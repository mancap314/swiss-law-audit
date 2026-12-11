import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');

function evalElg({ married, isAhv = true, region = 1, actualRent, kvg = 6000, pension, earned = 0, liquid, home = 0 }) {
  const thr = married ? 200000 : 100000;
  if (liquid >= thr) return { eligible: false, expenses: 0, income: 0, el: 0 };
  const living = married ? 31005 : 20670;
  const rSingle = region === 1 ? 18900 : (region === 2 ? 18300 : 16680);
  const r2nd = region === 3 ? 3480 : 3420;
  const rentCap = married ? rSingle + r2nd : rSingle;
  const expenses = living + Math.min(actualRent, rentCap) + kvg;

  const earnEx = married ? 1950 : 1300;
  const cEarn = Math.floor(Math.max(0, earned - earnEx) * 2 / 3);
  const cHome = Math.max(0, home - 112500);
  const assetEx = married ? 50000 : 30000;
  const excessW = Math.max(0, liquid + cHome - assetEx);
  const assetCons = Math.floor(excessW / (isAhv ? 10 : 15));
  const income = pension + cEarn + assetCons;

  if (expenses <= income) return { eligible: true, expenses, income, el: 0 };
  const gap = expenses - income;
  const minEl = Math.floor(kvg * 60 / 100);
  return { eligible: true, expenses, income, el: Math.max(gap, minEl) };
}

const scenarios = {
  wealthCliffSingle: {
    at99999: evalElg({ married: false, actualRent: 18900, kvg: 6000, pension: 21000, liquid: 99999 }),
    at100000: evalElg({ married: false, actualRent: 18900, kvg: 6000, pension: 21000, liquid: 100000 }),
  },
  wealthCliffMarried: {
    at199999: evalElg({ married: true, actualRent: 22320, kvg: 12000, pension: 32000, liquid: 199999 }),
    at200000: evalElg({ married: true, actualRent: 22320, kvg: 12000, pension: 32000, liquid: 200000 }),
  },
  homeownerVsRenterParadox: {
    homeowner550kTotalWealth: evalElg({ married: false, actualRent: 0, kvg: 6000, pension: 21000, liquid: 50000, home: 500000 }),
    homeownerWithRentLike500k: evalElg({ married: false, actualRent: 18900, kvg: 6000, pension: 21000, liquid: 50000, home: 500000 }),
    renter100kTotalWealth: evalElg({ married: false, actualRent: 18900, kvg: 6000, pension: 21000, liquid: 100000, home: 0 }),
  },
  minimumElPovertyTrap: {
    at45569: evalElg({ married: false, actualRent: 18900, kvg: 6000, pension: 45569, liquid: 0 }),
    at45570: evalElg({ married: false, actualRent: 18900, kvg: 6000, pension: 45570, liquid: 0 }),
  },
};

fs.mkdirSync(path.join(DIR, 'data'), { recursive: true });
fs.writeFileSync(path.join(DIR, 'data/elg_analysis_2026.json'), JSON.stringify(scenarios, null, 2));
console.log(JSON.stringify(scenarios, null, 2));
