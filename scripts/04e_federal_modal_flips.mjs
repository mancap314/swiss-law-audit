import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SCRATCH = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../data');
const HEADERS = { 'User-Agent': 'SwissLawAudit/2.0 (trilingual modal/obligation consistency check)' };

function cleanXmlText(s) {
  return s
    .replace(/<authorialNote\b[\s\S]*?<\/authorialNote>/g, ' ')
    .replace(/<num\b[\s\S]*?<\/num>/g, ' ')
    .replace(/<heading\b[\s\S]*?<\/heading>/g, ' ')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;|&#160;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/\s+/g, ' ')
    .trim();
}

function parseParagraphs(xml) {
  const map = new Map();
  const artRe = /<article\b[^>]*\beId="([^"]+)"[^>]*>([\s\S]*?)<\/article>/g;
  let am;
  while ((am = artRe.exec(xml)) !== null) {
    const artEid = am[1];
    const artBody = am[2];
    const numMatch = artBody.match(/<num\b[^>]*>([\s\S]*?)<\/num>/);
    const artNum = numMatch ? cleanXmlText(numMatch[1]) : artEid;

    const paraRe = /<paragraph\b[^>]*\beId="([^"]+)"[^>]*>([\s\S]*?)<\/paragraph>/g;
    let pm;
    let foundPara = false;
    while ((pm = paraRe.exec(artBody)) !== null) {
      foundPara = true;
      const pEid = pm[1];
      const text = cleanXmlText(pm[2]);
      if (text.length >= 25 && text.length <= 300) {
        map.set(pEid, { artEid, artNum, pEid, text });
      }
    }
    if (!foundPara) {
      const text = cleanXmlText(artBody);
      if (text.length >= 25 && text.length <= 300) {
        map.set(artEid, { artEid, artNum, pEid: artEid, text });
      }
    }
  }
  return map;
}

function classifyDeontic(text, lang) {
  const t = text.toLowerCase();
  // Skip conditional/subordinate-heavy or list-heavy paragraphs
  if ((t.match(/;/g) || []).length >= 2) return null;

  let hasObl = false, hasPerm = false, hasProh = false;

  if (lang === 'de') {
    if (/\b(?:darf\s+[^.]{0,35}\bnicht|dürfen\s+[^.]{0,35}\bnicht|ist\s+verboten|sind\s+verboten|ist\s+untersagt|sind\s+untersagt|verboten\s+ist|untersagt\s+ist)\b/.test(t)) {
      hasProh = true;
    }
    if (/\b(?:muss|müssen|ist\s+verpflichtet|sind\s+verpflichtet)\b/.test(t) && !/\b(?:muss\s+[^.]{0,30}\bnicht|müssen\s+[^.]{0,30}\bnicht|nicht\s+[^.]{0,20}\bmuss|nicht\s+[^.]{0,20}\bmüssen)\b/.test(t)) {
      hasObl = true;
    }
    if (/\b(?:kann|können)\b/.test(t) && !/\b(?:kann\s+[^.]{0,30}\bnicht|können\s+[^.]{0,30}\bnicht|nicht\s+[^.]{0,20}\bkann|nicht\s+[^.]{0,20}\bkönnen|kann\s+nur|können\s+nur)\b/.test(t)) {
      hasPerm = true;
    }
  } else if (lang === 'fr') {
    if (/\b(?:ne\s+peut\s+(?:pas|en\s+aucun)|ne\s+peuvent\s+(?:pas|en\s+aucun)|ne\s+doit\s+pas|ne\s+doivent\s+pas|est\s+interdit[es]?|sont\s+interdit[es]?|il\s+est\s+interdit)\b/.test(t)) {
      hasProh = true;
    }
    if (/\b(?:doit|doivent|est\s+tenu[es]?\s+de|sont\s+tenu[es]?\s+de)\b/.test(t) && !/\b(?:ne\s+doit\s+pas|ne\s+doivent\s+pas|n[’']est\s+pas\s+tenu|ne\s+sont\s+pas\s+tenu)\b/.test(t)) {
      hasObl = true;
    }
    if (/\b(?:peut|peuvent)\b/.test(t) && !/\b(?:ne\s+peut|ne\s+peuvent|ne\s+[^\s]+\s+peut|peut\s+que|peuvent\s+que)\b/.test(t)) {
      hasPerm = true;
    }
  } else if (lang === 'it') {
    if (/\b(?:non\s+può|non\s+possono|non\s+deve|non\s+devono|è\s+vietat[oa]|sono\s+vietat[ei])\b/.test(t)) {
      hasProh = true;
    }
    if (/\b(?:deve|devono|è\s+tenut[oa]\s+a|sono\s+tenut[ei]\s+a)\b/.test(t) && !/\b(?:non\s+deve|non\s+devono|non\s+è\s+tenut|non\s+sono\s+tenut)\b/.test(t)) {
      hasObl = true;
    }
    if (/\b(?:può|possono)\b/.test(t) && !/\b(?:non\s+può|non\s+possono|può\s+soltanto|può\s+solo|possono\s+soltanto|possono\s+solo)\b/.test(t)) {
      hasPerm = true;
    }
  }

  const count = (hasObl ? 1 : 0) + (hasPerm ? 1 : 0) + (hasProh ? 1 : 0);
  if (count !== 1) return null; // Only pure unambiguous single-modality paragraphs
  if (hasProh) return 'PROHIBITION';
  if (hasObl) return 'OBLIGATION';
  return 'PERMISSION';
}

async function fetchText(url) {
  for (let i = 0; i < 3; i++) {
    try {
      const r = await fetch(url, { headers: HEADERS });
      if (r.ok) return await r.text();
    } catch {}
    await new Promise(res => setTimeout(res, 400 * (i + 1)));
  }
  return null;
}

async function main() {
  const acts = JSON.parse(fs.readFileSync(path.join(SCRATCH, 'fedlex_v2_full_catalog.json'), 'utf8'));
  console.log(`Loaded ${acts.length} synced federal acts. Scanning DE/FR/IT paragraphs for modal/obligation flips...`);

  const flips = [];
  let scannedActs = 0;
  let scannedParas = 0;
  let idx = 0;
  const CONC = 24;

  async function worker() {
    while (idx < acts.length) {
      const act = acts[idx++];
      const [deXml, frXml, itXml] = await Promise.all([
        fetchText(act.langs.de.url),
        fetchText(act.langs.fr.url),
        fetchText(act.langs.it.url),
      ]);
      if (!deXml || !frXml || !itXml) continue;
      scannedActs++;
      if (scannedActs % 250 === 0) {
        console.log(`  Scanned ${scannedActs}/${acts.length} acts (${scannedParas} paragraphs, ${flips.length} modal flips)...`);
      }

      const pDe = parseParagraphs(deXml);
      const pFr = parseParagraphs(frXml);
      const pIt = parseParagraphs(itXml);

      for (const [pEid, d] of pDe.entries()) {
        const f = pFr.get(pEid);
        const it = pIt.get(pEid);
        if (!f || !it) continue;
        scannedParas++;

        const cDe = classifyDeontic(d.text, 'de');
        const cFr = classifyDeontic(f.text, 'fr');
        const cIt = classifyDeontic(it.text, 'it');
        if (!cDe || !cFr || !cIt) continue;
        if (cDe === cFr && cFr === cIt) continue;

        // 2-vs-1 consensus flip
        const twoVsOne = (cDe === cFr && cDe !== cIt) || (cDe === cIt && cDe !== cFr) || (cFr === cIt && cFr !== cDe);
        if (!twoVsOne) continue;

        const outlier = cDe === cFr ? 'it' : (cDe === cIt ? 'fr' : 'de');
        const majClass = outlier === 'de' ? cFr : cDe;
        const outClass = outlier === 'de' ? cDe : (outlier === 'fr' ? cFr : cIt);

        // Prioritize strongest contradictions: PROHIBITION <-> PERMISSION or OBLIGATION <-> PERMISSION
        flips.push({
          sr: act.sr,
          date: act.langs.de.date,
          artNum: d.artNum,
          pEid,
          flipType: `${majClass}_vs_${outClass}`,
          outlier,
          classes: { de: cDe, fr: cFr, it: cIt },
          eli: act.uri.replace('https://fedlex.data.admin.ch/', 'https://www.fedlex.admin.ch/'),
          texts: { de: d.text, fr: f.text, it: it.text },
        });
      }
    }
  }

  await Promise.all(Array.from({ length: CONC }, () => worker()));
  const byType = {};
  for (const f of flips) byType[f.flipType] = (byType[f.flipType] || 0) + 1;
  const outPath = path.join(SCRATCH, 'v2_federal_modal_flips.json');
  fs.writeFileSync(outPath, JSON.stringify({ scannedActs, scannedParas, totalFlips: flips.length, byType, flips }, null, 2));
  console.log(`\nDONE! Scanned ${scannedActs} acts (${scannedParas} paragraphs). Found ${flips.length} modal flip candidates:`, byType);
}

main().catch(e => { console.error(e); process.exit(1); });
