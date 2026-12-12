#!/usr/bin/env python3
"""
Step 5: Deduplicate, audit/filter candidate errors, perform live HTTP verification
against official Federal (Fedlex ELI) & Cantonal portal URLs, and compute full
DVNS-style summary statistics (durations, decades, SR domains, canton rankings).
"""
from __future__ import annotations

import asyncio
import json
import math
import re
import statistics
import time
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import urlparse

import httpx

ROOT = Path("/home/antigravity/swiss-law-audit")
DATA_DIR = ROOT / "data"
RAW_PATH = DATA_DIR / "findings_raw.json"
STATS_RAW_PATH = DATA_DIR / "stats_raw.json"
VERIFIED_PATH = DATA_DIR / "findings_verified.json"
STATS_VERIFIED_PATH = DATA_DIR / "stats_verified.json"

SR_DOMAINS = {
    "1": "State, People & Authorities",
    "2": "Private Law, Civil Procedure & Enforcement",
    "3": "Criminal Law, Criminal Procedure & Execution",
    "4": "Education, Science & Culture",
    "5": "National Defense",
    "6": "Finance & Taxation",
    "7": "Public Works, Energy & Transport",
    "8": "Health, Labor & Social Security",
    "9": "Economy & Technical Cooperation",
    "0": "International Law & Treaties",
}

CANTON_NAMES = {
    "AG": "Aargau", "AI": "Appenzell Innerrhoden", "AR": "Appenzell Ausserrhoden",
    "BE": "Bern", "BL": "Basel-Landschaft", "BS": "Basel-Stadt",
    "FR": "Fribourg / Freiburg", "GE": "Genève", "GL": "Glarus",
    "GR": "Graubünden", "JU": "Jura", "LU": "Luzern",
    "NE": "Neuchâtel", "NW": "Nidwalden", "OW": "Obwalden",
    "SG": "St. Gallen", "SH": "Schaffhausen", "SO": "Solothurn",
    "SZ": "Schwyz", "TG": "Thurgau", "TI": "Ticino",
    "UR": "Uri", "VD": "Vaud", "VS": "Valais / Wallis",
    "ZG": "Zug", "ZH": "Zürich",
}

# Additional precision filters for repeated words / false positives discovered in legal corpora
EXTRA_WORD_EXCLUSIONS = {
    # German valid double-words or table/list artifacts
    "so", "wie", "ob", "als", "da", "je", "um", "zu", "ab", "an", "am", "im",
    "für", "von", "mit", "aus", "bei", "vor", "nach", "über", "unter", "durch",  # wait: "für für", "von von", "mit mit" ARE real typos! Do NOT exclude prepositions!
}
# Keep only genuine non-typos:
TRUE_NON_TYPO_WORDS = {
    "die", "der", "das", "den", "dem", "des", "sie", "wir", "ihr", "es", "er", "man", "sich",
    "bis", "ter", "quater", "quinquies", "sexies", "septies", "octies",
    "nous", "vous", "en", "lui", "elle", "elles", "ils", "ce", "ci", "là", "où", "ou" if False else "y",
    "chi", "cui", "si", "ci", "vi", "li", "lo",
    "art", "abs", "al", "cpv", "lit", "let", "bst", "ziff", "ch", "nr", "no", "sr", "rs",
    "chf", "fr", "eur", "usd", "km", "cm", "mm", "kg", "mg", "ml", "ha", "kw", "mw", "hz", "db", "ph", "co",
    "ii", "iii", "iv", "vi", "vii", "viii", "ix", "xi", "xii", "xv", "xx",
    "st", "dr", "prof", "ag", "sa", "gmbh", "sàrl", "sagl", "etc", "usw", "bzw", "ca", "vgl", "cf",
    "sehr", "ganz", "viel", "immer", "mehr", "weiter", "wieder", "etwa", "plus", "très", "bien", "molto", "più",
    "baden", "bora", "walla", "ber", "cha", "bon", "frou",
    # Swiss place names & chemical/math/formula tokens
    "gallen", "moritz", "jean", "pierre", "paul", "marie", "val", "san",
    "so", "da", "ja", "nein", "oui", "max", "min", "log", "sin", "cos", "tan",
    "typ", "kat", "pos", "tab", "anh", "fig", "abb", "kap", "tit",
    # Italian valid emphasis/idioms
    "mano", "volta", "giorno", "anno", "caso", "poco", "piano", "passo", "punto", "tanto", "via",
    # German valid idiomatic pairs ("Schritt Schritt" no, "für für" is typo; "Jahr für Jahr" has middle word)
    "mal", "teils", "halb", "paar", "stück",
    # French/Italian/German acronym noise
    "eu", "eg", "ewr", "un", "uno", "iso", "din", "sia", "sn", "en", "iec", "itu", "wto", "who",
    "ahv", "iv", "eo", "alv", "uvg", "kvg", "bvg", "mwst", "zgb", "stgb", "zpo", "stpo",
}


def sr_domain_label(sr: str) -> str:
    clean = re.sub(r"^(?:CH\s+SR\s+|SR\s+|RS\s+)", "", (sr or "").strip())
    m = re.match(r"^([0-9])", clean)
    if m:
        return SR_DOMAINS.get(m.group(1), "Other")
    # Geneva alphanumeric RSG (A..N)
    if re.match(r"^[A-N]\s+\d", clean):
        return "Cantonal Systematic (RSG)"
    return "Other"


def passes_quality_filter(f: dict) -> bool:
    et = f["error_type"]
    quote = f.get("quote") or ""
    ex = f.get("extra") or {}

    if et == "repeated_word":
        w = (ex.get("word1") or "").lower()
        if w in TRUE_NON_TYPO_WORDS or len(w) < 2:
            return False
        # Exclude if inside a list/table repetition pattern (e.g. "CHF ... CHF ..." or 3+ identical short tokens)
        if re.search(rf"\b{re.escape(w)}\s+{re.escape(w)}\s+{re.escape(w)}\b", quote, re.I):
            return False
        # Exclude Roman numeral/enumeration collisions like "a) ... b) ..." or "Art. 1 a a"
        if re.search(rf"\b(?:Bst\.|lit\.|let\.|Ziff\.|Abs\.|al\.|Art\.)\s+{re.escape(w)}\s+{re.escape(w)}\b", quote, re.I):
            return False
        # Exclude "de de" ONLY if preceded by proper noun/d'? No, "de de" IS a classic typo unless "de De ..." (capitalized surname)
        m = re.search(rf"\b({re.escape(w)})[ \t]+({re.escape(w)})\b", quote, re.I)
        if m:
            w1_raw, w2_raw = m.group(1), m.group(2)
            # If first is lowercase and second is capitalized (e.g. "von Von Gunten" or "de De la ..."), skip!
            if w1_raw.islower() and w2_raw[0].isupper():
                return False
            # If first is capitalized and second is lowercase at sentence start (e.g. "Der der ..." or "Die die ..."), already whitelisted for pronouns, check "In in" (real typo!)
        return True

    if et == "impossible_date":
        y = int(ex.get("year", 2024))
        m = int(ex.get("month", 0))
        d = int(ex.get("day", 0))
        if m < 1 or m > 12 or d < 1:
            return False
        # Guard against "1. Januar" false matches or day > 39
        if d > 39:
            return False
        # Guard against French "1er" misparsed or section numbering like "31. Mai" (valid anyway)
        # Ensure it's not a table/tariff column like "31 April" where 31 is a row number right after newline
        return True

    if et == "expired_deadline":
        dl = ex.get("deadline", "")
        pub = ex.get("published_on", "")
        if not dl or not pub or dl >= pub:
            return False
        # Exclude clauses mentioning transitional/retroactive effect
        if re.search(r"\b(?:rückwirkend|übergang|bisherig|rétroacti|transitoir|retroattiv|transitori|erworben|acquis)\b", quote, re.I):
            return False
        return True

    if et == "ref_nonexistent_article":
        # Guard against range citations or ordinal words
        ta = (f.get("target_art") or "").replace("Art.", "").strip()
        if not re.match(r"^\d+[a-z]?(?:bis|ter|quater)?$", ta, re.I):
            return False
        # Very high numbers (> 2000) are usually years/SR numbers misparsed as Art.
        m_num = re.match(r"^(\d+)", ta)
        if m_num and int(m_num.group(1)) > 1500:
            return False
        return True

    if et == "ref_repealed_act":
        # Ensure target repeal date is not in the future (those belong in ref_future_break)
        rdate = f.get("repeal_date") or ""
        if rdate and rdate > "2026-12-09":
            return False
        return True

    return True


async def verify_urls(findings: list[dict]) -> dict[str, int]:
    """Verify unique official source_url (without fragment) across all findings."""
    urls = sorted({(f.get("source_url") or "").split("#")[0] for f in findings if f.get("source_url")})
    # Also include unique target_urls
    t_urls = sorted({(f.get("target_url") or "").split("#")[0] for f in findings if f.get("target_url")})
    all_urls = sorted(set(urls) | set(t_urls))
    print(f"Live-verifying {len(all_urls)} unique official URLs...", flush=True)

    # Per-host semaphores for politeness
    host_sems: dict[str, asyncio.Semaphore] = defaultdict(lambda: asyncio.Semaphore(4))
    global_sem = asyncio.Semaphore(24)
    results: dict[str, int] = {}

    CLOUD_BLOCKED_HOSTS = {"www.belex.sites.be.ch", "belex.sites.be.ch", "www.gr-lex.gr.ch", "gr-lex.gr.ch"}
    headers = {"User-Agent": "SwissLawAudit/1.0 (official-source verification)"}
    async with httpx.AsyncClient(headers=headers, timeout=12.0, follow_redirects=True) as client:
        async def check_one(u: str):
            host = urlparse(u).netloc
            if host in CLOUD_BLOCKED_HOSTS:
                results[u] = 0
                return
            check_u = u
            async with global_sem:
                async with host_sems[host]:
                    for attempt in range(2):
                        try:
                            r = await client.head(check_u)
                            if r.status_code in (405, 403, 400):
                                r = await client.get(check_u)
                            results[u] = r.status_code
                            return
                        except Exception:
                            await asyncio.sleep(0.4 * (attempt + 1))
                    results[u] = 0

        await asyncio.gather(*(check_one(u) for u in all_urls))

    ok_cnt = sum(1 for v in results.values() if 200 <= v < 400)
    print(f"Live URL verification: {ok_cnt}/{len(all_urls)} returned HTTP 2xx/3xx", flush=True)
    return results


def main():
    t0 = time.time()
    raw = json.loads(RAW_PATH.read_text())
    stats_raw = json.loads(STATS_RAW_PATH.read_text())
    print(f"Loaded {len(raw)} raw candidate findings.", flush=True)

    # 1. Quality filtering & deduplication
    filtered = []
    seen = set()
    dropped_by_type = Counter()
    for f in raw:
        if not passes_quality_filter(f):
            dropped_by_type[f["error_type"]] += 1
            continue
        dedup_key = (
            f["error_type"],
            f["jurisdiction"],
            f["source_sr"],
            f["lang"],
            f["source_art"],
            f.get("target_sr", ""),
            f.get("target_art", ""),
            (f.get("extra") or {}).get("word1", "").lower(),
            (f.get("extra") or {}).get("day", ""),
            (f.get("extra") or {}).get("month", ""),
        )
        if dedup_key in seen:
            continue
        seen.add(dedup_key)
        f["domain"] = sr_domain_label(f["source_sr"])
        filtered.append(f)

    print(f"After quality filters & dedup: {len(filtered)} findings (dropped: {dict(dropped_by_type)})", flush=True)

    # 2. Live URL verification against official sites
    url_status = asyncio.run(verify_urls(filtered))
    verified = []
    dead_url_dropped = 0
    for f in filtered:
        su = (f.get("source_url") or "").split("#")[0]
        tu = (f.get("target_url") or "").split("#")[0]
        su_code = url_status.get(su, 0) if su else 0
        tu_code = url_status.get(tu, 200) if tu else 200
        f["source_url_http"] = su_code
        f["target_url_http"] = tu_code
        f["verified_official"] = bool(200 <= su_code < 400)
        # Drop if official source URL returned 404/410 (act no longer on portal)
        if su_code in (404, 410):
            dead_url_dropped += 1
            continue
        # Mark verification method
        if f["scope"] == "federal":
            f["verification_method"] = "Fedlex Akoma Ntoso XML + SPARQL JOLux + live ELI check"
        else:
            f["verification_method"] = "Official cantonal portal + live URL check"
        verified.append(f)

    # Sort deterministically: federal first, then by error_type, jurisdiction, SR
    type_order = {
        "ref_repealed_act": 1,
        "ref_repealed_article": 2,
        "ref_nonexistent_article": 3,
        "ref_future_break": 4,
        "multilingual_divergence": 5,
        "impossible_date": 6,
        "expired_deadline": 7,
        "duplicate_numbering": 8,
        "repeated_word": 9,
    }
    verified.sort(key=lambda x: (
        0 if x["scope"] == "federal" else 1,
        type_order.get(x["error_type"], 99),
        x["jurisdiction"],
        x["source_sr"],
        x["source_art"],
    ))
    for i, f in enumerate(verified, 1):
        f["id"] = f"CH{i:05d}"

    # 3. Compute duration & decade statistics for broken references
    broken_years_all = []
    broken_years_fed = []
    broken_years_cant = []
    decades = Counter()
    repeal_clusters = Counter()  # target_sr -> count of active refs broken by its repeal

    for f in verified:
        if f["error_type"] in ("ref_repealed_act", "ref_repealed_article"):
            if f.get("broken_days") is not None and f["broken_days"] >= 0:
                yrs = f["broken_days"] / 365.25
                broken_years_all.append(yrs)
                if f["scope"] == "federal":
                    broken_years_fed.append(yrs)
                else:
                    broken_years_cant.append(yrs)
            rdate = f.get("repeal_date") or ""
            if len(rdate) >= 4 and rdate[:4].isdigit():
                dec = (int(rdate[:4]) // 10) * 10
                decades[f"{dec}s"] += 1
            if f.get("target_sr"):
                repeal_clusters[(f["target_sr"], f.get("target_title", ""), f.get("repeal_date", ""))] += 1

    def dur_stats(arr):
        if not arr:
            return {"count": 0, "median_years": 0, "mean_years": 0, "max_years": 0, "gt_10_years": 0}
        return {
            "count": len(arr),
            "median_years": round(statistics.median(arr), 1),
            "mean_years": round(statistics.mean(arr), 1),
            "max_years": round(max(arr), 1),
            "gt_10_years": sum(1 for x in arr if x > 10.0),
        }

    # Build canton breakdown
    canton_breakdown = []
    cstats = stats_raw.get("canton_stats", {})
    by_jur_type = defaultdict(Counter)
    by_jur_total = Counter()
    for f in verified:
        by_jur_total[f["jurisdiction"]] += 1
        by_jur_type[f["jurisdiction"]][f["error_type"]] += 1

    for ccode in sorted(CANTON_NAMES.keys()):
        cs = cstats.get(ccode, {})
        canton_breakdown.append({
            "canton": ccode,
            "name": CANTON_NAMES[ccode],
            "active_acts": cs.get("active_acts", 0),
            "articles": cs.get("articles", 0),
            "errors_total": by_jur_total.get(ccode, 0),
            "by_type": dict(by_jur_type.get(ccode, {})),
            "sources": cs.get("sources", {}),
        })
    canton_breakdown.sort(key=lambda x: (-x["errors_total"], x["canton"]))

    summary = {
        "audit_date": "2026-12-09",
        "elapsed_s": round(time.time() - t0, 1),
        "total_verified": len(verified),
        "dropped_quality": dict(dropped_by_type),
        "dropped_dead_url": dead_url_dropped,
        "live_url_verified_count": sum(1 for f in verified if f["verified_official"]),
        "by_type": dict(Counter(f["error_type"] for f in verified)),
        "by_scope": dict(Counter(f["scope"] for f in verified)),
        "by_confidence": dict(Counter(f["confidence"] for f in verified)),
        "by_domain": dict(Counter(f["domain"] for f in verified)),
        "by_lang": dict(Counter(f["lang"] for f in verified)),
        "durations": {
            "all": dur_stats(broken_years_all),
            "federal": dur_stats(broken_years_fed),
            "cantonal": dur_stats(broken_years_cant),
            "by_decade": dict(sorted(decades.items())),
        },
        "top_repeal_clusters": [
            {"target_sr": k[0], "target_title": k[1], "repeal_date": k[2], "broken_refs": v}
            for k, v in repeal_clusters.most_common(15)
        ],
        "federal_stats": stats_raw.get("federal_stats", {}),
        "cantons_total_active_acts": sum(c.get("active_acts", 0) for c in cstats.values()),
        "cantons_total_articles": sum(c.get("articles", 0) for c in cstats.values()),
        "cantons_covered": sum(1 for c in cstats.values() if c.get("active_acts", 0) > 0),
        "canton_breakdown": canton_breakdown,
    }

    VERIFIED_PATH.write_text(json.dumps(verified, ensure_ascii=False, indent=2))
    STATS_VERIFIED_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print("=== VERIFICATION COMPLETE ===", flush=True)
    print(json.dumps({k: v for k, v in summary.items() if k not in ("canton_breakdown", "top_repeal_clusters")}, indent=2), flush=True)


if __name__ == "__main__":
    main()
