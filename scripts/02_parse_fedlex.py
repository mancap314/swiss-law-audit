#!/usr/bin/env python3
"""
Step 2: Parse all downloaded Fedlex Akoma Ntoso XML files (DE, FR, IT, future_de)
into a structured SQLite database (data/fedlex_parsed.sqlite).

Preserves:
  - Exact article structure (eId, article_num, heading, section_heading)
  - Paragraph-level structure & repealed paragraph detection
  - Repealed article detection + extracted repeal date & repealing note
  - Separation of substantive clause text from <authorialNote> footnotes
  - Structured <ref> tags (fedlex:rs-uri, fedlex:rs, href) with distinction
    between substantive SR cross-reference footnotes vs amendment-history footnotes
  - Transitional / final / amendment-table section flagging
"""
from __future__ import annotations

import json
import re
import sqlite3
import time
from pathlib import Path
from lxml import etree

ROOT = Path("/home/antigravity/swiss-law-audit")
DATA_DIR = ROOT / "data"
XML_DIR = DATA_DIR / "fedlex_xml"
CATALOG_PATH = DATA_DIR / "fedlex_catalog.json"
DB_PATH = DATA_DIR / "fedlex_parsed.sqlite"

AKN_NS = "http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
FEDLEX_NS = "http://fedlex.admin.ch/"
AKN = f"{{{AKN_NS}}}"
FEDLEX = f"{{{FEDLEX_NS}}}"

TRANSITIONAL_RE = re.compile(
    r"\b(?:übergangsbestimmung|schlussbestimmung|aufhebung\s+(?:und\s+änderung\s+)?bisherigen\s+rechts|"
    r"änderung\s+(?:anderer\s+erlasse|bisherigen\s+rechts)|inkrafttreten|vollzugs|"
    r"dispositions?\s+transitoire|dispositions?\s+finale|abrogation\s+(?:et\s+modification\s+)?du\s+droit|"
    r"modification\s+d['’]autres\s+actes|entrée\s+en\s+vigueur|"
    r"disposizion[ei]\s+transitori|disposizion[ei]\s+final|abrogazione\s+(?:e\s+modifica\s+)?del\s+diritto|"
    r"modifica\s+di\s+altri\s+atti|entrata\s+in\s+vigore)\b",
    re.I,
)

HISTORY_NOTE_RE = re.compile(
    r"^(?:Fassung\s+gemäss|Eingefügt\s+durch|Aufgehoben\s+durch|Berichtigt|Ausdruck\s+gemäss|Bezeichnung\s+gemäss|In\s+Kraft|"
    r"Nouvelle\s+teneur\s+selon|Introduit\s+par|Abrogé\s+par|Rectifié|Expression\s+selon|Entrée\s+en\s+vigueur|"
    r"Nuovo\s+testo\s+giusta|Introdotto\s+dal|Abrogato\s+dal|Rettificato|Espressione\s+giusta|Entrata\s+in\s+vigore)",
    re.I,
)

REPEAL_NOTE_RE = re.compile(
    r"\b(?:Aufgehoben\s+durch|Abrog[ée]s?\s+par|Abrogat[oi]\s+dal?)\b",
    re.I,
)

MONTHS = {
    "jan": 1, "januar": 1, "janvier": 1, "gennaio": 1, "gen": 1,
    "feb": 2, "februar": 2, "février": 2, "fevrier": 2, "févr": 2, "fevr": 2, "febbraio": 2,
    "mär": 3, "märz": 3, "maerz": 3, "mars": 3, "marzo": 3, "mar": 3,
    "apr": 4, "april": 4, "avril": 4, "avr": 4, "aprile": 4,
    "mai": 5, "maggio": 5, "mag": 5,
    "jun": 6, "juni": 6, "juin": 6, "giugno": 6, "giu": 6,
    "jul": 7, "juli": 7, "juillet": 7, "juil": 7, "luglio": 7, "lug": 7,
    "aug": 8, "august": 8, "août": 8, "aout": 8, "agosto": 8, "ago": 8,
    "sep": 9, "sept": 9, "september": 9, "septembre": 9, "settembre": 9, "set": 9,
    "okt": 10, "oktober": 10, "oct": 10, "octobre": 10, "ottobre": 10, "ott": 10,
    "nov": 11, "november": 11, "novembre": 11,
    "dez": 12, "dezember": 12, "déc": 12, "dec": 12, "décembre": 12, "decembre": 12, "dicembre": 12, "dic": 12,
}


def extract_repeal_date(note_text: str) -> str:
    # Look for "mit Wirkung seit / ab / avec effet au / con effetto dal DD. Month YYYY"
    m = re.search(
        r"(?:mit\s+Wirkung\s+(?:seit|ab)|in\s+Kraft\s+seit|avec\s+effet\s+au|dès\s+le|con\s+effetto\s+dal)\s+"
        r"(?:dem\s+|le\s+|il\s+)?(\d{1,2})\.?\s*([A-Za-zäöüéèêûîàòù]+)\.?\s+(\d{4})",
        note_text,
        re.I,
    )
    if not m:
        # fallback: any date in note
        m = re.search(r"(\d{1,2})\.?\s*([A-Za-zäöüéèêûîàòù]+)\.?\s+(\d{4})", note_text)
    if m:
        day = int(m.group(1))
        mon_key = m.group(2).lower().rstrip(".")
        year = int(m.group(3))
        mon = MONTHS.get(mon_key)
        if mon and 1 <= day <= 31 and 1848 <= year <= 2035:
            return f"{year:04d}-{mon:02d}-{day:02d}"
    return ""


def safe_filename(uri: str, date_str: str) -> str:
    slug = uri.replace("https://fedlex.data.admin.ch/", "").replace("/", "_")
    slug = re.sub(r"[^a-zA-Z0-9_.-]", "_", slug)
    return f"{slug}__{date_str}.xml"


def text_without_notes(el) -> str:
    """Extract clean text of an XML element excluding <authorialNote> subtrees."""
    parts = []
    def walk(node):
        tag = node.tag.split("}")[-1] if isinstance(node.tag, str) else ""
        if tag == "authorialNote":
            if node.tail:
                parts.append(node.tail)
            return
        if node.text:
            parts.append(node.text)
        for ch in node:
            walk(ch)
        if tag in ("p", "item", "paragraph", "blockList", "tr", "br"):
            parts.append("\n")
        if node.tail:
            parts.append(node.tail)
    walk(el)
    raw = "".join(parts)
    lines = [re.sub(r"[ \t\xa0]+", " ", ln).strip() for ln in raw.split("\n")]
    return "\n".join(ln for ln in lines if ln)


def extract_art_num(num_el, eid: str) -> str:
    if num_el is not None:
        raw = text_without_notes(num_el).strip()
        # Strip Art. / § / Artikel / Article / Articolo
        m = re.match(r"^(?:Art(?:ikel|icle|icolo)?\.?|§)\s*(.+)$", raw, re.I)
        if m:
            val = m.group(1).strip().rstrip(".")
            if val:
                return val
        if raw:
            return raw.rstrip(".")
    if eid and eid.startswith("art_"):
        return eid[4:].replace("_", " ")
    return ""


def is_repealed_text(clean_txt: str, notes: list[str]) -> tuple[bool, str, str]:
    """Determine if an article/paragraph is completely repealed."""
    stripped = re.sub(r"[\s….\-*–—·•]+", "", clean_txt)
    repeal_notes = [n for n in notes if REPEAL_NOTE_RE.search(n)]
    if not stripped and repeal_notes:
        rnote = repeal_notes[-1]
        return True, extract_repeal_date(rnote), rnote[:300]
    low = clean_txt.strip().lower()
    if re.match(r"^(?:aufgehoben|abrog[ée]s?|abrogat[oi])[\s.,:;–—-]*$", low):
        rnote = repeal_notes[-1] if repeal_notes else clean_txt.strip()
        return True, extract_repeal_date(rnote), rnote[:300]
    if low.startswith(("aufgehoben durch", "abrogé par", "abrogée par", "abrogato dal", "abrogata dal")) and len(low) < 350:
        return True, extract_repeal_date(clean_txt), clean_txt[:300]
    return False, "", ""


def collect_refs_in_element(el, in_note: bool = False) -> list[dict]:
    """Extract all <ref> elements inside el, distinguishing body vs substantive-footnote vs history-footnote."""
    refs = []
    for node in el.iter():
        if not isinstance(node.tag, str):
            continue
        tag = node.tag.split("}")[-1]
        if tag == "authorialNote":
            note_txt = " ".join("".join(node.itertext()).split())
            is_hist = bool(HISTORY_NOTE_RE.search(note_txt))
            for r in node.iter(f"{AKN}ref"):
                rs_uri = r.attrib.get(f"{FEDLEX}rs-uri", "")
                rs_num = r.attrib.get(f"{FEDLEX}rs", "")
                href = r.attrib.get("href", "")
                rtxt = " ".join("".join(r.itertext()).split())
                if rs_uri or rs_num or "/eli/cc/" in href:
                    refs.append({
                        "rs_uri": rs_uri,
                        "rs": rs_num,
                        "href": href,
                        "text": rtxt,
                        "in_note": True,
                        "is_history_note": is_hist,
                        "note_text": note_txt[:220],
                    })
        elif tag == "ref":
            # Skip if ancestor is authorialNote (already collected above)
            anc = node.getparent()
            inside_note = False
            while anc is not None and anc is not el:
                if isinstance(anc.tag, str) and anc.tag.split("}")[-1] == "authorialNote":
                    inside_note = True
                    break
                anc = anc.getparent()
            if inside_note:
                continue
            rs_uri = node.attrib.get(f"{FEDLEX}rs-uri", "")
            rs_num = node.attrib.get(f"{FEDLEX}rs", "")
            href = node.attrib.get("href", "")
            rtxt = " ".join("".join(node.itertext()).split())
            if rs_uri or rs_num or "/eli/cc/" in href or href.startswith("#art_"):
                refs.append({
                    "rs_uri": rs_uri,
                    "rs": rs_num,
                    "href": href,
                    "text": rtxt,
                    "in_note": False,
                    "is_history_note": False,
                    "note_text": "",
                })
    return refs


def parse_xml_file(xml_path: Path) -> list[dict]:
    parser = etree.XMLParser(recover=True, remove_comments=True)
    tree = etree.parse(str(xml_path), parser)
    root = tree.getroot()
    body = root.find(f".//{AKN}body")
    if body is None:
        return []

    articles_out = []

    def walk(node, sec_stack: list[str], in_annex: bool = False):
        tag = node.tag.split("}")[-1] if isinstance(node.tag, str) else ""
        if tag in ("title", "chapter", "section", "subdivision", "part", "book", "level"):
            h_el = node.find(f"{AKN}heading")
            num_el = node.find(f"{AKN}num")
            h_txt = text_without_notes(h_el).strip() if h_el is not None else ""
            n_txt = text_without_notes(num_el).strip() if num_el is not None else ""
            label = f"{n_txt} {h_txt}".strip()
            new_stack = sec_stack + ([label] if label else [])
            for ch in node:
                walk(ch, new_stack, in_annex)
            return

        if tag == "article":
            eid = node.attrib.get("eId", "")
            num_el = node.find(f"{AKN}num")
            heading_el = node.find(f"{AKN}heading")
            art_num = extract_art_num(num_el, eid)
            heading = text_without_notes(heading_el).strip() if heading_el is not None else ""
            sec_heading = " > ".join(sec_stack)

            # Collect all authorialNotes at article level & inside paragraphs
            all_notes = [" ".join("".join(n.itertext()).split()) for n in node.iter(f"{AKN}authorialNote")]

            # Extract paragraphs
            para_els = node.findall(f"{AKN}paragraph")
            paragraphs = []
            body_parts = []
            if para_els:
                for pel in para_els:
                    peid = pel.attrib.get("eId", "")
                    pnum_el = pel.find(f"{AKN}num")
                    pnum = text_without_notes(pnum_el).strip().rstrip(".") if pnum_el is not None else ""
                    if not pnum and peid and "/para_" in peid:
                        pnum = peid.split("/para_")[-1]
                    # Build paragraph text without its num (or keep clean)
                    content_el = pel.find(f"{AKN}content")
                    ptxt = text_without_notes(content_el) if content_el is not None else text_without_notes(pel)
                    pnotes = [" ".join("".join(n.itertext()).split()) for n in pel.iter(f"{AKN}authorialNote")]
                    p_rep, p_rdate, p_rnote = is_repealed_text(ptxt, pnotes)
                    # Extract item letters/numbers (Bst. a, b, c / Ziff. 1, 2)
                    item_nums = []
                    for it in pel.iter(f"{AKN}item"):
                        inum_el = it.find(f"{AKN}num")
                        if inum_el is not None:
                            iv = text_without_notes(inum_el).strip().rstrip(".)")
                            if iv:
                                item_nums.append(iv)
                    paragraphs.append({
                        "num": pnum,
                        "eid": peid,
                        "text": ptxt,
                        "is_repealed": p_rep,
                        "repeal_date": p_rdate,
                        "repeal_note": p_rnote,
                        "items": item_nums,
                    })
                    if ptxt:
                        body_parts.append(f"{pnum} {ptxt}".strip() if pnum else ptxt)
                art_text = "\n".join(body_parts)
            else:
                # No <paragraph> children: get text excluding <num> and <heading>
                clone_parts = []
                for ch in node:
                    ct = ch.tag.split("}")[-1] if isinstance(ch.tag, str) else ""
                    if ct in ("num", "heading", "authorialNote"):
                        continue
                    t = text_without_notes(ch)
                    if t:
                        clone_parts.append(t)
                art_text = "\n".join(clone_parts)

            # Check if whole article is repealed
            art_rep, art_rdate, art_rnote = is_repealed_text(art_text, all_notes)
            if not art_rep and paragraphs and all(p["is_repealed"] for p in paragraphs):
                art_rep = True
                art_rdate = next((p["repeal_date"] for p in paragraphs if p["repeal_date"]), "")
                art_rnote = next((p["repeal_note"] for p in paragraphs if p["repeal_note"]), "")

            # Check transitional/final/amendment flag
            is_trans = bool(
                in_annex
                or TRANSITIONAL_RE.search(sec_heading)
                or TRANSITIONAL_RE.search(heading)
            )

            refs = collect_refs_in_element(node)
            articles_out.append({
                "eid": eid,
                "article_num": art_num,
                "heading": heading,
                "section_heading": sec_heading,
                "is_repealed": art_rep,
                "repeal_date": art_rdate,
                "repeal_note": art_rnote,
                "is_transitional": is_trans,
                "text": art_text,
                "paragraphs": paragraphs,
                "refs": refs,
            })
            return

        for ch in node:
            walk(ch, sec_stack, in_annex)

    walk(body, [], False)
    return articles_out


def main():
    t0 = time.time()
    catalog = json.loads(CATALOG_PATH.read_text())
    works = catalog["works"]

    if DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(str(DB_PATH))
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=OFF")

    conn.executescript("""
    CREATE TABLE acts (
        uri TEXT PRIMARY KEY,
        sr TEXT,
        eli_web TEXT,
        lifecycle TEXT,
        is_treaty INTEGER,
        status_code TEXT,
        date_document TEXT,
        date_publication TEXT,
        date_entry_in_force TEXT,
        date_no_longer_in_force TEXT,
        title_de TEXT,
        title_fr TEXT,
        title_it TEXT,
        short_de TEXT,
        short_fr TEXT,
        short_it TEXT,
        cons_date_de TEXT,
        cons_date_fr TEXT,
        cons_date_it TEXT,
        future_date_de TEXT
    );
    CREATE INDEX idx_acts_sr ON acts(sr);
    CREATE INDEX idx_acts_lifecycle ON acts(lifecycle);

    CREATE TABLE articles (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        act_uri TEXT,
        sr TEXT,
        lang TEXT,
        is_future INTEGER,
        eid TEXT,
        article_num TEXT,
        heading TEXT,
        section_heading TEXT,
        is_repealed INTEGER,
        repeal_date TEXT,
        repeal_note TEXT,
        is_transitional INTEGER,
        text TEXT,
        paragraphs_json TEXT,
        refs_json TEXT
    );
    CREATE INDEX idx_art_act_lang ON articles(act_uri, lang, is_future);
    CREATE INDEX idx_art_sr_lang ON articles(sr, lang, is_future);
    """)

    act_rows = []
    for uri, w in works.items():
        cxml = w.get("current_xml", {})
        fxml = w.get("future_xml", {})
        act_rows.append((
            uri, w["sr"], w["eli_web"], w["lifecycle"], 1 if w["is_treaty"] else 0,
            w["status_code"], w["date_document"], w["date_publication"],
            w["date_entry_in_force"], w["date_no_longer_in_force"],
            w["titles"].get("de", ""), w["titles"].get("fr", ""), w["titles"].get("it", ""),
            w["short_titles"].get("de", ""), w["short_titles"].get("fr", ""), w["short_titles"].get("it", ""),
            cxml.get("de", {}).get("date", ""), cxml.get("fr", {}).get("date", ""), cxml.get("it", {}).get("date", ""),
            fxml.get("de", {}).get("date", ""),
        ))
    conn.executemany("INSERT INTO acts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", act_rows)
    conn.commit()
    print(f"Inserted {len(act_rows)} federal acts into SQLite.", flush=True)

    # Parse all downloaded XML files
    parsed_files = 0
    total_articles = 0
    batch = []
    for uri, w in works.items():
        sr = w["sr"]
        for lang in ("de", "fr", "it"):
            info = w.get("current_xml", {}).get(lang)
            if not info:
                continue
            p = XML_DIR / lang / safe_filename(uri, info["date"])
            if not p.exists():
                continue
            try:
                arts = parse_xml_file(p)
            except Exception as e:
                continue
            parsed_files += 1
            for a in arts:
                batch.append((
                    uri, sr, lang, 0, a["eid"], a["article_num"], a["heading"],
                    a["section_heading"], 1 if a["is_repealed"] else 0,
                    a["repeal_date"], a["repeal_note"], 1 if a["is_transitional"] else 0,
                    a["text"], json.dumps(a["paragraphs"], ensure_ascii=False),
                    json.dumps(a["refs"], ensure_ascii=False),
                ))
                total_articles += 1
            if len(batch) >= 5000:
                conn.executemany(
                    "INSERT INTO articles (act_uri,sr,lang,is_future,eid,article_num,heading,section_heading,is_repealed,repeal_date,repeal_note,is_transitional,text,paragraphs_json,refs_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                    batch,
                )
                conn.commit()
                batch.clear()
                if parsed_files % 1000 == 0:
                    print(f"  Parsed {parsed_files} XML files, {total_articles} articles ({time.time()-t0:.1f}s)", flush=True)

        # Also parse future_de XML if present
        finfo = w.get("future_xml", {}).get("de")
        if finfo:
            fp = XML_DIR / "future_de" / safe_filename(uri, finfo["date"])
            if fp.exists():
                try:
                    arts = parse_xml_file(fp)
                    parsed_files += 1
                    for a in arts:
                        batch.append((
                            uri, sr, "de", 1, a["eid"], a["article_num"], a["heading"],
                            a["section_heading"], 1 if a["is_repealed"] else 0,
                            a["repeal_date"], a["repeal_note"], 1 if a["is_transitional"] else 0,
                            a["text"], json.dumps(a["paragraphs"], ensure_ascii=False),
                            json.dumps(a["refs"], ensure_ascii=False),
                        ))
                        total_articles += 1
                except Exception:
                    pass

    if batch:
        conn.executemany(
            "INSERT INTO articles (act_uri,sr,lang,is_future,eid,article_num,heading,section_heading,is_repealed,repeal_date,repeal_note,is_transitional,text,paragraphs_json,refs_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            batch,
        )
        conn.commit()

    conn.close()
    print(f"=== Fedlex parsing complete: {parsed_files} XML files, {total_articles} articles in {time.time()-t0:.1f}s ===", flush=True)


if __name__ == "__main__":
    main()
