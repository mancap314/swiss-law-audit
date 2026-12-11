import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SCRATCH = path.join(ROOT, 'data');
const SPARQL_ENDPOINT = 'https://fedlex.data.admin.ch/sparqlendpoint';
const TODAY = '2026-12-12';
const HEADERS = { 'User-Agent': 'SwissLawAudit/4.0 (brokenIngress & footnote triage)' };

async function sparql(query) {
  for (let i = 0; i < 4; i++) {
    try {
      const r = await fetch(SPARQL_ENDPOINT, {
        method: 'POST',
        headers: { ...HEADERS, 'Accept': 'application/sparql-results+json', 'Content-Type': 'application/x-www-form-urlencoded' },
        body: new URLSearchParams({ query }),
      });
      if (r.ok) return (await r.json()).results.bindings;
    } catch {}
    await new Promise(res => setTimeout(res, 1200 * (i + 1)));
  }
  throw new Error('SPARQL failed');
}

async function fetchRepealedMap() {
  const cachePath = path.join(SCRATCH, 'fedlex_repealed_sr_map.json');
  if (fs.existsSync(cachePath)) return JSON.parse(fs.readFileSync(cachePath, 'utf8'));

  console.log('Querying Fedlex SPARQL for all repealed & active federal SR numbers...');
  const activeSrs = new Set();
  const repealedBySr = {}; // sr -> { end, uri }
  let cursor = '';
  while (true) {
    const filt = cursor ? `FILTER(STR(?work) > "${cursor}")` : '';
    const q = `
PREFIX jolux: <http://data.legilux.public.lu/resource/ontology/jolux#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
SELECT DISTINCT ?work ?sr ?end WHERE {
  ?work a jolux:ConsolidationAbstract ;
        jolux:classifiedByTaxonomyEntry ?tax .
  ?tax skos:notation ?sr .
  ${filt}
  OPTIONAL { ?work jolux:dateNoLongerInForce ?end . }
}
ORDER BY ?work
LIMIT 5000`;
    const rows = await sparql(q);
    if (!rows.length) break;
    for (const b of rows) {
      const uri = b.work.value;
      const sr = b.sr.value;
      const end = b.end?.value || '';
      if (!end || end > TODAY) {
        activeSrs.add(sr);
      } else {
        if (!repealedBySr[sr] || end > repealedBySr[sr].end) {
          repealedBySr[sr] = { end, uri };
        }
      }
    }
    const lastUri = rows[rows.length - 1].work.value;
    if (rows.length < 5000 || lastUri === cursor) break;
    cursor = lastUri;
  }
  // Remove SRs that have a currently active replacement under the exact same SR number!
  for (const sr of activeSrs) delete repealedBySr[sr];
  const out = { activeCount: activeSrs.size, strictlyRepealedCount: Object.keys(repealedBySr).length, repealedBySr };
  fs.writeFileSync(cachePath, JSON.stringify(out));
  console.log(`Active SRs: ${out.activeCount}, Strictly repealed SRs: ${out.strictlyRepealedCount}`);
  return out;
}

function clean(s) {
  return s.replace(/<[^>]+>/g, ' ').replace(/&nbsp;|&#160;/g, ' ').replace(/\s+/g, ' ').trim();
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
  const { repealedBySr } = await fetchRepealedMap();
  const catalog = JSON.parse(fs.readFileSync(path.join(SCRATCH, 'fedlex_v2_full_catalog.json'), 'utf8'));
  const bySr = Object.fromEntries(catalog.map(a => [a.sr, a]));

  // =========================================================================
  // PART 1: brokenIngress scan across all 2,233 active domestic federal acts
  // =========================================================================
  console.log(`Scanning <preamble> of ${catalog.length} active domestic federal acts for brokenIngress...`);
  const brokenIngress = [];
  let scanned = 0;
  let idx = 0;
  const CONC = 24;

  async function worker() {
    while (idx < catalog.length) {
      const act = catalog[idx++];
      const xml = await fetchText(act.langs.de.url);
      if (!xml) continue;
      scanned++;
      if (scanned % 400 === 0) console.log(`  Scanned ${scanned}/${catalog.length} preambles (${brokenIngress.length} hits)...`);

      const preMatch = xml.match(/<preamble\b[^>]*>([\s\S]*?)<\/preamble>/);
      if (!preMatch) continue;
      const preXml = preMatch[1];

      // Extract all fedlex:rs="..." refs in preamble (both direct <ref> and <authorialNote> inside preamble)
      const citedSrs = new Set();
      const refRe = /fedlex:rs="([^"]+)"/g;
      let m;
      while ((m = refRe.exec(preXml)) !== null) {
        const sr = m[1].trim();
        if (sr && sr !== act.sr) citedSrs.add(sr);
      }
      // Also check SR numbers mentioned in preamble footnotes ("SR 123.45")
      const srTxtRe = /\bSR\s+(\d{3}(?:\.\d+)*)\b/g;
      while ((m = srTxtRe.exec(preXml)) !== null) {
        const sr = m[1].trim();
        if (sr && sr !== act.sr) citedSrs.add(sr);
      }
      if (!citedSrs.size) continue;

      const repealedCited = [];
      const liveCited = [];
      for (const sr of citedSrs) {
        if (repealedBySr[sr]) repealedCited.push({ sr, end: repealedBySr[sr].end });
        else liveCited.push(sr);
      }
      if (!repealedCited.length) continue;

      // Check if preamble footnote already says "Siehe heute:"
      const hasSieheHeute = /siehe\s+heute|heute\s*:|ersetzt\s+durch/i.test(preXml);
      const titleM = xml.match(/<docTitle\b[^>]*>([\s\S]*?)<\/docTitle>/);
      const title = titleM ? clean(titleM[1].replace(/<authorialNote[\s\S]*?<\/authorialNote>/g, '')) : `SR ${act.sr}`;
      const preText = clean(preXml.replace(/<authorialNote[\s\S]*?<\/authorialNote>/g, ' '));

      brokenIngress.push({
        sr: act.sr,
        title,
        date: act.langs.de.date,
        eli: act.uri.replace('https://fedlex.data.admin.ch/', 'https://www.fedlex.admin.ch/') + '/de',
        status: liveCited.length === 0 ? 'ALL_BASES_REPEALED' : 'PARTIAL_REPEALED',
        hasSieheHeute,
        repealedCited,
        liveCited,
        preamble: preText.slice(0, 350),
      });
    }
  }
  await Promise.all(Array.from({ length: CONC }, () => worker()));

  // =========================================================================
  // PART 2: Fedlex footnote triage on existing federal ref_repealed_* findings
  // =========================================================================
  console.log('\nRunning Fedlex footnote triage on existing federal ref_repealed_* findings...');
  const findings = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/findings_verified.json'), 'utf8'));
  const fedRefFindings = findings.filter(f => f.scope === 'federal' && (f.error_type === 'ref_repealed_act' || f.error_type === 'ref_repealed_article'));

  const triage = { total: fedRefFindings.length, flaggedInFootnote: 0, unflagged: 0, noXml: 0, items: [] };
  const xmlCache = new Map();

  for (const f of fedRefFindings) {
    const act = bySr[f.source_sr];
    if (!act) { triage.noXml++; continue; }
    let xml = xmlCache.get(f.source_sr);
    if (!xml) {
      xml = await fetchText(act.langs.de.url);
      if (xml) xmlCache.set(f.source_sr, xml);
    }
    if (!xml) { triage.noXml++; continue; }

    // Find the citing article XML block
    const artNumClean = f.source_art.replace(/^Art\.?\s*/i, '').trim().replace(/\s+/g, '_');
    const artRe = new RegExp(`<article\\b[^>]*\\beId="art_${artNumClean.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}"[^>]*>([\\s\\S]*?)</article>`, 'i');
    const am = xml.match(artRe);
    const block = am ? am[1] : '';
    const notes = [...block.matchAll(/<authorialNote\b[\s\S]*?<\/authorialNote>/g)].map(m => clean(m[0])).join(' | ');
    const known = /siehe\s+heute|voir\s+aujourd|vedi\s+ora|heute\s*:|ersetzt\s+durch/i.test(notes);
    if (known) triage.flaggedInFootnote++;
    else triage.unflagged++;
    triage.items.push({ id: f.id, sr: f.source_sr, art: f.source_art, type: f.error_type, target_sr: f.target_sr, knownInFootnote: known, notes: notes.slice(0, 220) });
  }

  const outPath = path.join(SCRATCH, 'v4_ingress_and_footnotes.json');
  fs.writeFileSync(outPath, JSON.stringify({
    brokenIngressTotal: brokenIngress.length,
    allBasesRepealed: brokenIngress.filter(x => x.status === 'ALL_BASES_REPEALED'),
    brokenIngress,
    triage,
  }, null, 2));

  const orphans = brokenIngress.filter(x => x.status === 'ALL_BASES_REPEALED');
  const orphansUnflagged = orphans.filter(x => !x.hasSieheHeute);
  console.log(`\n=== PART 1: brokenIngress SUMMARY ===`);
  console.log(`Total acts with repealed enabling act in preamble: ${brokenIngress.length}`);
  console.log(`ALL enabling acts repealed (orphan candidates): ${orphans.length} (${orphansUnflagged.length} without 'Siehe heute' footnote)`);
  for (const o of orphansUnflagged.slice(0, 15)) {
    console.log(`  [ORPHAN] SR ${o.sr} (${o.title.slice(0, 65)}) -> repealed: ${o.repealedCited.map(r => r.sr + '@' + r.end).join(', ')}`);
  }

  console.log(`\n=== PART 2: FEDLEX FOOTNOTE TRIAGE SUMMARY ===`);
  console.log(`Federal ref_repealed_act + ref_repealed_article: ${triage.total} total`);
  console.log(`  Already flagged in Fedlex footnote ("Siehe heute: ..."): ${triage.flaggedInFootnote}`);
  console.log(`  Completely UNFLAGGED on Fedlex: ${triage.unflagged}`);
  console.log(`  No synced DE XML in cache: ${triage.noXml}`);
}

main().catch(e => { console.error(e); process.exit(1); });
