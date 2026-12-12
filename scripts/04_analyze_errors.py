#!/usr/bin/env python3
"""
Step 4: High-precision static & multilingual formal analysis across:
  - Swiss Federal Legislation (Fedlex SR Akoma Ntoso XML in DE, FR, IT + future_de)
  - All 26 Swiss Cantons (LexWork, SIL, VD BLV, TI, ZH, LexFind)

Detects 9 verified legislative defect classes:
  1. ref_repealed_act        - Active law cites a repealed federal or cantonal act
  2. ref_repealed_article    - Active law cites an explicitly repealed article (internal or cross-act)
  3. ref_nonexistent_article - Active law cites a non-existent article in a structured act
  4. ref_future_break        - Active law cites a federal act/article scheduled for repeal (2027+)
  5. multilingual_divergence - DE / FR / IT (or bilingual cantonal) texts of the same article cite different articles
  6. impossible_date         - Calendar-impossible date (e.g., 31. Februar, 31. April, non-leap 29. Feb)
  7. expired_deadline        - Deadline already expired before act's publication
  8. duplicate_numbering     - Duplicate non-repealed article number in the same section of a structured act
  9. repeated_word           - Unambiguous consecutive repeated-word typo in substantive text
"""
from __future__ import annotations

import calendar
import json
import re
import sqlite3
import time
from collections import Counter, defaultdict, deque
from datetime import date
from pathlib import Path

ROOT = Path("/home/antigravity/swiss-law-audit")
DATA_DIR = ROOT / "data"
FEDLEX_DB = DATA_DIR / "fedlex_parsed.sqlite"
CANTON_DIR = DATA_DIR / "cantonal"
OUT_RAW = DATA_DIR / "findings_raw.json"
OUT_STATS = DATA_DIR / "stats_raw.json"

TODAY = date(2026, 12, 9)
TODAY_STR = "2026-12-09"

# =========================================================================
# Shared Patterns & Whitelists (hardened via dry-run sample audit)
# =========================================================================
TRANSITIONAL_RE = re.compile(
    r"\b(?:übergangsbestimmung|schlussbestimmung|aufhebung\s+(?:und\s+änderung\s+)?bisherigen\s+rechts|"
    r"änderung\s+(?:anderer\s+erlasse|bisherigen\s+rechts)|inkrafttreten|"
    r"dispositions?\s+transitoire|dispositions?\s+finale|abrogation\s+(?:et\s+modification\s+)?du\s+droit|"
    r"modification\s+d['’]autres\s+actes|entrée\s+en\s+vigueur|"
    r"disposizion[ei]\s+transitori|disposizion[ei]\s+final|abrogazione\s+(?:e\s+modifica\s+)?del\s+diritto|"
    r"modifica\s+di\s+altri\s+atti|entrata\s+in\s+vigore)\b",
    re.I,
)

HISTORICAL_CTX_RE = re.compile(
    r"\b(?:bisherig\w*|aufgehoben\w*|ausser\s+kraft|altes?\s+recht|früher\w*\s+(?:recht|fassung|gesetz|verordnung)|"
    r"vor\s+dem\s+inkrafttreten|bis\s+zum\s+inkrafttreten|datum\s+des\s+inkrafttretens|fassung\s+vom|geltenden\s+fassung|gemäss\s+anhang|"
    r"werden\s+aufgehoben|wird\s+aufgehoben|sind\s+aufgehoben|ist\s+aufgehoben|"
    r"ancien\w*\s+(?:droit|loi|ordonnance|teneur)|abrog[ée]\w*|droit\s+antérieur|avant\s+l['’]entrée\s+en\s+vigueur|"
    r"jusqu['’]à\s+l['’]entrée\s+en\s+vigueur|date\s+de\s+l['’]entrée\s+en\s+vigueur|teneur\s+(?:du|en\s+vigueur)|selon\s+l['’]annexe|"
    r"diritto\s+(?:anteriore|previgente)|abrogat[oiae]\w*|prima\s+dell['’]entrata\s+in\s+vigore|"
    r"fino\s+all['’]entrata\s+in\s+vigore|data\s+dell['’]entrata\s+in\s+vigore|tenore\s+(?:del|in\s+vigore)|giusta\s+l['’]allegato)\b",
    re.I,
)

# Full month names ONLY (plus unambiguous punctuated abbreviations) to prevent acronyms like "21.35 MAR"
FULL_MONTHS_MAP = {
    "januar": 1, "janvier": 1, "gennaio": 1,
    "februar": 2, "février": 2, "fevrier": 2, "febbraio": 2,
    "märz": 3, "maerz": 3, "mars": 3, "marzo": 3,
    "april": 4, "avril": 4, "aprile": 4,
    "mai": 5, "maggio": 5,
    "juni": 6, "juin": 6, "giugno": 6,
    "juli": 7, "juillet": 7, "luglio": 7,
    "august": 8, "août": 8, "aout": 8, "agosto": 8,
    "september": 9, "septembre": 9, "settembre": 9,
    "oktober": 10, "octobre": 10, "ottobre": 10,
    "november": 11, "novembre": 11,
    "dezember": 12, "décembre": 12, "decembre": 12, "dicembre": 12,
}
ABBR_MONTHS_MAP = {
    "jan.": 1, "gen.": 1, "feb.": 2, "févr.": 2, "fevr.": 2, "mär.": 3,
    "apr.": 4, "avr.": 4, "jun.": 6, "giu.": 6, "jul.": 7, "juil.": 7, "lug.": 7,
    "aug.": 8, "ago.": 8, "sep.": 9, "sept.": 9, "set.": 9,
    "okt.": 10, "oct.": 10, "ott.": 10, "nov.": 11, "dez.": 12, "déc.": 12, "dec.": 12, "dic.": 12,
}
MONTHS_ALL = {**FULL_MONTHS_MAP, **{k.rstrip("."): v for k, v in ABBR_MONTHS_MAP.items()}}
FULL_MONTH_RE = "|".join(sorted(FULL_MONTHS_MAP.keys(), key=len, reverse=True))

# Horizontal whitespace ONLY ([ \t]+) so dates NEVER match across table newlines ("17 h 30\nFévrier"),
# and negative lookbehind (?<![\d.]) so decimal numbers ("21.35") never match!
NAMED_DATE_RE = re.compile(
    rf"(?<![\d.])(\d{{1,2}})(?:\.|er)?[ \t]+({FULL_MONTH_RE})(?![A-Za-zÀ-ÖØ-öø-ÿ])(?:[ \t]+(\d{{4}}))?\b",
    re.I,
)

DEADLINE_PREFIX_RE = re.compile(
    r"(?:spätestens\s+(?:bis\s+(?:zum|am)\s+|am\s+)|bis\s+spätestens\s+(?:zum\s+|am\s+)?|"
    r"au\s+plus\s+tard\s+(?:le\s+|au\s+)|d['’]ici\s+(?:au\s+|le\s+)|"
    r"al\s+più\s+tardi\s+(?:il\s+|entro\s+il\s+)|entro\s+e\s+non\s+oltre\s+il\s+)"
    rf"(\d{{1,2}})(?:\.|er)?[ \t]+({FULL_MONTH_RE})[ \t]+(\d{{4}})\b",
    re.I,
)

# Legitimate consecutive repeated words across DE / FR / IT
REPEATED_WORD_WHITELIST = {
    # German valid relative/demonstrative pronouns & constructions
    "die", "der", "das", "den", "dem", "des", "sie", "wir", "ihr", "es", "er", "man", "sich",
    "bis", "ter", "quater", "quinquies", "sexies", "septies", "octies",
    # French valid reflexives & causatives ("faire faire", "nous nous", "vous vous", "en en")
    "nous", "vous", "en", "lui", "elle", "elles", "ils", "ce", "ci", "là", "faire",
    # Italian valid constructions
    "chi", "cui", "si", "ci", "vi", "ne", "li", "lo",
    "mano", "volta", "giorno", "anno", "caso", "poco", "piano", "passo", "punto", "tanto", "via",
    # Common legal/unit/roman abbreviations & noise
    "art", "abs", "al", "cpv", "lit", "let", "bst", "ziff", "ch", "nr", "no", "sr", "rs",
    "chf", "fr", "eur", "usd", "km", "cm", "mm", "kg", "mg", "ml", "ha", "kw", "mw", "hz", "db", "ph", "co",
    "ii", "iii", "iv", "vi", "vii", "viii", "ix", "xi", "xii", "xv", "xx",
    "st", "dr", "prof", "ag", "sa", "gmbh", "sàrl", "sagl", "etc", "usw", "bzw", "ca", "vgl", "cf",
    "sehr", "ganz", "viel", "immer", "mehr", "weiter", "wieder", "etwa", "plus", "très", "bien", "molto", "più",
    "baden", "bora", "walla", "ber", "cha", "bon", "frou",
    "so", "da", "ja", "nein", "oui", "max", "min", "log", "sin", "cos", "tan",
    "typ", "kat", "pos", "tab", "anh", "fig", "abb", "kap", "tit",
    "mal", "teils", "halb", "paar", "stück",
    "eu", "eg", "ewr", "un", "uno", "iso", "din", "sia", "sn", "iec", "itu", "wto", "who",
    "ahv", "iv", "eo", "alv", "uvg", "kvg", "bvg", "mwst", "zgb", "stgb", "zpo", "stpo",
}

SHORT_FUNC_WORDS = {
    "in", "an", "am", "im", "zu", "de", "du", "le", "la", "et", "ou", "di", "il", "da", "su",
    "per", "mit", "von", "für", "auf", "bei", "aus", "vor", "nach", "über", "unter", "durch",
    "oder", "und", "als", "wie", "ist", "sind", "hat", "wird", "kann", "muss", "pas", "non",
    "les", "des", "aux", "par", "sur", "dans", "pour", "avec", "sans", "qui", "que", "che",
    "con", "nel", "sul", "tra", "fra", "ein", "eine", "einen", "einem", "einer", "nicht", "auch",
    "sowie", "wenn", "dass", "wer", "was", "zum", "zur", "vom", "beim", "ins", "ans",
}

REPEATED_WORD_RE = re.compile(
    r"(?<![A-Za-zÀ-ÖØ-öø-ÿ0-9\-/])([A-Za-zÀ-ÖØ-öø-ÿ]{2,20})[ \t]+\1(?![A-Za-zÀ-ÖØ-öø-ÿ0-9\-/])",
    re.I,
)

# Sub-clause qualifier chain (BOTH abbreviated AND spelled-out in DE/FR/IT!)
SUBCLAUSE_CHAIN = (
    r"(?:[ \t,]*(?:Abs(?:atz|ätze|\.)|al(?:inéa|inéas|\.)|cpv\.|capovers[oi]|"
    r"Ziff(?:er|ern|\.)|ch(?:iffre|iffres|\.)|n(?:umero|umeri|\.)|"
    r"Bst\.|Buchstaben?|let(?:tre|tres|\.)|lit\.|lett(?:era|ere|\.)|"
    r"Satz|phrase|periodo)[ \t]*[0-9a-zA-Z]+(?:[ \t]*(?:und|oder|et|ou|e|o|bis|à|a|–|-)[ \t]*[0-9a-zA-Z]+)*)*"
)

ART_CITE_RE = re.compile(
    r"\b(?:Art(?:ikel|icle|icolo)?\.?|§)[ \t]*(\d+(?:[a-z](?:bis|ter|quater)?|bis|ter|quater|quinquies|sexies)?)\b(?![ \t]*-[A-Z])",
    re.I,
)

EXTERNAL_FOLLOW_RE = re.compile(
    rf"^{SUBCLAUSE_CHAIN}"
    r"[ \t]+(?:des[ \t]+|der[ \t]+|eines[ \t]+|einer[ \t]+|vom[ \t]+|gemäss[ \t]+|"
    r"du[ \t]+|de[ \t]+la[ \t]+|de[ \t]+l['’]|d['’]un[ \t]+|d['’]une[ \t]+|"
    r"della[ \t]+|del[ \t]+|dell['’]|dello[ \t]+|di[ \t]+un|"
    r"(?:[A-ZÄÖÜ]{2,12}|[A-ZÄÖÜ][a-zäöü]{1,5}[A-ZÄÖÜ][A-Za-zÄÖÜäöü]{0,7})\b)"
)

SELF_FOLLOW_RE = re.compile(
    rf"^{SUBCLAUSE_CHAIN}"
    r"[ \t]+(?:dieses[ \t]+Gesetzes\b|dieser[ \t]+Verordnung\b|dieses[ \t]+Beschlusses\b|dieser[ \t]+Verfassung\b|dieses[ \t]+Dekrets\b|dieses[ \t]+Reglements\b|"
    r"de[ \t]+la[ \t]+présente[ \t]+loi\b|du[ \t]+présent[ \t]+(?:règlement|décret|arrêté|code)\b|de[ \t]+la[ \t]+présente[ \t]+ordonnance\b|"
    r"della[ \t]+presente[ \t]+legge\b|del[ \t]+presente[ \t]+(?:regolamento|decreto|codice)\b|della[ \t]+presente[ \t]+ordinanza\b)",
    re.I,
)


def norm_art_num(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"^(?:art(?:ikel|icle|icolo)?\.?|§)\s*", "", s)
    s = re.sub(r"\s+", "", s)
    return s.rstrip(".")


def parse_iso_date(s: str) -> date | None:
    if not s or len(s) < 10:
        return None
    try:
        return date(int(s[:4]), int(s[5:7]), int(s[8:10]))
    except Exception:
        return None


def days_between(d_old: str, d_new: date = TODAY) -> int | None:
    dt = parse_iso_date(d_old)
    return (d_new - dt).days if dt else None


def is_valid_calendar_date(y: int, m: int, d: int) -> bool:
    if not (1 <= m <= 12):
        return False
    return 1 <= d <= calendar.monthrange(y, m)[1]


def is_article_repealed_text(text: str, heading: str = "") -> bool:
    low = (text or "").strip().lower()
    if not low:
        return bool(heading and re.match(r"^(?:aufgehoben|abrog[ée]s?|abrogat[oi])\b", heading.strip().lower()))
    if re.match(r"^(?:[\s….\-*–—·•]*)(?:aufgehoben|abrog[ée]s?|abrogat[oi]|gestrichen|weggefallen|gegenstandslos)(?:\b|$)", low):
        return len(low) < 280
    return False


def extract_snippet(text: str, start: int, end: int, radius: int = 120) -> str:
    s = max(0, start - radius)
    e = min(len(text), end + radius)
    sn = re.sub(r"\s+", " ", text[s:e]).strip()
    return ("…" if s > 0 else "") + sn + ("…" if e < len(text) else "")


def extract_canton_repeal_date(text: str) -> str:
    m = re.search(
        r"(?:aufgehoben|abrog[ée]s?|abrogat[oi])[^.\n]{0,120}?(\d{1,2})\.?\s*(?:(\d{1,2})\.|(" + FULL_MONTH_RE + r"))\s*(\d{4})",
        text,
        re.I,
    )
    if m:
        d = int(m.group(1))
        mon = int(m.group(2)) if m.group(2) else FULL_MONTHS_MAP.get((m.group(3) or "").lower(), 0)
        y = int(m.group(4))
        if mon and 1 <= d <= 31 and 1848 <= y <= 2035:
            return f"{y:04d}-{mon:02d}-{d:02d}"
    return ""


def is_clean_repeated_word(w1_raw: str, w2_raw: str, ctx: str) -> bool:
    wl = w1_raw.lower()
    if wl in REPEATED_WORD_WHITELIST or len(wl) < 2:
        return False
    # Skip all-caps acronyms up to 4 chars (table codes)
    if w1_raw.isupper() and len(w1_raw) <= 4:
        return False
    # Skip Latin biological tautonyms ("Thymallus thymallus")
    if w1_raw[0].isupper() and w1_raw[1:].islower() and w2_raw.islower() and wl not in SHORT_FUNC_WORDS:
        return False
    # Skip biological trinomial subspecies ("Chilostoma cingulatum cingulatum")
    if w1_raw.islower() and w2_raw.islower() and re.search(rf"\b[A-Z][a-z]{{3,20}}[ \t]+{re.escape(w1_raw)}[ \t]+{re.escape(w2_raw)}\b", ctx):
        if wl not in SHORT_FUNC_WORDS:
            return False
    # Skip Swiss district/municipality table columns where a capitalized proper place name repeats ("Lausanne Lausanne", "Morges Morges")
    if w1_raw[0].isupper() and w2_raw[0].isupper() and wl not in SHORT_FUNC_WORDS and w1_raw in {"Lausanne", "Morges", "Nyon", "Yverdon", "Vevey", "Aigle", "Genève", "Fribourg", "Bern", "Zürich", "Basel", "Luzern", "Chur", "Sion", "Aarau", "Frauenfeld", "Bellinzona", "Lugano", "Locarno", "Mendrisio"}:
        return False
    # Skip lowercase followed by Capitalized surname/proper noun ("de De ...", "von Von ...")
    if w1_raw.islower() and w2_raw[0].isupper():
        return False
    # Skip 3+ identical repetitions (table columns / formatting)
    if re.search(rf"\b{re.escape(wl)}[ \t]+{re.escape(wl)}[ \t]+{re.escape(wl)}\b", ctx, re.I):
        return False
    # Skip digit-unit pairs like "10 ml ml" or "Art. 1 a a"
    if re.search(rf"\d+[ \t]+{re.escape(wl)}", ctx, re.I) and len(wl) <= 3:
        return False
    return True


def make_finding(
    error_type: str, scope: str, jurisdiction: str, lang: str,
    source_sr: str, source_title: str, source_url: str, source_art: str,
    quote: str, explanation: str, confidence: str,
    target_sr: str = "", target_title: str = "", target_url: str = "",
    target_art: str = "", repeal_date: str = "", repeal_note: str = "",
    extra: dict | None = None,
) -> dict:
    broken_days = days_between(repeal_date) if repeal_date else None
    if broken_days is not None and broken_days < 0:
        broken_days = None
    return {
        "error_type": error_type,
        "scope": scope,
        "jurisdiction": jurisdiction,
        "lang": lang,
        "source_sr": source_sr,
        "source_title": source_title,
        "source_url": source_url,
        "source_art": source_art,
        "target_sr": target_sr,
        "target_title": target_title,
        "target_url": target_url,
        "target_art": target_art,
        "repeal_date": repeal_date,
        "repeal_note": repeal_note,
        "broken_days": broken_days,
        "quote": quote[:450],
        "explanation": explanation,
        "confidence": confidence,
        "extra": extra or {},
    }


# =========================================================================
# Load Federal Corpus
# =========================================================================
def load_federal():
    conn = sqlite3.connect(str(FEDLEX_DB))
    conn.row_factory = sqlite3.Row
    acts = {}
    sr_to_acts = defaultdict(list)
    active_srs = set()
    repealed_only_srs = {}
    scheduled_repeal_acts = {}
    scheduled_repeal_srs = {}
    short_to_active_act = {}

    short_candidates = defaultdict(list)
    for row in conn.execute("SELECT * FROM acts"):
        a = dict(row)
        acts[a["uri"]] = a
        sr = a["sr"]
        if sr:
            sr_to_acts[sr].append(a)
            if a["lifecycle"] in ("active", "not_yet_in_force", "scheduled_repeal"):
                active_srs.add(sr)
            if a["lifecycle"] == "scheduled_repeal":
                scheduled_repeal_acts[a["uri"]] = a
                scheduled_repeal_srs[sr] = a
        if a["lifecycle"] == "active" and not a["is_treaty"]:
            for k in ("short_de", "short_fr", "short_it"):
                st = (a[k] or "").strip()
                if st and 2 <= len(st) <= 12 and re.match(r"^[A-Za-zÄÖÜäöüÉÈÊéèê0-9-]+$", st):
                    short_candidates[st].append(a["uri"])

    # Unambiguous federal act abbreviations (excluding generic/cantonal acronyms)
    FORBIDDEN_ABBRS = {
        "ART", "ABS", "BIS", "DER", "DIE", "DAS", "UND", "FÜR", "VON", "MIT", "AUF", "AUS",
        "BEI", "ZUR", "ZUM", "EIN", "DES", "DEM", "DEN", "LES", "PAR", "SUR", "EST", "AUX",
        "UNE", "QUE", "QUI", "PER", "CON", "DEL", "NEL", "SUL", "TRA", "FRA", "CHE", "NON",
        "SIA", "SON", "GLI", "UNA", "CHF", "EUR", "USD", "BGS", "SGS", "SRL", "SAR", "SHR",
        "BSG", "RSG", "RSN", "RSV", "RLT", "RSJU", "GDB", "RB", "EG", "EU", "EWR", "STG",
        "VRG", "GOG", "KV", "GG", "PG", "BG", "VO", "VG", "AG", "AI", "AR", "BE", "BL", "BS",
        "FR", "GE", "GL", "GR", "JU", "LU", "NE", "NW", "OW", "SG", "SH", "SO", "SZ", "TG",
        "TI", "UR", "VD", "VS", "ZG", "ZH", "CH", "SR", "RS", "AS", "RO", "RU",
    }
    KNOWN_SAFE_SHORT = {
        "OR", "CC", "CO", "CP", "BV", "ZGB", "StGB", "ZPO", "StPO", "URG", "DSG", "AHVG", "IVG",
        "KVG", "UVG", "AVIG", "BVG", "DBG", "MWSTG", "StHG", "SchKG", "ArG", "SVG", "USG", "RPG",
        "AIG", "AsylG", "BGG", "VwVG", "VGG", "FINMAG", "BankG", "FIDLEG", "FINIG", "KG", "UWG",
        "MSchG", "PatG", "DesG", "FusG", "IPRG", "BGBB", "BöB", "ParlG", "RVOG", "BGFA", "BPR",
        "GSchG", "NHG", "WaG", "JSG", "TSchG", "LMG", "HMG", "EpG", "LFG", "EBG", "FMG", "RTVG",
        "EnG", "StromVG", "KEG", "LwG", "BüG", "ATSG", "ELG", "FamZG", "EOG", "VVG", "KAG", "VAG",
        "LAVS", "LAI", "LAMal", "LAA", "LACI", "LPP", "LIFD", "LTVA", "LHID", "LP", "LCR", "LPE",
        "LAT", "LEI", "LAsi", "LTF", "PA", "LTAF", "LFINMA", "LB", "LCart", "LCD", "LPM", "LBI",
        "LDIP", "LDA", "LPD", "LMP", "LLCA", "LDP", "LEaux", "LPN", "LFo", "LPGA", "LPC", "CPC", "CPP", "Cst",
        "LAINF", "LAID", "LEF", "LCS", "LPAmb", "LPT", "LStrI", "LIVA", "LPGA",
    }
    for st, uris in short_candidates.items():
        u = set(uris)
        if len(u) != 1:
            continue
        if st.upper() in FORBIDDEN_ABBRS:
            continue
        if st in KNOWN_SAFE_SHORT or (len(st) >= 4 and sum(1 for c in st if c.isupper()) >= 2):
            short_to_active_act[st] = next(iter(u))

    for sr, alist in sr_to_acts.items():
        if sr in active_srs:
            continue
        rep = [a for a in alist if a["lifecycle"] == "repealed"]
        if rep:
            rep.sort(key=lambda x: x["date_no_longer_in_force"] or "")
            repealed_only_srs[sr] = rep[-1]

    articles_by_act = defaultdict(list)
    art_lookup = {}
    eid_lookup = {}  # (act_uri, lang, is_future, eid) -> art

    for row in conn.execute("SELECT * FROM articles"):
        a = dict(row)
        a["paragraphs"] = json.loads(a["paragraphs_json"] or "[]")
        a["refs"] = json.loads(a["refs_json"] or "[]")
        a["norm_num"] = norm_art_num(a["article_num"])
        key = (a["act_uri"], a["lang"], a["is_future"])
        articles_by_act[key].append(a)
        if a["norm_num"]:
            lk = (a["act_uri"], a["lang"], a["is_future"], a["norm_num"])
            if lk not in art_lookup or (art_lookup[lk]["is_repealed"] and not a["is_repealed"]):
                art_lookup[lk] = a
        if a["eid"]:
            eid_lookup[(a["act_uri"], a["lang"], a["is_future"], a["eid"])] = a

    conn.close()
    return {
        "acts": acts,
        "sr_to_acts": sr_to_acts,
        "active_srs": active_srs,
        "repealed_only_srs": repealed_only_srs,
        "scheduled_repeal_acts": scheduled_repeal_acts,
        "scheduled_repeal_srs": scheduled_repeal_srs,
        "short_to_active_act": short_to_active_act,
        "articles_by_act": articles_by_act,
        "art_lookup": art_lookup,
        "eid_lookup": eid_lookup,
    }


# =========================================================================
# Federal Analysis
# =========================================================================
def analyze_federal(fed: dict) -> tuple[list[dict], dict]:
    print("=== Analyzing Federal Corpus (DE, FR, IT + Future) ===", flush=True)
    acts = fed["acts"]
    active_srs = fed["active_srs"]
    repealed_only_srs = fed["repealed_only_srs"]
    scheduled_repeal_acts = fed["scheduled_repeal_acts"]
    short_to_active = fed["short_to_active_act"]
    articles_by_act = fed["articles_by_act"]
    art_lookup = fed["art_lookup"]
    eid_lookup = fed["eid_lookup"]

    findings = []
    seen_keys = set()

    def add(key, f):
        if key not in seen_keys:
            seen_keys.add(key)
            findings.append(f)

    # Precompute future repealed articles from future_de XMLs (exact eId match + no active homonym + repeal_date > TODAY)
    future_repealed_articles = {}
    for uri, a in acts.items():
        if a["lifecycle"] != "active" or not a["future_date_de"] or a["future_date_de"] <= TODAY_STR:
            continue
        f_arts = articles_by_act.get((uri, "de", 1), [])
        f_active_nums = {x["norm_num"] for x in f_arts if not x["is_repealed"] and x["norm_num"]}
        for fa in f_arts:
            if fa["is_repealed"] and fa["norm_num"] and fa["eid"]:
                if fa["norm_num"] in f_active_nums:
                    continue  # another active homonym (e.g. Main Code vs SchlT) stays active!
                cur = eid_lookup.get((uri, "de", 0, fa["eid"]))
                if cur and not cur["is_repealed"]:
                    rdate = fa["repeal_date"] or a["future_date_de"]
                    if rdate > TODAY_STR:
                        future_repealed_articles[(uri, fa["norm_num"])] = (rdate, fa["repeal_note"])

    print(f"  Scheduled future federal act repeals: {len(scheduled_repeal_acts)}, future article repeals: {len(future_repealed_articles)}", flush=True)

    act_citation_graph = defaultdict(set)
    article_out_acts = []
    obsolete_deadline_articles = 0

    active_domestic_acts = [a for a in acts.values() if a["lifecycle"] in ("active", "scheduled_repeal") and not a["is_treaty"]]
    active_all_acts = [a for a in acts.values() if a["lifecycle"] in ("active", "scheduled_repeal")]

    abbr_sorted = sorted(short_to_active.keys(), key=len, reverse=True)
    abbr_pattern = re.compile(
        r"\b(?:Art(?:ikel|icle|icolo)?\.?)[ \t]*(\d+(?:[a-z](?:bis|ter|quater)?|bis|ter|quater)?)"
        + SUBCLAUSE_CHAIN
        + r"[ \t]+(?:des[ \t]+|der[ \t]+|du[ \t]+|de[ \t]+la[ \t]+|de[ \t]+l['’]|della[ \t]+|del[ \t]+|dell['’])?"
        + r"(" + "|".join(re.escape(x) for x in abbr_sorted) + r")\b"
    ) if abbr_sorted else None

    for act in active_all_acts:
        uri = act["uri"]
        sr = act["sr"]
        is_treaty = bool(act["is_treaty"])
        title_de = act["title_de"] or act["title_fr"] or act["title_it"] or sr
        eli_de = f"{act['eli_web']}/de"

        de_arts = articles_by_act.get((uri, "de", 0), [])
        if not de_arts:
            continue

        # --- Check 8: Duplicate non-repealed article numbering in same section ---
        if not is_treaty:
            num_examples = defaultdict(list)
            for art in de_arts:
                if art["is_repealed"] or not art["norm_num"] or art["is_transitional"]:
                    continue
                if art["norm_num"] in ("einzigerartikel", "einziger", "unique", "unico"):
                    continue
                num_examples[art["norm_num"]].append(art)
            for nn, lst in num_examples.items():
                # Filter out Fedlex XML quirk where 'bis'/'ter' sits at start of <heading> (e.g. art_27_b_bis)
                clean_lst = [x for x in lst if not re.match(r"^(?:bis|ter|quater|quinquies)\b", (x["heading"] or "").strip(), re.I) and not re.search(r"_(?:bis|ter|quater|quinquies)$", x["eid"] or "")]
                if len(clean_lst) >= 2:
                    eids = [x["eid"] for x in clean_lst]
                    if len(set(eids)) >= 2 and clean_lst[0]["section_heading"] == clean_lst[1]["section_heading"]:
                        a0, a1 = clean_lst[0], clean_lst[1]
                        add(
                            ("dup_num", uri, nn),
                            make_finding(
                                "duplicate_numbering", "federal", "CH", "de", sr, title_de,
                                f"{eli_de}#{a0['eid']}" if a0["eid"] else eli_de,
                                f"Art. {a0['article_num']}",
                                f"1) Art. {a0['article_num']} {a0['heading']}: {a0['text'][:140]} || 2) Art. {a1['article_num']} {a1['heading']}: {a1['text'][:140]}",
                                f"Article number Art. {a0['article_num']} appears {len(clean_lst)} times as non-repealed articles in the same section of SR {sr}.",
                                "certo",
                                extra={"occurrences": len(clean_lst), "eids": eids},
                            ),
                        )

        # Prefer non-repealed article when an act has homonyms (e.g. Main Code vs SchlT)
        act_art_map = {}
        for art in de_arts:
            nn = art["norm_num"]
            if not nn:
                continue
            if nn not in act_art_map or (act_art_map[nn]["is_repealed"] and not art["is_repealed"]):
                act_art_map[nn] = art

        for art in de_arts:
            if art["is_repealed"]:
                continue
            text = art["text"] or ""
            art_url = f"{eli_de}#{art['eid']}" if art["eid"] else eli_de
            art_label = f"Art. {art['article_num']}" if art["article_num"] else art["eid"]

            # Build citation graph from both <ref> tags AND abbreviation citations
            cited_acts_here = set()
            for ref in art["refs"]:
                if ref.get("is_history_note"):
                    continue
                t_uri = ref.get("rs_uri") or ""
                t_sr = ref.get("rs") or ""
                if t_uri and t_uri != uri and t_uri in acts:
                    cited_acts_here.add(t_uri)
                elif t_sr and t_sr != sr:
                    for cand in fed["sr_to_acts"].get(t_sr, []):
                        if cand["lifecycle"] == "active":
                            cited_acts_here.add(cand["uri"])
                            break
            if abbr_pattern and not is_treaty:
                for am in abbr_pattern.finditer(text):
                    tu = short_to_active.get(am.group(2))
                    if tu and tu != uri:
                        cited_acts_here.add(tu)
            if not is_treaty:
                act_citation_graph[uri].update(cited_acts_here)
                article_out_acts.append(len(cited_acts_here))

            # --- Check 1 & 4: Structured Fedlex <ref> to repealed or scheduled-repeal federal acts ---
            if not art["is_transitional"] and not is_treaty:
                for ref in art["refs"]:
                    if ref.get("is_history_note"):
                        continue
                    t_uri = ref.get("rs_uri") or ""
                    t_sr = ref.get("rs") or ""
                    if not t_uri and not t_sr:
                        continue
                    target = acts.get(t_uri) if t_uri else None
                    if target is None and t_sr in repealed_only_srs:
                        target = repealed_only_srs[t_sr]
                    if target is None or target["uri"] == uri:
                        continue
                    note_txt = ref.get("note_text") or ""
                    if HISTORICAL_CTX_RE.search(note_txt):
                        continue
                    if HISTORICAL_CTX_RE.search(text):
                        sents = re.split(r"(?<!\d)\.(?:\s|$)", text)
                        if any(HISTORICAL_CTX_RE.search(s) for s in sents if (t_sr and t_sr in s) or (ref["text"] and ref["text"] in s)):
                            continue
                        if ref.get("in_note") and re.search(r"\b(?:bisherig\w*|aufgehoben|altes?\s+recht|vor\s+dem\s+inkrafttreten)\b", text, re.I):
                            continue

                    if target["lifecycle"] == "repealed" and target["sr"] and target["sr"] not in active_srs:
                        rdate = target["date_no_longer_in_force"]
                        add(
                            ("fed_rep_act", uri, art["norm_num"], target["uri"]),
                            make_finding(
                                "ref_repealed_act", "federal", "CH", "de", sr, title_de, art_url, art_label,
                                text[:360] + (f" [Footnote: {note_txt}]" if note_txt else ""),
                                f"SR {sr} ({art_label}) references SR {target['sr']} ({target['title_de'] or target['sr']}), repealed on {rdate or 'an earlier date'} with no active replacement at SR {target['sr']}.",
                                "certo",
                                target_sr=target["sr"],
                                target_title=target["title_de"] or target["title_fr"] or target["sr"],
                                target_url=f"{target['eli_web']}/de",
                                repeal_date=rdate,
                            ),
                        )
                    elif target["lifecycle"] == "scheduled_repeal" and not act["future_date_de"] and act["lifecycle"] != "scheduled_repeal":
                        fdate = target["date_no_longer_in_force"]
                        add(
                            ("fed_fut_act", uri, art["norm_num"], target["uri"]),
                            make_finding(
                                "ref_future_break", "federal", "CH", "de", sr, title_de, art_url, art_label,
                                text[:360] + (f" [Footnote: {note_txt}]" if note_txt else ""),
                                f"SR {sr} ({art_label}) references SR {target['sr']} ({target['title_de'] or target['sr']}), scheduled for repeal on {fdate}, with no scheduled future consolidation updating SR {sr}.",
                                "certo",
                                target_sr=target["sr"],
                                target_title=target["title_de"] or target["sr"],
                                target_url=f"{target['eli_web']}/de",
                                repeal_date=fdate,
                                extra={"scheduled_repeal_date": fdate},
                            ),
                        )

            # --- Check 2 & 3: Internal references to repealed or non-existent articles ---
            if not art["is_transitional"] and not is_treaty and len(act_art_map) >= 3:
                for m in ART_CITE_RE.finditer(text):
                    cited_raw = m.group(1)
                    cited_norm = norm_art_num(cited_raw)
                    if not cited_norm or cited_norm == art["norm_num"]:
                        continue
                    after = text[m.end():m.end() + 140]
                    before = text[max(0, m.start() - 120):m.start()]
                    if re.match(r"^[ \t]*(?:–|-|bis|à|a)[ \t]*\d", after) or re.search(r"(?:–|-|\bbis|\bà)[ \t]*$", before):
                        continue
                    is_explicit_self = bool(SELF_FOLLOW_RE.match(after))
                    if not is_explicit_self and EXTERNAL_FOLLOW_RE.match(after):
                        continue
                    if not is_explicit_self and re.search(r"\b(?:SR|RS|AS|RO|RU|BBl|FF|ZGB|OR|StGB|ZPO|StPO|BV|Gesetz\w*|Verordnung\w*)[ \t]*$", before):
                        continue
                    # Extract full sentence (not splitting on ordinal dates like "1. Februar")
                    ctx_win = text[max(0, m.start() - 160):min(len(text), m.end() + 160)]
                    if HISTORICAL_CTX_RE.search(ctx_win):
                        continue
                    if not is_explicit_self:
                        if re.search(r"\b(?:des[ \t]+(?:Bundes)?gesetzes|der[ \t]+(?:Bundes)?verordnung|des[ \t]+(?:Zivil|Straf|Obligationen)|SR[ \t]+\d|EU|EG|EWR|Verordnung\s*\(EU\)|Richtlinie)\b", ctx_win, re.I):
                            continue
                        if any(not r.get("is_history_note") and r.get("rs") and r.get("rs") != sr for r in art["refs"]):
                            continue
                        # Multi-article list ending in an external federal abbreviation ("Artikel 71, 71ter, 72, 73 und 75 AHVV")
                        if re.match(r"^(?:[ \t,]+(?:Abs\.|Absatz|Absätze|al\.|Ziff\.|Bst\.|und|oder|et|ou|e|o|\d+[a-z]{0,7})){1,14}[ \t]+[A-ZÄÖÜ]{2,10}\b", after):
                            continue
                        if re.match(rf"^{SUBCLAUSE_CHAIN}[ \t]+[A-ZÄÖÜ]{{2,10}}\b", after):
                            continue

                    target_art = act_art_map.get(cited_norm)
                    if target_art is not None:
                        if target_art["is_repealed"]:
                            add(
                                ("fed_int_rep_art", uri, art["norm_num"], cited_norm),
                                make_finding(
                                    "ref_repealed_article", "federal", "CH", "de", sr, title_de, art_url, art_label,
                                    extract_snippet(text, m.start(), m.end()),
                                    f"SR {sr} ({art_label}) internally cites Art. {cited_raw}, which has been repealed ({target_art['repeal_date'] or 'repealed in consolidated text'}).",
                                    "certo",
                                    target_sr=sr, target_title=title_de,
                                    target_url=f"{eli_de}#{target_art['eid']}" if target_art["eid"] else eli_de,
                                    target_art=f"Art. {target_art['article_num']}",
                                    repeal_date=target_art["repeal_date"],
                                    repeal_note=target_art["repeal_note"],
                                ),
                            )
                        elif (uri, cited_norm) in future_repealed_articles:
                            f_art = art_lookup.get((uri, "de", 1, art["norm_num"]))
                            if f_art and not f_art["is_repealed"] and re.search(rf"\bArt\.?\s*{re.escape(cited_raw)}\b", f_art["text"] or ""):
                                fdate, fnote = future_repealed_articles[(uri, cited_norm)]
                                add(
                                    ("fed_fut_int_art", uri, art["norm_num"], cited_norm),
                                    make_finding(
                                        "ref_future_break", "federal", "CH", "de", sr, title_de, art_url, art_label,
                                        extract_snippet(text, m.start(), m.end()),
                                        f"SR {sr} ({art_label}) cites Art. {cited_raw}, repealed in the scheduled {fdate} consolidation while {art_label} still references it.",
                                        "certo",
                                        target_sr=sr, target_title=title_de, target_url=eli_de,
                                        target_art=f"Art. {cited_raw}", repeal_date=fdate, repeal_note=fnote,
                                    ),
                                )
                    else:
                        # Non-existent internal article: STRICT — require explicit self-reference ("Art. X dieses Gesetzes/dieser Verordnung")!
                        if is_explicit_self:
                            add(
                                ("fed_int_nonex", uri, art["norm_num"], cited_norm),
                                make_finding(
                                    "ref_nonexistent_article", "federal", "CH", "de", sr, title_de, art_url, art_label,
                                    extract_snippet(text, m.start(), m.end()),
                                    f"SR {sr} ({art_label}) explicitly cites Art. {cited_raw} of this act, which does not exist in SR {sr}.",
                                    "certo",
                                    target_sr=sr, target_title=title_de, target_url=eli_de,
                                    target_art=f"Art. {cited_raw}",
                                ),
                            )

            # --- Check 2b, 3b, 4b: External Federal -> Federal by unambiguous abbreviation ---
            if not art["is_transitional"] and not is_treaty and abbr_pattern:
                for m in abbr_pattern.finditer(text):
                    cited_raw = m.group(1)
                    cited_norm = norm_art_num(cited_raw)
                    abbr = m.group(2)
                    t_uri = short_to_active.get(abbr)
                    if not t_uri or t_uri == uri:
                        continue
                    t_act = acts[t_uri]
                    sent_start = max(text.rfind(".", 0, m.start()), text.rfind("\n", 0, m.start())) + 1
                    sent_end = text.find(".", m.end())
                    sent = text[sent_start:(sent_end if sent_end != -1 else len(text))]
                    if HISTORICAL_CTX_RE.search(sent):
                        continue
                    t_art = art_lookup.get((t_uri, "de", 0, cited_norm))
                    if t_art is not None:
                        if t_art["is_repealed"]:
                            add(
                                ("fed_ext_rep_art", uri, art["norm_num"], t_uri, cited_norm),
                                make_finding(
                                    "ref_repealed_article", "federal", "CH", "de", sr, title_de, art_url, art_label,
                                    extract_snippet(text, m.start(), m.end()),
                                    f"SR {sr} ({art_label}) cites Art. {cited_raw} {abbr} (SR {t_act['sr']}), repealed on {t_art['repeal_date'] or 'an earlier date'}.",
                                    "certo",
                                    target_sr=t_act["sr"], target_title=t_act["title_de"] or abbr,
                                    target_url=f"{t_act['eli_web']}/de#{t_art['eid']}" if t_art["eid"] else f"{t_act['eli_web']}/de",
                                    target_art=f"Art. {t_art['article_num']}",
                                    repeal_date=t_art["repeal_date"], repeal_note=t_art["repeal_note"],
                                ),
                            )
                        elif (t_uri, cited_norm) in future_repealed_articles and not act["future_date_de"]:
                            fdate, fnote = future_repealed_articles[(t_uri, cited_norm)]
                            add(
                                ("fed_fut_ext_art", uri, art["norm_num"], t_uri, cited_norm),
                                make_finding(
                                    "ref_future_break", "federal", "CH", "de", sr, title_de, art_url, art_label,
                                    extract_snippet(text, m.start(), m.end()),
                                    f"SR {sr} ({art_label}) cites Art. {cited_raw} {abbr} (SR {t_act['sr']}), scheduled for repeal on {fdate}.",
                                    "certo",
                                    target_sr=t_act["sr"], target_title=t_act["title_de"] or abbr,
                                    target_url=f"{t_act['eli_web']}/de", target_art=f"Art. {cited_raw}",
                                    repeal_date=fdate, repeal_note=fnote,
                                ),
                            )
                    elif len(articles_by_act.get((t_uri, "de", 0), [])) >= 5:
                        # Skip if target abbreviation might be an ordinance with same short code or range
                        if not re.search(r"(?:–|-|bis)[ \t]*$", text[max(0, m.start()-10):m.start()]):
                            add(
                                ("fed_ext_nonex", uri, art["norm_num"], t_uri, cited_norm),
                                make_finding(
                                    "ref_nonexistent_article", "federal", "CH", "de", sr, title_de, art_url, art_label,
                                    extract_snippet(text, m.start(), m.end()),
                                    f"SR {sr} ({art_label}) cites Art. {cited_raw} {abbr} (SR {t_act['sr']}), which does not exist in SR {t_act['sr']}.",
                                    "certo",
                                    target_sr=t_act["sr"], target_title=t_act["title_de"] or abbr,
                                    target_url=f"{t_act['eli_web']}/de", target_art=f"Art. {cited_raw}",
                                ),
                            )

            # --- Check 6, 7, 9 across DE, FR, IT ---
            for lang_code in ("de", "fr", "it"):
                l_art = art if lang_code == "de" else art_lookup.get((uri, lang_code, 0, art["norm_num"]))
                if not l_art or l_art["is_repealed"]:
                    continue
                l_txt = l_art["text"] or ""
                l_url = f"{act['eli_web']}/{lang_code}#{l_art['eid']}" if l_art["eid"] else f"{act['eli_web']}/{lang_code}"

                # Impossible calendar dates
                for dm in NAMED_DATE_RE.finditer(l_txt):
                    day = int(dm.group(1))
                    mon = FULL_MONTHS_MAP.get(dm.group(2).lower(), 0)
                    yr = int(dm.group(3)) if dm.group(3) else 2024
                    if mon and 1 <= day <= 39 and not is_valid_calendar_date(yr, mon, day):
                        add(
                            ("fed_imp_date", uri, art["norm_num"], lang_code, day, mon, yr if dm.group(3) else 0),
                            make_finding(
                                "impossible_date", "federal", "CH", lang_code, sr,
                                act.get(f"title_{lang_code}") or title_de, l_url, art_label,
                                extract_snippet(l_txt, dm.start(), dm.end()),
                                f"Calendar-impossible date '{dm.group(0)}' in SR {sr} ({art_label}, {lang_code.upper()}).",
                                "certo",
                                extra={"year": yr, "month": mon, "day": day, "has_year": bool(dm.group(3))},
                            ),
                        )

                # Expired deadlines before publication
                if not is_treaty and not l_art["is_transitional"] and act["date_publication"]:
                    pub_dt = parse_iso_date(act["date_publication"])
                    if pub_dt:
                        for dlm in DEADLINE_PREFIX_RE.finditer(l_txt):
                            d_d = int(dlm.group(1))
                            d_m = FULL_MONTHS_MAP.get(dlm.group(2).lower(), 0)
                            d_y = int(dlm.group(3))
                            if d_m and is_valid_calendar_date(d_y, d_m, d_d):
                                dl_dt = date(d_y, d_m, d_d)
                                if dl_dt < pub_dt and 1 <= (pub_dt - dl_dt).days <= 365 * 5:
                                    ctx = l_txt[max(0, dlm.start()-100):dlm.end()+100]
                                    if not HISTORICAL_CTX_RE.search(ctx):
                                        add(
                                            ("fed_exp_dl", uri, art["norm_num"], lang_code, dl_dt.isoformat()),
                                            make_finding(
                                                "expired_deadline", "federal", "CH", lang_code, sr,
                                                act.get(f"title_{lang_code}") or title_de, l_url, art_label,
                                                extract_snippet(l_txt, dlm.start(), dlm.end()),
                                                f"Deadline {dl_dt.isoformat()} in SR {sr} ({art_label}) had already expired when SR {sr} was first published ({act['date_publication']}).",
                                                "probabile",
                                                extra={"deadline": dl_dt.isoformat(), "published_on": act["date_publication"]},
                                            ),
                                        )

                # Repeated word typos (domestic acts)
                if not is_treaty:
                    for rm in REPEATED_WORD_RE.finditer(l_txt):
                        m_str = rm.group(0)
                        parts = re.split(r"[ \t]+", m_str)
                        if len(parts) != 2:
                            continue
                        w1, w2 = parts[0], parts[1]
                        ctx = l_txt[max(0, rm.start()-30):rm.end()+30]
                        if not is_clean_repeated_word(w1, w2, ctx):
                            continue
                        add(
                            ("fed_rep_word", uri, art["norm_num"], lang_code, w1.lower()),
                            make_finding(
                                "repeated_word", "federal", "CH", lang_code, sr,
                                act.get(f"title_{lang_code}") or title_de, l_url, art_label,
                                extract_snippet(l_txt, rm.start(), rm.end()),
                                f"Repeated word '{w1} {w2}' in SR {sr} ({art_label}, {lang_code.upper()}).",
                                "certo",
                                extra={"word1": w1, "word2": w2},
                            ),
                        )

            if not is_treaty and not art["is_transitional"]:
                dls = list(DEADLINE_PREFIX_RE.finditer(text))
                if dls and len(text) < 400 and all(int(dlm.group(3)) < 2026 for dlm in dls):
                    obsolete_deadline_articles += 1

        # --- Check 5: Multilingual Divergence (DE vs FR vs IT on same SR & consolidation date) ---
        if not is_treaty and act["cons_date_de"] and act["cons_date_de"] == act["cons_date_fr"] == act["cons_date_it"]:
            for de_a in de_arts:
                if de_a["is_repealed"] or de_a["is_transitional"] or not de_a["eid"]:
                    continue
                fr_a = eid_lookup.get((uri, "fr", 0, de_a["eid"]))
                it_a = eid_lookup.get((uri, "it", 0, de_a["eid"]))
                if not fr_a or not it_a or fr_a["is_repealed"] or it_a["is_repealed"]:
                    continue
                lens = [len(de_a["text"] or ""), len(fr_a["text"] or ""), len(it_a["text"] or "")]
                if min(lens) < 30 or max(lens) > 2.2 * min(lens):
                    continue

                def cited_art_set(txt: str) -> set[str]:
                    if re.search(r"\bArt\.?[ \t]*\d+[a-z]?[ \t]*(?:–|-|bis|à|a|,)[ \t]*\d+", txt, re.I):
                        return set()
                    if re.search(r"\b(?:ff\.|ss\.|seg\.|suiv\.)", txt, re.I):
                        return set()
                    s = set()
                    for m in ART_CITE_RE.finditer(txt):
                        n = norm_art_num(m.group(1))
                        if n and re.match(r"^\d+[a-z]?(?:bis|ter|quater)?$", n):
                            s.add(n)
                    return s

                s_de = cited_art_set(de_a["text"] or "")
                s_fr = cited_art_set(fr_a["text"] or "")
                s_it = cited_art_set(it_a["text"] or "")
                if not (s_de and s_fr and s_it) or (s_de == s_fr == s_it):
                    continue

                outlier = None
                majority = None
                if s_de == s_fr and s_it != s_de:
                    outlier, majority = ("it", s_it), ("de/fr", s_de)
                elif s_de == s_it and s_fr != s_de:
                    outlier, majority = ("fr", s_fr), ("de/it", s_de)
                elif s_fr == s_it and s_de != s_fr:
                    outlier, majority = ("de", s_de), ("fr/it", s_fr)

                if outlier and majority:
                    ol_lang, ol_set = outlier
                    maj_label, maj_set = majority
                    diff_ol = ol_set - maj_set
                    diff_maj = maj_set - ol_set
                    if len(ol_set) == len(maj_set) and len(diff_ol) == 1 and len(diff_maj) == 1:
                        n_ol = next(iter(diff_ol))
                        n_maj = next(iter(diff_maj))
                        # Filter out equivalent a/bis, b/ter, c/quater numbering in older Swiss codes (same eId!)
                        maj_lang0 = maj_label.split("/")[0]
                        a_ol_target = art_lookup.get((uri, ol_lang, 0, n_ol))
                        a_maj_target = art_lookup.get((uri, maj_lang0, 0, n_maj))
                        if a_ol_target and a_maj_target and a_ol_target["eid"] == a_maj_target["eid"]:
                            continue
                        # Also filter generic Latin vs letter suffix equivalence when same base number (e.g. 112a vs 112bis)
                        base_ol = re.match(r"^(\d+)(.*)$", n_ol)
                        base_maj = re.match(r"^(\d+)(.*)$", n_maj)
                        if base_ol and base_maj and base_ol.group(1) == base_maj.group(1):
                            equiv = {("a", "bis"), ("bis", "a"), ("b", "ter"), ("ter", "b"), ("c", "quater"), ("quater", "c"), ("d", "quinquies"), ("quinquies", "d")}
                            if (base_ol.group(2), base_maj.group(2)) in equiv:
                                continue

                        ol_text = {"de": de_a["text"], "fr": fr_a["text"], "it": it_a["text"]}[ol_lang] or ""
                        if re.search(rf"\b{re.escape(n_maj)}\b", ol_text):
                            continue
                        maj_texts = [{"de": de_a["text"], "fr": fr_a["text"], "it": it_a["text"]}[ml] or "" for ml in maj_label.split("/")]
                        if any(re.search(rf"\b{re.escape(n_ol)}\b", mt) for mt in maj_texts):
                            continue

                        art_label = f"Art. {de_a['article_num']}"
                        add(
                            ("fed_multiling", uri, de_a["norm_num"], ol_lang),
                            make_finding(
                                "multilingual_divergence", "federal", "CH", ol_lang, sr, title_de,
                                f"{act['eli_web']}/{ol_lang}#{de_a['eid']}",
                                art_label,
                                f"[DE] {de_a['text'][:135]} | [FR] {fr_a['text'][:135]} | [IT] {it_a['text'][:135]}",
                                f"In SR {sr} ({art_label}), {maj_label.upper()} cite Art. {n_maj} whereas {ol_lang.upper()} cites Art. {n_ol} (identical consolidation {act['cons_date_de']}).",
                                "certo",
                                target_sr=sr, target_title=title_de,
                                target_url=f"{act['eli_web']}/de#{de_a['eid']}",
                                target_art=f"Art. {n_maj} vs Art. {n_ol}",
                                extra={
                                    "outlier_lang": ol_lang,
                                    "refs_majority": sorted(maj_set),
                                    "refs_outlier": sorted(ol_set),
                                    "consolidation_date": act["cons_date_de"],
                                },
                            ),
                        )

    # Transitive citation-chain depth across active domestic federal laws
    transitive_counts = []
    for a in active_domestic_acts:
        u = a["uri"]
        if not articles_by_act.get((u, "de", 0)):
            continue
        visited = set()
        q = deque(act_citation_graph.get(u, set()))
        while q:
            cur = q.popleft()
            if cur in visited or cur == u:
                continue
            visited.add(cur)
            for nxt in act_citation_graph.get(cur, set()):
                if nxt not in visited and nxt != u:
                    q.append(nxt)
        transitive_counts.append(len(visited))

    transitive_counts.sort()
    article_out_acts.sort()

    def pct(arr, p):
        return arr[min(len(arr) - 1, int(len(arr) * p / 100.0))] if arr else 0

    fed_stats = {
        "total_catalog_works": len(acts),
        "active_works": len(active_all_acts),
        "active_domestic_works": len(active_domestic_acts),
        "repealed_works": sum(1 for a in acts.values() if a["lifecycle"] == "repealed"),
        "scheduled_repeal_works": len(scheduled_repeal_acts),
        "xml_parsed_acts_de": sum(1 for a in active_all_acts if articles_by_act.get((a["uri"], "de", 0))),
        "xml_parsed_articles_de": sum(len(articles_by_act.get((a["uri"], "de", 0), [])) for a in active_all_acts),
        "xml_parsed_articles_all_langs": sum(len(v) for (u, l, f), v in articles_by_act.items() if f == 0),
        "obsolete_deadline_articles": obsolete_deadline_articles,
        "citation_chains": {
            "direct_acts_per_article_median": pct(article_out_acts, 50),
            "direct_acts_per_article_p90": pct(article_out_acts, 90),
            "transitive_acts_per_law_median": pct(transitive_counts, 50),
            "transitive_acts_per_law_p90": pct(transitive_counts, 90),
            "transitive_acts_per_law_p99": pct(transitive_counts, 99),
            "pct_laws_gt10_transitive": round(100.0 * sum(1 for x in transitive_counts if x > 10) / max(1, len(transitive_counts)), 1),
        },
    }
    print(f"  Federal findings raw: {len(findings)}", flush=True)
    return findings, fed_stats


# =========================================================================
# Cantonal Analysis (All 26 Cantons)
# =========================================================================
FED_SR_CITE_DE_RE = re.compile(r"\bSR[ \t]+(\d{3}(?:\.\d+){1,4})\b")
FED_SR_CITE_FR_RE = re.compile(r"\b(?:RS[ \t]+(?:féd\.?[ \t]+|fédéral[ \t]+)?|loi[ \t]+fédérale[^.\n]{0,60}RS[ \t]+|ordonnance[ \t]+fédérale[^.\n]{0,60}RS[ \t]+)(\d{3}(?:\.\d+){1,4})\b", re.I)
FED_SR_CITE_IT_RE = re.compile(r"\bRS[ \t]+(\d{3}(?:\.\d+){1,4})\b")
FEDLEX_LINK_RE = re.compile(r"fedlex\.admin\.ch/eli/cc/([^/\"'\s]+/[^/\"'\s]+)", re.I)

STRICT_FED_CODES_FOR_NONEX = {
    "ZGB", "OR", "StGB", "ZPO", "StPO", "BV", "URG", "DSG", "AHVG", "IVG", "KVG", "UVG",
    "AVIG", "BVG", "DBG", "MWSTG", "StHG", "SchKG", "ArG", "SVG", "USG", "RPG", "AIG",
    "AsylG", "BGG", "VwVG", "VGG", "ATSG", "CC", "CO", "CP", "CPC", "CPP", "Cst", "LAVS",
    "LAI", "LAMal", "LAA", "LACI", "LPP", "LIFD", "LTVA", "LHID", "LP", "LCR", "LPE", "LAT",
    "LEI", "LTF", "LPGA",
}


def analyze_cantons(fed: dict) -> tuple[list[dict], dict]:
    print("=== Analyzing All 26 Cantons ===", flush=True)
    acts = fed["acts"]
    active_srs = fed["active_srs"]
    repealed_only_srs = fed["repealed_only_srs"]
    scheduled_repeal_srs = fed["scheduled_repeal_srs"]
    short_to_active = fed["short_to_active_act"]
    art_lookup = fed["art_lookup"]
    articles_by_act = fed["articles_by_act"]

    findings = []
    seen_keys = set()
    canton_stats = {}

    def add(key, f):
        if key not in seen_keys:
            seen_keys.add(key)
            findings.append(f)

    abbr_sorted = sorted(short_to_active.keys(), key=len, reverse=True)
    abbr_pattern = re.compile(
        r"\b(?:Art(?:ikel|icle|icolo)?\.?)[ \t]*(\d+(?:[ \t]*[a-z](?:bis|ter|quater)?)?(?:bis|ter|quater)?)"
        + SUBCLAUSE_CHAIN
        + r"[ \t]+(?:des[ \t]+|der[ \t]+|du[ \t]+|de[ \t]+la[ \t]+|de[ \t]+l['’]|della[ \t]+|del[ \t]+|dell['’])?"
        + r"(" + "|".join(re.escape(x) for x in abbr_sorted) + r")\b"
    ) if abbr_sorted else None

    for jpath in sorted(CANTON_DIR.glob("*.jsonl")):
        canton = jpath.stem
        rows = []
        for line in jpath.read_text(errors="replace").splitlines():
            try:
                rows.append(json.loads(line))
            except Exception:
                pass

        active_rows = [r for r in rows if r.get("is_active", True)]
        by_sr_lang = {}
        active_canton_srs = set()
        inactive_canton_srs = {}
        for r in rows:
            sr = r.get("sr_number", "").strip()
            lang = r.get("language", "de")
            if r.get("is_active", True):
                active_canton_srs.add(sr)
                by_sr_lang[(sr, lang)] = r
            else:
                inactive_canton_srs[sr] = r

        total_arts = 0
        for r in active_rows:
            sr = r.get("sr_number", "").strip()
            title = r.get("title", "") or sr
            lang = r.get("language", "de")
            url = r.get("original_url", "")
            tsrc = r.get("text_source", "")
            is_structured = tsrc in ("lexwork_json", "blv_html")
            arts = r.get("articles") or []
            total_arts += len(arts)

            c_art_map = {}
            c_num_examples = defaultdict(list)
            for a in arts:
                nn = norm_art_num(a.get("article_num", ""))
                if not nn:
                    continue
                is_rep = is_article_repealed_text(a.get("text", ""), a.get("heading", ""))
                a["_norm_num"] = nn
                a["_is_repealed"] = is_rep
                a["_is_transitional"] = bool(
                    TRANSITIONAL_RE.search(a.get("section_heading", ""))
                    or TRANSITIONAL_RE.search(a.get("heading", ""))
                )
                if nn not in c_art_map:
                    c_art_map[nn] = a
                if not is_rep and is_structured and not a["_is_transitional"] and nn not in ("einzigerartikel", "einziger", "unique", "unico"):
                    c_num_examples[nn].append(a)

            if is_structured:
                for nn, lst in c_num_examples.items():
                    if len(lst) >= 2 and lst[0].get("section_heading") == lst[1].get("section_heading"):
                        a0, a1 = lst[0], lst[1]
                        add(
                            ("cant_dup_num", canton, sr, lang, nn),
                            make_finding(
                                "duplicate_numbering", "cantonal", canton, lang, sr, title, url, f"Art./§ {a0['article_num']}",
                                f"1) {a0['article_num']} {a0['heading']}: {a0['text'][:130]} || 2) {a1['article_num']} {a1['heading']}: {a1['text'][:130]}",
                                f"Duplicate non-repealed article number {a0['article_num']} appears {len(lst)} times in the same section of {canton} {sr}.",
                                "certo",
                                extra={"occurrences": len(lst)},
                            ),
                        )

            for a in arts:
                if a.get("_is_repealed"):
                    continue
                text = a.get("text") or ""
                if not text:
                    continue
                art_num = re.sub(r"<[^>]+>", "", a.get("article_num", "")).replace("\xa0", " ").strip(" *")
                art_label = f"Art./§ {art_num}" if art_num else "Text"
                is_trans = a.get("_is_transitional", False)

                # --- Cantonal -> Repealed or Future-Repeal Federal Act ---
                if not is_trans:
                    fed_srs_found = []
                    if lang == "de":
                        for m in FED_SR_CITE_DE_RE.finditer(text):
                            fed_srs_found.append((m.group(1), m.start(), m.end()))
                    elif lang == "fr":
                        for m in FED_SR_CITE_FR_RE.finditer(text):
                            fed_srs_found.append((m.group(1), m.start(), m.end()))
                    elif lang == "it":
                        for m in FED_SR_CITE_IT_RE.finditer(text):
                            if m.group(1) not in active_canton_srs:
                                fed_srs_found.append((m.group(1), m.start(), m.end()))

                    # Structured LexWork hyperlinks pointing to Fedlex ELI
                    for lk in a.get("links") or []:
                        href = lk.get("href") or ""
                        fm = FEDLEX_LINK_RE.search(href)
                        if fm:
                            full_uri = f"https://fedlex.data.admin.ch/eli/cc/{fm.group(1)}"
                            target = acts.get(full_uri)
                            if target and target["lifecycle"] == "repealed" and target["sr"] and target["sr"] not in active_srs:
                                if not HISTORICAL_CTX_RE.search(text):
                                    add(
                                        ("cant_fed_link_rep", canton, sr, art_num, target["uri"]),
                                        make_finding(
                                            "ref_repealed_act", "cantonal", canton, lang, sr, title, url, art_label,
                                            f"{text[:320]} [Link: {href}]",
                                            f"{canton} {sr} ({art_label}) links directly to repealed federal act SR {target['sr']} ({target['title_de'] or target['sr']}), repealed on {target['date_no_longer_in_force']}.",
                                            "certo",
                                            target_sr=f"CH SR {target['sr']}",
                                            target_title=target["title_de"] or target["title_fr"] or target["sr"],
                                            target_url=f"{target['eli_web']}/{lang if lang in ('de','fr','it') else 'de'}",
                                            repeal_date=target["date_no_longer_in_force"],
                                        ),
                                    )

                    for fsr, ms, me in fed_srs_found:
                        if fsr in repealed_only_srs and fsr not in active_canton_srs:
                            sent_start = max(text.rfind(".", 0, ms), text.rfind("\n", 0, ms)) + 1
                            sent_end = text.find(".", me)
                            sent = text[sent_start:(sent_end if sent_end != -1 else len(text))]
                            if HISTORICAL_CTX_RE.search(sent):
                                continue
                            target = repealed_only_srs[fsr]
                            rdate = target["date_no_longer_in_force"]
                            t_title = target.get(f"title_{lang}") or target["title_de"] or fsr
                            add(
                                ("cant_fed_rep_sr", canton, sr, art_num, fsr),
                                make_finding(
                                    "ref_repealed_act", "cantonal", canton, lang, sr, title, url, art_label,
                                    extract_snippet(text, ms, me),
                                    f"{canton} {sr} ({art_label}) cites federal SR {fsr} ({t_title}), repealed on {rdate or 'an earlier date'} with no active replacement at SR {fsr}.",
                                    "certo" if is_structured else "probabile",
                                    target_sr=f"CH SR {fsr}",
                                    target_title=t_title,
                                    target_url=f"{target['eli_web']}/{lang if lang in ('de','fr','it') else 'de'}",
                                    repeal_date=rdate,
                                ),
                            )
                        elif fsr in scheduled_repeal_srs and fsr not in active_canton_srs:
                            target = scheduled_repeal_srs[fsr]
                            fdate = target["date_no_longer_in_force"]
                            t_title = target.get(f"title_{lang}") or target["title_de"] or fsr
                            add(
                                ("cant_fed_fut_sr", canton, sr, art_num, fsr),
                                make_finding(
                                    "ref_future_break", "cantonal", canton, lang, sr, title, url, art_label,
                                    extract_snippet(text, ms, me),
                                    f"{canton} {sr} ({art_label}) cites federal SR {fsr} ({t_title}), scheduled for repeal on {fdate}.",
                                    "certo",
                                    target_sr=f"CH SR {fsr}",
                                    target_title=t_title,
                                    target_url=f"{target['eli_web']}/{lang if lang in ('de','fr','it') else 'de'}",
                                    repeal_date=fdate,
                                ),
                            )

                # --- Cantonal -> Repealed or Non-Existent Federal Article ---
                if not is_trans and abbr_pattern:
                    for m in abbr_pattern.finditer(text):
                        cited_raw = m.group(1)
                        cited_norm = norm_art_num(cited_raw)
                        abbr = m.group(2)
                        t_uri = short_to_active.get(abbr)
                        if not t_uri:
                            continue
                        t_act = acts[t_uri]
                        sent_start = max(text.rfind(".", 0, m.start()), text.rfind("\n", 0, m.start())) + 1
                        sent_end = text.find(".", m.end())
                        sent = text[sent_start:(sent_end if sent_end != -1 else len(text))]
                        if HISTORICAL_CTX_RE.search(sent):
                            continue
                        t_lang = lang if lang in ("de", "fr", "it") else "de"
                        t_art = art_lookup.get((t_uri, t_lang, 0, cited_norm)) or art_lookup.get((t_uri, "de", 0, cited_norm))
                        if t_art and t_art["is_repealed"]:
                            t_title = t_act.get(f"title_{t_lang}") or t_act["title_de"] or abbr
                            add(
                                ("cant_fed_rep_art", canton, sr, art_num, t_uri, cited_norm),
                                make_finding(
                                    "ref_repealed_article", "cantonal", canton, lang, sr, title, url, art_label,
                                    extract_snippet(text, m.start(), m.end()),
                                    f"{canton} {sr} ({art_label}) cites Art. {cited_raw} {abbr} (federal SR {t_act['sr']}), repealed on {t_art['repeal_date'] or 'an earlier date'}.",
                                    "certo" if is_structured else "probabile",
                                    target_sr=f"CH SR {t_act['sr']}",
                                    target_title=t_title,
                                    target_url=f"{t_act['eli_web']}/{t_lang}#{t_art['eid']}" if t_art["eid"] else f"{t_act['eli_web']}/{t_lang}",
                                    target_art=f"Art. {t_art['article_num']}",
                                    repeal_date=t_art["repeal_date"],
                                    repeal_note=t_art["repeal_note"],
                                ),
                            )
                        elif t_art is None and abbr in STRICT_FED_CODES_FOR_NONEX and len(articles_by_act.get((t_uri, "de", 0), [])) >= 5:
                            if not re.search(r"(?:–|-|bis)[ \t]*$", text[max(0, m.start()-10):m.start()]):
                                t_title = t_act.get(f"title_{t_lang}") or t_act["title_de"] or abbr
                                add(
                                    ("cant_fed_nonex_art", canton, sr, art_num, t_uri, cited_norm),
                                    make_finding(
                                        "ref_nonexistent_article", "cantonal", canton, lang, sr, title, url, art_label,
                                        extract_snippet(text, m.start(), m.end()),
                                        f"{canton} {sr} ({art_label}) cites Art. {cited_raw} {abbr} (federal SR {t_act['sr']}), which does not exist in SR {t_act['sr']}.",
                                        "certo" if is_structured else "probabile",
                                        target_sr=f"CH SR {t_act['sr']}",
                                        target_title=t_title,
                                        target_url=f"{t_act['eli_web']}/{t_lang}",
                                        target_art=f"Art. {cited_raw}",
                                    ),
                                )

                # --- Cantonal Internal Repealed Article ---
                if not is_trans and is_structured and len(c_art_map) >= 3:
                    for m in ART_CITE_RE.finditer(text):
                        cited_raw = m.group(1)
                        cited_norm = norm_art_num(cited_raw)
                        if not cited_norm or cited_norm == a["_norm_num"]:
                            continue
                        after = text[m.end():m.end() + 120]
                        before = text[max(0, m.start() - 80):m.start()]
                        if re.match(r"^[ \t]*(?:–|-|bis|à|a)[ \t]*\d", after) or re.search(r"(?:–|-|\bbis|\bà)[ \t]*$", before):
                            continue
                        is_explicit_self = bool(SELF_FOLLOW_RE.match(after))
                        if not is_explicit_self and EXTERNAL_FOLLOW_RE.match(after):
                            continue
                        if not is_explicit_self and re.match(rf"^{SUBCLAUSE_CHAIN}[ \t]+[A-ZÄÖÜ]{{2,10}}\b", after):
                            continue
                        if not is_explicit_self and re.search(r"\b(?:SR|RS|BGS|BSG|SRL|SGS|SAR|SHR|sGS|ZGB|OR|StGB|ZPO|StPO|BV|Gesetz\w*|Verordnung\w*)[ \t]*$", before):
                            continue
                        sent_start = max(text.rfind(".", 0, m.start()), text.rfind("\n", 0, m.start())) + 1
                        sent_end = text.find(".", m.end())
                        sent = text[sent_start:(sent_end if sent_end != -1 else len(text))]
                        if HISTORICAL_CTX_RE.search(sent):
                            continue
                        if not is_explicit_self and re.search(r"\b(?:des[ \t]+(?:Bundes)?gesetzes|der[ \t]+(?:Bundes)?verordnung|des[ \t]+(?:Zivil|Straf|Obligationen)|SR[ \t]+\d|RS[ \t]+\d|de[ \t]+la[ \t]+loi[ \t]+fédérale|del[ \t]+codice)\b", sent, re.I):
                            continue
                        t_art = c_art_map.get(cited_norm)
                        if t_art and t_art.get("_is_repealed"):
                            rdate = extract_canton_repeal_date(t_art.get("text", "") + " " + t_art.get("heading", ""))
                            add(
                                ("cant_int_rep_art", canton, sr, lang, art_num, cited_norm),
                                make_finding(
                                    "ref_repealed_article", "cantonal", canton, lang, sr, title, url, art_label,
                                    extract_snippet(text, m.start(), m.end()),
                                    f"{canton} {sr} ({art_label}) internally cites Art./§ {cited_raw}, which is marked repealed in the consolidated cantonal text.",
                                    "certo",
                                    target_sr=f"{canton} {sr}", target_title=title, target_url=url,
                                    target_art=f"Art./§ {t_art['article_num']}",
                                    repeal_date=rdate,
                                    repeal_note=(t_art.get("text") or t_art.get("heading") or "")[:200],
                                ),
                            )

                # --- Impossible Calendar Dates in Cantons ---
                for dm in NAMED_DATE_RE.finditer(text):
                    day = int(dm.group(1))
                    mon = FULL_MONTHS_MAP.get(dm.group(2).lower(), 0)
                    yr = int(dm.group(3)) if dm.group(3) else 2024
                    if mon and 1 <= day <= 39 and not is_valid_calendar_date(yr, mon, day):
                        add(
                            ("cant_imp_date", canton, sr, lang, art_num, day, mon, yr if dm.group(3) else 0),
                            make_finding(
                                "impossible_date", "cantonal", canton, lang, sr, title, url, art_label,
                                extract_snippet(text, dm.start(), dm.end()),
                                f"Calendar-impossible date '{dm.group(0)}' in {canton} {sr} ({art_label}).",
                                "certo" if is_structured else "probabile",
                                extra={"year": yr, "month": mon, "day": day, "has_year": bool(dm.group(3))},
                            ),
                        )

                # --- Repeated words in structured/HTML cantonal acts ---
                if tsrc in ("lexwork_json", "blv_html", "sil_html", "ti_html"):
                    for rm in REPEATED_WORD_RE.finditer(text):
                        parts = re.split(r"[ \t]+", rm.group(0))
                        if len(parts) != 2:
                            continue
                        w1, w2 = parts[0], parts[1]
                        ctx = text[max(0, rm.start()-30):rm.end()+30]
                        if not is_clean_repeated_word(w1, w2, ctx):
                            continue
                        add(
                            ("cant_rep_word", canton, sr, lang, art_num, w1.lower()),
                            make_finding(
                                "repeated_word", "cantonal", canton, lang, sr, title, url, art_label,
                                extract_snippet(text, rm.start(), rm.end()),
                                f"Repeated word '{w1} {w2}' in {canton} {sr} ({art_label}).",
                                "certo" if is_structured else "probabile",
                                extra={"word1": w1, "word2": w2},
                            ),
                        )

        # --- Bilingual Cantonal Divergence (BE, FR, VS, GR) ---
        if canton in ("BE", "FR", "VS", "GR"):
            l1, l2 = ("de", "fr") if canton in ("BE", "VS") else (("fr", "de") if canton == "FR" else ("de", "it"))
            for sr in active_canton_srs:
                r1 = by_sr_lang.get((sr, l1))
                r2 = by_sr_lang.get((sr, l2))
                if not r1 or not r2 or r1.get("text_source") != "lexwork_json" or r2.get("text_source") != "lexwork_json":
                    continue
                m1 = {norm_art_num(a.get("article_num", "")): a for a in r1.get("articles", []) if a.get("article_num")}
                m2 = {norm_art_num(a.get("article_num", "")): a for a in r2.get("articles", []) if a.get("article_num")}
                for nn, a1 in m1.items():
                    a2 = m2.get(nn)
                    if not a2:
                        continue
                    if is_article_repealed_text(a1.get("text", "")) or is_article_repealed_text(a2.get("text", "")):
                        continue
                    if TRANSITIONAL_RE.search(a1.get("section_heading", "")) or TRANSITIONAL_RE.search(a1.get("heading", "")):
                        continue
                    t1, t2 = a1.get("text", ""), a2.get("text", "")
                    if min(len(t1), len(t2)) < 30 or max(len(t1), len(t2)) > 2.2 * min(len(t1), len(t2)):
                        continue
                    if re.search(r"\bArt\.?[ \t]*\d+[a-z]?[ \t]*(?:–|-|bis|à|a|,)[ \t]*\d+", t1 + " " + t2, re.I):
                        continue
                    if re.search(r"\b(?:ff\.|ss\.|seg\.|suiv\.)", t1 + " " + t2, re.I):
                        continue
                    s1 = {norm_art_num(x.group(1)) for x in ART_CITE_RE.finditer(t1) if re.match(r"^\d+[a-z]?(?:bis|ter|quater)?$", norm_art_num(x.group(1)))}
                    s2 = {norm_art_num(x.group(1)) for x in ART_CITE_RE.finditer(t2) if re.match(r"^\d+[a-z]?(?:bis|ter|quater)?$", norm_art_num(x.group(1)))}
                    if s1 and s2 and s1 != s2 and len(s1) == len(s2) and len(s1 - s2) == 1 and len(s2 - s1) == 1:
                        n1 = next(iter(s1 - s2))
                        n2 = next(iter(s2 - s1))
                        # Filter Latin/letter suffix equivalence
                        b1, b2 = re.match(r"^(\d+)(.*)$", n1), re.match(r"^(\d+)(.*)$", n2)
                        if b1 and b2 and b1.group(1) == b2.group(1):
                            if (b1.group(2), b2.group(2)) in {("a", "bis"), ("bis", "a"), ("b", "ter"), ("ter", "b"), ("c", "quater"), ("quater", "c")}:
                                continue
                        if re.search(rf"\b{re.escape(n2)}\b", t1) or re.search(rf"\b{re.escape(n1)}\b", t2):
                            continue
                        add(
                            ("cant_biling", canton, sr, nn),
                            make_finding(
                                "multilingual_divergence", "cantonal", canton, f"{l1}/{l2}", sr, r1.get("title", sr),
                                r1.get("original_url", ""), f"Art. {a1['article_num']}",
                                f"[{l1.upper()}] {t1[:165]} | [{l2.upper()}] {t2[:165]}",
                                f"In {canton} {sr} (Art. {a1['article_num']}), the {l1.upper()} text cites Art. {n1} whereas the {l2.upper()} text cites Art. {n2}.",
                                "certo",
                                target_sr=f"{canton} {sr}", target_title=r2.get("title", sr),
                                target_url=r2.get("original_url", ""),
                                target_art=f"Art. {n1} vs Art. {n2}",
                                extra={"refs_a": sorted(s1), "refs_b": sorted(s2)},
                            ),
                        )

        canton_stats[canton] = {
            "total_rows": len(rows),
            "active_acts": len(active_canton_srs),
            "inactive_acts": len(inactive_canton_srs),
            "articles": total_arts,
            "sources": dict(Counter(r.get("text_source", "") for r in active_rows)),
        }
        print(f"  [{canton}] active_acts={len(active_canton_srs)}, articles={total_arts}", flush=True)

    print(f"  Cantonal findings raw: {len(findings)}", flush=True)
    return findings, canton_stats


def main():
    t0 = time.time()
    fed = load_federal()
    fed_findings, fed_stats = analyze_federal(fed)
    cant_findings, canton_stats = analyze_cantons(fed)

    all_findings = fed_findings + cant_findings
    for idx, f in enumerate(all_findings, 1):
        f["id"] = f"CH{idx:05d}"

    summary = {
        "audit_date": TODAY_STR,
        "elapsed_s": round(time.time() - t0, 1),
        "total_raw_findings": len(all_findings),
        "by_type": dict(Counter(f["error_type"] for f in all_findings)),
        "by_scope": dict(Counter(f["scope"] for f in all_findings)),
        "by_confidence": dict(Counter(f["confidence"] for f in all_findings)),
        "by_jurisdiction": dict(Counter(f["jurisdiction"] for f in all_findings)),
        "federal_stats": fed_stats,
        "canton_stats": canton_stats,
    }
    OUT_RAW.write_text(json.dumps(all_findings, ensure_ascii=False, indent=2))
    OUT_STATS.write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print("=== ANALYSIS COMPLETE ===", flush=True)
    print(json.dumps({k: v for k, v in summary.items() if k != "canton_stats"}, indent=2), flush=True)


if __name__ == "__main__":
    main()
