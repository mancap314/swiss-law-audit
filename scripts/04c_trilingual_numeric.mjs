import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SCRATCH = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../data');
const SPARQL_ENDPOINT = 'https://fedlex.data.admin.ch/sparqlendpoint';
const TODAY = '2026-12-10';
const HEADERS = { 'User-Agent': 'SwissLawAudit/2.0 (trilingual numeric consistency check)' };

async function sparql(query) {
  for (let attempt = 0; attempt < 4; attempt++) {
    try {
      const body = new URLSearchParams({ query });
      const r = await fetch(SPARQL_ENDPOINT, {
        method: 'POST',
        headers: { ...HEADERS, 'Accept': 'application/sparql-results+json', 'Content-Type': 'application/x-www-form-urlencoded' },
        body,
      });
      if (!r.ok) throw new Error(`SPARQL HTTP ${r.status}`);
      const j = await r.json();
      return j.results.bindings;
    } catch (e) {
      if (attempt === 3) throw e;
      await new Promise(res => setTimeout(res, 1500 * (attempt + 1)));
    }
  }
}

async function fetchFullCatalog() {
  const cachePath = path.join(SCRATCH, 'fedlex_v2_full_catalog.json');
  if (fs.existsSync(cachePath)) {
    return JSON.parse(fs.readFileSync(cachePath, 'utf8'));
  }
  console.log('Querying Fedlex SPARQL (keyset pagination) for ALL active domestic federal acts...');
  const langMap = {
    'http://publications.europa.eu/resource/authority/language/DEU': 'de',
    'http://publications.europa.eu/resource/authority/language/FRA': 'fr',
    'http://publications.europa.eu/resource/authority/language/ITA': 'it',
  };
  const works = {};
  let cursor = '';
  let page = 0;
  const PAGE_SIZE = 5000;

  while (true) {
    const filt = cursor ? `FILTER(STR(?work) > "${cursor}")` : '';
    const q = `
PREFIX jolux: <http://data.legilux.public.lu/resource/ontology/jolux#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?work ?sr ?dateApp ?lang ?xmlUrl WHERE {
  ?work a jolux:ConsolidationAbstract ;
        jolux:classifiedByTaxonomyEntry ?tax .
  ?tax skos:notation ?sr .
  ${filt}
  FILTER(!STRSTARTS(STR(?sr), "0."))
  FILTER NOT EXISTS {
    ?work jolux:dateNoLongerInForce ?end .
    FILTER(?end <= "${TODAY}"^^xsd:date)
  }
  ?cons jolux:isMemberOf ?work ;
        jolux:dateApplicability ?dateApp ;
        jolux:isRealizedBy ?expr .
  FILTER(?dateApp <= "${TODAY}"^^xsd:date)
  ?expr jolux:language ?lang ;
        jolux:isEmbodiedBy ?manif .
  VALUES ?lang {
    <http://publications.europa.eu/resource/authority/language/DEU>
    <http://publications.europa.eu/resource/authority/language/FRA>
    <http://publications.europa.eu/resource/authority/language/ITA>
  }
  ?manif jolux:format <http://publications.europa.eu/resource/authority/file-type/XML> ;
         jolux:isExemplifiedBy ?xmlUrl .
}
ORDER BY ?work
LIMIT ${PAGE_SIZE}
`;
    const rows = await sparql(q);
    page++;
    if (!rows.length) break;
    for (const b of rows) {
      const uri = b.work.value;
      const sr = b.sr.value;
      const lang = langMap[b.lang.value];
      const dateApp = b.dateApp.value;
      const xmlUrl = b.xmlUrl.value;
      if (!lang) continue;
      const w = (works[uri] ||= { uri, sr, langs: {} });
      if (!w.langs[lang] || dateApp > w.langs[lang].date) {
        w.langs[lang] = { date: dateApp, url: xmlUrl };
      }
    }
    const lastUri = rows[rows.length - 1].work.value;
    console.log(`  [SPARQL page ${page}] +${rows.length} rows (${Object.keys(works).length} unique works)`);
    if (rows.length < PAGE_SIZE || lastUri === cursor) break;
    // Fetch complete boundary work so we don't miss languages split across page boundary
    const bq = `
PREFIX jolux: <http://data.legilux.public.lu/resource/ontology/jolux#>
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
SELECT DISTINCT ?sr ?dateApp ?lang ?xmlUrl WHERE {
  <${lastUri}> jolux:classifiedByTaxonomyEntry ?tax .
  ?tax skos:notation ?sr .
  ?cons jolux:isMemberOf <${lastUri}> ;
        jolux:dateApplicability ?dateApp ;
        jolux:isRealizedBy ?expr .
  FILTER(?dateApp <= "${TODAY}"^^xsd:date)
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
    const brows = await sparql(bq);
    for (const b of brows) {
      const lang = langMap[b.lang.value];
      const dateApp = b.dateApp.value;
      const xmlUrl = b.xmlUrl.value;
      if (!lang) continue;
      const w = (works[lastUri] ||= { uri: lastUri, sr: b.sr.value, langs: {} });
      if (!w.langs[lang] || dateApp > w.langs[lang].date) {
        w.langs[lang] = { date: dateApp, url: xmlUrl };
      }
    }
    cursor = lastUri;
  }

  const synced = Object.values(works).filter(w =>
    w.langs.de && w.langs.fr && w.langs.it &&
    w.langs.de.date === w.langs.fr.date &&
    w.langs.de.date === w.langs.it.date
  );
  console.log(`Catalog complete: ${Object.keys(works).length} active domestic acts; ${synced.length} synced on exact same date across DE/FR/IT.`);
  fs.writeFileSync(cachePath, JSON.stringify(synced));
  return synced;
}

function parseArticles(xml) {
  const articles = new Map();
  const artRe = /<article\b[^>]*\beId="([^"]+)"[^>]*>([\s\S]*?)<\/article>/g;
  let m;
  while ((m = artRe.exec(xml)) !== null) {
    const eId = m[1];
    let body = m[2];
    const numMatch = body.match(/<num\b[^>]*>([\s\S]*?)<\/num>/);
    const artNum = numMatch
      ? numMatch[1].replace(/<authorialNote\b[\s\S]*?<\/authorialNote>/g, '').replace(/<[^>]+>/g, '').replace(/\s+/g, ' ').trim()
      : eId;
    body = body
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
    if (!body || body.length < 15) continue;
    if (/^(?:\.{2,}|aufgehoben|abrog[ée]|abrogat[oi])$/i.test(body)) continue;
    articles.set(eId, { eId, artNum, text: body });
  }
  return articles;
}

// Compound & simple word-numbers (longest/compound FIRST, never matching inside hyphenated words!)
const WORD_NUMS = [
  [/(?<![\p{L}-])(?:soixante-dix|septante|siebzig|settanta)(?![\p{L}-])/giu, '70'],
  [/(?<![\p{L}-])(?:quatre-vingt-dix|nonante|neunzig|novanta)(?![\p{L}-])/giu, '90'],
  [/(?<![\p{L}-])(?:quatre-vingts?|huitante|octante|achtzig|ottanta)(?![\p{L}-])/giu, '80'],
  [/(?<![\p{L}-])(?:soixante|sechzig|sessanta)(?![\p{L}-])/giu, '60'],
  [/(?<![\p{L}-])(?:cinquante|fünfzig|cinquanta)(?![\p{L}-])/giu, '50'],
  [/(?<![\p{L}-])(?:quarante|vierzig|quaranta)(?![\p{L}-])/giu, '40'],
  [/(?<![\p{L}-])(?:trente|dreissig|trenta)(?![\p{L}-])/giu, '30'],
  [/(?<![\p{L}-])(?:vingt-cinq|fünfundzwanzig|venticinque)(?![\p{L}-])/giu, '25'],
  [/(?<![\p{L}-])(?:vingt-quatre|vierundzwanzig|ventiquattro)(?![\p{L}-])/giu, '24'],
  [/(?<![\p{L}-])(?:vingt|zwanzig|venti)(?![\p{L}-])/giu, '20'],
  [/(?<![\p{L}-])(?:dix-neuf|neunzehn|diciannove)(?![\p{L}-])/giu, '19'],
  [/(?<![\p{L}-])(?:dix-huit|achtzehn|diciotto)(?![\p{L}-])/giu, '18'],
  [/(?<![\p{L}-])(?:dix-sept|siebzehn|diciassette)(?![\p{L}-])/giu, '17'],
  [/(?<![\p{L}-])(?:seize|sechzehn|sedici)(?![\p{L}-])/giu, '16'],
  [/(?<![\p{L}-])(?:quinze|fünfzehn|quindici)(?![\p{L}-])/giu, '15'],
  [/(?<![\p{L}-])(?:quatorze|vierzehn|quattordici)(?![\p{L}-])/giu, '14'],
  [/(?<![\p{L}-])(?:treize|dreizehn|tredici)(?![\p{L}-])/giu, '13'],
  [/(?<![\p{L}-])(?:douze|zwölf|dodici)(?![\p{L}-])/giu, '12'],
  [/(?<![\p{L}-])(?:onze|elf|undici)(?![\p{L}-])/giu, '11'],
  [/(?<![\p{L}-])(?:dix|zehn|dieci)(?![\p{L}-])/giu, '10'],
  [/(?<![\p{L}-])(?:neuf|neun|nove)(?![\p{L}-])/giu, '9'],
  [/(?<![\p{L}-])(?:huit|acht|otto)(?![\p{L}-])/giu, '8'],
  [/(?<![\p{L}-])(?:sept|sieben|sette)(?![\p{L}-])/giu, '7'],
  [/(?<![\p{L}-])(?:six|sechs|sei)(?![\p{L}-])/giu, '6'],
  [/(?<![\p{L}-])(?:cinq|fünf|cinque)(?![\p{L}-])/giu, '5'],
  [/(?<![\p{L}-])(?:quatre|vier|quattro)(?![\p{L}-])/giu, '4'],
  [/(?<![\p{L}-])(?:trois|drei|tre)(?![\p{L}-])/giu, '3'],
  [/(?<![\p{L}-])(?:deux|zwei|zweier|due)(?![\p{L}-])/giu, '2'],
];

function cleanNum(raw) {
  let s = raw.replace(/['’\u2019\u00a0\s]/g, '').replace(',', '.');
  const n = Number(s);
  return Number.isFinite(n) ? n : null;
}

function normalizeText(text) {
  let t = text;
  for (const [re, rep] of WORD_NUMS) t = t.replace(re, rep);
  return t;
}

function extractMetrics(normText) {
  const t = normText;
  const out = { chf: [], days: [], weeks: [], months: [], years: [], pct: [] };

  const chfRe = /(?:CHF\s*(\d+(?:['’\s]\d{3})*(?:[.,]\d+)?)|(\d+(?:['’\s]\d{3})*(?:[.,]\d+)?)\s*(?:(Million(?:en)?|Mio\.?|Milliarde(?:n)?|Mrd\.?|millions?|milliards?|milion[ei]|miliard[oi])\s*)?(?:Franken|francs?|franch[io]|CHF)\b)/gi;
  let m;
  while ((m = chfRe.exec(t)) !== null) {
    let val = cleanNum(m[1] || m[2]);
    if (val === null || val < 2) continue;
    const mult = (m[3] || '').toLowerCase();
    if (mult.startsWith('mio') || mult.startsWith('mil')) {
      val *= mult.includes('mrd') || mult.includes('milliard') || mult.includes('miliard') ? 1e9 : 1e6;
    }
    out.chf.push(val);
  }

  const dayRe = /\b(\d+)\s*(?:Tag(?:en?|e)?|jours?|giorn[io])\b/gi;
  while ((m = dayRe.exec(t)) !== null) {
    const val = cleanNum(m[1]);
    if (val !== null && val >= 2 && val <= 1000) out.days.push(val);
  }

  const wkRe = /\b(\d+)\s*(?:Wochen?|semaines?|settiman[ea])\b/gi;
  while ((m = wkRe.exec(t)) !== null) {
    const val = cleanNum(m[1]);
    if (val !== null && val >= 2 && val <= 200) out.weeks.push(val);
  }

  const moRe = /\b(\d+)\s*(?:Monat(?:en?|e)?|mois|mes[ei])\b/gi;
  while ((m = moRe.exec(t)) !== null) {
    const val = cleanNum(m[1]);
    if (val !== null && val >= 2 && val <= 240) out.months.push(val);
  }

  const yrRe = /\b(\d+)\s*(?:Jahr(?:en?|e)?|ans?|ann[ée]es?|ann[io])\b/gi;
  while ((m = yrRe.exec(t)) !== null) {
    const val = cleanNum(m[1]);
    if (val !== null && val >= 2 && val <= 200) out.years.push(val);
  }

  const pctRe = /\b(\d+(?:[.,]\d+)?)\s*(?:%|Prozent(?:en?)?|pour\s*cent|per\s*cento)\b/gi;
  while ((m = pctRe.exec(t)) !== null) {
    const val = cleanNum(m[1]);
    if (val !== null && val > 0 && val <= 100) out.pct.push(val);
  }

  for (const k of Object.keys(out)) out[k].sort((a, b) => a - b);
  return out;
}

function key(arr) { return arr.join(','); }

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
  const acts = await fetchFullCatalog();
  const findings = [];
  let scannedActs = 0;
  let scannedArticles = 0;

  const CONCURRENCY = 24;
  let idx = 0;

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
      if (scannedActs % 200 === 0) {
        console.log(`  Scanned ${scannedActs}/${acts.length} acts (${scannedArticles} articles, ${findings.length} candidates)...`);
      }

      const deArts = parseArticles(deXml);
      const frArts = parseArticles(frXml);
      const itArts = parseArticles(itXml);

      for (const [eId, deA] of deArts.entries()) {
        const frA = frArts.get(eId);
        const itA = itArts.get(eId);
        if (!frA || !itA) continue;
        scannedArticles++;

        const nDe = normalizeText(deA.text);
        const nFr = normalizeText(frA.text);
        const nIt = normalizeText(itA.text);

        const mDe = extractMetrics(nDe);
        const mFr = extractMetrics(nFr);
        const mIt = extractMetrics(nIt);

        for (const cat of ['chf', 'days', 'weeks', 'months', 'years', 'pct']) {
          const kDe = key(mDe[cat]);
          const kFr = key(mFr[cat]);
          const kIt = key(mIt[cat]);
          if (kDe === kFr && kFr === kIt) continue;

          const sameLen = mDe[cat].length === mFr[cat].length && mFr[cat].length === mIt[cat].length && mDe[cat].length > 0;
          const twoVsOne = (kDe === kFr && kDe !== kIt) || (kDe === kIt && kDe !== kFr) || (kFr === kIt && kFr !== kDe);

          if (sameLen && twoVsOne) {
            const outlier = kDe === kFr ? 'it' : (kDe === kIt ? 'fr' : 'de');
            const majArr = outlier === 'de' ? mFr[cat] : mDe[cat];
            const outArr = outlier === 'de' ? mDe[cat] : (outlier === 'fr' ? mFr[cat] : mIt[cat]);
            // Filter out elided-unit cases where all majority numbers already appear literally in the outlier normalized text
            const outNorm = outlier === 'de' ? nDe : (outlier === 'fr' ? nFr : nIt);
            const missingInOutlier = majArr.filter(v => !outArr.includes(v));
            const allMissingPresentAsNum = missingInOutlier.length > 0 && missingInOutlier.every(v => new RegExp(`(?<!\\d)${String(v).replace('.', '[.,]')}(?!\\d)`).test(outNorm));
            if (allMissingPresentAsNum) continue;

            findings.push({
              sr: act.sr,
              date: act.langs.de.date,
              eId,
              artNum: deA.artNum,
              category: cat,
              outlier,
              values: { de: mDe[cat], fr: mFr[cat], it: mIt[cat] },
              eli: act.uri.replace('https://fedlex.data.admin.ch/', 'https://www.fedlex.admin.ch/'),
              texts: { de: deA.text, fr: frA.text, it: itA.text },
            });
          }
        }
      }
    }
  }

  await Promise.all(Array.from({ length: CONCURRENCY }, () => worker()));
  findings.sort((a, b) => a.sr.localeCompare(b.sr));
  const outPath = path.join(SCRATCH, 'v2_trilingual_numeric_full.json');
  fs.writeFileSync(outPath, JSON.stringify({ scannedActs, scannedArticles, totalCandidates: findings.length, findings }, null, 2));
  console.log(`\nDONE! Scanned ${scannedActs} domestic acts (${scannedArticles} trilingual articles). Found ${findings.length} clean 2-vs-1 numeric contradiction candidates!`);
  for (const f of findings) {
    console.log(`  SR ${f.sr} ${f.artNum} [${f.category}] outlier=${f.outlier} -> DE:${JSON.stringify(f.values.de)} FR:${JSON.stringify(f.values.fr)} IT:${JSON.stringify(f.values.it)}`);
  }
}

main().catch(err => { console.error(err); process.exit(1); });
