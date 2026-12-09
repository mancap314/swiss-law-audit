import SwissLawAudit
open SwissLawAudit

theorem proof_CH00201 : verifyFinding (.repeatedWord ⟨"CH00201", "vom", "vom"⟩) = true := by decide
theorem proof_CH00202 : verifyFinding (.repeatedWord ⟨"CH00202", "contrôle", "contrôle"⟩) = true := by decide
theorem proof_CH00203 : verifyFinding (.repeatedWord ⟨"CH00203", "lesquelles", "lesquelles"⟩) = true := by decide
theorem proof_CH00204 : verifyFinding (.repeatedWord ⟨"CH00204", "einem", "einem"⟩) = true := by decide
theorem proof_CH00205 : verifyFinding (.repeatedWord ⟨"CH00205", "holz", "holz"⟩) = true := by decide
theorem proof_CH00206 : verifyFinding (.repeatedWord ⟨"CH00206", "de", "de"⟩) = true := by decide
theorem proof_CH00207 : verifyFinding (.repeatedWord ⟨"CH00207", "il", "il"⟩) = true := by decide
theorem proof_CH00208 : verifyFinding (.repeatedWord ⟨"CH00208", "pas", "pas"⟩) = true := by decide
theorem proof_CH00209 : verifyFinding (.repeatedWord ⟨"CH00209", "può", "può"⟩) = true := by decide
theorem proof_CH00210 : verifyFinding (.repeatedWord ⟨"CH00210", "banca", "banca"⟩) = true := by decide
theorem proof_CH00211 : verifyFinding (.repeatedWord ⟨"CH00211", "la", "la"⟩) = true := by decide
theorem proof_CH00212 : verifyFinding (.repeatedWord ⟨"CH00212", "gemeinden", "gemeinden"⟩) = true := by decide
theorem proof_CH00213 : verifyFinding (.brokenRef ⟨"CH00213", "AR:833.22", "Art./§ 12", "CH SR 832.312.11", none, (.repealed ⟨2007, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00214 : verifyFinding (.brokenRef ⟨"CH00214", "AR:833.22", "Art./§ 14", "CH SR 832.312.11", none, (.repealed ⟨2007, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00215 : verifyFinding (.brokenRef ⟨"CH00215", "BE:141.113", "Art./§ 10", "CH SR 161.5", none, (.repealed ⟨2015, 11, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00216 : verifyFinding (.brokenRef ⟨"CH00216", "BE:169.112", "Art./§ 42a", "CH SR 943.033", none, (.repealed ⟨2018, 2, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00217 : verifyFinding (.brokenRef ⟨"CH00217", "BE:215.341", "Art./§ 2", "CH SR 211.432.27", none, (.repealed ⟨2023, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00218 : verifyFinding (.brokenRef ⟨"CH00218", "BE:271.1", "Art./§ 85", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00219 : verifyFinding (.brokenRef ⟨"CH00219", "BE:271.1", "Art./§ 85", "CH SR 741.031", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00220 : verifyFinding (.brokenRef ⟨"CH00220", "BE:439.18-1", "Art./§ 3", "CH SR 414.71", none, (.repealed ⟨2015, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00221 : verifyFinding (.brokenRef ⟨"CH00221", "BE:439.32-1", "Art./§ 2", "CH SR 414.71", none, (.repealed ⟨2015, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00222 : verifyFinding (.brokenRef ⟨"CH00222", "BE:439.32-2", "Art./§ 1", "CH SR 414.71", none, (.repealed ⟨2015, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00223 : verifyFinding (.brokenRef ⟨"CH00223", "BE:669.11", "Art./§ 2", "CH SR 671.1", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00224 : verifyFinding (.brokenRef ⟨"CH00224", "BE:731.2-1", "Art./§ 65", "CH SR 172.056.111", none, (.repealed ⟨2021, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00225 : verifyFinding (.brokenRef ⟨"CH00225", "BE:763.1-1", "Art./§ 5", "CH SR 172.011.1", none, (.repealed ⟨2001, 2, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00226 : verifyFinding (.brokenRef ⟨"CH00226", "BE:815.122", "Art./§ 13", "CH SR 818.101.24", none, (.repealed ⟨2020, 6, 22⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00227 : verifyFinding (.brokenRef ⟨"CH00227", "BE:815.122", "Art./§ 13", "CH SR 818.102.2", none, .repealedUndated, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00228 : verifyFinding (.brokenRef ⟨"CH00228", "BE:910.1", "Art./§ 1", "CH SR 914.1", none, (.repealed ⟨1999, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00229 : verifyFinding (.brokenRef ⟨"CH00229", "BE:910.1", "Art./§ 1", "CH SR 916.350.1", none, (.repealed ⟨2009, 5, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00230 : verifyFinding (.brokenRef ⟨"CH00230", "BE:910.112", "Art./§ 42", "CH SR 916.205.1", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00231 : verifyFinding (.brokenRef ⟨"CH00231", "BE:916.141.1", "Art./§ 2", "CH SR 916.140.1", none, (.repealed ⟨2025, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00232 : verifyFinding (.brokenRef ⟨"CH00232", "BS:953.100", "Art./§ 19", "CH SR 742.221", none, (.repealed ⟨2025, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00233 : verifyFinding (.brokenRef ⟨"CH00233", "FR:122.91.3", "Art./§ 65", "CH SR 172.056.111", none, (.repealed ⟨2021, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00234 : verifyFinding (.brokenRef ⟨"CH00234", "GR:150.100", "Art./§ 3", "CH SR 161.5", none, (.repealed ⟨2015, 11, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00235 : verifyFinding (.brokenRef ⟨"CH00235", "GR:350.100", "Art./§ 46", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00236 : verifyFinding (.brokenRef ⟨"CH00236", "GR:496.100", "Art./§ 36", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00237 : verifyFinding (.brokenRef ⟨"CH00237", "GR:496.100", "Art./§ 36", "CH SR 741.031", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00238 : verifyFinding (.brokenRef ⟨"CH00238", "GR:500.000", "Art./§ 66", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00239 : verifyFinding (.brokenRef ⟨"CH00239", "GR:618.100", "Art./§ 5a", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00240 : verifyFinding (.brokenRef ⟨"CH00240", "GR:720.000", "Art./§ 187", "CH SR 823.33", none, (.repealed ⟨2016, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00241 : verifyFinding (.brokenRef ⟨"CH00241", "GR:740.030", "Art./§ 8", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00242 : verifyFinding (.brokenRef ⟨"CH00242", "GR:740.030", "Art./§ 8", "CH SR 741.031", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00243 : verifyFinding (.brokenRef ⟨"CH00243", "GR:760.160", "Art./§ 9", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00244 : verifyFinding (.brokenRef ⟨"CH00244", "GR:760.160", "Art./§ 9", "CH SR 741.031", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00245 : verifyFinding (.brokenRef ⟨"CH00245", "GR:803.200", "Art./§ 40", "CH SR 721.10", none, (.repealed ⟨2013, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00246 : verifyFinding (.brokenRef ⟨"CH00246", "GR:803.510", "Art./§ 22", "CH SR 172.056.4", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00247 : verifyFinding (.brokenRef ⟨"CH00247", "GR:803.710", "Art./§ 65", "CH SR 172.056.111", none, (.repealed ⟨2021, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00248 : verifyFinding (.brokenRef ⟨"CH00248", "GR:820.100", "Art./§ 56", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00249 : verifyFinding (.brokenRef ⟨"CH00249", "GR:877.110", "Art./§ 11", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00250 : verifyFinding (.brokenRef ⟨"CH00250", "GR:877.110", "Art./§ 11", "CH SR 741.031", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00251 : verifyFinding (.brokenRef ⟨"CH00251", "GR:920.100", "Art./§ 62", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00252 : verifyFinding (.brokenRef ⟨"CH00252", "GR:935.300", "Art./§ 8", "CH SR 941.281", none, (.repealed ⟨2013, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00253 : verifyFinding (.brokenRef ⟨"CH00253", "GR:950.000", "Art./§ 1", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00254 : verifyFinding (.brokenRef ⟨"CH00254", "GR:950.000", "Art./§ 1", "CH SR 741.031", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00255 : verifyFinding (.brokenRef ⟨"CH00255", "JU:174.01", "Art./§ 65", "CH SR 172.056.111", none, (.repealed ⟨2021, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00256 : verifyFinding (.brokenRef ⟨"CH00256", "JU:212.121", "Art./§ 24", "CH SR 211.112.1", none, (.repealed ⟨2005, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00257 : verifyFinding (.brokenRef ⟨"CH00257", "JU:215.341.11", "Art./§ 67", "CH SR 431.012.1", none, (.repealed ⟨2025, 6, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00258 : verifyFinding (.brokenRef ⟨"CH00258", "JU:221.211", "Art./§ 19", "CH SR 221.121.1", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00259 : verifyFinding (.brokenRef ⟨"CH00259", "JU:410.111", "Art./§ 286", "CH SR 831.232.41", none, (.repealed ⟨2008, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00260 : verifyFinding (.brokenRef ⟨"CH00260", "JU:410.113", "Art./§ 11", "CH SR 744.11", none, (.repealed ⟨2010, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00261 : verifyFinding (.brokenRef ⟨"CH00261", "JU:412.311.1", "Art./§ 44", "CH SR 413.16", none, .repealedUndated, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00262 : verifyFinding (.brokenRef ⟨"CH00262", "JU:412.351", "Art./§ 20", "CH SR 413.16", none, .repealedUndated, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00263 : verifyFinding (.brokenRef ⟨"CH00263", "JU:413.255", "Art./§ 46", "CH SR 412.101.243", none, .repealedUndated, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00264 : verifyFinding (.brokenRef ⟨"CH00264", "JU:414.72", "Art./§ 23", "CH SR 413.21", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00265 : verifyFinding (.brokenRef ⟨"CH00265", "JU:521.1", "Art./§ 47", "CH SR 520.112", none, (.repealed ⟨2021, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00266 : verifyFinding (.brokenRef ⟨"CH00266", "JU:556.1", "Art./§ 24", "CH SR 211.112.1", none, (.repealed ⟨2005, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00267 : verifyFinding (.brokenRef ⟨"CH00267", "JU:641.543.1", "Art./§ 41", "CH SR 211.412.123", none, (.repealed ⟨1994, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00268 : verifyFinding (.brokenRef ⟨"CH00268", "JU:649.11", "Art./§ 5", "CH SR 671.1", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00269 : verifyFinding (.brokenRef ⟨"CH00269", "JU:732.1", "Art./§ 2", "CH SR 732.0", none, (.repealed ⟨2005, 2, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00270 : verifyFinding (.brokenRef ⟨"CH00270", "JU:732.1", "Art./§ 2", "CH SR 732.01", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00271 : verifyFinding (.brokenRef ⟨"CH00271", "JU:742.92", "Art./§ 7", "CH SR 742.40", none, (.repealed ⟨2010, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00272 : verifyFinding (.brokenRef ⟨"CH00272", "JU:744.12", "Art./§ 20", "CH SR 744.11", none, (.repealed ⟨2010, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00273 : verifyFinding (.brokenRef ⟨"CH00273", "JU:744.12", "Art./§ 20", "CH SR 742.101.1", none, (.repealed ⟨2010, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00274 : verifyFinding (.brokenRef ⟨"CH00274", "JU:810.01", "Art./§ 79", "CH SR 501.31", none, (.repealed ⟨2025, 5, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00275 : verifyFinding (.brokenRef ⟨"CH00275", "JU:810.01", "Art./§ 79", "CH SR 501.32", none, (.repealed ⟨2005, 6, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00276 : verifyFinding (.brokenRef ⟨"CH00276", "JU:823.112", "Art./§ 7", "CH SR 837.100", none, (.repealed ⟨1983, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00277 : verifyFinding (.brokenRef ⟨"CH00277", "JU:832.25", "Art./§ 4", "CH SR 211.112.1", none, (.repealed ⟨2005, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00278 : verifyFinding (.brokenRef ⟨"CH00278", "JU:837.021", "Art./§ 15", "CH SR 823.21", none, (.repealed ⟨2008, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00279 : verifyFinding (.brokenRef ⟨"CH00279", "JU:837.022", "Art./§ 3", "CH SR 837.171", none, (.repealed ⟨2017, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00280 : verifyFinding (.brokenRef ⟨"CH00280", "JU:901.811", "Art./§ 14", "CH SR 951.261", none, (.repealed ⟨2020, 12, 19⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00281 : verifyFinding (.brokenRef ⟨"CH00281", "JU:916.413", "Art./§ 3", "CH SR 916.313", none, (.repealed ⟨1999, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00282 : verifyFinding (.brokenRef ⟨"CH00282", "JU:916.413", "Art./§ 3", "CH SR 916.313.1", none, (.repealed ⟨1999, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00283 : verifyFinding (.brokenRef ⟨"CH00283", "JU:916.450.1", "Art./§ 5", "CH SR 916.350", none, (.repealed ⟨1999, 5, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00284 : verifyFinding (.brokenRef ⟨"CH00284", "JU:917.32", "Art./§ 12", "CH SR 917.1", none, (.repealed ⟨1984, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00285 : verifyFinding (.brokenRef ⟨"CH00285", "JU:935.993.3", "Art./§ 12", "CH SR 817.641", none, (.repealed ⟨1995, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00286 : verifyFinding (.brokenRef ⟨"CH00286", "JU:942.1", "Art./§ 9", "CH SR 941.281", none, (.repealed ⟨2013, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00287 : verifyFinding (.brokenRef ⟨"CH00287", "JU:942.1", "Art./§ 9", "CH SR 942.201", none, (.repealed ⟨1976, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00288 : verifyFinding (.brokenRef ⟨"CH00288", "JU:942.1", "Art./§ 9", "CH SR 942.301", none, (.repealed ⟨1999, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00289 : verifyFinding (.brokenRef ⟨"CH00289", "JU:942.1", "Art./§ 9", "CH SR 942.211.3", none, (.repealed ⟨1976, 4, 20⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00290 : verifyFinding (.brokenRef ⟨"CH00290", "JU:942.1", "Art./§ 9", "CH SR 942.309", none, (.repealed ⟨1979, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00291 : verifyFinding (.brokenRef ⟨"CH00291", "JU:942.1", "Art./§ 9", "CH SR 942.30", none, (.repealed ⟨1999, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00292 : verifyFinding (.brokenRef ⟨"CH00292", "LU:352", "Art./§ 15", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00293 : verifyFinding (.brokenRef ⟨"CH00293", "LU:401", "Art./§ 3", "CH SR 411.9", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00294 : verifyFinding (.brokenRef ⟨"CH00294", "LU:660", "Art./§ 1", "CH SR 671.1", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00295 : verifyFinding (.brokenRef ⟨"CH00295", "LU:733a", "Art./§ 22", "CH SR 172.056.111", none, (.repealed ⟨2021, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00296 : verifyFinding (.brokenRef ⟨"CH00296", "LU:786", "Art./§ 1", "CH SR 743.22", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00297 : verifyFinding (.brokenRef ⟨"CH00297", "NE:166.10", "Art./§ 106", "CH SR 943.033", none, (.repealed ⟨2018, 2, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00298 : verifyFinding (.brokenRef ⟨"CH00298", "NE:212.120", "Art./§ 28", "CH SR 211.112.1", none, (.repealed ⟨2005, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00299 : verifyFinding (.brokenRef ⟨"CH00299", "NE:212.120.10", "Art./§ 32", "CH SR 211.112.1", none, (.repealed ⟨2005, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00300 : verifyFinding (.brokenRef ⟨"CH00300", "NE:215.111", "Art./§ 14", "CH SR 916.350", none, (.repealed ⟨1999, 5, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00301 : verifyFinding (.brokenRef ⟨"CH00301", "NE:215.420", "Art./§ 71", "CH SR 211.432.27", none, (.repealed ⟨2023, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00302 : verifyFinding (.brokenRef ⟨"CH00302", "NE:416.634.200", "Art./§ 9", "CH SR 134.11", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00303 : verifyFinding (.brokenRef ⟨"CH00303", "NE:416.651.0", "Art./§ 27", "CH SR 414.711.12", none, (.repealed ⟨2015, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00304 : verifyFinding (.brokenRef ⟨"CH00304", "NE:416.651.0", "Art./§ 27", "CH SR 414.712", none, (.repealed ⟨2015, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00305 : verifyFinding (.brokenRef ⟨"CH00305", "NE:416.68", "Art./§ 68", "CH SR 414.71", none, (.repealed ⟨2015, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00306 : verifyFinding (.brokenRef ⟨"CH00306", "NE:701.6", "Art./§ 26", "CH SR 901.1", none, (.repealed ⟨2008, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00307 : verifyFinding (.brokenRef ⟨"CH00307", "NE:720.10", "Art./§ 15", "CH SR 817.022.102", none, (.repealed ⟨2017, 5, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00308 : verifyFinding (.brokenRef ⟨"CH00308", "NE:720.11", "Art./§ 15", "CH SR 817.022.102", none, (.repealed ⟨2017, 5, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00309 : verifyFinding (.brokenRef ⟨"CH00309", "NE:720.12", "Art./§ 15", "CH SR 817.022.102", none, (.repealed ⟨2017, 5, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00310 : verifyFinding (.brokenRef ⟨"CH00310", "NE:764.3", "Art./§ 18", "CH SR 743.22", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00311 : verifyFinding (.brokenRef ⟨"CH00311", "NE:806.15", "Art./§ 5", "CH SR 817.025.21", none, (.repealed ⟨2017, 5, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00312 : verifyFinding (.brokenRef ⟨"CH00312", "NE:811.21", "Art./§ 8", "CH SR 822.22", none, (.repealed ⟨2025, 4, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00313 : verifyFinding (.brokenRef ⟨"CH00313", "NE:811.40", "Art./§ 15", "CH SR 823.21", none, (.repealed ⟨2008, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00314 : verifyFinding (.brokenRef ⟨"CH00314", "NE:813.31", "Art./§ 9", "CH SR 823.21", none, (.repealed ⟨2008, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00315 : verifyFinding (.brokenRef ⟨"CH00315", "NW:653.111", "Art./§ 4", "CH SR 743.22", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00316 : verifyFinding (.brokenRef ⟨"CH00316", "OW:752.52", "Art./§ 12", "CH SR 721.102", none, (.repealed ⟨2013, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00317 : verifyFinding (.brokenRef ⟨"CH00317", "OW:752.53", "Art./§ 10", "CH SR 721.102", none, (.repealed ⟨2013, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00318 : verifyFinding (.brokenRef ⟨"CH00318", "OW:816.2", "Art./§ 16", "CH SR 916.404", none, (.repealed ⟨2012, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00319 : verifyFinding (.brokenRef ⟨"CH00319", "OW:975.61", "Art./§ 12", "CH SR 172.056.5", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00320 : verifyFinding (.brokenRef ⟨"CH00320", "OW:975.61", "Art./§ 22", "CH SR 172.056.5", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00321 : verifyFinding (.brokenRef ⟨"CH00321", "OW:975.61", "Art./§ 22", "CH SR 172.056.4", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00322 : verifyFinding (.brokenRef ⟨"CH00322", "SG:712.11", "Art./§ 4", "CH SR 743.22", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00323 : verifyFinding (.brokenRef ⟨"CH00323", "SG:718.1", "Art./§ 16", "CH SR 744.11", none, (.repealed ⟨2010, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00324 : verifyFinding (.brokenRef ⟨"CH00324", "SG:821.5", "Art./§ 12", "CH SR 520.2", none, (.repealed ⟨2004, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00325 : verifyFinding (.brokenRef ⟨"CH00325", "SG:821.5", "Art./§ 12", "CH SR 520.21", none, (.repealed ⟨2004, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00326 : verifyFinding (.brokenRef ⟨"CH00326", "SO:415.219", "Art./§ 3", "CH SR 413.21", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00327 : verifyFinding (.brokenRef ⟨"CH00327", "SO:721.521", "Art./§ 22", "CH SR 172.056.111", none, (.repealed ⟨2021, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00328 : verifyFinding (.brokenRef ⟨"CH00328", "SO:735.421", "Art./§ 2", "CH SR 742.221", none, (.repealed ⟨2025, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00329 : verifyFinding (.brokenRef ⟨"CH00329", "SZ:312.320.1", "Art./§ 44", "CH SR 723.1", none, (.repealed ⟨1997, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00330 : verifyFinding (.brokenRef ⟨"CH00330", "SZ:330.211", "Art./§ 11", "CH SR 941.292", none, (.repealed ⟨2013, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00331 : verifyFinding (.brokenRef ⟨"CH00331", "SZ:453.110.1", "Art./§ 14", "CH SR 172.056.12", none, (.repealed ⟨2021, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00332 : verifyFinding (.brokenRef ⟨"CH00332", "SZ:511.311", "Art./§ 7", "CH SR 611.1", none, .repealedUndated, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00333 : verifyFinding (.brokenRef ⟨"CH00333", "SZ:512.111", "Art./§ 30", "CH SR 520.14", none, (.repealed ⟨2021, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00334 : verifyFinding (.brokenRef ⟨"CH00334", "SZ:520.250.1", "Art./§ 45", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00335 : verifyFinding (.brokenRef ⟨"CH00335", "SZ:573.411", "Art./§ 21", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00336 : verifyFinding (.brokenRef ⟨"CH00336", "SZ:581.220.1", "Art./§ 292a", "CH SR 916.404", none, (.repealed ⟨2012, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00337 : verifyFinding (.brokenRef ⟨"CH00337", "SZ:722.311", "Art./§ 30", "CH SR 910.14", none, (.repealed ⟨2014, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00338 : verifyFinding (.brokenRef ⟨"CH00338", "SZ:781.211", "Art./§ 9", "CH SR 744.11", none, (.repealed ⟨2010, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00339 : verifyFinding (.brokenRef ⟨"CH00339", "TI:917.150", "Art./§ 1", "CH SR 916.314.1", none, (.repealed ⟨2020, 12, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00340 : verifyFinding (.brokenRef ⟨"CH00340", "VD:743.91.1", "Art./§ 4", "CH SR 743.22", none, (.repealed ⟨2005, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00341 : verifyFinding (.brokenRef ⟨"CH00341", "ZG:612.14", "Art./§ 4", "CH SR 442.15", none, .repealedUndated, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00342 : verifyFinding (.brokenRef ⟨"CH00342", "ZG:821.16", "Art./§ Ziff. 1", "CH SR 501.31", none, (.repealed ⟨2025, 5, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00343 : verifyFinding (.brokenRef ⟨"CH00343", "ZH:170.1", "Art./§ 35", "CH SR 173.114.11", none, (.repealed ⟨2008, 8, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00344 : verifyFinding (.brokenRef ⟨"CH00344", "ZH:211.1", "Art./§ 212", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00345 : verifyFinding (.brokenRef ⟨"CH00345", "ZH:410.4", "Art./§ 5", "CH SR 414.71", none, (.repealed ⟨2015, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00346 : verifyFinding (.brokenRef ⟨"CH00346", "ZH:415.111", "Art./§ 85", "CH SR 818.101.24", none, (.repealed ⟨2020, 6, 22⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00347 : verifyFinding (.brokenRef ⟨"CH00347", "ZH:551.101", "Art./§ 14", "CH SR 312.8", none, (.repealed ⟨2011, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00348 : verifyFinding (.brokenRef ⟨"CH00348", "ZH:551.172", "Art./§ 18", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00349 : verifyFinding (.brokenRef ⟨"CH00349", "ZH:551.174", "Art./§ 18", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00350 : verifyFinding (.brokenRef ⟨"CH00350", "ZH:551.175", "Art./§ 17", "CH SR 741.03", none, (.repealed ⟨2020, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00351 : verifyFinding (.brokenRef ⟨"CH00351", "ZH:720.1", "Art./§ 65", "CH SR 172.056.111", none, (.repealed ⟨2021, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00352 : verifyFinding (.brokenRef ⟨"CH00352", "ZH:818.17", "Art./§ 3", "CH SR 818.102.3", none, .repealedUndated, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00353 : verifyFinding (.brokenRef ⟨"CH00353", "ZH:901.2", "Art./§ 13", "CH SR 823.33", none, (.repealed ⟨2016, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00354 : verifyFinding (.brokenRef ⟨"CH00354", "ZH:901.21", "Art./§ 4", "CH SR 823.331", none, (.repealed ⟨2016, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00355 : verifyFinding (.brokenRef ⟨"CH00355", "ZH:935.32", "Art./§ 21", "CH SR 935.52", none, (.repealed ⟨2019, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00356 : verifyFinding (.brokenRef ⟨"CH00356", "AG:393.400", "Art./§ 7", "CH SR 455.1", (some "Art. 68"), (.repealed ⟨2017, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00357 : verifyFinding (.brokenRef ⟨"CH00357", "AG:393.411", "Art./§ 17", "CH SR 455.1", (some "Art. 68"), (.repealed ⟨2017, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00358 : verifyFinding (.brokenRef ⟨"CH00358", "AG:931.100", "Art./§ 7", "CH SR 921.0", (some "Art. 8"), (.repealed ⟨2013, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00359 : verifyFinding (.brokenRef ⟨"CH00359", "AI:640.000", "Art./§ 68", "CH SR 220", (some "Art. 670"), (.repealed ⟨2023, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00360 : verifyFinding (.brokenRef ⟨"CH00360", "AI:640.010", "Art./§ 33", "CH SR 220", (some "Art. 670"), (.repealed ⟨2023, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00361 : verifyFinding (.brokenRef ⟨"CH00361", "AR:621.11", "Art./§ 79", "CH SR 220", (some "Art. 670"), (.repealed ⟨2023, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00362 : verifyFinding (.brokenRef ⟨"CH00362", "AR:824.11", "Art./§ 15", "CH SR 837.0", (some "Art. 19"), (.repealed ⟨2003, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00363 : verifyFinding (.brokenRef ⟨"CH00363", "BE:212.223.1", "Art./§ 14", "CH SR 831.40", (some "Art. 53"), (.repealed ⟨2012, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00364 : verifyFinding (.brokenRef ⟨"CH00364", "BE:812.11", "Art./§ 51", "CH SR 220", (some "Art. 663bbis"), (.repealed ⟨2023, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00365 : verifyFinding (.brokenRef ⟨"CH00365", "BL:824.1", "Art./§ 3", "CH SR 822.31", (some "Art. 16"), (.repealed ⟨2007, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00366 : verifyFinding (.brokenRef ⟨"CH00366", "BS:123.200", "Art./§ 6", "CH SR 120", (some "Art. 3"), (.repealed ⟨2017, 9, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00367 : verifyFinding (.brokenRef ⟨"CH00367", "BS:154.200", "Art./§ 24", "CH SR 832.20", (some "Art. 106"), (.repealed ⟨2007, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00368 : verifyFinding (.brokenRef ⟨"CH00368", "BS:340.500", "Art./§ 1", "CH SR 812.121", (some "Art. 15"), (.repealed ⟨2011, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00369 : verifyFinding (.brokenRef ⟨"CH00369", "FR:122.73.1", "Art./§ 20", "CH SR 831.40", (some "Art. 53"), (.repealed ⟨2012, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00370 : verifyFinding (.brokenRef ⟨"CH00370", "FR:842.2.1", "Art./§ 5", "CH SR 832.20", (some "Art. 106"), (.repealed ⟨2007, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00371 : verifyFinding (.brokenRef ⟨"CH00371", "GL:IX E/1/1", "Art./§ 5", "CH SR 921.0", (some "Art. 8"), (.repealed ⟨2013, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00372 : verifyFinding (.brokenRef ⟨"CH00372", "GL:VI C/1/1", "Art./§ 72", "CH SR 220", (some "Art. 670"), (.repealed ⟨2023, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00373 : verifyFinding (.brokenRef ⟨"CH00373", "LU:728", "Art./§ 9", "CH SR 455.1", (some "Art. 62"), (.repealed ⟨2014, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00374 : verifyFinding (.brokenRef ⟨"CH00374", "NW:744.1", "Art./§ 3", "CH SR 837.0", (some "Art. 19"), (.repealed ⟨2003, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00375 : verifyFinding (.brokenRef ⟨"CH00375", "SG:811.1", "Art./§ 91", "CH SR 220", (some "Art. 670"), (.repealed ⟨2023, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00376 : verifyFinding (.brokenRef ⟨"CH00376", "SG:811.11", "Art./§ 43", "CH SR 220", (some "Art. 670"), (.repealed ⟨2023, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00377 : verifyFinding (.brokenRef ⟨"CH00377", "SG:911.11", "Art./§ 9", "CH SR 210", (some "Art. 309"), (.repealed ⟨2014, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00378 : verifyFinding (.brokenRef ⟨"CH00378", "SO:931.12", "Art./§ 12", "CH SR 921.0", (some "Art. 8"), (.repealed ⟨2013, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00379 : verifyFinding (.brokenRef ⟨"CH00379", "SZ:231.110", "Art./§ 20", "CH SR 311.0", (some "Art. 192"), (.repealed ⟨2024, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00380 : verifyFinding (.brokenRef ⟨"CH00380", "SZ:364.111", "Art./§ 2", "CH SR 837.0", (some "Art. 67"), (.repealed ⟨2003, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00381 : verifyFinding (.brokenRef ⟨"CH00381", "SZ:512.111", "Art./§ 3", "CH SR 520.3", (some "Art. 14"), (.repealed ⟨2016, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00382 : verifyFinding (.brokenRef ⟨"CH00382", "VS:178.104", "Art./§ 11", "CH SR 210", (some "Art. 779e"), (.repealed ⟨2012, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00383 : verifyFinding (.brokenRef ⟨"CH00383", "VS:180.100", "Art./§ 8", "CH SR 831.40", (some "Art. 53"), (.repealed ⟨2012, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00384 : verifyFinding (.brokenRef ⟨"CH00384", "VS:831.1", "Art./§ 12", "CH SR 831.10", (some "Art. 85"), (.repealed ⟨2003, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00385 : verifyFinding (.brokenRef ⟨"CH00385", "VS:831.103", "Art./§ 6", "CH SR 831.10", (some "Art. 50"), (.repealed ⟨2003, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00386 : verifyFinding (.brokenRef ⟨"CH00386", "ZG:154.21", "Art./§ 2ter", "CH SR 311.0", (some "Art. 371a"), (.repealed ⟨2023, 1, 23⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00387 : verifyFinding (.brokenRef ⟨"CH00387", "ZG:211.1", "Art./§ 43", "CH SR 210", (some "Art. 309"), (.repealed ⟨2014, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00388 : verifyFinding (.brokenRef ⟨"CH00388", "ZG:412.11", "Art./§ 46", "CH SR 311.0", (some "Art. 371a"), (.repealed ⟨2023, 1, 23⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00389 : verifyFinding (.brokenRef ⟨"CH00389", "ZG:831.521", "Art./§ 2", "CH SR 220", (some "Art. 343"), (.repealed ⟨2011, 1, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00390 : verifyFinding (.brokenRef ⟨"CH00390", "ZH:551.101", "Art./§ 7", "CH SR 311.0", (some "Art. 238"), (.repealed ⟨2023, 7, 1⟩), ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00391 : verifyFinding (.brokenRef ⟨"CH00391", "AI:330.001", "Art./§ 1", "CH SR 311.0", (some "Art. 359"), .nonexistent, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00392 : verifyFinding (.brokenRef ⟨"CH00392", "AI:640.011", "Art./§ 10", "CH SR 220", (some "Art. 666"), .nonexistent, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00393 : verifyFinding (.brokenRef ⟨"CH00393", "AR:211.1", "Art./§ 35a", "CH SR 210", (some "Art. 89bis"), .nonexistent, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00394 : verifyFinding (.brokenRef ⟨"CH00394", "BL:361.12", "Art./§ 2", "CH SR 311.0", (some "Art. 39"), .nonexistent, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00395 : verifyFinding (.brokenRef ⟨"CH00395", "BL:421", "Art./§ 22", "CH SR 220", (some "Art. 665"), .nonexistent, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00396 : verifyFinding (.brokenRef ⟨"CH00396", "BL:702.14", "Art./§ 9", "CH SR 311.0", (some "Art. 224s"), .nonexistent, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00397 : verifyFinding (.brokenRef ⟨"CH00397", "BS:258.600", "Art./§ Ziff. 2", "CH SR 311.0", (some "Art. 39"), .nonexistent, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00398 : verifyFinding (.brokenRef ⟨"CH00398", "FR:214.5.16", "Art./§ 2", "CH SR 831.40", (some "Art. 150"), .nonexistent, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00399 : verifyFinding (.brokenRef ⟨"CH00399", "FR:841.4.12", "Art./§ 2", "CH SR 210", (some "Art. 89bis"), .nonexistent, ⟨2026, 12, 9⟩, false⟩) = true := by decide
theorem proof_CH00400 : verifyFinding (.brokenRef ⟨"CH00400", "GL:I C/21/2", "Art./§ 19", "CH SR 831.10", (some "Art. 50e"), .nonexistent, ⟨2026, 12, 9⟩, false⟩) = true := by decide
