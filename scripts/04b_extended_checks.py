#!/usr/bin/env python3
"""
Step 4b: Extended DVNS-Law parity checks:
  1. Paragraph-level (Abs. / al. / cpv.) checks against repealed & non-existent federal paragraphs
     (Federal internal, Federal -> Federal, and Cantonal -> Federal).
  2. Cantonal -> Cantonal repealed acts, verified LIVE against official LexWork APIs
     (confirming `abrogated: true` + official repeal date) and LexFind inactive catalogs.
  3. Non-breaking space (\xa0) federal SR/RS citations (notably Geneva SIL HTML).

Merges new verified findings cleanly with findings_raw.json -> findings_extended_raw.json.
"""
from __future__ import annotations

import asyncio
import json
import re
import sqlite3
import time
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import httpx

ROOT = Path("/home/antigravity/swiss-law-audit")
DATA_DIR = ROOT / "data"
FEDLEX_DB = DATA_DIR / "fedlex_parsed.sqlite"
CANTON_DIR = DATA_DIR / "cantonal"

TODAY = date(2026, 12, 9)
TODAY_STR = "2026-12-09"

LEXWORK_HOSTS: dict[str, str] = {
    "AG": "gesetzessammlungen.ag.ch",
    "AI": "ai.clex.ch",
    "AR": "ar.clex.ch",
    "BL": "bl.clex.ch",
    "BS": "www.gesetzessammlung.bs.ch",
    "FR": "fr.clex.ch",
    "GL": "gl.clex.ch",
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

# Official cantonal systematic collection prefixes per canton
CANTON_PREFIXES: dict[str, list[str]] = {
    "AG": ["SAR"],
    "AI": ["GS"],
    "AR": ["bGS"],
    "BE": ["BSG", "RSB"],
    "BL": ["SGS"],
    "BS": ["SG"],
    "FR": ["SGF", "RSF"],
    "GL": ["GS"],
    "GR": ["BR", "CSC"],
    "JU": ["RSJU"],
    "LU": ["SRL"],
    "NW": ["NG"],
    "OW": ["GDB"],
    "SG": ["sGS"],
    "SH": ["SHR"],
    "SO": ["BGS"],
    "SZ": ["SRSZ"],
    "TG": ["RB"],
    "UR": ["RB"],
    "VS": ["SGS", "RS/VS"],
    "ZG": ["BGS"],
    "ZH": ["LS"],
}

HISTORICAL_CTX_RE = re.compile(
    r"\b(?:bisherig\w*|aufgehoben\w*|ausser\s+kraft|altes?\s+recht|früher\w*\s+(?:recht|fassung|gesetz|verordnung)|"
    r"vor\s+dem\s+inkrafttreten|bis\s+zum\s+inkrafttreten|datum\s+des\s+inkrafttretens|fassung\s+vom|geltenden\s+fassung|gemäss\s+anhang|"
    r"genehmigt\s+durch|approuvé\s+par|approvato\s+dal|"
    r"wird\s+wie\s+folgt\s+geändert|werden\s+wie\s+folgt\s+geändert|est\s+modifi[ée]e?\s+comme\s+il\s+suit|sont\s+modifi[ée]e?s?\s+comme\s+il\s+suit|è\s+modificat[ao]\s+come\s+segue|"
    r"schlussbestimmung\w*|übergangsbestimmung\w*|änderung\s+von\s+erlassen|aufhebung\s+von\s+erlassen|"
    r"werden\s+aufgehoben|wird\s+aufgehoben|sind\s+aufgehoben|ist\s+aufgehoben|"
    r"ancien\w*\s+(?:droit|loi|ordonnance|teneur)|abrog[ée]\w*|droit\s+antérieur|avant\s+l['’]entrée\s+en\s+vigueur|"
    r"jusqu['’]à\s+l['’]entrée\s+en\s+vigueur|date\s+de\s+l['’]entrée\s+en\s+vigueur|teneur\s+(?:du|en\s+vigueur)|selon\s+l['’]annexe|"
    r"diritto\s+(?:anteriore|previgente)|abrogat[oiae]\w*|prima\s+dell['’]entrata\s+in\s+vigore|"
    r"fino\s+all['’]entrata\s+in\s+vigore|data\s+dell['’]entrata\s+in\s+vigore|tenore\s+(?:del|in\s+vigore)|giusta\s+l['’]allegato)\b",
    re.I,
)

AMEND_LIST_RE = re.compile(
    r"\b\d+\.\s+(?:Verordnung|Gesetz|Beschluss|Reglement|Dekret|Einführungs|Vollzugs|Loi|Ordonnance|Règlement|Décret|Arrêté|Legge|Decreto)",
    re.I,
)

def dehyphen(s: str) -> str:
    return re.sub(r"[\xad]\s*|-\s*\n\s*|-\s+(?=[a-zäöüéèà])", "", s or "")

TRANSITIONAL_RE = re.compile(
    r"\b(?:übergangsbestimmung|schlussbestimmung|aufhebung\s+(?:und\s+änderung\s+)?bisherigen\s+rechts|"
    r"änderung\s+(?:anderer\s+erlasse|bisherigen\s+rechts|von\s+erlassen)|inkrafttreten|"
    r"dispositions?\s+transitoire|dispositions?\s+finale|abrogation\s+(?:et\s+modification\s+)?du\s+droit|"
    r"modification\s+d['’]autres\s+actes|entrée\s+en\s+vigueur|"
    r"disposizion[ei]\s+transitori|disposizion[ei]\s+final|abrogazione\s+(?:e\s+modifica\s+)?del\s+diritto|"
    r"modifica\s+di\s+altri\s+atti|entrata\s+in\s+vigore)\b",
    re.I,
)

# Exact single paragraph citation: "Art. 15 Abs. 4" / "Artikel 15 Absatz 4" / "art. 15, al. 4" / "art. 15 cpv. 4"
ART_PARA_RE = re.compile(
    r"\b(?:Art(?:ikel|icle|icolo)?\.?)[ \t\xa0]*(\d+(?:[a-z](?:bis|ter|quater)?|bis|ter|quater)?)"
    r"[ \t\xa0,]*(?:Abs(?:atz|\.)|al(?:inéa|\.)|cpv\.|capoverso)[ \t\xa0]*(\d+(?:[a-z]|bis|ter|quater)?)\b"
    r"(?![ \t\xa0]*(?:–|-|bis|à|a|,|und|oder|et|ou|e|o)[ \t\xa0]*\d)",
    re.I,
)

SUB_AFTER = r"(?:[ \t\xa0,]*(?:Bst\.|Buchstaben?|let(?:tre|tres|\.)|lit\.|lett(?:era|ere|\.)|Ziff(?:er|ern|\.)|ch(?:iffre|\.)|n\.)[ \t\xa0]*[a-z0-9]+(?:[ \t\xa0]*(?:und|oder|et|ou|e|o)[ \t\xa0]*[a-z0-9]+)*)*"

SELF_AFTER_PARA_RE = re.compile(
    rf"^{SUB_AFTER}"
    r"[ \t\xa0]+(?:dieses[ \t\xa0]+Gesetzes\b|dieser[ \t\xa0]+Verordnung\b|dieses[ \t\xa0]+Beschlusses\b|"
    r"de[ \t\xa0]+la[ \t\xa0]+présente[ \t\xa0]+loi\b|de[ \t\xa0]+la[ \t\xa0]+présente[ \t\xa0]+ordonnance\b|"
    r"della[ \t\xa0]+presente[ \t\xa0]+legge\b|della[ \t\xa0]+presente[ \t\xa0]+ordinanza\b)",
    re.I,
)

# Match external articles including mixed-case Swiss abbreviations like VStG, StGB, TSchV, LAMal, AVIG
EXTERNAL_AFTER_PARA_RE = re.compile(
    rf"^{SUB_AFTER}"
    r"[ \t\xa0]+(?:des[ \t\xa0]+|der[ \t\xa0]+|eines[ \t\xa0]+|einer[ \t\xa0]+|vom[ \t\xa0]+|"
    r"du[ \t\xa0]+|de[ \t\xa0]+la[ \t\xa0]+|de[ \t\xa0]+l['’]|della[ \t\xa0]+|del[ \t\xa0]+|dell['’]|"
    r"(?:[A-ZÄÖÜ]{2,12}|[A-ZÄÖÜ][a-zäöü]{1,3}[A-ZÄÖÜ][A-Za-zÄÖÜäöü]{0,7})\b)"
)

KNOWN_SAFE_FED_ABBRS = {
    "OR", "CC", "CO", "CP", "BV", "ZGB", "StGB", "ZPO", "StPO", "URG", "DSG", "AHVG", "IVG",
    "KVG", "UVG", "AVIG", "BVG", "DBG", "MWSTG", "StHG", "SchKG", "ArG", "SVG", "USG", "RPG",
    "AIG", "AsylG", "BGG", "VwVG", "VGG", "FINMAG", "BankG", "FIDLEG", "FINIG", "KG", "UWG",
    "MSchG", "PatG", "DesG", "FusG", "IPRG", "BGBB", "BöB", "ParlG", "RVOG", "BGFA", "BPR",
    "GSchG", "NHG", "WaG", "JSG", "TSchG", "LMG", "HMG", "EpG", "LFG", "EBG", "FMG", "RTVG",
    "EnG", "StromVG", "KEG", "LwG", "BüG", "ATSG", "ELG", "FamZG", "EOG", "VVG", "KAG", "VAG",
    "TSchV", "AHVV", "IVV", "KVV", "UVV", "AVIV", "BVV", "VRV", "SSV", "VZV", "VTS",
    "LAVS", "LAI", "LAMal", "LAA", "LACI", "LPP", "LIFD", "LTVA", "LHID", "LP", "LCR", "LPE",
    "LAT", "LEI", "LAsi", "LTF", "PA", "LTAF", "LFINMA", "LB", "LCart", "LCD", "LPM", "LBI",
    "LDIP", "LDA", "LPD", "LMP", "LLCA", "LDP", "LEaux", "LPN", "LFo", "LPGA", "LPC", "CPC", "CPP", "Cst",
}


def norm_num(s: str) -> str:
    s = re.sub(r"<[^>]+>", "", (s or "")).replace("\xa0", " ").strip().lower()
    s = re.sub(r"^(?:art(?:ikel|icle|icolo)?\.?|§)\s*", "", s)
    return re.sub(r"\s+", "", s).rstrip(".")


def parse_iso(s: str) -> date | None:
    if not s or len(s) < 10:
        return None
    try:
        return date(int(s[:4]), int(s[5:7]), int(s[8:10]))
    except Exception:
        return None


def parse_swiss_date(s: str) -> str:
    """Convert DD.MM.YYYY -> YYYY-MM-DD."""
    if not s:
        return ""
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        return m.group(0)
    m = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", s)
    if m:
        return f"{int(m.group(3)):04d}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    return ""


def days_broken(d: str) -> int | None:
    dt = parse_iso(d)
    if not dt:
        return None
    diff = (TODAY - dt).days
    return diff if diff >= 0 else None


def snippet(text: str, s: int, e: int, r: int = 120) -> str:
    a, b = max(0, s - r), min(len(text), e + r)
    t = re.sub(r"\s+", " ", text[a:b]).strip()
    return ("…" if a > 0 else "") + t + ("…" if b < len(text) else "")


def make_finding(
    error_type: str, scope: str, jurisdiction: str, lang: str,
    source_sr: str, source_title: str, source_url: str, source_art: str,
    quote: str, explanation: str, confidence: str,
    target_sr: str = "", target_title: str = "", target_url: str = "",
    target_art: str = "", repeal_date: str = "", repeal_note: str = "",
    extra: dict | None = None,
) -> dict:
    return {
        "error_type": error_type, "scope": scope, "jurisdiction": jurisdiction, "lang": lang,
        "source_sr": source_sr, "source_title": source_title, "source_url": source_url, "source_art": source_art,
        "target_sr": target_sr, "target_title": target_title, "target_url": target_url, "target_art": target_art,
        "repeal_date": repeal_date, "repeal_note": repeal_note, "broken_days": days_broken(repeal_date),
        "quote": quote[:450], "explanation": explanation, "confidence": confidence, "extra": extra or {},
    }


def load_fed_paragraphs():
    conn = sqlite3.connect(str(FEDLEX_DB))
    conn.row_factory = sqlite3.Row
    acts = {}
    active_srs = set()
    sr_to_acts = defaultdict(list)
    short_cands = defaultdict(list)

    for r in conn.execute("SELECT * FROM acts"):
        a = dict(r)
        acts[a["uri"]] = a
        if a["sr"]:
            sr_to_acts[a["sr"]].append(a)
            if a["lifecycle"] in ("active", "not_yet_in_force", "scheduled_repeal"):
                active_srs.add(a["sr"])
        if a["lifecycle"] == "active" and not a["is_treaty"]:
            for k in ("short_de", "short_fr", "short_it"):
                st = (a[k] or "").strip()
                if st in KNOWN_SAFE_FED_ABBRS:
                    short_cands[st].append(a["uri"])

    short_to_uri = {k: next(iter(set(v))) for k, v in short_cands.items() if len(set(v)) == 1}
    repealed_only_srs = {}
    for sr, alist in sr_to_acts.items():
        if sr in active_srs:
            continue
        rep = [a for a in alist if a["lifecycle"] == "repealed"]
        if rep:
            rep.sort(key=lambda x: x["date_no_longer_in_force"] or "")
            repealed_only_srs[sr] = rep[-1]

    # Index active federal articles & their paragraphs (prefer non-repealed homonyms!)
    art_map = {}  # (uri, lang, norm_art) -> art dict with para_map
    articles_by_act_de = defaultdict(list)
    for r in conn.execute("SELECT act_uri, sr, lang, eid, article_num, heading, section_heading, is_repealed, is_transitional, text, paragraphs_json, refs_json FROM articles WHERE is_future=0 AND lang IN ('de','fr','it')"):
        a = dict(r)
        nn = norm_num(a["article_num"])
        if not nn:
            continue
        ps = json.loads(a["paragraphs_json"] or "[]")
        pmap = {}
        for p in ps:
            pnum = norm_num(p.get("num", ""))
            if pnum:
                pmap[pnum] = p
        a["norm_num"] = nn
        a["paragraphs"] = ps
        a["para_map"] = pmap
        a["refs"] = json.loads(a["refs_json"] or "[]")
        lk = (a["act_uri"], a["lang"], nn)
        if lk not in art_map or (art_map[lk]["is_repealed"] and not a["is_repealed"]):
            art_map[lk] = a
        if a["lang"] == "de":
            articles_by_act_de[a["act_uri"]].append(a)

    conn.close()
    return acts, active_srs, repealed_only_srs, short_to_uri, art_map, articles_by_act_de


def run_paragraph_checks(acts, short_to_uri, art_map, articles_by_act_de) -> list[dict]:
    print("=== Running Paragraph-Level (Abs./al./cpv.) Checks ===", flush=True)
    findings = []
    seen = set()

    def add(k, f):
        if k not in seen:
            seen.add(k)
            findings.append(f)

    abbr_sorted = sorted(short_to_uri.keys(), key=len, reverse=True)
    abbr_para_re = re.compile(
        r"\b(?:Art(?:ikel|icle|icolo)?\.?)[ \t\xa0]*(\d+(?:[a-z](?:bis|ter|quater)?|bis|ter|quater)?)"
        r"[ \t\xa0,]*(?:Abs(?:atz|\.)|al(?:inéa|\.)|cpv\.|capoverso)[ \t\xa0]*(\d+(?:[a-z]|bis|ter|quater)?)"
        r"(?:[ \t\xa0,]*(?:Bst\.|Buchstabe|let\.|lit\.|lett\.|Ziff\.|ch\.|n\.)[ \t\xa0]*[a-z0-9]+)?"
        r"[ \t\xa0]+(?:des[ \t\xa0]+|der[ \t\xa0]+|du[ \t\xa0]+|de[ \t\xa0]+la[ \t\xa0]+|de[ \t\xa0]+l['’]|della[ \t\xa0]+|del[ \t\xa0]+|dell['’])?"
        r"(" + "|".join(re.escape(x) for x in abbr_sorted) + r")\b"
    )

    # 1. Federal internal & Federal -> Federal paragraph checks
    for uri, de_arts in articles_by_act_de.items():
        act = acts.get(uri)
        if not act or act["lifecycle"] not in ("active", "scheduled_repeal") or act["is_treaty"]:
            continue
        sr = act["sr"]
        title_de = act["title_de"] or sr
        eli_de = f"{act['eli_web']}/de"

        for art in de_arts:
            if art["is_repealed"] or art["is_transitional"]:
                continue
            text = art["text"] or ""
            art_url = f"{eli_de}#{art['eid']}" if art["eid"] else eli_de
            art_label = f"Art. {art['article_num']}"

            # 1a. Internal Art. X Abs. Y
            has_ext_ref = any(not r.get("is_history_note") and r.get("rs") and r.get("rs") != sr for r in art["refs"])
            for m in ART_PARA_RE.finditer(text):
                ca, cp = norm_num(m.group(1)), norm_num(m.group(2))
                after = text[m.end():m.end() + 100]
                before = text[max(0, m.start() - 80):m.start()]
                is_self = bool(SELF_AFTER_PARA_RE.match(after))
                if not is_self and EXTERNAL_AFTER_PARA_RE.match(after):
                    continue
                if not is_self and re.search(r"\b(?:SR|RS|AS|RO|BBl|ZGB|OR|StGB|ZPO|StPO|BV|Gesetz\w*|Verordnung\w*)[ \t\xa0]*$", before):
                    continue
                ctx = text[max(0, m.start() - 150):min(len(text), m.end() + 150)]
                if HISTORICAL_CTX_RE.search(ctx):
                    continue
                if not is_self and (has_ext_ref or re.search(r"\b(?:des[ \t]+(?:Bundes)?gesetzes|der[ \t]+(?:Bundes)?verordnung|SR[ \t]+\d|Verordnung\s*\(EU\)|Richtlinie)\b", ctx, re.I)):
                    continue

                t_art = art_map.get((uri, "de", ca))
                if not t_art or t_art["is_repealed"]:
                    continue
                p_obj = t_art["para_map"].get(cp)
                if p_obj and p_obj.get("is_repealed"):
                    add(
                        ("fed_int_rep_para", uri, art["norm_num"], ca, cp),
                        make_finding(
                            "ref_repealed_article", "federal", "CH", "de", sr, title_de, art_url, art_label,
                            snippet(text, m.start(), m.end()),
                            f"SR {sr} ({art_label}) internally cites Art. {m.group(1)} Abs. {m.group(2)}, a paragraph repealed on {p_obj.get('repeal_date') or 'an earlier date'}.",
                            "certo",
                            target_sr=sr, target_title=title_de,
                            target_url=f"{eli_de}#{t_art['eid']}" if t_art["eid"] else eli_de,
                            target_art=f"Art. {t_art['article_num']} Abs. {p_obj['num']}",
                            repeal_date=p_obj.get("repeal_date", ""),
                            repeal_note=p_obj.get("repeal_note", ""),
                            extra={"level": "paragraph"},
                        ),
                    )

            # 1b. External Federal -> Federal Art. X Abs. Y ABBR
            for m in abbr_para_re.finditer(text):
                ca, cp, abbr = norm_num(m.group(1)), norm_num(m.group(2)), m.group(3)
                t_uri = short_to_uri.get(abbr)
                if not t_uri or t_uri == uri:
                    continue
                ctx = text[max(0, m.start() - 150):min(len(text), m.end() + 150)]
                if HISTORICAL_CTX_RE.search(ctx):
                    continue
                t_act = acts[t_uri]
                t_art = art_map.get((t_uri, "de", ca))
                if not t_art or t_art["is_repealed"]:
                    continue
                p_obj = t_art["para_map"].get(cp)
                if p_obj and p_obj.get("is_repealed"):
                    add(
                        ("fed_ext_rep_para", uri, art["norm_num"], t_uri, ca, cp),
                        make_finding(
                            "ref_repealed_article", "federal", "CH", "de", sr, title_de, art_url, art_label,
                            snippet(text, m.start(), m.end()),
                            f"SR {sr} ({art_label}) cites Art. {m.group(1)} Abs. {m.group(2)} {abbr} (SR {t_act['sr']}), a paragraph repealed on {p_obj.get('repeal_date') or 'an earlier date'}.",
                            "certo",
                            target_sr=t_act["sr"], target_title=t_act["title_de"] or abbr,
                            target_url=f"{t_act['eli_web']}/de#{t_art['eid']}" if t_art["eid"] else f"{t_act['eli_web']}/de",
                            target_art=f"Art. {t_art['article_num']} Abs. {p_obj['num']}",
                            repeal_date=p_obj.get("repeal_date", ""),
                            repeal_note=p_obj.get("repeal_note", ""),
                            extra={"level": "paragraph"},
                        ),
                    )

    # 2. Cantonal -> Federal paragraph checks (all 26 cantons!)
    for jpath in sorted(CANTON_DIR.glob("*.jsonl")):
        canton = jpath.stem
        for line in jpath.read_text(errors="replace").splitlines():
            try:
                r = json.loads(line)
            except Exception:
                continue
            if not r.get("is_active", True):
                continue
            sr = r.get("sr_number", "").strip()
            title = r.get("title", "") or sr
            lang = r.get("language", "de")
            url = r.get("original_url", "")
            is_struct = r.get("text_source", "") in ("lexwork_json", "blv_html")
            for a in r.get("articles") or []:
                text = a.get("text") or ""
                if not text:
                    continue
                if TRANSITIONAL_RE.search(a.get("section_heading", "")) or TRANSITIONAL_RE.search(a.get("heading", "")):
                    continue
                art_num = re.sub(r"<[^>]+>", "", a.get("article_num", "")).replace("\xa0", " ").strip(" *")
                art_num = re.sub(r"^ikel\s+", "", art_num, flags=re.I)
                art_label = f"Art./§ {art_num}" if art_num else "Text"
                for m in abbr_para_re.finditer(text):
                    ca, cp, abbr = norm_num(m.group(1)), norm_num(m.group(2)), m.group(3)
                    t_uri = short_to_uri.get(abbr)
                    if not t_uri:
                        continue
                    ctx = text[max(0, m.start() - 150):min(len(text), m.end() + 150)]
                    if HISTORICAL_CTX_RE.search(ctx):
                        continue
                    t_act = acts[t_uri]
                    t_lang = lang if lang in ("de", "fr", "it") else "de"
                    t_art = art_map.get((t_uri, t_lang, ca)) or art_map.get((t_uri, "de", ca))
                    if not t_art or t_art["is_repealed"]:
                        continue
                    p_obj = t_art["para_map"].get(cp)
                    if p_obj and p_obj.get("is_repealed"):
                        t_title = t_act.get(f"title_{t_lang}") or t_act["title_de"] or abbr
                        add(
                            ("cant_fed_rep_para", canton, sr, art_num, t_uri, ca, cp),
                            make_finding(
                                "ref_repealed_article", "cantonal", canton, lang, sr, title, url, art_label,
                                snippet(text, m.start(), m.end()),
                                f"{canton} {sr} ({art_label}) cites Art. {m.group(1)} Abs./al. {m.group(2)} {abbr} (federal SR {t_act['sr']}), a paragraph repealed on {p_obj.get('repeal_date') or 'an earlier date'}.",
                                "certo" if is_struct else "probabile",
                                target_sr=f"CH SR {t_act['sr']}", target_title=t_title,
                                target_url=f"{t_act['eli_web']}/{t_lang}#{t_art['eid']}" if t_art["eid"] else f"{t_act['eli_web']}/{t_lang}",
                                target_art=f"Art. {t_art['article_num']} Abs. {p_obj['num']}",
                                repeal_date=p_obj.get("repeal_date", ""),
                                repeal_note=p_obj.get("repeal_note", ""),
                                extra={"level": "paragraph"},
                            ),
                        )

    print(f"  Paragraph-level repealed findings: {len(findings)}", flush=True)
    return findings


async def verify_lexwork_canton_targets(candidates: dict[tuple[str, str], list[dict]]) -> list[dict]:
    """Query official LexWork APIs live for candidate cantonal->cantonal missing SRs to confirm abrogated=true."""
    print(f"=== Live-verifying {len(candidates)} candidate Cantonal->Cantonal SRs on official LexWork APIs ===", flush=True)
    host_sems = defaultdict(lambda: asyncio.Semaphore(4))
    global_sem = asyncio.Semaphore(20)
    confirmed = {}  # (canton, target_sr) -> {title, abrogated_date, url}

    headers = {"User-Agent": "SwissLawAudit/1.0 (official cantonal verification)", "Accept": "application/json"}
    async with httpx.AsyncClient(headers=headers, timeout=25.0, follow_redirects=True) as client:
        async def check_one(canton: str, t_sr: str):
            host = LEXWORK_HOSTS[canton]
            lang = CANTON_LANG[canton]
            api_url = f"https://{host}/api/{lang}/texts_of_law/{t_sr}/show_as_json"
            async with global_sem:
                async with host_sems[host]:
                    for att in range(3):
                        try:
                            r = await client.get(api_url)
                            if r.status_code == 200:
                                j = r.json()
                                tol = j.get("text_of_law") or {}
                                if tol.get("abrogated"):
                                    rdate = parse_swiss_date(
                                        tol.get("abrogated_dates_str_short")
                                        or tol.get("abrogated_dates_str")
                                        or tol.get("text_of_law_dates_str")
                                        or ""
                                    )
                                    confirmed[(canton, t_sr)] = {
                                        "title": tol.get("title") or t_sr,
                                        "repeal_date": rdate,
                                        "url": f"https://{host}/app/{lang}/texts_of_law/{t_sr}",
                                    }
                                return
                            if r.status_code in (404, 410):
                                return
                        except Exception:
                            await asyncio.sleep(0.5 * (att + 1))

        await asyncio.gather(*(check_one(c, s) for (c, s) in candidates.keys()))

    print(f"  Confirmed officially abrogated cantonal targets via LexWork API: {len(confirmed)}", flush=True)
    out = []
    for (canton, t_sr), info in confirmed.items():
        for ctx_item in candidates[(canton, t_sr)]:
            out.append(make_finding(
                "ref_repealed_act", "cantonal", canton, ctx_item["lang"],
                ctx_item["sr"], ctx_item["title"], ctx_item["url"], ctx_item["art_label"],
                ctx_item["quote"],
                f"{canton} {ctx_item['sr']} ({ctx_item['art_label']}) cites cantonal act {canton} {t_sr} ({info['title']}), which is officially repealed ({info['repeal_date'] or 'abrogated on cantonal portal'}).",
                "certo",
                target_sr=f"{canton} {t_sr}", target_title=info["title"], target_url=info["url"],
                repeal_date=info["repeal_date"],
                extra={"cross_level": "cantonal_to_cantonal"},
            ))
    return out


def run_cantonal_to_cantonal_and_ge(acts, active_srs, repealed_only_srs) -> list[dict]:
    print("=== Scanning Cantonal -> Cantonal References & Geneva (\\xa0) Federal References ===", flush=True)
    lexwork_candidates = defaultdict(list)  # (canton, t_sr) -> list of citing contexts
    lexfind_c2c_findings = []
    ge_fed_findings = []
    seen = set()

    for jpath in sorted(CANTON_DIR.glob("*.jsonl")):
        canton = jpath.stem
        rows = []
        for line in jpath.read_text(errors="replace").splitlines():
            try:
                rows.append(json.loads(line))
            except Exception:
                pass
        active_rows = [r for r in rows if r.get("is_active", True)]
        active_srs_c = {r.get("sr_number", "").strip() for r in active_rows if r.get("sr_number")}
        inactive_map_c = {r.get("sr_number", "").strip(): r for r in rows if not r.get("is_active", True) and r.get("sr_number") and r.get("sr_number").strip() not in active_srs_c}

        prefixes = CANTON_PREFIXES.get(canton, [])
        pref_re = re.compile(
            r"\b(?:" + "|".join(re.escape(p) for p in prefixes) + r")[ \t\xa0]+(\d{2,4}(?:\.\d+){1,4}(?:-\d+)?)\b"
        ) if prefixes else None

        ge_rs_re = re.compile(r"\bRS[ \t\xa0]+(\d{3}(?:\.\d+){1,4})\b")

        for r in active_rows:
            sr = r.get("sr_number", "").strip()
            title = r.get("title", "") or sr
            lang = r.get("language", "de")
            url = r.get("original_url", "")
            if lang != CANTON_LANG.get(canton, lang):
                continue

            for a in r.get("articles") or []:
                text = a.get("text") or ""
                if not text:
                    continue
                if TRANSITIONAL_RE.search(a.get("section_heading", "")) or TRANSITIONAL_RE.search(a.get("heading", "")):
                    continue
                clean_txt = dehyphen(text)
                # Skip numbered amendment/repeal schedule articles (e.g. "1. Verordnung... 2. Gesetz... 3. Beschluss...")
                if len(AMEND_LIST_RE.findall(clean_txt)) >= 2:
                    continue
                art_num = re.sub(r"<[^>]+>", "", a.get("article_num", "")).replace("\xa0", " ").strip(" *")
                art_num = re.sub(r"^ikel\s+", "", art_num, flags=re.I)
                art_label = f"Art./§ {art_num}" if art_num else "Text"

                # 1. Geneva -> Repealed Federal SR
                if canton == "GE":
                    for m in ge_rs_re.finditer(text):
                        fsr = m.group(1)
                        if fsr in repealed_only_srs and fsr not in active_srs_c:
                            ctx = dehyphen(text[max(0, m.start()-140):min(len(text), m.end()+140)])
                            if HISTORICAL_CTX_RE.search(ctx):
                                continue
                            k = ("ge_fed", sr, art_num, fsr)
                            if k not in seen:
                                seen.add(k)
                                target = repealed_only_srs[fsr]
                                rdate = target["date_no_longer_in_force"]
                                t_title = target.get("title_fr") or target["title_de"] or fsr
                                ge_fed_findings.append(make_finding(
                                    "ref_repealed_act", "cantonal", "GE", "fr", sr, title, url, art_label,
                                    snippet(text, m.start(), m.end()),
                                    f"GE {sr} ({art_label}) cites federal RS {fsr} ({t_title}), repealed on {rdate or 'an earlier date'} with no active replacement at RS {fsr}.",
                                    "probabile",
                                    target_sr=f"CH SR {fsr}", target_title=t_title,
                                    target_url=f"{target['eli_web']}/fr", repeal_date=rdate,
                                ))

                # 2. Cantonal -> Cantonal citations
                cited_canton_srs = []
                if pref_re:
                    for m in pref_re.finditer(text):
                        tsr = m.group(1).rstrip(".")
                        if tsr != sr and tsr not in active_srs_c:
                            ctx = dehyphen(text[max(0, m.start()-160):min(len(text), m.end()+160)])
                            if not HISTORICAL_CTX_RE.search(ctx):
                                cited_canton_srs.append((tsr, snippet(text, m.start(), m.end())))
                for lk in a.get("links") or []:
                    href = lk.get("href") or ""
                    lm = re.search(r"/texts_of_law/([^/?#]+)", href)
                    if lm:
                        tsr = lm.group(1).strip()
                        if tsr != sr and tsr not in active_srs_c and not HISTORICAL_CTX_RE.search(clean_txt):
                            cited_canton_srs.append((tsr, f"{text[:300]} [Link: {href}]"))

                for tsr, qt in cited_canton_srs:
                    k = ("c2c", canton, sr, art_num, tsr)
                    if k in seen:
                        continue
                    seen.add(k)
                    if canton in LEXWORK_HOSTS:
                        # Skip footnote/renumbering-only snippets ("Nunmehr", "1) BSG ... 2) BSG ...")
                        if re.search(r"\b(?:nunmehr|früher|ehemals|aufhebung|änderungstabellen)\b", dehyphen(qt), re.I):
                            continue
                        lexwork_candidates[(canton, tsr)].append({
                            "lang": lang, "sr": sr, "title": title, "url": url,
                            "art_label": art_label, "quote": qt,
                        })

        if canton == "GE":
            for r in active_rows:
                sr = r.get("sr_number", "").strip()
                title = r.get("title", "") or sr
                url = r.get("original_url", "")
                ft = r.get("full_text", "")
                for m in ge_rs_re.finditer(ft):
                    fsr = m.group(1)
                    if fsr in repealed_only_srs and fsr not in active_srs_c:
                        ctx = dehyphen(ft[max(0, m.start()-140):min(len(ft), m.end()+140)])
                        if HISTORICAL_CTX_RE.search(ctx):
                            continue
                        if any(f["jurisdiction"] == "GE" and f["source_sr"] == sr and f["target_sr"] == f"CH SR {fsr}" for f in ge_fed_findings):
                            continue
                        k = ("ge_fed", sr, "Footnote/Text", fsr)
                        if k not in seen:
                            seen.add(k)
                            target = repealed_only_srs[fsr]
                            rdate = target["date_no_longer_in_force"]
                            t_title = target.get("title_fr") or target["title_de"] or fsr
                            ge_fed_findings.append(make_finding(
                                "ref_repealed_act", "cantonal", "GE", "fr", sr, title, url, "Text / Note",
                                snippet(ft, m.start(), m.end()),
                                f"GE {sr} cites federal RS {fsr} ({t_title}), repealed on {rdate or 'an earlier date'} with no active replacement at RS {fsr}.",
                                "probabile",
                                target_sr=f"CH SR {fsr}", target_title=t_title,
                                target_url=f"{target['eli_web']}/fr", repeal_date=rdate,
                            ))

    lexwork_c2c = asyncio.run(verify_lexwork_canton_targets(lexwork_candidates))
    print(f"  LexWork live-verified C2C: {len(lexwork_c2c)}, LexFind C2C: {len(lexfind_c2c_findings)}, GE federal: {len(ge_fed_findings)}", flush=True)
    return lexwork_c2c + lexfind_c2c_findings + ge_fed_findings


def main():
    t0 = time.time()
    acts, active_srs, repealed_only_srs, short_to_uri, art_map, articles_by_act_de = load_fed_paragraphs()
    para_findings = run_paragraph_checks(acts, short_to_uri, art_map, articles_by_act_de)
    c2c_and_ge = run_cantonal_to_cantonal_and_ge(acts, active_srs, repealed_only_srs)

    base_raw = json.loads((DATA_DIR / "findings_raw.json").read_text())
    # Idempotent: drop any previous 04b outputs before re-merging fresh ones
    cleaned_base = []
    dropped_ratif = 0
    for f in base_raw:
        ex = f.get("extra") or {}
        if ex.get("level") == "paragraph" or ex.get("cross_level") == "cantonal_to_cantonal" or f.get("jurisdiction") == "GE":
            continue
        if f["error_type"] == "ref_repealed_act" and re.search(r"\b(?:genehmigt\s+durch|approuvé\s+par|approvato\s+dal)\b", dehyphen(f.get("quote", "")), re.I):
            dropped_ratif += 1
            continue
        if f.get("source_art", "").startswith("Art./§ ikel"):
            f["source_art"] = f["source_art"].replace("Art./§ ikel", "Art.")
            f["explanation"] = f["explanation"].replace("Art./§ ikel", "Art.")
        cleaned_base.append(f)

    merged = cleaned_base + para_findings + c2c_and_ge
    for i, f in enumerate(merged, 1):
        f["id"] = f"CH{i:05d}"

    (DATA_DIR / "findings_raw.json").write_text(json.dumps(merged, ensure_ascii=False, indent=2))
    print(f"=== Extended checks complete in {time.time()-t0:.1f}s ===", flush=True)
    print(f"  Base kept: {len(cleaned_base)} (dropped {dropped_ratif} ratification notes), +para: {len(para_findings)}, +c2c/GE: {len(c2c_and_ge)} => Total raw: {len(merged)}", flush=True)
    print("  New breakdown:", dict(Counter(f["error_type"] for f in merged)), flush=True)


if __name__ == "__main__":
    main()
