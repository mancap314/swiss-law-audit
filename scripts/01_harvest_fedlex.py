#!/usr/bin/env python3
"""
Step 1: Harvest full Swiss Federal Legislation catalog from Fedlex SPARQL
and download Akoma Ntoso XML files (DE, FR, IT) for all active & future-scheduled acts.
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import sys
import time
import urllib.parse
from pathlib import Path

import httpx

SPARQL_ENDPOINT = "https://fedlex.data.admin.ch/sparqlendpoint"
TODAY = "2026-12-09"
ROOT = Path("/home/antigravity/swiss-law-audit")
DATA_DIR = ROOT / "data"
XML_DIR = DATA_DIR / "fedlex_xml"
CATALOG_PATH = DATA_DIR / "fedlex_catalog.json"

LANG_MAP = {
    "http://publications.europa.eu/resource/authority/language/DEU": "de",
    "http://publications.europa.eu/resource/authority/language/FRA": "fr",
    "http://publications.europa.eu/resource/authority/language/ITA": "it",
}

HEADERS = {
    "User-Agent": "SwissLawAudit/1.0 (formal verification research; polite rate limits)",
}


def sparql_query(client: httpx.Client, query: str, label: str = "") -> list[dict]:
    for attempt in range(5):
        try:
            r = client.post(
                SPARQL_ENDPOINT,
                data={"query": query},
                headers={**HEADERS, "Accept": "application/sparql-results+json"},
                timeout=120.0,
            )
            r.raise_for_status()
            return r.json()["results"]["bindings"]
        except Exception as e:
            print(f"[SPARQL {label}] attempt {attempt+1} failed: {e}", flush=True)
            time.sleep(2 ** attempt)
    raise RuntimeError(f"SPARQL query failed after 5 attempts: {label}")


def sparql_keyset(client: httpx.Client, template_query: str, label: str, page_size: int = 5000) -> list[dict]:
    """Keyset pagination over ?work URI using STR(?work) > cursor so Virtuoso never hits OFFSET>=10000 cap."""
    all_rows = []
    cursor = ""
    while True:
        filt = f'FILTER(STR(?work) > "{cursor}")' if cursor else ""
        q = template_query.replace("/*CURSOR*/", filt) + f"\nORDER BY ?work\nLIMIT {page_size}"
        rows = sparql_query(client, q, f"{label}@{len(all_rows)}")
        if not rows:
            break
        all_rows.extend(rows)
        last_uri = rows[-1]["work"]["value"]
        print(f"  [{label}] +{len(rows)} rows (total {len(all_rows)}, cursor=...{last_uri[-28:]})", flush=True)
        if len(rows) < page_size:
            break
        # Important: if multiple rows share last_uri at page boundary, re-fetch last_uri cleanly by advancing cursor
        # only if last_uri != cursor; to avoid losing rows on same ?work, fetch all rows for last_uri separately if needed
        if last_uri == cursor:
            break
        # Fetch any remaining rows for exact last_uri so we never drop multi-valued rows at boundary
        boundary_q = template_query.replace("/*CURSOR*/", f'FILTER(?work = <{last_uri}>)')
        b_rows = sparql_query(client, boundary_q, f"{label}@boundary")
        # Remove partial last_uri rows from tail and replace with complete boundary rows
        while all_rows and all_rows[-1]["work"]["value"] == last_uri:
            all_rows.pop()
        all_rows.extend(b_rows)
        cursor = last_uri
    return all_rows


def harvest_catalog() -> dict:
    print("=== Harvesting Fedlex SPARQL Catalog (Keyset Pagination) ===", flush=True)
    with httpx.Client(http2=False) as client:
        # 1. Core work metadata for all ConsolidationAbstracts
        q_works = """
PREFIX jolux: <http://data.legilux.public.lu/resource/ontology/jolux#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
SELECT DISTINCT ?work ?sr ?histId ?status ?dateDoc ?datePub ?dateInForce ?dateEnd ?basicAct WHERE {
  ?work a jolux:ConsolidationAbstract .
  /*CURSOR*/
  OPTIONAL {
    ?work jolux:classifiedByTaxonomyEntry ?tax .
    ?tax skos:notation ?sr .
  }
  OPTIONAL { ?work jolux:historicalLegalId ?histId . }
  OPTIONAL { ?work jolux:inForceStatus ?status . }
  OPTIONAL { ?work jolux:dateDocument ?dateDoc . }
  OPTIONAL { ?work jolux:firstPublicationDate ?datePub . }
  OPTIONAL { ?work jolux:dateEntryInForce ?dateInForce . }
  OPTIONAL { ?work jolux:dateNoLongerInForce ?dateEnd . }
  OPTIONAL { ?work jolux:basicAct ?basicAct . }
}
"""
        work_rows = sparql_keyset(client, q_works, "works", page_size=5000)
        works: dict[str, dict] = {}
        for b in work_rows:
            uri = b["work"]["value"]
            w = works.setdefault(uri, {
                "uri": uri,
                "eli_web": uri.replace("https://fedlex.data.admin.ch/", "https://www.fedlex.admin.ch/"),
                "sr": "",
                "all_srs": [],
                "status_code": "",
                "date_document": "",
                "date_publication": "",
                "date_entry_in_force": "",
                "date_no_longer_in_force": "",
                "basic_act": "",
                "titles": {},
                "short_titles": {},
            })
            sr = b.get("sr", {}).get("value") or b.get("histId", {}).get("value") or ""
            if sr:
                if not w["sr"]:
                    w["sr"] = sr
                if sr not in w["all_srs"]:
                    w["all_srs"].append(sr)
            if "status" in b and not w["status_code"]:
                w["status_code"] = b["status"]["value"].split("/")[-1]
            if "dateDoc" in b and not w["date_document"]:
                w["date_document"] = b["dateDoc"]["value"]
            if "datePub" in b and not w["date_publication"]:
                w["date_publication"] = b["datePub"]["value"]
            if "dateInForce" in b and not w["date_entry_in_force"]:
                w["date_entry_in_force"] = b["dateInForce"]["value"]
            if "dateEnd" in b and not w["date_no_longer_in_force"]:
                w["date_no_longer_in_force"] = b["dateEnd"]["value"]
            if "basicAct" in b and not w["basic_act"]:
                w["basic_act"] = b["basicAct"]["value"]

        print(f"Total unique ConsolidationAbstracts: {len(works)}", flush=True)

        # 2. Titles & short titles in DE, FR, IT
        q_titles = """
PREFIX jolux: <http://data.legilux.public.lu/resource/ontology/jolux#>
SELECT DISTINCT ?work ?lang ?title ?shortTitle ?altTitle WHERE {
  ?work a jolux:ConsolidationAbstract ;
        jolux:isRealizedBy ?expr .
  /*CURSOR*/
  ?expr jolux:language ?lang .
  VALUES ?lang {
    <http://publications.europa.eu/resource/authority/language/DEU>
    <http://publications.europa.eu/resource/authority/language/FRA>
    <http://publications.europa.eu/resource/authority/language/ITA>
  }
  OPTIONAL { ?expr jolux:title ?title . }
  OPTIONAL { ?expr jolux:titleShort ?shortTitle . }
  OPTIONAL { ?expr jolux:titleAlternative ?altTitle . }
}
"""
        title_rows = sparql_keyset(client, q_titles, "titles", page_size=5000)
        for b in title_rows:
            uri = b["work"]["value"]
            if uri not in works:
                continue
            lang = LANG_MAP.get(b["lang"]["value"])
            if not lang:
                continue
            if "title" in b and lang not in works[uri]["titles"]:
                works[uri]["titles"][lang] = b["title"]["value"]
            st = b.get("shortTitle", {}).get("value") or b.get("altTitle", {}).get("value")
            if st and lang not in works[uri]["short_titles"]:
                works[uri]["short_titles"][lang] = st

        # 3. Latest current (<= TODAY) and any future (> TODAY) Consolidation XML URLs for active / not-yet-in-force works
        q_xml = f"""
PREFIX jolux: <http://data.legilux.public.lu/resource/ontology/jolux#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?work ?dateApp ?lang ?xmlUrl WHERE {{
  ?work a jolux:ConsolidationAbstract .
  /*CURSOR*/
  FILTER NOT EXISTS {{
    ?work jolux:dateNoLongerInForce ?end .
    FILTER(?end <= "{TODAY}"^^xsd:date)
  }}
  ?cons jolux:isMemberOf ?work ;
        jolux:dateApplicability ?dateApp ;
        jolux:isRealizedBy ?expr .
  ?expr jolux:language ?lang ;
        jolux:isEmbodiedBy ?manif .
  VALUES ?lang {{
    <http://publications.europa.eu/resource/authority/language/DEU>
    <http://publications.europa.eu/resource/authority/language/FRA>
    <http://publications.europa.eu/resource/authority/language/ITA>
  }}
  ?manif jolux:format <http://publications.europa.eu/resource/authority/file-type/XML> ;
         jolux:isExemplifiedBy ?xmlUrl .
}}
"""
        xml_rows = sparql_keyset(client, q_xml, "xml_manifestations", page_size=5000)

        # Group by work -> lang -> latest <= TODAY, plus earliest > TODAY
        per_work_lang: dict[str, dict[str, list[tuple[str, str]]]] = {}
        for b in xml_rows:
            uri = b["work"]["value"]
            if uri not in works:
                continue
            lang = LANG_MAP.get(b["lang"]["value"])
            if not lang:
                continue
            date_app = b["dateApp"]["value"]
            xml_url = b["xmlUrl"]["value"]
            per_work_lang.setdefault(uri, {}).setdefault(lang, []).append((date_app, xml_url))

        for uri, lang_dict in per_work_lang.items():
            current_xml = {}
            future_xml = {}
            for lang, items in lang_dict.items():
                items_sorted = sorted(set(items), key=lambda x: (x[0], x[1]))
                past_or_now = [it for it in items_sorted if it[0] <= TODAY]
                future = [it for it in items_sorted if it[0] > TODAY]
                if past_or_now:
                    current_xml[lang] = {"date": past_or_now[-1][0], "url": past_or_now[-1][1]}
                if future:
                    future_xml[lang] = {"date": future[0][0], "url": future[0][1]}
            works[uri]["current_xml"] = current_xml
            works[uri]["future_xml"] = future_xml

        for w in works.values():
            w.setdefault("current_xml", {})
            w.setdefault("future_xml", {})
            # Determine active / repealed / future status
            end = w["date_no_longer_in_force"]
            start = w["date_entry_in_force"]
            if end and end <= TODAY:
                w["lifecycle"] = "repealed"
            elif end and end > TODAY:
                w["lifecycle"] = "scheduled_repeal"
            elif w["status_code"] == "3":
                w["lifecycle"] = "repealed"
            elif w["status_code"] == "4" or (start and start > TODAY):
                w["lifecycle"] = "not_yet_in_force"
            elif w["status_code"] == "1":
                w["lifecycle"] = "not_published_sr"
            else:
                w["lifecycle"] = "active"
            w["is_treaty"] = w["sr"].startswith("0.")

    catalog = {
        "harvested_at": TODAY,
        "total_works": len(works),
        "works": works,
    }
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CATALOG_PATH.write_text(json.dumps(catalog, ensure_ascii=False))
    # Print summary
    from collections import Counter
    lc = Counter(w["lifecycle"] for w in works.values())
    with_xml = sum(1 for w in works.values() if w["current_xml"])
    domestic_xml = sum(1 for w in works.values() if w["current_xml"] and not w["is_treaty"])
    treaty_xml = sum(1 for w in works.values() if w["current_xml"] and w["is_treaty"])
    print(f"Saved catalog: {CATALOG_PATH}", flush=True)
    print(f"Lifecycle counts: {dict(lc)}", flush=True)
    print(f"Works with current XML: {with_xml} (domestic SR: {domestic_xml}, treaties 0.x: {treaty_xml})", flush=True)
    return catalog


def safe_filename(uri: str, date_str: str) -> str:
    slug = uri.replace("https://fedlex.data.admin.ch/", "").replace("/", "_")
    slug = re.sub(r"[^a-zA-Z0-9_.-]", "_", slug)
    return f"{slug}__{date_str}.xml"


async def download_all_xml(catalog: dict, concurrency: int = 20):
    print("=== Downloading Fedlex Akoma Ntoso XML (DE, FR, IT) ===", flush=True)
    tasks_list = []
    for uri, w in catalog["works"].items():
        # Download current_xml for ALL works that have it (active, scheduled_repeal, not_yet_in_force)
        for lang, info in w.get("current_xml", {}).items():
            out_dir = XML_DIR / lang
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / safe_filename(uri, info["date"])
            tasks_list.append((info["url"], out_path))
        # Also download future_xml (DE) so we can verify future-breaking changes!
        for lang, info in w.get("future_xml", {}).items():
            if lang == "de":
                out_dir = XML_DIR / "future_de"
                out_dir.mkdir(parents=True, exist_ok=True)
                out_path = out_dir / safe_filename(uri, info["date"])
                tasks_list.append((info["url"], out_path))

    todo = [(u, p) for (u, p) in tasks_list if not (p.exists() and p.stat().st_size > 100)]
    print(f"Total XML targets: {len(tasks_list)}, already cached: {len(tasks_list)-len(todo)}, to download: {len(todo)}", flush=True)
    if not todo:
        return

    sem = asyncio.Semaphore(concurrency)
    ok = 0
    failed = 0
    t0 = time.time()

    limits = httpx.Limits(max_connections=concurrency + 5, max_keepalive_connections=concurrency)
    async with httpx.AsyncClient(headers=HEADERS, limits=limits, timeout=45.0, follow_redirects=True) as client:
        async def fetch_one(url: str, path: Path):
            nonlocal ok, failed
            async with sem:
                for attempt in range(4):
                    try:
                        r = await client.get(url)
                        if r.status_code == 200 and len(r.content) > 50:
                            tmp = path.with_suffix(".tmp")
                            tmp.write_bytes(r.content)
                            tmp.replace(path)
                            ok += 1
                            if (ok + failed) % 500 == 0:
                                dt = time.time() - t0
                                rate = (ok + failed) / max(dt, 0.1)
                                print(f"  XML progress: {ok+failed}/{len(todo)} (ok={ok}, fail={failed}, {rate:.1f}/s)", flush=True)
                            return
                        if r.status_code in (404, 410):
                            failed += 1
                            return
                    except Exception:
                        pass
                    await asyncio.sleep(0.5 * (attempt + 1))
                failed += 1

        await asyncio.gather(*(fetch_one(u, p) for u, p in todo))

    print(f"Finished XML downloads: ok={ok}, failed={failed}, elapsed={time.time()-t0:.1f}s", flush=True)


def main():
    if CATALOG_PATH.exists() and "--refresh-catalog" not in sys.argv:
        print(f"Loading cached catalog from {CATALOG_PATH}", flush=True)
        catalog = json.loads(CATALOG_PATH.read_text())
    else:
        catalog = harvest_catalog()
    asyncio.run(download_all_xml(catalog))


if __name__ == "__main__":
    main()
