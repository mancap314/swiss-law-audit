import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BASE = 'https://swisstaxcalculator.estv.admin.ch/delegate/ost-integration/v1/lg-proxy/operation/c3b67379_ESTV';
const HEADERS = { 'Content-Type': 'application/json', 'Accept': 'application/json', 'User-Agent': 'SwissLawAudit/3.0' };

const SINGLE_BRACKETS = [
  [15200, 0, 77], [33200, 13860, 88], [43500, 22920, 264], [58000, 61200, 297],
  [76200, 115250, 594], [82100, 150295, 660], [108900, 327175, 880],
  [141500, 614055, 1100], [185100, 1093655, 1320], [793900, 9129815, 1185], [794000, 9131000, 1150],
];
const MARRIED_BRACKETS = [
  [29700, 0, 100], [53400, 23700, 200], [61300, 39500, 300], [79100, 92900, 400],
  [94900, 156100, 500], [108700, 225100, 600], [120600, 296500, 700], [130500, 365800, 800],
  [138400, 429000, 900], [144300, 482100, 1000], [148300, 522100, 1100], [150400, 545200, 1200],
  [152400, 569200, 1300], [941300, 10824900, 1200], [941400, 10826100, 1150],
];

function evalTariff(inc, brackets) {
  let acc = 0;
  for (const [t, b, r] of brackets) if (inc >= t) acc = b + Math.floor((inc - t) / 100) * r;
  return acc;
}
function leanFedTaxChf(taxableFed, useMarriedTariff, numChildren) {
  const raw = evalTariff(taxableFed, useMarriedTariff ? MARRIED_BRACKETS : SINGLE_BRACKETS);
  const afterCredit = Math.max(0, raw - numChildren * 26300);
  const finalRp = afterCredit < 2500 ? 0 : afterCredit;
  return { exactChf: finalRp / 100, roundedChf: Math.round(finalRp / 100) };
}

async function queryEstv({ rel, rev1, rev2 = 0, kids = [], revType1 = 1, revType2 = 0 }) {
  const payload = {
    SimKey: null,
    TaxYear: 2026,
    TaxLocationID: 800000000,
    Relationship: rel, // 1=Single, 2=Married
    Confession1: 5,
    Confession2: rel === 2 ? 5 : 0,
    Children: kids.map(age => ({ Age: age })),
    Age1: 35,
    Age2: rel === 2 ? 35 : 0,
    RevenueType1: revType1,
    Revenue1: rev1,
    RevenueType2: rev2 > 0 ? (revType2 || 1) : 0,
    Revenue2: rev2,
    Fortune: 0,
    Budget: [],
  };
  const r = await fetch(`${BASE}/API_calculateDetailedTaxes`, {
    method: 'POST', headers: HEADERS, body: JSON.stringify(payload),
  });
  const j = await r.json();
  return j.response;
}

const CASES = [
  { name: 'Single low-income below CHF 25 cliff', rel: 1, rev1: 23000 },
  { name: 'Single low-income just above CHF 25 cliff', rel: 1, rev1: 26000 },
  { name: 'Single near 43,500 rounding boundary', rel: 1, rev1: 55000 },
  { name: 'Single near 76,200 rounding boundary', rel: 1, rev1: 90000 },
  { name: 'Single near 82,100 rounding boundary', rel: 1, rev1: 97000 },
  { name: 'Single mid-income (100k gross)', rel: 1, rev1: 100000 },
  { name: 'Single high-income (250k gross)', rel: 1, rev1: 250000 },
  { name: 'Single top bracket inversion (900k gross)', rel: 1, rev1: 900000 },
  { name: 'Single ultra-high (2M gross, 11.5% cap)', rel: 1, rev1: 2000000 },
  { name: 'Single parent 1 child (100k gross)', rel: 1, rev1: 100000, kids: [8] },
  { name: 'Single parent 2 children (120k gross)', rel: 1, rev1: 120000, kids: [6, 10] },
  { name: 'Married low-income below CHF 25 cliff', rel: 2, rev1: 42000 },
  { name: 'Married low-income above CHF 25 cliff', rel: 2, rev1: 48000 },
  { name: 'Married dual-earner < 8,600 edge case (200k + 1k)', rel: 2, rev1: 200000, rev2: 1000 },
  { name: 'Married dual-earner (200k + 5k)', rel: 2, rev1: 200000, rev2: 5000 },
  { name: 'Married equal split (100k + 100k)', rel: 2, rev1: 100000, rev2: 100000 },
  { name: 'Married equal split peak penalty (200k + 200k)', rel: 2, rev1: 200000, rev2: 200000 },
  { name: 'Married single earner (200k + 0)', rel: 2, rev1: 200000, rev2: 0 },
  { name: 'Married 2 children (150k + 80k)', rel: 2, rev1: 150000, rev2: 80000, kids: [5, 9] },
  { name: 'Married top bracket inversion (1.2M + 0)', rel: 2, rev1: 1200000, rev2: 0 },
];

const results = [];
let exactMatches = 0;
let diffCount = 0;

for (const c of CASES) {
  const res = await queryEstv(c);
  const taxableFed = res.TaxableIncomeFed;
  const estvFed = res.IncomeTaxFed;
  const useMarried = c.rel === 2 || (c.kids && c.kids.length > 0);
  const lean = leanFedTaxChf(taxableFed, useMarried, (c.kids || []).length);
  const diff = estvFed - lean.roundedChf;
  const ok = Math.abs(diff) <= 1; // ESTV rounds to integer CHF
  if (diff === 0) exactMatches++;
  if (!ok) diffCount++;
  results.push({
    case: c.name,
    taxableIncomeFed: taxableFed,
    estvFedTaxChf: estvFed,
    leanExactChf: lean.exactChf,
    leanRoundedChf: lean.roundedChf,
    diffChf: diff,
  });
  console.log(`${diff === 0 ? 'MATCH' : (ok ? 'ROUND' : 'DIFF ')} | ${c.name.padEnd(46)} | taxable=${String(taxableFed).padStart(7)} | ESTV=${String(estvFed).padStart(6)} | Lean=${lean.exactChf.toFixed(2).padStart(9)} | diff=${diff}`);
}

// Check specifically how ESTV handled dual-earner (200k + 1k) vs (200k + 0)
const r200_0 = results.find(r => r.case.includes('200k + 0'));
const r200_1k = results.find(r => r.case.includes('200k + 1k'));
const r200_5k = results.find(r => r.case.includes('200k + 5k'));
console.log('\nDual-earner Art. 33 Abs. 2 behavior on ESTV:');
console.log('  200k + 0  -> TaxableIncomeFed =', r200_0.taxableIncomeFed, 'FedTax =', r200_0.estvFedTaxChf);
console.log('  200k + 1k -> TaxableIncomeFed =', r200_1k.taxableIncomeFed, 'FedTax =', r200_1k.estvFedTaxChf, '(delta taxable =', r200_1k.taxableIncomeFed - r200_0.taxableIncomeFed, ')');
console.log('  200k + 5k -> TaxableIncomeFed =', r200_5k.taxableIncomeFed, 'FedTax =', r200_5k.estvFedTaxChf, '(delta taxable =', r200_5k.taxableIncomeFed - r200_0.taxableIncomeFed, ')');

fs.writeFileSync(path.join(DIR, 'data/estv_differential_2026.json'), JSON.stringify({
  testedCases: results.length,
  exactMatches,
  diffsGt1Chf: diffCount,
  results,
}, null, 2));
console.log(`\nSummary: ${exactMatches}/${results.length} exact CHF matches, ${diffCount} discrepancies > 1 CHF.`);
