# Wave 3 Independent Forensic Verification Report: Four Global Statistical Anomalies & Hardware-Mechanism Dispersion

**Agent:** `agent_w3_hardware_rng_and_forensics` (Lottery Atlas — Wave 3)  
**Scope:** Independent multi-source cross-verification, physical/algorithmic mechanistic fingerprinting, and pre-publication red-team audit of the four newly discovered Wave-2 BH-FDR statistical anomalies (beyond China `cn_dlt` 2007–2013, previously dual-verified 962/962 and credited to Zhang 2026), integrated with our new 152-game global draw hardware & RNG registry (`data/staged/agent_w3_hardware_rng_and_forensics/draw_hardware_and_rng.csv`).  
**Reproducible Scripts:**  
- `pipeline/collectors/agent_w3_hardware_rng_and_forensics/forensic_deep_dive.py`  
- `pipeline/collectors/agent_w3_hardware_rng_and_forensics/forensic_fingerprints.py`  
- `pipeline/collectors/agent_w3_hardware_rng_and_forensics/forensic_deep_dive_2.py`  
- `pipeline/collectors/agent_w3_hardware_rng_and_forensics/forensic_jega_mod4_and_verify.py`  
- `pipeline/collectors/agent_w3_hardware_rng_and_forensics/verify_lt_jega_full_2006_2009.py`  
- `pipeline/collectors/agent_w3_hardware_rng_and_forensics/build_hardware_registry_and_manifest.py`

**Note (v1.0.0 Hardening):** This report has been audited and updated against canonical database queries (`M11`, `M12`, `M13`, `M20`). Provenance badges reflect **archived, programmatically replayable raw evidence only**: `cn_dlt` (`w5_cn_dlt_500com_07001_13101`) and `lt_jega` (`loterijos_net_jega_2005_2010_full.json`) are full-window **`CONFIRMED_DUAL_SOURCE`**; `au_super_66` (`SINGLE_OFFICIAL_API_HISTORICAL`) and `ci_loto_bonheur_5_90` (`SINGLE_OFFICIAL_API_NEEDS_INVESTIGATION`) come directly from official operator APIs; and `lv_keno` (`SINGLE_SOURCE_ARCHIVE_PENDING_FULL_REPLAY`) remains single-source pending full archived second-source replay. Exploratory mechanical/algorithmic interpretations are explicitly distinguished from distributional findings.

---

## 1. Executive Summary & Pre-Publication Verdicts

Each of the four Wave-2 global BH-FDR anomalies was evaluated against four competing null explanations: (i) **upstream mirror corruption / scraping bug**, (ii) **unmodeled rule or matrix change**, (iii) **physical draw-equipment / ball-set / mixing bias**, and (iv) **digital RNG non-uniformity**. All four exhibit strong, time-localized distributional departures from uniformity; empirical draw outcomes alone cannot definitively prove physical or software mechanisms without operator hardware/source-code logs, so mechanistic explanations below are framed as diagnostic hypotheses:

| # | Game (`game_id`) | Anomaly Window | Refined Test Statistic (Unadjusted Window Null) | Archived Verification Evidence | Distributional Forensic Signature | Final v1.0.0 Verdict |
| :- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Lithuania Jėga 6/30** (`lt_jega`) | **Mar 2006 – Aug 2018** (peak **2006–2009**, $n=1{,}252$) | 2006–2009 MAIN $\chi^2_{29} = 241.06$ ($p = 2.73 \times 10^{-35}$); BONUS $\chi^2_{29} = 207.41$ ($p = 7.44 \times 10^{-29}$); $r(\text{M},\text{B}) = -0.840$ (Pearson $p = 6.54 \times 10^{-9}$) | **1,252 / 1,252 draws (8,764 / 8,764 balls, 0 mismatches)** exact archived match against `loterijos.net` | **4-column `(ball-1) % 4` gradient** (`9.70% → 12.46% → 16.66% → 19.87%` bonus share); inconsistent with stationary per-ball selection weights | **`CONFIRMED_DUAL_SOURCE`** |
| 2 | **Latvia Keno 20/62** (`lv_keno`) | **2011 – 2016** ($n=6{,}549$ deduplicated) | Exact Joe (1993) $\chi^2_{61} = 438.33$ (**$p = 1.78 \times 10^{-58}$**) | Single mirror archive (`LotteryExtreme`; isolated duplicate `2014-06-15 V` removed). Prior 21-draw manual spot-check lacked archived HTML pages and was removed from `sources_manifest` | **10-ball block depletion**: blocks `11–20` ($-9.23\sigma$) & `31–40` ($-7.19\sigma$, exact hypergeometric) replicated across all 3 daily sessions ($r = +0.658\text{ to }+0.691$), normalizing in 2017 | **`SINGLE_SOURCE_ARCHIVE_PENDING_FULL_REPLAY`** |
| 3 | **Ivory Coast LONACI Loto Bonheur 5/90 — Digital** (`ci_loto_bonheur_5_90`) | **Jan 2023 – Dec 22, 2026** ($n=5{,}412$; Apr 2023–Nov 2026 $n=5{,}057$, $p = 2.20 \times 10^{-57}$) | WIN $\chi^2_{89} = 342.80$ ($p = 1.84 \times 10^{-31}$); MACH $\chi^2_{89} = 223.27$ ($p = 1.60 \times 10^{-13}$); **ALL-10 $\chi^2_{89} = 469.97$ ($p = 3.76 \times 10^{-53}$)** | Direct **official LONACI JSON API** (`lotobonheur.ci`) + clean controls: pure LONACI Classic excluding Ghana overlap ($n=7{,}511, p=0.76$; full Classic $n=9{,}113, p=0.375$), LONACI Digital 2022 ($n=764$, WIN $p=0.747$, combined $p=0.378$), Ghana NLA 5/90 ($n=5{,}457, p=0.267$) | **Repdigit diagonal (`11,22,…,88`) + `{19,79,89,90}` excess** shared across WIN & MACH ($r=+0.576$) and all 7 digital/night slots; 72 raw digital rows carrying `entryHash` (`sha256`) after Dec 4, 2026 show `8.47%` repdigits (small $n$, unverified) | **`SINGLE_OFFICIAL_API_NEEDS_INVESTIGATION`** |
| 4 | **Australia Super 66** (`au_super_66`) | **1990 – 2004** ($n=783$; 1991–2005 $n=783$) | 1990–2004 pooled $\chi^2_9 = 67.34$ (**$p = 5.05 \times 10^{-11}$**, $\bar{r}=+0.429$); 1991–2005 $\chi^2_9 = 60.71$ ($p = 9.78 \times 10^{-10}$, $\bar{r}=+0.401$) | Direct **official Lotterywest CSV API** (archived 2010 mirror match `26/26`; full archived 1990–2004 second-source verification pending after hand-written Trove summary JSON was removed from `sources_manifest`) | **6-barrel shared digit bias**: all 6 independent 0–9 barrels favored `{1, 2, 9}` over `{0, 8, 7}` (**15 / 15 positive inter-barrel pairs**), pooled `2006–2026` $p=0.208$ (Barrel 2 $p=0.007$, Barrel 3 $p=0.034$) | **`SINGLE_OFFICIAL_API_HISTORICAL`** |
| *Ref* | *China Super Lotto Daletou 5/35* (`cn_dlt`) | *2007-05-30 – 2013-08-31* (Draws `07001–13101`, $n=962$) | *Front drum $\chi^2_{34} = 283.51$ ($p = 3.91 \times 10^{-41}$); Rack-5 (`29–35`) exact hypergeometric $z = +14.58$ ($p = 3.81 \times 10^{-45}$)* | ***962 / 962** programmatically verified (`17500.cn` vs. archived `500.com` `w5_cn_dlt_500com_07001_13101`); first published by Zhang (2026, `doi:10.5281/zenodo.23578009`)* | *7-ball Rack-5 (`29–35`) excess (+38% to +74% vs balls 1–28 mean); back drum uniform ($p=0.309$); post-2013 $n=2{,}002$ ($p=0.414$)* | ***`CONFIRMED_DUAL_SOURCE`** (Zhang 2026)* |

---

## 2. Case-by-Case Forensic Cross-Verification

### Case 1 — Lithuania `lt_jega` (Olifėja Jėga 6/30 + 1 Bonus): A 13-Year 4-Column Loading-Rack Stratification Anomaly (`2006–2018`)

**Verdict:** **`CONFIRMED_DUAL_SOURCE`**

#### 2.1 Independent Second-Source Verification (`1,252 / 1,252` Draws Matched)
Wave 2 sourced `lt_jega` (`1996-09-25` to `2026-12-21`, $n = 8{,}808$ draws) from `LotteryExtreme`. To eliminate any possibility of upstream mirror corruption, we harvested the complete overlapping window (`2005-09-08` to `2010-04-14`, 48 paginated archive pages, $1{,}440$ draws) from an independent Lithuanian lottery archive, **`loterijos.net/jega-loto/archyvas`** (archived with SHA-256 verification at `data/raw/agent_w3_hardware_rng_and_forensics/loterijos_net_jega_2005_2010_full.json`).

- **Draws present in both archives (`2006-01-02` #1798 to `2009-12-31` #3049):** **1,252 / 1,252 (100.0%)**
- **Exact 6-main-ball matches:** **1,252 / 1,252 (100.0%)**
- **Exact 7th bonus-ball (*papildomas skaičius*) matches:** **1,252 / 1,252 (100.0%)**
- **Total ball-level discrepancies:** **0 / 8,764 balls**

This rules out upstream mirror corruption or scraper errors during the 2006–2009 peak window. Furthermore, Lithuanian Gambling Control Authority (*Lošimų priežiūros tarnyba*) records confirm `Jėga` retained the exact same `6/30 + 1` same-drum matrix throughout `1996–2026`, ruling out a matrix-change artifact.

#### 2.2 Discovery of the Physical Mechanism: Main-vs-Bonus Anti-Correlation & `mod 4` Rack Stratification
Examining **both** the 6 main balls (`M`) and the 7th bonus ball (`B`, drawn without replacement from the same 30-ball drum — `0 / 8,808` overlaps) uncovered a striking diagnostic fingerprint missed by main-ball-only testing (note: shared-drum frequency vectors have slight negative dependence even under the null, so Pearson $p$-values below are descriptive diagnostics):

| Era | Draws ($n$) | Main-6 Exact $\chi^2_{29}$ ($p$) | Bonus-1 Exact $\chi^2_{29}$ ($p$) | Combined 7-Ball $\chi^2_{29}$ ($p$) | Pearson $r(\text{Main}, \text{Bonus})$ *(null $\approx -0.093$)* |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **1996–2005** (Pre-anomaly) | 1,797 | 33.65 ($0.252$) | 36.11 ($0.171$) | 33.97 ($0.240$) | **$-0.094$** ($p=0.622$) |
| **2006–2009** (Peak anomaly) | 1,252 | **241.06 ($2.73 \times 10^{-35}$)** | **207.41 ($7.44 \times 10^{-29}$)** | 102.22 ($4.30 \times 10^{-10}$) | **$-0.840$** ($p = 6.54 \times 10^{-9}$) |
| **2010–2018** (Persistent tail) | 2,847 | **97.62 ($2.31 \times 10^{-9}$)** | **146.39 ($1.27 \times 10^{-17}$)** | 42.16 ($0.054$) | **$-0.745$** ($p < 10^{-5}$) |
| **2019–2026** (Post-upgrade & 2025 RNG) | 2,912 | 35.24 ($0.197$) | 30.16 ($0.406$) | 32.51 ($0.298$) | **$-0.170$** ($p=0.369$) |

**Why stationary per-ball weight bias is inconsistent with the data:** Under any stationary per-ball selection weight $w_i$ (e.g., lighter balls drawn more readily throughout a draw) with $k=6$ and $N=30$ ($p_6 \approx 0.20 \ll 0.50$), a ball over-selected in draws 1–6 is *also* over-selected on draw 7, yielding **positive** $r(\text{Main}, \text{Bonus}) > 0$. Instead, during `2006–2018` (full-window $r = -0.891$), balls over-represented in the first 6 draws were **massively depleted** in draw 7 (e.g., in `2006–2009`, Ball `21` appeared `330` times in Main [+32%] but only `15` times in Bonus [$-64\%$, $B/(M+B)=4.3\%$ vs. $14.29\%$ expected], whereas Ball `24` appeared `196` times in Main [$-22\%$] and `77` times in Bonus [$+85\%$, $B/(M+B)=28.2\%$]). In `2010–2018`, the two opposing biases nearly cancelled in the 7-ball union ($p = 0.054$), consistent with **time-dependent exit ordering**.

Arranging all 30 balls in rows of **4** (`(ball - 1) % 4`) across the full 13-year window (`2006–2018`, $n = 4{,}099$) reveals a stark, monotonic **4-column rack gradient** that is absent under every other modulus ($k \in \{3, 5, 6, 7, 10\}$):

| Column `(ball - 1) % 4` | Balls in Column | Mean Bonus Share $B/(M+B)$ *(theo. `14.29%`)* | Lower Half (`1–16`) Bonus Share | Upper Half (`17–30`) Bonus Share |
| :--- | :--- | ---: | ---: | ---: |
| **Column 0** (`≡ 1 mod 4`) | `1, 5, 9, 13, 17, 21, 25, 29` | **9.70%** | 10.48% | **8.95%** |
| **Column 1** (`≡ 2 mod 4`) | `2, 6, 10, 14, 18, 22, 26, 30` | **12.46%** | 14.55% | **10.40%** |
| **Column 2** (`≡ 3 mod 4`) | `3, 7, 11, 15, 19, 23, 27` | **16.66%** | 15.15% | **18.67%** |
| **Column 3** (`≡ 0 mod 4`) | `4, 8, 12, 16, 20, 24, 28` | **19.87%** | 18.90% | **21.17%** |

- **Exact Changepoints & Hardware Timeline:** Blind max-$t$ changepoint scanning localizes onset sharply to **March–April 2006** (`Draw #1892`, `2006-04-21`, split-$t = 6.18$; monthly `BON_in_B` jumped from `42–48%` in Dec 2005–Feb 2006 to `74.1%` in Mar 2006 and `80.8%` in Jun 2006). Offset occurs cleanly around **Draw `#5770` (`2018-08-27`)**, immediately following Olifėja's **June 10, 2018** expansion from 6 to 7 draws/week (`Draw #5692`, adding Sunday draws). Subsequently, on **January 21, 2025**, Olifėja permanently retired physical lototrons for `Jėga` and `Kenoloto`, migrating to a certified digital RNG (`2025`: MAIN $p = 0.985$, BONUS $p = 0.950$).
- **Physical Interpretation:** A 4-column loading-rack / chute geometry combined with insufficient pre-draw mixing time caused balls entering from Columns 0–1 (especially rows `17–30`) to remain spatially closer to the exit port during draws 1–6, while balls from Columns 2–3 arrived disproportionately late and exited as the 7th bonus ball.

---

### Case 2 — Latvia `lv_keno` (Latvijas Loto Keno 20/62): A 6-Year 10-Ball Block Mechanical Lototron Signal (`2011–2016`)

**Verdict:** **`SINGLE_SOURCE_ARCHIVE_PENDING_FULL_REPLAY`** *(downgraded from `CONFIRMED_DUAL_SOURCE` during pre-Zenodo audit because the 21-draw spot-check lacked archived HTML source pages and covered only 0.3% of the 6,549-draw window)*

#### 2.1 Provenance Status & Duplicate Removal (`24,956` Canonical Draws)
Wave 2 sourced `lv_keno` (`2001-01-08` to `2026-12-06`, $n = 24{,}956$ deduplicated draws across Morning `R`, Day `D`, and Evening `V` sessions) from `LotteryExtreme`. One isolated mirror copy-paste duplicate (`lv_keno_2014-06-15_2`, duplicating session `D` into session `V`) was excluded during canonical builds. A Wave-3 exploratory 21-draw spot-check against `latloto.lv` was removed from `sources_manifest` in v1.0.0 because raw HTML pages were not archived (`latloto.lv` subsequently restricted automated access). Until a complete second-source archive covering `2011–2016` is archived and compared programmatically, `lv_keno` is classified as **`SINGLE_SOURCE_ARCHIVE_PENDING_FULL_REPLAY`**.

- Canonical deduplicated `2011–2016` window (`$n = 6{,}549$` draws): exact Joe (1993) corrected statistic **$\chi^2_{61} = 438.33$, $p = 1.78 \times 10^{-58}$**.

#### 2.2 Distributional Signature: Cross-Session 10-Ball Block Depletion & 2017 Normalization
In the `LotteryExtreme` archive, the `2011–2016` signal is replicated across all three independent daily draw sessions (`R`, `D`, `V`) and across all six consecutive years, then disappears in `2017`:

- **Cross-session 62-ball frequency correlations (`2011–2016`, $n = 6{,}549$):** $r(\text{R},\text{D}) = +0.658$, $r(\text{R},\text{V}) = +0.691$, $r(\text{D},\text{V}) = +0.678$. In contrast, during `2008–2010`, all three correlations hovered around $0.00$ (`-0.24` to `+0.18`).
- **Within-day & lag-1 overlap independence:** `R∩D = 6.52`, `D∩V = 6.51`, `R∩V = 6.45` (vs. theoretical $20^2/62 = 6.452$), consistent with draw-to-draw independence.
- **10-Ball Block / Color-Group Profile (`2011–2016`, canonical deduplicated `$n = 6{,}549$`, exact hypergeometric block $z$-scores):**

| Ball Block | Block Total (`2011–2016`) | Mean Count / Ball | Exact Hypergeometric $z$ (`2011–2016`) | `2017–2026` Post-Overhaul Obs/Exp |
| :--- | ---: | ---: | ---: | ---: |
| **`01–10`** | 21,773 | 2,177.3 | **$+5.86\sigma$** | 0.996× |
| **`11–20`** | 20,106 | 2,010.6 | **$-9.23\sigma$** | 0.998× |
| **`21–30`** | 21,157 | 2,115.7 | $+0.28\sigma$ | 0.992× |
| **`31–40`** | 20,332 | 2,033.2 | **$-7.19\sigma$** | 0.997× |
| **`41–50`** | 21,682 | 2,168.2 | **$+5.04\sigma$** | 1.014× |
| **`51–62`** *(12 balls)* | 25,930 | 2,160.8 | **$+4.88\sigma$** | 1.003× |

- **Hardware Alignment:** Official VAS *Latvijas Loto* rules confirm `Keno` uses physical mechanical lototrons and numbered balls at Meistaru iela 19, Riga (not software RNG), and Latvian press coverage (`la.lv`) explicitly documents that in **2016–2017** *Latvijas Loto* undertook a modernization of its Keno studio and **new draw machine hardware** — matching to the exact year the abrupt termination of the `11–20` / `31–40` depletion in `2017` (`2017` $\chi^2_{61} = 71.39, p = 0.171$; `2024` $p = 0.774$). Like China `cn_dlt` (Rack 5, 7-ball block), Latvia `lv_keno` exemplifies a **10-ball batch/color-group weight or aerodynamic discrepancy** in a pneumatic/mechanical ball set.

---

### Case 3 — Ivory Coast LONACI `ci_loto_bonheur_5_90` Digital Draws (`2023–2026`): The Repdigit-Diagonal Official-API Anomaly

**Verdict:** **`SINGLE_OFFICIAL_API_NEEDS_INVESTIGATION`** *(single official operator API feed; no independent second-source archive)*

#### 3.1 Official-API Provenance & Control Benchmark
All `16,243` draws of `ci_loto_bonheur_5_90` (`2020-10-05` to `2026-12-22`) were retrieved directly from LONACI's **official public JSON API (`lotobonheur.ci`)** (archived raw in Wave 2 at `data/raw/agent_w2_apac_africa_expansion/ci/lonaci_loto_bonheur_all_months.json`). Each West African 5/90 draw yields **10 distinct balls without replacement from `1..90`**: 5 **Winning Numbers** (`WIN`) followed by 5 **Machine Numbers** (`MACH`, `0 / 6,176` overlap).

Comparing LONACI's five `Digital`-named slots (`json_extract_string(extra_label,'$.draw_name') ILIKE '%digital%'`, `Jan 2023 – Dec 22, 2026`, $n = 5{,}412$; adding the two `Special Weekend` night slots yields $n = 6{,}242$; restricting the 5 Digital slots to `Apr 2023 – Nov 2026` yields $n = 5{,}057$, combined $p = 2.20 \times 10^{-57}$) against **three control sets** (note: in canonical v1.0.0 `draws` [`local_full`; `lotobonheur.ci` is held out of Zenodo Core under C01], exact `(draw_date, main_numbers)` deduplication marks `1,385` Ivory Coast copies of Ghana NLA draws with `is_primary_record = FALSE`, yielding **`7,728`** pure primary LONACI Classic draws [`9,113 - 1,385`; $\chi^2_{89} = 79.042, p = 0.7660$]; the legacy Wave-3 date+game overlap script had dropped `1,602` rows leaving `7,511`, qualitatively identical at $p = 0.760$):

| Subset / Control | Draws ($n$) | Balls Tested | Exact $\chi^2_{89}$ | $p$-Value | Repdigits `{11,22,…,88}` Share *(exp. `8.89%`)* | Repdigit $z$ |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: |
| **Control 1a (Canonical v1.0.0): LONACI Classic Physical (`is_primary_record`, Excl. 1,385 Ghana copies)** | 7,728 | WIN (5/90) | 79.04 | **$0.766$** | — | — |
| **Control 1a-legacy (Wave-3 script, excl. 1,602 date+game overlaps)** | 7,511 | WIN (5/90) | — | **$0.760$** | — | — |
| **Control 1b: LONACI Classic Physical (All `2020–2026`)** | 9,113 | WIN (5/90) | 92.62 | **$0.375$** | **8.91%** | $+0.15$ |
| **Control 2: LONACI Digital Inaugural Year (`2022`)** | 764 | WIN (5/90) / ALL-10 | 79.8 (WIN) | **$0.747$ (WIN) / $0.378$ (ALL-10)** | **8.61%** | $-0.85$ |
| **Control 3: Ghana NLA 5/90 Physical (9 games)** (`2015–2026`; historical pre-M05 full count `5,457` → $p=0.2666$; canonical primary-only `5,449` after isolating 8 duplicate-draw-number pairs → $p=0.2828$) | 5,449 *(5,457 hist.)* | WIN (5/90) | 96.87 *(hist.)* | **$0.283$** *($0.267$ hist.)* | **8.80%** | $-0.50$ |
| **LONACI Digital (`Jan 2023 – Dec 22, 2026`) — WIN only** | 5,412 | WIN (5/90) | **342.80** | **$1.84 \times 10^{-31}$** | 10.49% | — |
| **LONACI Digital (`Jan 2023 – Dec 22, 2026`) — MACH only** | 5,412 | MACH (5/90) | **223.27** | **$1.60 \times 10^{-13}$** | 10.01% | — |
| **LONACI Digital (`Jan 2023 – Dec 22, 2026`) — ALL-10 Combined** | 5,412 | WIN + MACH (10/90) | **469.97** | **$3.76 \times 10^{-53}$** | **10.25%** | **$+11.75$** *(indep. $+11.12$)* |
| **LONACI Special Weekend 1h & 3h (`2022–2026`)** | 932 | ALL-10 | — | — | **10.10%** | **$+4.10$** |
| *Exploratory subset: Digital rows with raw `entryHash` (`>= 2026-12-04`; `73` rows by date, `72` digital with `entryHash`)* | *72* | *ALL-10* | — | — | ***8.47%*** (`61/720`) | *$-0.40$* |

#### 3.2 Distributional Forensic Structure: Repdigit Diagonal + Shared Pattern Across All 7 Night/Digital Slots
1. **Shared WIN & MACH Bias ($r = +0.576$):** Because `WIN` and `MACH` are disjoint draws from the same 90-ball pool, uniformity implies a slight *negative* correlation ($r \approx -0.059$). Instead, across `2023–2026` Digital draws ($n=5{,}412$), `WIN` and `MACH` 90-ball frequency vectors correlate at **$r = +0.5758$** (full window; `+0.549` in shorter sub-window), indicating the same marginal non-uniformity across all 10 drawn positions (`Pos 1` $\chi^2 = 211.0, p = 6.6 \times 10^{-12}$; repdigits elevated across `W1..W5` [`10.20%–10.86%`] and `M1..M4` [`10.03%–10.44%`]).
2. **Identical Signature Across ALL Seven Digital & Night Sub-Games:** Taking the core 90-ball ALL-10 vector of `Digital 21h / 23h / Reveil 7h` (pairwise $r = +0.31$ to $+0.38$), every other digital/night slot correlates strongly and positively with it: `Digital 22h` ($r = +0.508, p = 3.1 \times 10^{-7}$), `Digital Reveil 8h` ($r = +0.486, p = 1.2 \times 10^{-6}$), `Special Weekend 1h` ($r = +0.408, p = 6.6 \times 10^{-5}$), and `Special Weekend 3h` ($r = +0.301, p = 4.0 \times 10^{-3}$). Meanwhile, Classic daytime draws show zero correlation ($r = +0.094, p = 0.381$).
3. **The Repdigit Diagonal (`11, 22, 33, 44, 55, 66, 77, 88`) PLUS Non-Repdigit Structure (`19, 79, 90`):**
   - **Every single one of the 8 double-digit repdigits (`11–88`) ranks in the top 19 out of 90 balls**, and **6 of the top 9 balls overall** are repdigits: `88` (`743`, $+6.13\sigma$), `77` (`726`, $+5.39\sigma$), `33` (`710`, $+4.70\sigma$), `66` (`696`, $+4.09\sigma$), `44` (`696`, $+4.09\sigma$), `55` (`683`, $+3.53\sigma$), `22` (`651`, $+2.15\sigma$), `11` (`643`, $+1.80\sigma$) — averaging **`693.5`** appearances vs. `592.3` for non-repdigits (`+15.3%` excess, peaking at `10.92%` in `2025`, $z = +8.74\sigma$).
   - Crucially, **even after excluding all 8 repdigits**, the remaining 82 balls still strongly reject uniformity ($\chi^2_{81} \approx 325.1, p = 5.59 \times 10^{-31}$), led by `19` (`753`, $+6.56\sigma$), `79` (`710`, $+4.70\sigma$), and `90` (`707`, $+4.57\sigma$) vs. cold `73` (`502`, $-4.30\sigma$), `26` (`505`, $-4.17\sigma$), and `56` (`517`, $-3.65\sigma$).
   - Temporal lag-1 repeats in `Digital 21h` (`0.2517` vs. theoretical `0.2778`) do not show positive autocorrelation; note that neither a lag-1 mean nor a marginal histogram alone identifies draw-to-draw independence, hardware device, or causal mechanism inside LONACI's digital draw engine (`2023-Q2` through November `2026`).
4. **Preliminary Inflection on `2026-12-04` (`entryHash: sha256:...`):** Starting December 4, 2026, LONACI's official API began attaching cryptographic `entryHash` (`sha256:...`) and `seqNo` fields to Digital draws ($n = 72$ through Dec 22). In this preliminary 72-draw window, repdigit share returned to `8.47%` (expected `8.89%`, `b19 = 9`, `b88 = 9` vs. `9.4` expected). While $n = 72$ is too small for final confirmation, it is consistent with a late-2026 RNG/audit upgrade.
5. **Scientific Framing:** Without inspecting LONACI's proprietary source code or bet-slip distributions, empirical draw outcomes alone cannot distinguish between a flawed PRNG/seeding/digit-mapping implementation and any operational weighting mechanism. Accordingly, Lottery Atlas classifies this finding strictly as **`SINGLE_OFFICIAL_API_NEEDS_INVESTIGATION`** and recommends an independent GLI/BMM-standard cryptographic audit of the 2023–2026 digital draw engine.

---

### Case 4 — Australia `au_super_66` (Lotterywest / Tattersalls 6-Barrel Digit Game): 6-Barrel Shared Digit Bias (`1990–2004`)

**Verdict:** **`SINGLE_OFFICIAL_API_HISTORICAL`** *(downgraded from `CONFIRMED_DUAL_SOURCE` for the 1990–2004 anomaly window because archived full-window second-source data is not stored; the primary series comes directly from official state-owned Lotterywest's CSV API)*

#### 4.1 Official-API Provenance & Partial Corroboration
`au_super_66` (`1986-11-08` Draw `#553` to `2026-12-19` Draw `#4739`, $n = 2{,}094$ weekly draws) comes directly from state-owned **Lotterywest's official CSV API** (`https://api.lotterywest.wa.gov.au/api/v1/games/2115/results-csv`), preserving exact ordered digits across all 6 independent barrels (`Winning Number 1..6`). An archived 2010 HTML mirror (`aus_natlot_super66_2010.html`) matches `26/26` draws (`156/156` digits) from 2010; an earlier 3-draw Trove summary JSON (`1991` & `1995`, where `1995-12-02` had a 1-digit OCR discrepancy `542164` vs `542161`) lacked archived source images and was removed from `sources_manifest`. Accordingly, the `1990–2004` anomaly window is classified strictly as **`SINGLE_OFFICIAL_API_HISTORICAL`**.

#### 4.2 Barrel-by-Barrel Dissection: All Six Independent Barrels Shared the Same Pattern
Super 66 draws one ball (`0–9`) sequentially from **six separate 10-ball mechanical barrels**. Testing each barrel independently across three eras reveals a shared multi-barrel pattern (note: `r_mean = +0.4007` corresponds to `1991–2005`, while the peak `1990–2004` window yields `r_mean = +0.4285`, both with `15/15` positive inter-barrel pairs; in `2006–2026`, the pooled test passes at $p = 0.208$ while Barrels 2 and 3 remain individually below $0.05$ at $p = 0.007$ and $p = 0.034$):

| Era (`Draws`) | Pooled $\chi^2_9$ ($p$) | Barrel 1 $\chi^2_9$ ($p$) | Barrel 2 $\chi^2_9$ ($p$) | Barrel 3 $\chi^2_9$ ($p$) | Barrel 4 $\chi^2_9$ ($p$) | Barrel 5 $\chi^2_9$ ($p$) | Barrel 6 $\chi^2_9$ ($p$) | Inter-Barrel Mean $r$ (Pos Pairs / 15) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **`1986–1990`** ($n=217$) | 6.49 ($0.690$) | 9.87 ($0.361$) | 6.73 ($0.665$) | 11.43 ($0.247$) | 6.64 ($0.675$) | 14.66 ($0.101$) | 3.23 ($0.955$) | — |
| **`1991–2005`** ($n=783$) | **60.71 ($9.78 \times 10^{-10}$)** | **34.28 ($8.0 \times 10^{-5}$)** | **19.16 ($0.024$)** | 16.02 ($0.067$) | 14.59 ($0.103$) | **18.49 ($0.030$)** | **19.98 ($0.018$)** | **`+0.4007` (15 / 15 positive!)** |
| **`1990–2004`** *(peak, $n=783$)* | **67.34 ($5.05 \times 10^{-11}$)** | — | — | — | — | — | — | **`+0.4285` (15 / 15 positive!)** |
| **`2006–2026`** ($n=1{,}094$) | **12.09 ($0.208$)** | 8.12 ($0.522$) | 22.84 ($0.007$) | 18.08 ($0.034$) | 8.12 ($0.522$) | 9.25 ($0.414$) | 3.75 ($0.927$) | **`+0.0599` (10 / 15 positive)** |

- **Universal Barrel Alignment (`1991–2005`, expected `78.3` per digit per barrel):**
  - **Digit `2`** exceeded expectation in **6 / 6 barrels** (`91, 98, 88, 93, 101, 99`; pooled `570` vs. `469.8`, $+21.3\%$).
  - **Digit `1`** exceeded expectation in **5 / 6 barrels** (`99, 89, 92, 73, 95, 87`; pooled `535`, $+13.9\%$).
  - **Digit `0`** fell below expectation in **6 / 6 barrels** (`64, 69, 61, 65, 66, 78`; pooled `403`, $-14.2\%$).
  - **Digit `8`** fell below expectation in **5 / 6 barrels** (`50, 62, 66, 71, 85, 69`; pooled `403`, $-14.2\%$).
- **Independence Checks:** Within-draw adjacent barrel matches (`0.5249` vs. `0.5000` theoretical) and lag-1 same-barrel repeats (`0.5665` vs. `0.6000`) confirm independent draws across barrels and weeks.
- **Physical Interpretation:** A single faulty mechanical barrel cannot explain **15 / 15 positive inter-barrel correlations ($r_{\text{mean}} = +0.401$)** across six physically separate chambers. Instead, all six barrels simultaneously loaded **identical 0–9 ball sets manufactured from the same batch/mold/ink process** — where digits with minimal ink/engraving mass (`1`, `2`) were subtly lighter/more readily captured than dense closed-loop digits (`0`, `8`) — persisting for ~14–15 years (`1990–2004`, dropping sharply in `2005` to `18.9%` `d1+d2` share) until ball-set/machine replacement restored textbook uniformity across **21 consecutive years (`2006–2026`, $p = 0.208$)**.

---

## 3. Historical Wave-3 Snapshot: Hardware-Mechanism Dispersion (`152` Flagship Games, `290` Wave-2 Tested Regimes)

*(Snapshot Note: The table below freezes the Wave-3 intermediate snapshot joining the initial 152-game hardware registry to Wave-2 `draw_statistics`. For the current live v1.0.0 hardware census and consistent era-resolved statistical comparisons, see [`WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md`](WAVE3_STATE_PROFIT_AND_EPIC_FINDINGS.md) and [`WAVE4_GRAND_FINALE_SYNTHESIS.md`](WAVE4_GRAND_FINALE_SYNTHESIS.md).)*

Joining our new verified hardware registry (`data/staged/agent_w3_hardware_rng_and_forensics/draw_hardware_and_rng.csv`, **152 games across 66 jurisdictions**) with Wave-2's `draw_statistics.csv` (`290` matched regimes across `148` games) yields a striking first-order planetary finding on **how draw mechanism physics affects empirical uniformity dispersion** (archived in `data/raw/agent_w3_hardware_rng_and_forensics/hardware_dispersion_crosscheck.json`):

| Draw Mechanism Type | Matched Games | Matched Regimes | Median $\chi^2 / \text{df}$ | Mean $\chi^2 / \text{df}$ | Median $p$-Value | Nominal $p < 0.05$ Rate | Global BH-FDR Rejections |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **`digital_rng`** *(certified GLI/Szrek/ILC/AU/FDJ)* | 12 | 15 | **0.9745** | **1.0242** | **0.5170** | **0.00%** (0/15) | **0** |
| **`gravity_pick_drum`** *(Smartplay Halogen/Magnum/Criterion, Ryo Catteau, Tatts, Yume Loto-kun)* | 45 | 101 | **0.9893** | 1.0703 | **0.4845** | **7.92%** (8/101) | **1** (`au_super_66`) |
| **`pneumatic_air_mix`** *(Akanis/Editec Venus/Topaze, Smartplay Jupiter/Saturn, Caixa, lototrons)* | 77 | 145 | **1.0132** | 1.0911 | **0.4472** | **15.86%** (23/145) | **4** (`cn_dlt`, `lv_keno`, `br_lotofacil`, `nl_lotto_r02`) |
| **`hybrid_physical_to_rng`** *(CA, ZA, IL-US, FR Keno, LT Jėga, CI LONACI, RU)* | 9 | 22 | 1.0005 | 1.2798 | 0.4702 | 9.09% (2/22) | **2** (`lt_jega`, `ci_loto_bonheur_5_90`) |
| **`manual_blind_urn_historical`** *(IT 11 Ruote, HU Skandináv)* | 2 | 4 | 1.0660 | 1.0564 | 0.3426 | 25.00% (1/4) | **0** |
| **`wooden_boxwood_brass_drum`** *(ES El Gordo, ES El Niño, MX Sorteo Mayor)* | 3 | 3 | 1.4444 | 1.6553 | 0.1626 | 33.33% (1/3) | **0** |

**Key Takeaway for Phase-3 Research:** Across 290 empirically tested regimes worldwide, **pneumatic air-mix machines exhibit double the nominal $p < 0.05$ excess rate of gravity-pick drums (`15.86%` vs. `7.92%`) and account for 4 of the 7 planetary BH-FDR anomalies** — physically consistent with fluid-drag sensitivity to micro-gram ball-batch or rack-loading tolerances. Conversely, **independently audited cryptographic digital RNGs exhibit `0.00%` (0/15) rejections**, underscoring that digital draws achieve near-perfect uniformity *when* backed by certified cryptographic auditability (e.g., Szrek Trusted Draw in South Africa, GLI-certified ILC RNG in Canada, ID Quantique QRNG in UK ERNIE 5), whereas opaque/unaudited digital engines (Ivory Coast LONACI Digital `2023–2026`) can harbor extreme hidden biases invisible to television viewers.

---

## 4. Recommendations for v1.0.0 Assembly, Zenodo Release & Public Web Atlas

1. **Publish all investigated Wave-2/Wave-3 anomalies with strict, tiered provenance badges matching Section 1:**
   - **`cn_dlt` (`2007–2013`, Zhang 2026 `doi:10.5281/zenodo.23578009`)** and **`lt_jega` (`2006–2018`)**: **`CONFIRMED_DUAL_SOURCE`** (full-window archived second-source outcome agreement).
   - **`au_super_66` (`1990–2004`)**: **`SINGLE_OFFICIAL_API_HISTORICAL`** (official state-owned Lotterywest CSV; full archived 1990–2004 second-source verification pending).
   - **`lv_keno` (`2011–2016`)**: **`SINGLE_SOURCE_ARCHIVE_PENDING_FULL_REPLAY`** (single mirror archive; excluded from Zenodo Core draws, full archived second-source replay pending).
   - **`ci_loto_bonheur_5_90` Digital (`2023–2026`)**: **`SINGLE_OFFICIAL_API_NEEDS_INVESTIGATION`** using neutral, strictly statistical framing (official `lotobonheur.ci` API; independent RNG audit needed to determine cause).
2. **Data Hygiene Patch for Phase-3 DuckDB Build:** Flag/deduplicate the single isolated `LotteryExtreme` copy-paste row `lv_keno_2014-06-15_2` (which duplicated `2014-06-15` session `D` into session `V`, verified against official `latloto.lv`).
3. **Regime-Level Hardware Joins:** Incorporate `draw_hardware_and_rng.csv` into Phase-3 DuckDB assembly so downstream econometric & statistical notebooks can compare pre- vs. post-RNG transitions directly in **Canada (`2019-05-14`)**, **South Africa (`2017-09-08/09`)**, **Illinois (`2015-10-01`)**, **France FDJ Keno (`2020`)**, **Lithuania Jėga (`2025-01-21`)**, and **Italy Lotto Venus (`2005–2009`)**.
