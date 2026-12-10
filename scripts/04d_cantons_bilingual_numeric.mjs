import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const SCRATCH = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../data');
const HEADERS = {
  'User-Agent': 'SwissLawAudit/2.0 (bilingual cantonal numeric consistency check)',
  'Accept': 'application/json',
};

const CANTONS = [
  { code: 'FR', host: 'fr.clex.ch', langs: ['fr', 'de'] },
  { code: 'VS', host: 'vs.clex.ch', langs: ['de', 'fr'] },
  { code: 'BE', host: 'www.belex.sites.be.ch', langs: ['de', 'fr'] },
  { code: 'GR', host: 'www.gr-lex.gr.ch', langs: ['de', 'it'] },
];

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

function cleanHtml(h) {
  if (!h) return '';
  return h
    .replace(/<a\b[^>]*class=['"][^'"]*footnote[^'"]*['"][^>]*>[\s\S]*?<\/a>/gi, '')
    .replace(/<sup\b[^>]*class=['"][^'"]*footnote[^'"]*['"][^>]*>[\s\S]*?<\/sup>/gi, '')
    .replace(/<sup\b[^>]*>\s*\*?\d+\s*<\/sup>/gi, '')
    .replace(/<[^>]+>/g, ' ')
    .replace(/&nbsp;|&#160;/g, ' ')
    .replace(/&amp;/g, '&')
    .replace(/&lt;/g, '<')
    .replace(/&gt;/g, '>')
    .replace(/&quot;/g, '"')
    .replace(/&#39;|&apos;/g, "'")
    .replace(/\s+/g, ' ')
    .trim();
}

function walkLexWork(node, lang, out) {
  if (!node || typeof node !== 'object') return;
  if (node.type === 'article') {
    const rawNum = (node.number && node.number[lang]) || '';
    const artNum = cleanHtml(rawNum).replace(/^(?:Art\.?|§)\s*/i, '').trim();
    const parts = [];
    function collect(ch) {
      if (!ch || typeof ch !== 'object') return;
      if (ch.type === 'footnote' || ch.type === 'footnote_reference') return;
      const hc = ch.html_content && ch.html_content[lang];
      if (hc) {
        const t = cleanHtml(hc);
        if (t) parts.push(t);
      }
      if (Array.isArray(ch.children)) ch.children.forEach(collect);
    }
    if (Array.isArray(node.children)) node.children.forEach(collect);
    const text = parts.join(' ').replace(/\s+/g, ' ').trim();
    if (artNum && text.length >= 15 && !/^(?:\.{2,}|aufgehoben|abrog[ée]|abrogat[oi])$/i.test(text)) {
      out.set(artNum, text);
    }
    return;
  }
  if (Array.isArray(node.children)) {
    for (const ch of node.children) walkLexWork(ch, lang, out);
  }
}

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

  const chfRe = /(?:(?:CHF|Fr\.)\s*(\d+(?:['’\s]\d{3})*(?:[.,]\d+)?)|(\d+(?:['’\s]\d{3})*(?:[.,]\d+)?)\s*(?:(Million(?:en)?|Mio\.?|Milliarde(?:n)?|Mrd\.?|millions?|milliards?|milion[ei]|miliard[oi])\s*)?(?:Franken|francs?|franch[io]|CHF|Fr\.)(?![a-zA-Z]))/gi;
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
  while ((m = dayRe.exec(t)) !== null) { const v = cleanNum(m[1]); if (v !== null && v >= 2 && v <= 1000) out.days.push(v); }
  const wkRe = /\b(\d+)\s*(?:Wochen?|semaines?|settiman[ea])\b/gi;
  while ((m = wkRe.exec(t)) !== null) { const v = cleanNum(m[1]); if (v !== null && v >= 2 && v <= 200) out.weeks.push(v); }
  const moRe = /\b(\d+)\s*(?:Monat(?:en?|e)?|mois|mes[ei])\b/gi;
  while ((m = moRe.exec(t)) !== null) { const v = cleanNum(m[1]); if (v !== null && v >= 2 && v <= 240) out.months.push(v); }
  const yrRe = /\b(\d+)\s*(?:Jahr(?:en?|e)?|ans?|ann[ée]es?|ann[io])\b/gi;
  while ((m = yrRe.exec(t)) !== null) { const v = cleanNum(m[1]); if (v !== null && v >= 2 && v <= 200) out.years.push(v); }
  const pctRe = /\b(\d+(?:[.,]\d+)?)\s*(?:%|Prozent(?:en?)?|pour\s*cent|per\s*cento)\b/gi;
  while ((m = pctRe.exec(t)) !== null) { const v = cleanNum(m[1]); if (v !== null && v > 0 && v <= 100) out.pct.push(v); }

  for (const k of Object.keys(out)) out[k].sort((a, b) => a - b);
  return out;
}

async function fetchJson(url, timeoutMs = 15000) {
  for (let i = 0; i < 3; i++) {
    const ctrl = new AbortController();
    const timer = setTimeout(() => ctrl.abort(), timeoutMs);
    try {
      const r = await fetch(url, { headers: HEADERS, signal: ctrl.signal });
      clearTimeout(timer);
      if (r.ok) return await r.json();
      if (r.status === 404 || r.status === 410 || r.status === 403) return null;
    } catch {
      clearTimeout(timer);
    }
    await new Promise(res => setTimeout(res, 500 * (i + 1)));
  }
  return null;
}

async function scanCanton(cfg) {
  const [l1, l2] = cfg.langs;
  const idxUrl = `https://${cfg.host}/api/${l1}/texts_of_law/lightweight_index`;
  console.log(`[${cfg.code}] Fetching index from ${cfg.host}...`);
  const idx = await fetchJson(idxUrl, 20000);
  if (!idx) {
    console.log(`[${cfg.code}] FAILED to reach ${cfg.host}`);
    return { canton: cfg.code, reachable: false, actsScanned: 0, articlesScanned: 0, candidates: [] };
  }
  const srs = [];
  const seen = new Set();
  for (const items of Object.values(idx)) {
    if (!Array.isArray(items)) continue;
    for (const it of items) {
      const sr = String(it.systematic_number || '').trim();
      if (sr && !seen.has(sr)) { seen.add(sr); srs.push(sr); }
    }
  }
  console.log(`[${cfg.code}] Found ${srs.length} active acts. Scanning ${l1.toUpperCase()}/${l2.toUpperCase()}...`);

  let actsScanned = 0;
  let articlesScanned = 0;
  const candidates = [];
  let cursor = 0;
  const CONC = 10;

  async function worker() {
    while (cursor < srs.length) {
      const sr = srs[cursor++];
      const [j1, j2] = await Promise.all([
        fetchJson(`https://${cfg.host}/api/${l1}/texts_of_law/${encodeURIComponent(sr)}/show_as_json`),
        fetchJson(`https://${cfg.host}/api/${l2}/texts_of_law/${encodeURIComponent(sr)}/show_as_json`),
      ]);
      if (!j1?.text_of_law || !j2?.text_of_law) continue;
      const sv1 = j1.text_of_law.selected_version || j1.text_of_law.current_version;
      const sv2 = j2.text_of_law.selected_version || j2.text_of_law.current_version;
      if (!sv1?.json_content?.document?.content || !sv2?.json_content?.document?.content) continue;
      // Ensure same version date
      if (sv1.version_active_since && sv2.version_active_since && sv1.version_active_since !== sv2.version_active_since) continue;

      actsScanned++;
      const a1 = new Map(), a2 = new Map();
      walkLexWork(sv1.json_content.document.content, l1, a1);
      walkLexWork(sv2.json_content.document.content, l2, a2);

      const title = (j1.text_of_law.title && (j1.text_of_law.title[l1] || j1.text_of_law.title[l2])) || sr;

      for (const [artNum, t1] of a1.entries()) {
        const t2 = a2.get(artNum);
        if (!t2) continue;
        articlesScanned++;

        const n1 = normalizeText(t1);
        const n2 = normalizeText(t2);
        const m1 = extractMetrics(n1);
        const m2 = extractMetrics(n2);

        for (const cat of ['chf', 'days', 'weeks', 'months', 'years', 'pct']) {
          if (!m1[cat].length || m1[cat].length !== m2[cat].length) continue;
          const k1 = m1[cat].join(','), k2 = m2[cat].join(',');
          if (k1 === k2) continue;

          // Filter elided-unit cases where differing values already appear literally in the other text
          const diff1 = m1[cat].filter(v => !m2[cat].includes(v));
          const diff2 = m2[cat].filter(v => !m1[cat].includes(v));
          const inOther1 = diff1.length > 0 && diff1.every(v => new RegExp(`(?<!\\d)${String(v).replace('.', '[.,]')}(?!\\d)`).test(n2));
          const inOther2 = diff2.length > 0 && diff2.every(v => new RegExp(`(?<!\\d)${String(v).replace('.', '[.,]')}(?!\\d)`).test(n1));
          if (inOther1 && inOther2) continue;

          candidates.push({
            canton: cfg.code,
            sr,
            title,
            artNum,
            date: sv1.version_active_since || '',
            category: cat,
            langs: [l1, l2],
            values: { [l1]: m1[cat], [l2]: m2[cat] },
            url1: `https://${cfg.host}/app/${l1}/texts_of_law/${sr}`,
            url2: `https://${cfg.host}/app/${l2}/texts_of_law/${sr}`,
            texts: { [l1]: t1, [l2]: t2 },
          });
        }
      }
    }
  }

  await Promise.all(Array.from({ length: CONC }, () => worker()));
  console.log(`[${cfg.code}] Done: ${actsScanned} synced JSON acts, ${articlesScanned} bilingual articles, ${candidates.length} candidates.`);
  return { canton: cfg.code, reachable: true, actsScanned, articlesScanned, candidates };
}

async function main() {
  const results = await Promise.all(CANTONS.map(scanCanton));
  const outPath = path.join(SCRATCH, 'v2_cantons_bilingual_numeric.json');
  fs.writeFileSync(outPath, JSON.stringify(results, null, 2));
  console.log('\n=== SUMMARY ===');
  for (const r of results) {
    console.log(`${r.canton}: reachable=${r.reachable} acts=${r.actsScanned} articles=${r.articlesScanned} candidates=${r.candidates.length}`);
    for (const c of r.candidates.slice(0, 15)) {
      console.log(`  ${c.canton} ${c.sr} Art. ${c.artNum} [${c.category}] -> ${JSON.stringify(c.values)}`);
    }
  }
}

main().catch(e => { console.error(e); process.exit(1); });
