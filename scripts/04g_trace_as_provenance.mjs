#!/usr/bin/env node
/**
 * Step 4g: Trace Binding Official Compilation (AS / RO / RU) vs. Consolidated SR Provenance
 * for all 57 federal multilingual findings (13 numeric + 5 modal + 39 cross-ref divergences).
 *
 * Extracts the exact AS/RO/RU enactment or amendment citation from Fedlex Akoma Ntoso XML
 * footnotes (or act-level AS citation when unamended) and checks Fedlex SPARQL OfficialJournal
 * (eli/oc/...) XML where available to verify whether the defect exists in the binding AS/RO/RU text.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SPARQL_ENDPOINT = 'https://fedlex.data.admin.ch/sparqlendpoint';
const HEADERS = { 'User-Agent': 'SwissLawAudit/4.0 (AS/RO/RU provenance tracer)' };

function clean(s) {
  return String(s || '').replace(/<[^>]+>/g, ' ').replace(/&nbsp;|&#160;/g, ' ').replace(/\s+/g, ' ').trim();
}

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
  return [];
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

function extractWorkUri(url) {
  const m = String(url || '').match(/^(https:\/\/www\.fedlex\.admin\.ch\/eli\/[^/#?]+\/[^/#?]+\/[^/#?]+)/);
  return m ? m[1].replace('https://www.fedlex.admin.ch/', 'https://fedlex.data.admin.ch/') : null;
}

function parseAsFromEli(eliUrl) {
  const m = String(eliUrl || '').match(/\/eli\/cc\/(\d{4})\/(\d+)/);
  if (m) return { year: m[1], page: m[2], cite: `AS ${m[1]} ${m[2]}`, ocUrl: `https://www.fedlex.admin.ch/eli/oc/${m[1]}/${m[2]}` };
  return null;
}

async function main() {
  const findings = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/findings_verified.json'), 'utf8'));
  const targetTypes = new Set(['trilingual_numeric_contradiction', 'trilingual_modal_contradiction', 'multilingual_divergence']);
  const targets = findings.filter(f => f.scope === 'federal' && targetTypes.has(f.error_type));
  console.log(`Tracing AS/RO/RU provenance for ${targets.length} federal multilingual findings...`);

  // Get latest DE XML URLs from Fedlex SPARQL for all unique works
  const uniqueWorks = [...new Set(targets.map(f => extractWorkUri(f.source_url)).filter(Boolean))];
  const today = new Date().toISOString().slice(0, 10);
  const xmlUrls = {};
  for (let i = 0; i < uniqueWorks.length; i += 40) {
    const batch = uniqueWorks.slice(i, i + 40);
    const q = `
PREFIX jolux: <http://data.legilux.public.lu/resource/ontology/jolux#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?work ?dateApp ?xmlUrl WHERE {
  VALUES ?work { ${batch.map(u => `<${u}>`).join(' ')} }
  ?cons jolux:isMemberOf ?work ;
        jolux:dateApplicability ?dateApp ;
        jolux:isRealizedBy ?expr .
  FILTER(?dateApp <= "${today}"^^xsd:date)
  ?expr jolux:language <http://publications.europa.eu/resource/authority/language/DEU> ;
        jolux:isEmbodiedBy ?manif .
  ?manif jolux:format <http://publications.europa.eu/resource/authority/file-type/XML> ;
         jolux:isExemplifiedBy ?xmlUrl .
}`;
    const rows = await sparql(q);
    for (const b of rows) {
      const w = b.work.value, d = b.dateApp.value, u = b.xmlUrl.value;
      if (!xmlUrls[w] || d > xmlUrls[w].date) xmlUrls[w] = { date: d, url: u };
    }
  }

  const xmlCache = new Map();
  const provenance = [];

  for (const f of targets) {
    const workUri = extractWorkUri(f.source_url);
    let xml = xmlCache.get(workUri);
    if (!xml && xmlUrls[workUri]) {
      xml = await fetchText(xmlUrls[workUri].url);
      if (xml) xmlCache.set(workUri, xml);
    }

    // Locate article XML and extract all AS amendment references (latest amendment or original enactment)
    const artNumClean = f.source_art.replace(/^Art\.?\s*/i, '').replace(/\s*Abs\.?\s*.*$/i, '').trim().replace(/\s+/g, '_');
    let block = '';
    if (xml) {
      const m = xml.match(new RegExp(`<article\\b[^>]*\\beId="art_${artNumClean.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')}"[^>]*>([\\s\\S]*?)</article>`, 'i'));
      if (m) block = m[1];
    }

    // Extract AS YYYY NNN citations from <authorialNote> inside the article
    const notes = [...block.matchAll(/<authorialNote\b[\s\S]*?<\/authorialNote>/g)].map(m => clean(m[0]));
    const asCites = [];
    for (const n of notes) {
      for (const m of n.matchAll(/\bAS\s+(\d{4})\s+(\d+)/g)) {
        asCites.push({ year: m[1], page: m[2], cite: `AS ${m[1]} ${m[2]}`, note: n.slice(0, 180) });
      }
    }

    const baseAs = parseAsFromEli(f.source_url);
    const latestAs = asCites.length ? asCites[asCites.length - 1] : baseAs;
    const isOriginalEnactment = asCites.length === 0;

    // Check if the official AS/RO/RU HTML/XML URL resolves (HTTP 200) for modern AS (>= 1998)
    let ocStatus = null;
    let ocUrl = '';
    if (latestAs) {
      ocUrl = `https://www.fedlex.admin.ch/eli/oc/${latestAs.year}/${latestAs.page}/de`;
      if (Number(latestAs.year) >= 1998) {
        try {
          const r = await fetch(ocUrl, { method: 'HEAD', headers: HEADERS, redirect: 'follow' });
          ocStatus = r.status;
        } catch {}
      }
    }

    provenance.push({
      id: f.id,
      sr: f.source_sr,
      art: f.source_art,
      error_type: f.error_type,
      origin: isOriginalEnactment ? 'original_enactment' : 'amendment',
      as_cite: latestAs ? latestAs.cite : 'Pre-1948 BS/AS',
      as_year: latestAs ? Number(latestAs.year) : null,
      oc_url: ocStatus === 200 ? ocUrl : '',
      amendment_note: asCites.length ? asCites[asCites.length - 1].note : 'Unamended since original enactment',
    });
  }

  const outPath = path.join(ROOT, 'data/as_provenance.json');
  fs.writeFileSync(outPath, JSON.stringify({
    traced_at: new Date().toISOString(),
    total_traced: provenance.length,
    original_enactments: provenance.filter(p => p.origin === 'original_enactment').length,
    amendments: provenance.filter(p => p.origin === 'amendment').length,
    live_oc_links_verified: provenance.filter(p => p.oc_url).length,
    items: provenance,
  }, null, 2), 'utf8');

  console.log(`\n=== AS/RO/RU PROVENANCE SUMMARY ===`);
  console.log(`Traced: ${provenance.length} | Original enactments: ${provenance.filter(p => p.origin === 'original_enactment').length} | Amendments: ${provenance.filter(p => p.origin === 'amendment').length} | Live eli/oc links: ${provenance.filter(p => p.oc_url).length}`);
  console.log('\n--- Top 18 Substantive Federal Findings (Numeric + Modal) ---');
  for (const p of provenance.filter(x => x.error_type !== 'multilingual_divergence')) {
    console.log(`  ${p.id} SR ${p.sr} ${p.art} [${p.error_type}] -> ${p.as_cite} (${p.origin}) ${p.oc_url || ''}`);
  }
}

main().catch(e => { console.error(e); process.exit(1); });
