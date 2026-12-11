import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

const SINGLE_BRACKETS = [
  [15200,   0,        77],
  [33200,   13860,    88],
  [43500,   22920,    264],
  [58000,   61200,    297],
  [76200,   115250,   594],
  [82100,   150295,   660],
  [108900,  327175,   880],
  [141500,  614055,   1100],
  [185100,  1093655,  1320],
  [793900,  9129815,  1185],
  [794000,  9131000,  1150],
];

const MARRIED_BRACKETS = [
  [29700,   0,        100],
  [53400,   23700,    200],
  [61300,   39500,    300],
  [79100,   92900,    400],
  [94900,   156100,   500],
  [108700,  225100,   600],
  [120600,  296500,   700],
  [130500,  365800,   800],
  [138400,  429000,   900],
  [144300,  482100,   1000],
  [148300,  522100,   1100],
  [150400,  545200,   1200],
  [152400,  569200,   1300],
  [941300,  10824900, 1200],
  [941400,  10826100, 1150],
];

function evalTariff(income, brackets) {
  let acc = 0;
  for (const [thr, base, rate] of brackets) {
    if (income >= thr) {
      acc = base + Math.floor((income - thr) / 100) * rate;
    }
  }
  return acc;
}

const singleTaxRp = inc => { const t = evalTariff(inc, SINGLE_BRACKETS); return t < 2500 ? 0 : t; };
const marriedTaxRp = (inc, kids = 0) => { const t = Math.max(0, evalTariff(inc, MARRIED_BRACKETS) - kids * 26300); return t < 2500 ? 0 : t; };

function dualEarnerCapped(a, b) {
  if (a === 0 || b === 0) return 0;
  const lo = Math.min(a, b);
  const raw = Math.min(14100, Math.max(8600, Math.floor(lo / 2)));
  return Math.min(lo, raw);
}

function unmarriedTax(a, b) {
  return singleTaxRp(Math.max(0, a - 1800)) + singleTaxRp(Math.max(0, b - 1800));
}

function marriedTax(a, b) {
  const ded = 3700 + 2800 + dualEarnerCapped(a, b);
  return marriedTaxRp(Math.max(0, a + b - ded), 0);
}

// 1. Check exact bracket boundary continuity
function checkDiscontinuities(name, brackets) {
  const issues = [];
  for (let i = 0; i < brackets.length - 1; i++) {
    const [t0, b0, r0] = brackets[i];
    const [t1, b1] = brackets[i + 1];
    const projected = b0 + Math.floor((t1 - t0) / 100) * r0;
    if (projected !== b1) {
      issues.push({ tariff: name, thresholdChf: t1, projectedRp: projected, statutoryRp: b1, diffRp: b1 - projected });
    }
  }
  return issues;
}

const discontinuities = [
  ...checkDiscontinuities('Art. 36 Abs. 1 (Single)', SINGLE_BRACKETS),
  ...checkDiscontinuities('Art. 36 Abs. 2 (Married)', MARRIED_BRACKETS),
];

// 2. Exhaustive monotonicity, constitutional cap (11.5%), and marginal cliff check (0 .. 2,000,000 CHF in 100 CHF steps)
let maxSingleAvgRate = 0, maxMarriedAvgRate = 0;
let singleViolations115 = 0, marriedViolations115 = 0;
let singleMonotonic = true, marriedMonotonic = true;
const cliffs = [];

for (let inc = 100; inc <= 2000000; inc += 100) {
  const s0 = singleTaxRp(inc - 100), s1 = singleTaxRp(inc);
  const m0 = marriedTaxRp(inc - 100), m1 = marriedTaxRp(inc);
  if (s1 < s0) singleMonotonic = false;
  if (m1 < m0) marriedMonotonic = false;
  if (s1 * 10 > inc * 115) singleViolations115++;
  if (m1 * 10 > inc * 115) marriedViolations115++;
  maxSingleAvgRate = Math.max(maxSingleAvgRate, s1 / (inc * 100));
  maxMarriedAvgRate = Math.max(maxMarriedAvgRate, m1 / (inc * 100));
  if (s1 - s0 > 1320) cliffs.push({ tariff: 'Single', incomeChf: inc, deltaTaxChf: (s1 - s0) / 100, marginalRatePct: (s1 - s0) / 100 });
  if (m1 - m0 > 1300) cliffs.push({ tariff: 'Married', incomeChf: inc, deltaTaxChf: (m1 - m0) / 100, marginalRatePct: (m1 - m0) / 100 });
}

// 3. Marriage Penalty / Bonus table across common Swiss household incomes (equal 50/50 vs single-earner 100/0)
const marriageTable = [];
for (const total of [60000, 100000, 150000, 200000, 250000, 300000, 400000, 500000, 1000000]) {
  const eqUnm = unmarriedTax(total / 2, total / 2) / 100;
  const eqMar = marriedTax(total / 2, total / 2) / 100;
  const sglUnm = unmarriedTax(total, 0) / 100;
  const sglMar = marriedTax(total, 0) / 100;
  marriageTable.push({
    totalIncomeChf: total,
    equalSplit50_50: { unmarriedChf: eqUnm, marriedChf: eqMar, penaltyChf: Math.round((eqMar - eqUnm) * 100) / 100 },
    singleEarner100_0: { unmarriedChf: sglUnm, marriedChf: sglMar, penaltyChf: Math.round((sglMar - sglUnm) * 100) / 100 },
  });
}

// Find exact peak marriage penalty for 50/50 split (0 .. 1,500,000 in 1,000 steps)
let peakPenalty = { totalChf: 0, penaltyChf: -Infinity };
let peakBonus = { totalChf: 0, bonusChf: -Infinity };
for (let total = 20000; total <= 1500000; total += 1000) {
  const pen = (marriedTax(total / 2, total / 2) - unmarriedTax(total / 2, total / 2)) / 100;
  if (pen > peakPenalty.penaltyChf) peakPenalty = { totalChf: total, penaltyChf: Math.round(pen * 100) / 100 };
  const bon = (unmarriedTax(total, 0) - marriedTax(total, 0)) / 100;
  if (bon > peakBonus.bonusChf) peakBonus = { totalChf: total, bonusChf: Math.round(bon * 100) / 100 };
}

const report = {
  law: 'SR 642.11 (DBG, Art. 16-36) + SR 642.119.2 (VKalP 2026)',
  discontinuities,
  cliffs,
  monotonicity: { single: singleMonotonic, married: marriedMonotonic },
  constitutionalCap11_5Pct: {
    singleViolations: singleViolations115,
    marriedViolations: marriedViolations115,
    maxSingleAvgPct: Math.round(maxSingleAvgRate * 10000) / 100,
    maxMarriedAvgPct: Math.round(maxMarriedAvgRate * 10000) / 100,
  },
  peakMarriagePenalty50_50: peakPenalty,
  peakMarriageBonus100_0: peakBonus,
  marriageTable,
};

fs.mkdirSync(path.join(DIR, 'data'), { recursive: true });
fs.writeFileSync(path.join(DIR, 'data/dbg_analysis_2026.json'), JSON.stringify(report, null, 2));

console.log('=== 2026 DBG FORMAL PROPERTY CHECK SUMMARY ===');
console.log('Bracket rounding discontinuities:', discontinuities);
console.log('Marginal tax cliffs (>13.2%):', cliffs);
console.log('Monotonicity (0..2M CHF):', report.monotonicity);
console.log('Constitutional 11.5% cap (Art. 128 BV):', report.constitutionalCap11_5Pct);
console.log('Peak 50/50 Marriage Penalty:', peakPenalty);
console.log('Peak 100/0 Marriage Bonus:', peakBonus);
console.log('\nMarriage Penalty/Bonus Table (CHF):');
for (const r of marriageTable) {
  console.log(`  Total ${String(r.totalIncomeChf).padStart(7)}: 50/50 delta=${r.equalSplit50_50.penaltyChf >= 0 ? '+' : ''}${r.equalSplit50_50.penaltyChf.toFixed(2)} | 100/0 delta=${r.singleEarner100_0.penaltyChf >= 0 ? '+' : ''}${r.singleEarner100_0.penaltyChf.toFixed(2)}`);
}
