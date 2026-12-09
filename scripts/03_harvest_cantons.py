#!/usr/bin/env python3
"""
Step 3: Harvest all 26 Swiss cantons from official cantonal portals + LexFind fallback.
  - 19 LexWork cantons (AG, AI, AR, BE, BL, BS, FR, GL, GR, LU, NW, OW, SG, SH, SO, TG, UR, VS, ZG)
    including secondary languages for bilingual/trilingual cantons (BE, FR, VS, GR).
  - 2 SIL cantons (GE, NE)
  - 3 custom official portals (VD BLV JSON API, TI RLeggi, ZH zh.ch + PDF)
  - 2 LexFind cantons (JU, SZ) + LexFind catalog metadata for ZH complement

Runs all 26 cantons in parallel (one polite worker per canton) and writes resumable
JSONL files to data/cantonal/{CANTON}.jsonl.
"""
from __future__ import annotations

import concurrent.futures
import html as html_lib
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx
from bs4 import BeautifulSoup, Tag

ROOT = Path("/home/antigravity/swiss-law-audit")
OUT_DIR = ROOT / "data" / "cantonal"
OUT_DIR.mkdir(parents=True, exist_ok=True)

USER_AGENT = "SwissLawAudit/1.0 (formal verification research; polite rate limits)"

LEXWORK_HOSTS: dict[str, str] = {
    "AG": "gesetzessammlungen.ag.ch",
    "AI": "ai.clex.ch",
    "AR": "ar.clex.ch",
    "BE": "www.belex.sites.be.ch",
    "BL": "bl.clex.ch",
    "BS": "www.gesetzessammlung.bs.ch",
    "FR": "fr.clex.ch",
    "GL": "gl.clex.ch",
    "GR": "www.gr-lex.gr.ch",
    "LU": "srl.lu.ch",
    "NW": "nw.clex.ch",
    "OW": "ow.clex.ch",
    "SG": "www.gesetzessammlung.sg.ch",
    "SH": "sh.clex.ch",
    "SO": "bgs.so.ch",
    "TG": "www.rechtsbuch.tg.ch",
    "UR": "rechtsbuch.ur.ch",
    "VS": "vs.clex.ch",
    "ZG": "zg.clex.ch",
}

CANTON_LANG: dict[str, str] = {
    "AG": "de", "AI": "de", "AR": "de", "BE": "de", "BL": "de",
    "BS": "de", "FR": "fr", "GE": "fr", "GL": "de", "GR": "de",
    "JU": "fr", "LU": "de", "NE": "fr", "NW": "de", "OW": "de",
    "SG": "de", "SH": "de", "SO": "de", "SZ": "de", "TG": "de",
    "TI": "it", "UR": "de", "VD": "fr", "VS": "de", "ZG": "de",
    "ZH": "de",
}

BILINGUAL_SECONDARY: dict[str, list[str]] = {
    "BE": ["fr"],
    "FR": ["de"],
    "VS": ["fr"],
    "GR": ["it"],
}

SIL_CONFIG = {
    "NE": {"host": "rsn.ne.ch", "base_path": "/DATA/program/books/rsne", "lang": "fr"},
    "GE": {"host": "silgeneve.ch", "base_path": "/legis/program/books/rsg", "lang": "fr"},
}

LEXFIND_ENTITY_IDS = {"BE": 4, "GR": 10, "JU": 11, "SZ": 19, "ZH": 26}


def make_client(timeout: float = 35.0) -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": USER_AGENT},
        timeout=timeout,
        follow_redirects=True,
        limits=httpx.Limits(max_connections=8, max_keepalive_connections=4),
    )


def get_with_retry(client: httpx.Client, url: str, headers: dict | None = None, params: dict | None = None, delay: float = 0.08) -> httpx.Response | None:
    if delay > 0:
        time.sleep(delay)
    for attempt in range(4):
        try:
            r = client.get(url, headers=headers, params=params)
            if r.status_code == 200:
                return r
            if r.status_code in (404, 410, 403):
                return r
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(1.5 * (attempt + 1))
                continue
            return r
        except Exception:
            time.sleep(1.0 * (attempt + 1))
    return None


def clean_html_snippet(h: str) -> tuple[str, list[dict]]:
    """Return (clean_text, links) from an HTML snippet."""
    if not h:
        return "", []
    links = []
    for m in re.finditer(r"<a\s+[^>]*href=['\"]([^'\"]+)['\"][^>]*>(.*?)</a>", h, flags=re.S | re.I):
        href = html_lib.unescape(m.group(1)).strip()
        ltxt = re.sub(r"<[^>]+>", "", m.group(2))
        ltxt = html_lib.unescape(re.sub(r"\s+", " ", ltxt)).strip()
        if href and not href.startswith("#fn"):
            links.append({"href": href, "text": ltxt})

    # Remove superscript footnote numbers so they don't fuse with words/numbers
    t = re.sub(r"<a\s+[^>]*class=['\"][^'\"]*footnote[^'\"]*['\"][^>]*>.*?</a>", "", h, flags=re.S | re.I)
    t = re.sub(r"<sup[^>]*class=['\"][^'\"]*footnote[^'\"]*['\"][^>]*>.*?</sup>", "", t, flags=re.S | re.I)
    t = re.sub(r"<br\s*/?>", "\n", t, flags=re.I)
    t = re.sub(r"</(?:p|div|li|tr)>", "\n", t, flags=re.I)
    t = re.sub(r"<span\s+class=['\"]number['\"]>([^<]*)</span>", r"\1 ", t, flags=re.I)
    t = re.sub(r"<span\s+class=['\"]article_symbol['\"]>([^<]*)</span>", r"\1", t, flags=re.I)
    t = re.sub(r"<[^>]+>", "", t)
    t = html_lib.unescape(t)
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in t.split("\n")]
    lines = [ln for ln in lines if ln]
    return "\n".join(lines), links


def segment_plain_articles(text: str) -> list[dict]:
    """Segment plain text (PDF/HTML) into articles."""
    pattern = re.compile(
        r"(?m)^((?:Art\.?|§)\s*(\d+(?:\s*[a-z](?:bis|ter|quater)?)?(?:bis|ter|quater|quinquies|sexies)?)\b[^\n]*)"
    )
    matches = list(pattern.finditer(text))
    articles = []
    for i, m in enumerate(matches):
        num = re.sub(r"\s+", "", m.group(2))
        first_line = m.group(1).strip()
        heading = first_line[len(m.group(0).split(m.group(2))[0]) + len(m.group(2)):].strip(" .:\t")
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        body = text[start:end].strip()
        articles.append({
            "article_num": num,
            "heading": heading[:200],
            "section_heading": "",
            "text": body,
            "paragraphs": [],
            "links": [],
        })
    return articles


def extract_pdf_text(pdf_bytes: bytes) -> tuple[str, list[dict]]:
    import pymupdf
    try:
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        full_text = "\n".join(page.get_text() for page in doc)
        doc.close()
    except Exception:
        return "", []
    full_text = full_text.strip()
    return full_text, segment_plain_articles(full_text)


# =========================================================================
# 1. LexWork Harvester (19 cantons)
# =========================================================================
def walk_lexwork_tree(node: dict, lang: str, articles: list[dict], section_heading: str = ""):
    ntype = node.get("type", "")
    tdict = node.get("text") or {}
    title_text = tdict.get(lang, "") if isinstance(tdict, dict) else ""
    hc_dict = node.get("html_content") or {}
    hc = hc_dict.get(lang, "") if isinstance(hc_dict, dict) else ""

    if ntype == "title":
        h = title_text or clean_html_snippet(hc)[0]
        if h:
            num_d = node.get("number") or {}
            num = num_d.get(lang, "") if isinstance(num_d, dict) else ""
            section_heading = f"{num} {h}".strip() if num else h
    elif ntype == "article":
        num_d = node.get("number") or {}
        raw_num = num_d.get(lang, "") if isinstance(num_d, dict) else ""
        art_num = re.sub(r"^[§Art.\s]+", "", html_lib.unescape(raw_num)).strip()
        art_heading = html_lib.unescape(title_text).strip() if title_text else ""

        paragraphs = []
        all_links = []
        para_texts = []

        def collect_child(ch: dict, depth: int = 0) -> str:
            ct = ch.get("type", "")
            if ct in ("footnote_reference", "footnote"):
                return ""
            ch_hc = (ch.get("html_content") or {}).get(lang, "") if isinstance(ch.get("html_content"), dict) else ""
            txt, lks = clean_html_snippet(ch_hc)
            all_links.extend(lks)
            sub_parts = []
            for sub in ch.get("children", []):
                st = collect_child(sub, depth + 1)
                if st:
                    sub_parts.append(st)
            combined = txt + ("\n" + "\n".join(sub_parts) if sub_parts else "")
            if ct == "paragraph" and combined.strip():
                pnum_m = re.match(r"^(\d+[a-z]?)\s+", combined.strip())
                pnum = pnum_m.group(1) if pnum_m else ""
                paragraphs.append({"num": pnum, "text": combined.strip()})
            return combined.strip()

        for ch in node.get("children", []):
            pt = collect_child(ch)
            if pt:
                para_texts.append(pt)

        # Also check if repealed marker is directly inside article html_content
        art_text = "\n".join(para_texts).strip()
        if not art_text and hc:
            t_hc, l_hc = clean_html_snippet(hc)
            all_links.extend(l_hc)
            # Strip leading Art. X heading
            if t_hc and ("aufgehoben" in t_hc.lower() or "abrog" in t_hc.lower()):
                art_text = t_hc

        if art_num or art_text or art_heading:
            articles.append({
                "article_num": art_num,
                "heading": art_heading,
                "section_heading": section_heading,
                "text": art_text,
                "paragraphs": paragraphs,
                "links": all_links,
            })
        return

    for ch in node.get("children", []):
        walk_lexwork_tree(ch, lang, articles, section_heading)


def harvest_lexwork(canton: str) -> dict:
    host = LEXWORK_HOSTS[canton]
    base_url = f"https://{host}"
    primary_lang = CANTON_LANG[canton]
    out_path = OUT_DIR / f"{canton}.jsonl"
    done_keys: set[tuple[str, str]] = set()

    if out_path.exists():
        for line in out_path.read_text(errors="replace").splitlines():
            try:
                obj = json.loads(line)
                done_keys.add((obj["sr_number"], obj["language"]))
            except Exception:
                pass

    client = make_client(timeout=35.0)
    idx_resp = get_with_retry(client, f"{base_url}/api/{primary_lang}/texts_of_law/lightweight_index", headers={"Accept": "application/json"}, delay=0.0)
    if not idx_resp or idx_resp.status_code != 200:
        return {"canton": canton, "status": "INDEX_FAILED", "count": len(done_keys)}

    idx_data = idx_resp.json()
    stubs = []
    seen_sr = set()
    for _cat, items in idx_data.items():
        for item in items:
            sr = str(item.get("systematic_number", "")).strip()
            if not sr or sr in seen_sr:
                continue
            seen_sr.add(sr)
            stubs.append(item)

    langs_to_fetch = [primary_lang] + BILINGUAL_SECONDARY.get(canton, [])
    fetched = 0
    failed = 0
    t0 = time.time()

    with out_path.open("a", encoding="utf-8") as fp:
        for i, stub in enumerate(stubs):
            sr = str(stub["systematic_number"]).strip()
            for lang in langs_to_fetch:
                if (sr, lang) in done_keys:
                    continue
                r = get_with_retry(
                    client,
                    f"{base_url}/api/{lang}/texts_of_law/{sr}/show_as_json",
                    headers={"Accept": "application/json"},
                    delay=0.12,
                )
                if not r or r.status_code != 200:
                    failed += 1
                    continue
                try:
                    j = r.json()
                    tol = j["text_of_law"]
                    sv = tol.get("selected_version") or tol.get("current_version") or {}
                    jc = sv.get("json_content") or {}
                    articles = []
                    text_source = "lexwork_json"
                    full_text = ""
                    if jc and isinstance(jc, dict) and jc.get("document"):
                        content_node = jc["document"].get("content") or {}
                        walk_lexwork_tree(content_node, lang, articles)
                        full_text = "\n\n".join(
                            f"Art. {a['article_num']} {a['heading']}\n{a['text']}".strip() for a in articles
                        )
                    # Collect footer/footnotes & external_links
                    ext_links = sv.get("external_links") or []
                    footer_html = ""
                    if jc and isinstance(jc, dict) and jc.get("document"):
                        ft = jc["document"].get("footer") or {}
                        footer_html = ft.get(lang, "") if isinstance(ft, dict) else ""
                    footer_text, footer_links = clean_html_snippet(footer_html)

                    # PDF fallback if no structured articles
                    if not articles and not full_text.strip():
                        pdf_link = sv.get("pdf_link_tol") or tol.get("pdf_link") or ""
                        if pdf_link:
                            parsed = urlparse(pdf_link)
                            pdf_url = pdf_link if parsed.scheme else f"{base_url}{pdf_link}"
                            if parsed.netloc in ("", host) or re.match(r"^/api/[a-z]{2}/versions/\d+/pdf_file", parsed.path or ""):
                                if parsed.netloc and parsed.netloc != host:
                                    pdf_url = f"{base_url}{parsed.path}" + (f"?{parsed.query}" if parsed.query else "")
                                pr = get_with_retry(client, pdf_url, headers={"Accept": "application/pdf,*/*"}, delay=0.1)
                                if pr and pr.status_code == 200 and pr.content.startswith(b"%PDF"):
                                    full_text, articles = extract_pdf_text(pr.content)
                                    text_source = "lexwork_pdf"

                    row = {
                        "canton": canton,
                        "sr_number": tol.get("systematic_number") or sr,
                        "title": tol.get("title") or stub.get("title") or "",
                        "abbreviation": tol.get("abbreviation") or "",
                        "language": lang,
                        "is_active": not bool(tol.get("abrogated", False)),
                        "abrogated_date": tol.get("abrogated_dates_str_short") or tol.get("abrogated_dates_str") or "",
                        "abrogated_scheduled": bool(tol.get("abrogated_scheduled", False)),
                        "abrogated_scheduled_date": tol.get("abrogated_scheduled_date_str_short") or tol.get("abrogated_scheduled_date_str") or "",
                        "has_future_versions": bool(tol.get("future_versions")),
                        "date_of_decision": tol.get("date_of_decision") or "",
                        "version_active_since": tol.get("publication_enactment") or tol.get("enactment") or "",
                        "original_url": f"{base_url}/app/{lang}/texts_of_law/{sr}",
                        "text_source": text_source,
                        "external_links": ext_links,
                        "footer_links": footer_links,
                        "articles": articles,
                        "full_text": full_text[:250000],
                    }
                    fp.write(json.dumps(row, ensure_ascii=False) + "\n")
                    done_keys.add((sr, lang))
                    fetched += 1
                except Exception:
                    failed += 1
            if (i + 1) % 150 == 0:
                print(f"  [{canton}] {i+1}/{len(stubs)} laws (fetched={fetched}, fail={failed}, {time.time()-t0:.0f}s)", flush=True)

    client.close()
    print(f"[DONE {canton}] total_rows={len(done_keys)}, new={fetched}, fail={failed}, {time.time()-t0:.1f}s", flush=True)
    return {"canton": canton, "status": "OK", "total_stubs": len(stubs), "rows": len(done_keys), "failed": failed}


# =========================================================================
# 2. SIL Harvester (GE, NE)
# =========================================================================
def harvest_sil(canton: str) -> dict:
    cfg = SIL_CONFIG[canton]
    data_base = f"https://{cfg['host']}{cfg['base_path']}"
    out_path = OUT_DIR / f"{canton}.jsonl"
    done_srs: set[str] = set()
    if out_path.exists():
        for line in out_path.read_text(errors="replace").splitlines():
            try:
                done_srs.add(json.loads(line)["sr_number"])
            except Exception:
                pass

    client = make_client(timeout=35.0)
    r = get_with_retry(client, f"{data_base}/content.htm", delay=0.0)
    if not r or r.status_code != 200:
        return {"canton": canton, "status": "INDEX_FAILED", "rows": len(done_srs)}

    text_toc = r.content.decode("windows-1252", errors="replace")
    pattern = re.compile(r"href=['\"]htm/([^'\"]+\.htm)['\"]>([^<]+)<", re.I)
    stubs = []
    seen = set()
    for m in pattern.finditer(text_toc):
        fname = m.group(1)
        if fname in seen:
            continue
        seen.add(fname)
        raw = html_lib.unescape(m.group(2).strip())
        # Extract SR (numeric or Geneva alphanumeric like A 1 01)
        m_sr = re.match(r"^([A-Z]\s+\d+(?:\s+\d+)*|\d+(?:\.\d+)*[a-z]?)\s+(.*)$", raw)
        if m_sr:
            sr = re.sub(r"\s+", " ", m_sr.group(1)).strip()
            title = m_sr.group(2).strip()
        else:
            sr = fname.replace(".htm", "")
            title = raw
        stubs.append({"sr": sr, "title": title, "url": f"{data_base}/htm/{fname}"})

    fetched = 0
    failed = 0
    t0 = time.time()
    with out_path.open("a", encoding="utf-8") as fp:
        for i, st in enumerate(stubs):
            if st["sr"] in done_srs:
                continue
            lr = get_with_retry(client, st["url"], delay=0.12)
            if not lr or lr.status_code != 200:
                failed += 1
                continue
            law_html = lr.content.decode("windows-1252", errors="replace")
            bm = re.search(r"<body[^>]*>(.*)</body>", law_html, re.S | re.I)
            body = bm.group(1) if bm else law_html
            body = re.sub(r"<(script|style)[^>]*>.*?</\1>", "", body, flags=re.S | re.I)
            full_text, links = clean_html_snippet(body)
            articles = segment_plain_articles(full_text)
            row = {
                "canton": canton,
                "sr_number": st["sr"],
                "title": st["title"],
                "abbreviation": "",
                "language": "fr",
                "is_active": True,
                "abrogated_date": "",
                "abrogated_scheduled": False,
                "abrogated_scheduled_date": "",
                "has_future_versions": False,
                "date_of_decision": "",
                "version_active_since": "",
                "original_url": st["url"],
                "text_source": "sil_html",
                "external_links": [],
                "footer_links": links[:200],
                "articles": articles,
                "full_text": full_text[:250000],
            }
            fp.write(json.dumps(row, ensure_ascii=False) + "\n")
            done_srs.add(st["sr"])
            fetched += 1
            if (i + 1) % 200 == 0:
                print(f"  [{canton}] {i+1}/{len(stubs)} (fetched={fetched}, fail={failed}, {time.time()-t0:.0f}s)", flush=True)

    client.close()
    print(f"[DONE {canton}] rows={len(done_srs)}, new={fetched}, fail={failed}, {time.time()-t0:.1f}s", flush=True)
    return {"canton": canton, "status": "OK", "total_stubs": len(stubs), "rows": len(done_srs), "failed": failed}


# =========================================================================
# 3. VD Harvester (Base législative vaudoise)
# =========================================================================
def harvest_vd() -> dict:
    canton = "VD"
    base = "https://prestations.vd.ch/pub/blv-publication"
    out_path = OUT_DIR / "VD.jsonl"
    done_ids: set[str] = set()
    if out_path.exists():
        for line in out_path.read_text(errors="replace").splitlines():
            try:
                obj = json.loads(line)
                done_ids.add(str(obj.get("source_key") or obj["sr_number"]))
            except Exception:
                pass

    client = make_client(timeout=45.0)
    # Prime session
    get_with_retry(client, base + "/", delay=0.0)
    client.headers["Referer"] = base + "/"

    # Fetch all MAJEUR acts in force (laws, regulations, concordats)
    search_url = base + "/api/actes/rechercher?textes=ABREVIATION%2CCOTE%2CTITRE&statuts=EN_VIGUEUR&importances=MAJEUR&categories=CONSOLIDE&sortBy=COTE"
    r = get_with_retry(client, search_url, headers={"Accept": "application/json, text/plain, */*"}, delay=0.3)
    if not r or r.status_code != 200:
        return {"canton": "VD", "status": "INDEX_FAILED", "rows": len(done_ids)}
    acts = r.json()

    fetched = 0
    failed = 0
    t0 = time.time()
    with out_path.open("a", encoding="utf-8") as fp:
        for i, a in enumerate(acts):
            aid = str(a["id"])
            if aid in done_ids:
                continue
            cote = a["cote"]
            cat = (a.get("categorie") or "CONSOLIDE").upper()
            vr = get_with_retry(
                client,
                f"{base}/api/actes/{cat}",
                headers={"Accept": "application/json, text/plain, */*"},
                params={"id": a["id"], "cote": cote},
                delay=0.35,
            )
            if not vr or vr.status_code != 200:
                failed += 1
                continue
            versions = vr.json()
            cur = next((v for v in versions if v.get("versionType") == "ACTUELLE"), None)
            if not cur:
                in_f = [v for v in versions if v.get("statut") == "EN_VIGUEUR"]
                cur = (in_f or versions)[-1] if versions else None
            if not cur or not cur.get("htmlId"):
                failed += 1
                continue
            hr = get_with_retry(client, f"{base}/api/actes/{cur['htmlId']}/html", delay=0.35)
            if not hr or hr.status_code != 200 or "akn-" not in hr.text:
                failed += 1
                continue

            soup = BeautifulSoup(hr.text, "lxml")
            root = soup.body or soup
            for sel in (".akn-modifiants-container", ".akn-modifiants", ".akn-modification", ".akn-modifiant-number", ".popper", "script", "style", ".nav", ".akn-commentaire-link"):
                for n in root.select(sel):
                    n.decompose()

            articles = []
            parts = []
            for cont in root.find_all("div", class_="akn-article-container"):
                num_td = cont.find("td", class_="akn-num")
                num_raw = num_td.get_text(" ", strip=True) if num_td else ""
                m = re.match(r"^\s*Art(?:icle)?\.?\s*(.+?)\s*$", num_raw, re.I)
                art_num = m.group(1) if m else num_raw
                hd_div = cont.find("div", class_="akn-heading")
                heading = hd_div.get_text(" ", strip=True) if hd_div else ""
                body = cont.find_next_sibling("div")
                lines = []
                paragraphs = []
                if body is not None and "collapse" in (body.get("class") or []):
                    for el in body.find_all(True):
                        cls = el.get("class") or []
                        if "akn-alinea" in cls:
                            sup = el.find("sup", class_="akn-sup-num")
                            pnum = sup.get_text(" ", strip=True) if sup else ""
                            if sup:
                                sup.extract()
                            ptxt = re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip()
                            line = f"{pnum} {ptxt}".strip()
                            if line:
                                lines.append(line)
                                paragraphs.append({"num": pnum, "text": line})
                        elif "akn-point" in cls:
                            pn = el.find("td", class_="akn-num")
                            pc = el.find("td", class_="akn-pointContent")
                            if pc:
                                line = f"{pn.get_text(' ', strip=True) if pn else ''} {pc.get_text(' ', strip=True)}".strip()
                                lines.append(re.sub(r"\s+", " ", line))
                text = "\n".join(lines)
                if text or heading:
                    articles.append({
                        "article_num": art_num,
                        "heading": heading,
                        "section_heading": "",
                        "text": text,
                        "paragraphs": paragraphs,
                        "links": [],
                    })
                    parts.append(f"Art. {art_num} {heading}\n{text}".strip())

            row = {
                "canton": "VD",
                "sr_number": cote,
                "source_key": aid,
                "title": a.get("titreCompletSansCote") or a.get("titre") or "",
                "abbreviation": a.get("abreviation") or "",
                "language": "fr",
                "is_active": True,
                "abrogated_date": "",
                "abrogated_scheduled": False,
                "abrogated_scheduled_date": "",
                "has_future_versions": any(v.get("versionType") == "FUTURE" for v in versions),
                "date_of_decision": a.get("dateAdoption") or "",
                "version_active_since": cur.get("versionDateMiseEnVigueur") or a.get("dateMiseEnVigueur") or "",
                "original_url": f"{base}/actes/{cat.lower()}/{cote}?id={aid}",
                "text_source": "blv_html",
                "external_links": [],
                "footer_links": [],
                "articles": articles,
                "full_text": "\n\n".join(parts)[:250000],
            }
            fp.write(json.dumps(row, ensure_ascii=False) + "\n")
            done_ids.add(aid)
            fetched += 1
            if (i + 1) % 100 == 0:
                print(f"  [VD] {i+1}/{len(acts)} (fetched={fetched}, fail={failed}, {time.time()-t0:.0f}s)", flush=True)

    client.close()
    print(f"[DONE VD] rows={len(done_ids)}, new={fetched}, fail={failed}, {time.time()-t0:.1f}s", flush=True)
    return {"canton": "VD", "status": "OK", "total_stubs": len(acts), "rows": len(done_ids), "failed": failed}


# =========================================================================
# 4. TI Harvester (www3.ti.ch/CAN/RLeggi)
# =========================================================================
def harvest_ti() -> dict:
    base = "https://www3.ti.ch/CAN/RLeggi/public/index.php"
    out_path = OUT_DIR / "TI.jsonl"
    done_ids: set[str] = set()
    if out_path.exists():
        for line in out_path.read_text(errors="replace").splitlines():
            try:
                obj = json.loads(line)
                done_ids.add(str(obj.get("source_key") or obj["sr_number"]))
            except Exception:
                pass

    client = make_client(timeout=35.0)
    r = get_with_retry(client, f"{base}/raccolta-leggi/elenco-atti", delay=0.0)
    if not r or r.status_code != 200:
        return {"canton": "TI", "status": "INDEX_FAILED", "rows": len(done_ids)}

    seen = {}
    for m in re.finditer(r'href="[^"]*legge-piatta/num/(\d+)"[^>]*>([^<]+)<', r.text):
        lid = m.group(1)
        if lid not in seen:
            seen[lid] = html_lib.unescape(m.group(2).strip())

    fetched = 0
    failed = 0
    t0 = time.time()
    items = sorted(seen.items(), key=lambda x: int(x[0]))
    with out_path.open("a", encoding="utf-8") as fp:
        for i, (lid, title_stub) in enumerate(items):
            if lid in done_ids:
                continue
            url = f"{base}/raccolta-leggi/legge-piatta/num/{lid}"
            lr = get_with_retry(client, url, delay=0.25)
            if not lr or lr.status_code != 200:
                failed += 1
                continue
            soup = BeautifulSoup(lr.text, "lxml")
            h1 = soup.find("h1")
            raw_h1 = h1.get_text(" ", strip=True) if h1 else title_stub
            m_sr = re.match(r"^(\d+(?:\.\d+)*)\s+(.*)$", raw_h1)
            if m_sr:
                sr = m_sr.group(1)
                title = m_sr.group(2).strip()
            else:
                sr_el = soup.find(class_=re.compile(r"numero", re.I))
                sr = re.search(r"[\d.]+", sr_el.get_text()).group(0).rstrip(".") if sr_el and re.search(r"[\d.]+", sr_el.get_text()) else lid
                title = raw_h1
            main = soup.find("div", id=re.compile(r"content|legge|main", re.I)) or soup.body or soup
            for s in main.find_all(["script", "style", "nav", "header", "footer"]):
                s.decompose()
            full_text, links = clean_html_snippet(str(main))
            articles = segment_plain_articles(full_text)
            row = {
                "canton": "TI",
                "sr_number": sr,
                "source_key": lid,
                "title": title,
                "abbreviation": "",
                "language": "it",
                "is_active": True,
                "abrogated_date": "",
                "abrogated_scheduled": False,
                "abrogated_scheduled_date": "",
                "has_future_versions": False,
                "date_of_decision": "",
                "version_active_since": "",
                "original_url": url,
                "text_source": "ti_html",
                "external_links": [],
                "footer_links": links[:200],
                "articles": articles,
                "full_text": full_text[:250000],
            }
            fp.write(json.dumps(row, ensure_ascii=False) + "\n")
            done_ids.add(lid)
            fetched += 1
            if (i + 1) % 150 == 0:
                print(f"  [TI] {i+1}/{len(items)} (fetched={fetched}, fail={failed}, {time.time()-t0:.0f}s)", flush=True)

    client.close()
    print(f"[DONE TI] rows={len(done_ids)}, new={fetched}, fail={failed}, {time.time()-t0:.1f}s", flush=True)
    return {"canton": "TI", "status": "OK", "total_stubs": len(items), "rows": len(done_ids), "failed": failed}


# =========================================================================
# 5. ZH Harvester (zh.ch JSON + PDF)
# =========================================================================
def harvest_zh() -> dict:
    search_url = "https://www.zh.ch/de/politik-staat/gesetze-beschluesse/gesetzessammlung/_jcr_content/main/lawcollectionsearch_312548694.zhweb-zhlex-ls.zhweb-cache.json"
    out_path = OUT_DIR / "ZH.jsonl"
    done_srs: set[str] = set()
    if out_path.exists():
        for line in out_path.read_text(errors="replace").splitlines():
            try:
                done_srs.add(json.loads(line)["sr_number"])
            except Exception:
                pass

    client = make_client(timeout=40.0)
    stubs = []
    page = 0
    total_exp = None
    while True:
        r = get_with_retry(client, search_url, params={"page": page} if page > 0 else None, delay=0.15)
        if not r or r.status_code != 200:
            break
        d = r.json()
        res = d.get("data") or []
        if total_exp is None:
            total_exp = d.get("numberOfResults", 0)
        if not res:
            break
        stubs.extend(res)
        if len(stubs) >= total_exp:
            break
        page += 1

    fetched = 0
    failed = 0
    t0 = time.time()
    with out_path.open("a", encoding="utf-8") as fp:
        for i, law in enumerate(stubs):
            sr = str(law.get("referenceNumber", "")).strip()
            if not sr or sr in done_srs:
                continue
            detail_url = f"https://www.zh.ch{law['link']}"
            dr = get_with_retry(client, detail_url, delay=0.15)
            if not dr or dr.status_code != 200:
                failed += 1
                continue
            m_pdf = re.search(r'href="(https?://[^"]*\.pdf[^"]*|https?://notes\.zh\.ch/[^"]*OpenAttachment[^"]*)"', dr.text, re.I)
            full_text, articles = "", []
            if m_pdf:
                pdf_url = html_lib.unescape(m_pdf.group(1))
                pr = get_with_retry(client, pdf_url, delay=0.1)
                if pr and pr.status_code == 200 and pr.content.startswith(b"%PDF"):
                    full_text, articles = extract_pdf_text(pr.content)
            if not full_text:
                failed += 1
                continue
            wdate = law.get("withdrawalDate") or ""
            row = {
                "canton": "ZH",
                "sr_number": sr,
                "title": law.get("enactmentTitle") or "",
                "abbreviation": "",
                "language": "de",
                "is_active": not bool(wdate),
                "abrogated_date": wdate,
                "abrogated_scheduled": False,
                "abrogated_scheduled_date": "",
                "has_future_versions": False,
                "date_of_decision": law.get("enactmentDate") or "",
                "version_active_since": law.get("enactmentDate") or "",
                "original_url": detail_url,
                "text_source": "zh_pdf",
                "external_links": [],
                "footer_links": [],
                "articles": articles,
                "full_text": full_text[:250000],
            }
            fp.write(json.dumps(row, ensure_ascii=False) + "\n")
            done_srs.add(sr)
            fetched += 1
            if (i + 1) % 100 == 0:
                print(f"  [ZH] {i+1}/{len(stubs)} (fetched={fetched}, fail={failed}, {time.time()-t0:.0f}s)", flush=True)

    client.close()
    print(f"[DONE ZH] rows={len(done_srs)}, new={fetched}, fail={failed}, {time.time()-t0:.1f}s", flush=True)
    return {"canton": "ZH", "status": "OK", "total_stubs": len(stubs), "rows": len(done_srs), "failed": failed}


# =========================================================================
# 6. LexFind Harvester (JU, SZ)
# =========================================================================
def harvest_lexfind(canton: str) -> dict:
    entity_id = LEXFIND_ENTITY_IDS[canton]
    lang = CANTON_LANG[canton]
    base = "https://www.lexfind.ch/api/fe"
    seeds = ["de", "et", "art"] if lang == "fr" else ["der", "und", "Art"]
    out_path = OUT_DIR / f"{canton}.jsonl"
    done_ids: set[int] = set()
    if out_path.exists():
        for line in out_path.read_text(errors="replace").splitlines():
            try:
                done_ids.add(int(json.loads(line)["lexfind_id"]))
            except Exception:
                pass

    client = make_client(timeout=35.0)
    laws: dict[int, dict] = {}
    for seed in seeds:
        before = len(laws)
        body = {
            "search_text": seed, "active_only": False,
            "search_in_systematic_number": False, "search_in_title": True,
            "search_in_keywords": True, "search_in_content": True,
            "use_global_systematics": True, "entity_filter": [entity_id],
            "systematic_filter": [], "category_filter": [], "direct_search": False,
        }
        try:
            r = client.post(f"{base}/{lang}/fulltext-search", json=body, headers={"Accept": "application/json"})
            if r.status_code != 200:
                continue
            d = r.json()
            sid, ssid = d.get("id"), d.get("session_id", "")
            if not sid:
                continue
        except Exception:
            continue
        page = 1
        total = None
        while True:
            r2 = get_with_retry(
                client,
                f"{base}/{lang}/fulltext-search/{sid}?session_id={ssid}&page_no={page}&results_per_page=60",
                headers={"Accept": "application/json"},
                delay=0.2,
            )
            if not r2 or r2.status_code != 200:
                break
            d2 = r2.json()
            tols = d2.get("texts_of_law_with_matches") or []
            if not tols:
                break
            for tol in tols:
                tid = tol.get("id")
                if not tid or tid in laws:
                    continue
                matches = tol.get("matches") or []
                m0 = matches[0] if matches else {}
                title = re.sub(r"<[^>]+>", "", m0.get("title_hl") or m0.get("title") or "").strip()
                is_active = bool(tol.get("is_active", True) and m0.get("is_active", True))
                orig_url = ""
                for dta in tol.get("dta_urls") or []:
                    if dta.get("original_url"):
                        orig_url = dta["original_url"]
                        if dta.get("language") == lang:
                            break
                laws[tid] = {
                    "lexfind_id": tid,
                    "sr_number": str(tol.get("systematic_number") or "").strip(),
                    "title": title,
                    "is_active": is_active,
                    "original_url": orig_url or f"https://www.lexfind.ch/tol/{tid}/{lang}",
                    "version_active_since": m0.get("version_active_since") or "",
                }
            if total is None:
                total = sum(x.get("number_of_results", 0) for x in d2.get("results", []))
            if page >= max(1, (total + 59) // 60):
                break
            page += 1
        if len(laws) >= 50 and (len(laws) - before) <= max(5, len(laws) // 100) and seed != seeds[0]:
            break

    fetched = 0
    failed = 0
    t0 = time.time()
    active_laws = [l for l in laws.values() if l["is_active"]]
    inactive_laws = [l for l in laws.values() if not l["is_active"]]
    # Save inactive stubs immediately (so we know which SR numbers are repealed!) and fetch PDFs for active laws
    with out_path.open("a", encoding="utf-8") as fp:
        for l in inactive_laws:
            if l["lexfind_id"] in done_ids:
                continue
            row = {
                "canton": canton, "lexfind_id": l["lexfind_id"], "sr_number": l["sr_number"],
                "title": l["title"], "abbreviation": "", "language": lang, "is_active": False,
                "abrogated_date": "", "abrogated_scheduled": False, "abrogated_scheduled_date": "",
                "has_future_versions": False, "date_of_decision": "", "version_active_since": l["version_active_since"],
                "original_url": l["original_url"], "text_source": "lexfind_meta",
                "external_links": [], "footer_links": [], "articles": [], "full_text": "",
            }
            fp.write(json.dumps(row, ensure_ascii=False) + "\n")
            done_ids.add(l["lexfind_id"])

        for i, l in enumerate(active_laws):
            if l["lexfind_id"] in done_ids:
                continue
            pr = get_with_retry(client, f"https://www.lexfind.ch/tol/{l['lexfind_id']}/{lang}", delay=0.25)
            if not pr or pr.status_code != 200:
                failed += 1
                continue
            if pr.content.startswith(b"%PDF"):
                full_text, articles = extract_pdf_text(pr.content)
                tsrc = "lexfind_pdf"
            else:
                full_text, _ = clean_html_snippet(pr.text)
                articles = segment_plain_articles(full_text)
                tsrc = "lexfind_html"
            if not full_text.strip():
                failed += 1
                continue
            row = {
                "canton": canton, "lexfind_id": l["lexfind_id"], "sr_number": l["sr_number"],
                "title": l["title"], "abbreviation": "", "language": lang, "is_active": True,
                "abrogated_date": "", "abrogated_scheduled": False, "abrogated_scheduled_date": "",
                "has_future_versions": False, "date_of_decision": "", "version_active_since": l["version_active_since"],
                "original_url": l["original_url"], "text_source": tsrc,
                "external_links": [], "footer_links": [], "articles": articles,
                "full_text": full_text[:250000],
            }
            fp.write(json.dumps(row, ensure_ascii=False) + "\n")
            done_ids.add(l["lexfind_id"])
            fetched += 1
            if (i + 1) % 100 == 0:
                print(f"  [{canton}] {i+1}/{len(active_laws)} active (fetched={fetched}, fail={failed}, {time.time()-t0:.0f}s)", flush=True)

    client.close()
    print(f"[DONE {canton}] total_catalog={len(laws)}, active={len(active_laws)}, rows={len(done_ids)}, fail={failed}, {time.time()-t0:.1f}s", flush=True)
    return {"canton": canton, "status": "OK", "total_stubs": len(laws), "rows": len(done_ids), "failed": failed}


def harvest_one(canton: str) -> dict:
    try:
        if canton in LEXFIND_ENTITY_IDS:
            return harvest_lexfind(canton)
        elif canton in LEXWORK_HOSTS:
            return harvest_lexwork(canton)
        elif canton in SIL_CONFIG:
            return harvest_sil(canton)
        elif canton == "VD":
            return harvest_vd()
        elif canton == "TI":
            return harvest_ti()
        else:
            return {"canton": canton, "status": "UNKNOWN"}
    except Exception as e:
        print(f"[ERR {canton}] {e}", flush=True)
        return {"canton": canton, "status": f"ERROR: {e}"}


def main():
    cantons = sys.argv[1:] if len(sys.argv) > 1 else sorted(CANTON_LANG.keys())
    print(f"=== Harvesting {len(cantons)} cantons in parallel: {', '.join(cantons)} ===", flush=True)
    t0 = time.time()
    results = []
    # 12 workers concurrently across distinct cantonal hosts
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as ex:
        futs = {ex.submit(harvest_one, c): c for c in cantons}
        for fut in concurrent.futures.as_completed(futs):
            res = fut.result()
            results.append(res)
    summary_path = OUT_DIR / "_harvest_summary.json"
    summary_path.write_text(json.dumps({"elapsed_s": round(time.time() - t0, 1), "results": results}, indent=2))
    print(f"=== ALL CANTONS FINISHED in {time.time()-t0:.1f}s ===", flush=True)
    for r in sorted(results, key=lambda x: x["canton"]):
        print(" ", r, flush=True)


if __name__ == "__main__":
    main()
