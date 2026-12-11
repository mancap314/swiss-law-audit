#!/usr/bin/env node
/**
 * Live Fedlex Quote-Drift Checker
 * Fetches the current live Akoma Ntoso XML from Fedlex for all federal findings
 * in data/findings_verified.json and verifies whether each verbatim quote still
 * matches the active statutory text — automatically detecting when Fedlex or
 * Parliament fixes a reported error.
 */
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SPARQL_ENDPOINT = 'https://fedlex.data.admin.ch/sparqlendpoint';
const HEADERS = { 'User-Agent': 'SwissLawAudit/4.0 (weekly live quote-drift check)' };

function normTypo(s) {
  return String(s || '')
    .replace(/<authorialNote\b[\s\S]*?<\/authorialNote>/g, '')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;|&#160;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/[\u2018\u2019\u02bc`´]/g, "'")
    .replace(/[\u201c\u201d«»„“”]/g, '"')
    .replace(/[\u2013\u2014\u00ad-]/g, '-')
    .replace(/\s+/g, ' ')
    .replace(/\s+([,.;:)])/g, '$1')
    .replace(/(\()\s+/g, '$1')
    .trim()
    .toLowerCase();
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
  throw new Error('Fedlex SPARQL query failed');
}

async function fetchXmlUrlsForEliList(eliWorks) {
  const today = new Date().toISOString().slice(0, 10);
  const langMap = {
    'http://publications.europa.eu/resource/authority/language/DEU': 'de',
    'http://publications.europa.eu/resource/authority/language/FRA': 'fr',
    'http://publications.europa.eu/resource/authority/language/ITA': 'it',
  };
  const out = {}; // workUri -> { de: {date, url}, fr: ..., it: ... }
  const CHUNK = 40;
  for (let i = 0; i < eliWorks.length; i += CHUNK) {
    const batch = eliWorks.slice(i, i + CHUNK);
    const values = batch.map(u => `<${u}>`).join(' ');
    const q = `
PREFIX jolux: <http://data.legilux.public.lu/resource/ontology/jolux#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?work ?dateApp ?lang ?xmlUrl WHERE {
  VALUES ?work { ${values} }
  ?cons jolux:isMemberOf ?work ;
        jolux:dateApplicability ?dateApp ;
        jolux:isRealizedBy ?expr .
  FILTER(?dateApp <= "${today}"^^xsd:date)
  ?expr jolux:language ?lang ;
        jolux:isEmbodiedBy ?manif .
  VALUES ?lang {
    <http://publications.europa.eu/resource/authority/language/DEU>
    <http://publications.europa.eu/resource/authority/language/FRA>
    <http://publications.europa.eu/resource/authority/language/ITA>
  }
  ?manif jolux:format <http://publications.europa.eu/resource/authority/file-type/XML> ;
         jolux:isExemplifiedBy ?xmlUrl .
}`;
    const rows = await sparql(q);
    for (const b of rows) {
      const work = b.work.value;
      const lang = langMap[b.lang.value];
      const dateApp = b.dateApp.value;
      const xmlUrl = b.xmlUrl.value;
      if (!lang) continue;
      const entry = (out[work] ||= {});
      if (!entry[lang] || dateApp > entry[lang].date) {
        entry[lang] = { date: dateApp, url: xmlUrl };
      }
    }
  }
  return out;
}

function extractWorkUri(url) {
  const m = String(url || '').match(/^(https:\/\/www\.fedlex\.admin\.ch\/eli\/[^/#?]+\/[^/#?]+\/[^/#?]+)/);
  return m ? m[1].replace('https://www.fedlex.admin.ch/', 'https://fedlex.data.admin.ch/') : null;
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

function checkQuoteInXml(quote, xmlNorm) {
  // Split on ellipsis markers and verify substantive chunks (>= 15 chars),
  // ignoring leading/trailing paragraph numbers or whitespace differences
  const chunks = quote
    .split(/\[\.\.\.\]|\[…\]|\.\.\.|…/)
    .map(c => normTypo(c))
    .filter(c => c.length >= 15);
  if (!chunks.length) {
    const qn = normTypo(quote);
    return qn.length >= 8 ? xmlNorm.includes(qn) : true;
  }
  let hits = 0;
  for (const ch of chunks) {
    if (xmlNorm.includes(ch)) { hits++; continue; }
    // Fallback: compare a 40-char core slice from the middle of the chunk (avoids boundary truncation/para-num diffs)
    if (ch.length > 48) {
      const mid = ch.slice(Math.floor((ch.length - 40) / 2), Math.floor((ch.length - 40) / 2) + 40).trim();
      if (mid.length >= 25 && xmlNorm.includes(mid)) hits++;
    }
  }
  return hits >= Math.ceil(chunks.length * 0.6);
}

async function main() {
  const findings = JSON.parse(fs.readFileSync(path.join(ROOT, 'data/findings_verified.json'), 'utf8'));
  const fed = findings.filter(f => f.scope === 'federal' && f.quote && extractWorkUri(f.source_url));

  const uniqueWorks = [...new Set(fed.map(f => extractWorkUri(f.source_url)))];
  console.log(`Checking ${fed.length} federal findings across ${uniqueWorks.length} unique Fedlex acts...`);

  const xmlMap = await fetchXmlUrlsForEliList(uniqueWorks);
  const xmlNormCache = new Map();

  async function getXmlNorm(workUri, lang) {
    const key = `${workUri}|${lang}`;
    if (xmlNormCache.has(key)) return xmlNormCache.get(key);
    const info = xmlMap[workUri]?.[lang];
    if (!info) { xmlNormCache.set(key, null); return null; }
    const xml = await fetchText(info.url);
    const norm = xml ? normTypo(xml) : null;
    xmlNormCache.set(key, norm);
    return norm;
  }

  let matched = 0, drifted = 0, skipped = 0;
  const driftedItems = [];
  const substantiveTypes = new Set(['trilingual_numeric_contradiction', 'trilingual_modal_contradiction', 'broken_ingress']);

  for (const f of fed) {
    const workUri = extractWorkUri(f.source_url);
    // Check multilingual [DE] ... | [FR] ... | [IT] ... quotes per language
    const multiParts = [...f.quote.matchAll(/\[(DE|FR|IT)\]\s*([^|]+)/gi)];
    if (multiParts.length >= 2) {
      let allOk = true;
      let anyChecked = false;
      const failedLangs = [];
      for (const mp of multiParts) {
        const lang = mp[1].toLowerCase();
        const seg = mp[2].trim();
        const xmlNorm = await getXmlNorm(workUri, lang);
        if (!xmlNorm) continue;
        anyChecked = true;
        if (!checkQuoteInXml(seg, xmlNorm)) {
          allOk = false;
          failedLangs.push(lang);
        }
      }
      if (!anyChecked) { skipped++; continue; }
      if (allOk) matched++;
      else {
        drifted++;
        driftedItems.push({
          id: f.id, sr: f.source_sr, art: f.source_art, error_type: f.error_type,
          substantive: substantiveTypes.has(f.error_type),
          failedLangs, url: f.source_url,
        });
      }
    } else {
      const lang = ['de', 'fr', 'it'].includes(f.lang) ? f.lang : 'de';
      const xmlNorm = await getXmlNorm(workUri, lang);
      if (!xmlNorm) { skipped++; continue; }
      if (checkQuoteInXml(f.quote, xmlNorm)) matched++;
      else {
        drifted++;
        driftedItems.push({
          id: f.id, sr: f.source_sr, art: f.source_art, error_type: f.error_type,
          substantive: substantiveTypes.has(f.error_type),
          failedLangs: [lang], url: f.source_url,
        });
      }
    }
  }

  const report = {
    checked_at: new Date().toISOString(),
    total_federal_checked: matched + drifted,
    matched,
    drifted,
    skipped,
    match_rate_pct: matched + drifted > 0 ? Math.round(matched / (matched + drifted) * 1000) / 10 : 100,
    substantive_drifted: driftedItems.filter(x => x.substantive),
    drifted_items: driftedItems,
  };

  const outPath = path.join(ROOT, 'data/quote_drift_report.json');
  fs.writeFileSync(outPath, JSON.stringify(report, null, 2), 'utf8');

  console.log(`\n=== LIVE FEDLEX QUOTE-DRIFT SUMMARY ===`);
  console.log(`Checked: ${report.total_federal_checked} | Matched: ${matched} (${report.match_rate_pct}%) | Drifted: ${drifted} | Skipped: ${skipped}`);
  if (report.substantive_drifted.length) {
    console.log('\n!!! SUBSTANTIVE FINDINGS WITH QUOTE DRIFT (POSSIBLE FEDLEX FIX!) !!!');
    for (const d of report.substantive_drifted) console.log(`  ${d.id} SR ${d.sr} ${d.art} [${d.error_type}] langs=${d.failedLangs.join(',')} ${d.url}`);
  }

  // Write GitHub Actions step summary if running in CI
  if (process.env.GITHUB_STEP_SUMMARY) {
    const lines = [
      `## Live Fedlex Quote-Drift Check (${report.checked_at.slice(0, 10)})`,
      `- **Checked:** ${report.total_federal_checked} federal findings`,
      `- **Verbatim Match:** ${matched} (**${report.match_rate_pct}%**)`,
      `- **Drifted / Possibly Fixed by Fedlex:** ${drifted} (${report.substantive_drifted.length} substantive)`,
      '',
    ];
    if (driftedItems.length) {
      lines.push('| ID | SR | Article | Class | Langs | URL |', '|---|---|---|---|---|---|');
      for (const d of driftedItems.slice(0, 30)) {
        lines.push(`| ${d.id} | ${d.sr} | ${d.art} | ${d.error_type} | ${d.failedLangs.join(',')} | [Fedlex](${d.url}) |`);
      }
    }
    fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, lines.join('\n') + '\n');
  }
}

main().catch(e => { console.error(e); process.exit(1); });
