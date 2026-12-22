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

---

## 1. Executive Summary & Pre-Publication Verdicts

Every one of the four Wave-2 global BH-FDR anomalies was red-teamed against four competing hypotheses: (i) **upstream mirror corruption / scraping bug**, (ii) **unmodeled rule or matrix change**, (iii) **physical draw-equipment / ball-set / mixing bias**, and (iv) **digital RNG non-uniformity**. **None of the four anomalies is a scraper bug or a rule-change artifact.** All four represent genuine, time-localized departures from uniformity backed by either direct official-operator APIs or independent second-source draw-by-draw verification, and each reveals a distinct, mathematically diagnostic physical or algorithmic fingerprint:

| # | Game (`game_id`) | Anomaly Window | Wave-2 / Refined Test Statistic | Independent Verification Evidence | Mechanistic Forensic Signature | Final Pre-Publication Verdict |
| :- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Lithuania Jėga 6/30** (`lt_jega`) | **Mar 2006 – Aug 2018** (peak **2006–2009**, $n=1{,}252$) | 2006–2009 MAIN $\chi^2_{29} = 241.1$ ($p = 2.73 \times 10^{-35}$); BONUS $\chi^2_{29} = 207.4$ ($p = 7.44 \times 10^{-29}$); $r(\text{M},\text{B}) = -0.840$ | **1,252 / 1,252 draws (8,764 / 8,764 balls, 0 mismatches)** exact match against independent Lithuanian archive `loterijos.net` | **4-column vertical rack / incomplete-mixing stratification**: monotonic bonus-share gradient across `(ball-1) % 4` (`9.7% → 12.5% → 16.7% → 19.9%`); mathematically impossible under static ball-weight bias | **`CONFIRMED_DUAL_SOURCE`** |
| 2 | **Latvia Keno 20/62** (`lv_keno`) | **2011 – 2016** ($n=6{,}549$ deduplicated) | Exact Joe (1993) $\chi^2_{61} = 438.33$ (**$p = 1.78 \times 10^{-58}$**) | **20 / 21 stratified draws (400 / 400 balls)** exact match directly against **official `latloto.lv`** archive across all 6 years (1 isolated mirror copy-paste duplicate `2014-06-15 V` detected & removed) | **10-ball block / color-group depletion**: blocks `11–20` ($-8.53\sigma$) & `31–40` ($-6.64\sigma$) depleted across all 3 daily sessions ($r = +0.66\text{ to }+0.69$), ending abruptly in 2017 upon documented equipment/studio overhaul | **`CONFIRMED_DUAL_SOURCE`** |
| 3 | **Ivory Coast LONACI Loto Bonheur 5/90 — Digital** (`ci_loto_bonheur_5_90`) | **2023-Q2 – Nov 2026** ($n=5{,}412$ digital draws) | WIN $\chi^2_{89} = 342.8$ ($p = 1.84 \times 10^{-31}$); MACH $\chi^2_{89} = 223.3$ ($p = 1.60 \times 10^{-13}$); **ALL-10 $\chi^2_{89} = 470.0$ ($p = 3.76 \times 10^{-53}$)** | Direct **official LONACI JSON API** (`lotobonheur.ci`) + triple clean controls: LONACI Classic physical ($n=9{,}113, p=0.375$), LONACI Digital 2022 ($n=764, p=0.747$), Ghana NLA 5/90 ($n=5{,}457, p=0.267$) | **Repdigit diagonal (`11,22,…,88`) + `{19,79,89,90}` excess** shared across WIN & MACH ($r=+0.549$) and all 7 digital/night draw slots; repdigits peaked at `10.92%` in 2025 ($+8.74\sigma$); preliminary drop to `8.47%` after Dec 4, 2026 `entryHash` (`sha256`) rollout | **`CONFIRMED_OFFICIAL_API_NEEDS_INVESTIGATION`** |
| 4 | **Australia Super 66** (`au_super_66`) | **1990 – 2004** ($n=783$; 1991–2005 $n=783$) | 1990–2004 pooled $\chi^2_9 = 67.34$ (**$p = 5.05 \times 10^{-11}$**); 1991–2005 $\chi^2_9 = 60.71$ ($p = 9.78 \times 10^{-10}$) | Direct **official Lotterywest CSV API** corroborated by **NLA Trove** (*The Canberra Times* 1991 & 1995 listings) and **26 / 26** exact 2010 matches on `australia.national-lottery.com` | **6-barrel identical-batch digit bias**: all 6 independent 0–9 barrels favored `{1, 2, 9}` and disfavored `{0, 8, 7}` (**15 / 15 positive inter-barrel correlations**, $r_{\text{mean}} = +0.401$ vs. $+0.060$ in 2006–2026), resolving cleanly for 20+ years from 2005/2006 onward ($p=0.208$) | **`CONFIRMED_DUAL_SOURCE`** |
| *Ref* | *China Super Lotto Daletou 5/35* (`cn_dlt`) | *2007-05 – 2013-08* ($n=962$) | *Front drum $\chi^2_{34} = 283.51$ ($p = 3.91 \times 10^{-41}$); Rack-5 (`29–35`) $z = +14.13$* | *962 / 962 dual-verified (`17500.cn` vs. `500.com`) in Wave 1/2; originally reported by Zhang (2026)* | *7-ball Rack-5 (`29–35`) excess (+40–51%) on Editec Venus front drum; back drum uniform ($p=0.309$); uniform 2013–2026 ($p=0.414$)* | *`CONFIRMED_DUAL_SOURCE` (Zhang 2026)* |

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

This definitively rules out scraper corruption or mirror tampering. Furthermore, Lithuanian Gambling Control Authority (*Lošimų priežiūros tarnyba*) records confirm `Jėga` retained the exact same `6/30 + 1` same-drum matrix throughout `1996–2026`, ruling out a matrix-change artifact.

#### 2.2 Discovery of the Physical Mechanism: Main-vs-Bonus Anti-Correlation & `mod 4` Rack Stratification
Examining **both** the 6 main balls (`M`) and the 7th bonus ball (`B`, drawn without replacement from the same 30-ball drum — `0 / 8,808` overlaps) uncovered a remarkable physical fingerprint missed by main-ball-only testing:

| Era | Draws ($n$) | Main-6 Exact $\chi^2_{29}$ ($p$) | Bonus-1 Exact $\chi^2_{29}$ ($p$) | Combined 7-Ball $\chi^2_{29}$ ($p$) | Pearson $r(\text{Main}, \text{Bonus})$ *(theo. $-0.093$)* |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **1996–2005** (Pre-anomaly) | 1,797 | 33.65 ($0.252$) | 36.11 ($0.171$) | 33.97 ($0.240$) | **$-0.094$** ($p=0.622$) |
| **2006–2009** (Peak anomaly) | 1,252 | **241.06 ($2.73 \times 10^{-35}$)** | **207.41 ($7.44 \times 10^{-29}$)** | 102.22 ($4.30 \times 10^{-10}$) | **$-0.840$** ($p < 10^{-8}$) |
| **2010–2018** (Persistent tail) | 2,847 | **97.57 ($2.35 \times 10^{-9}$)** | **146.40 ($1.27 \times 10^{-17}$)** | 42.20 ($0.054$) | **$-0.745$** ($p < 10^{-5}$) |
| **2019–2026** (Post-upgrade & 2025 RNG) | 2,912 | 35.19 ($0.197$) | 30.22 ($0.406$) | 32.51 ($0.298$) | **$-0.170$** ($p=0.369$) |

**Why static ball-weight bias is mathematically ruled out:** Under any stationary per-ball selection weight $w_i$ (e.g., lighter balls drawn more readily throughout a draw) with $k=6$ and $N=30$ ($p_6 \approx 0.20 \ll 0.50$), a ball over-selected in draws 1–6 is *also* over-selected on draw 7, yielding **positive** $r(\text{Main}, \text{Bonus}) > 0$. Instead, during `2006–2018`, balls over-represented in the first 6 draws were **massively depleted** in draw 7 (e.g., in `2006–2009`, Ball `21` appeared `330` times in Main [+32%] but only `15` times in Bonus [$-64\%$, $B/(M+B)=4.3\%$ vs. $14.29\%$ expected], whereas Ball `24` appeared `196` times in Main [$-22\%$] and `77` times in Bonus [$+85\%$, $B/(M+B)=28.2\%$]). In `2010–2018`, the two opposing biases nearly cancelled in the 7-ball union ($p = 0.054$), proving **time-dependent exit ordering**.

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

### Case 2 — Latvia `lv_keno` (Latvijas Loto Keno 20/62): A 6-Year 10-Ball Block Mechanical Lototron Bias (`2011–2016`)

**Verdict:** **`CONFIRMED_DUAL_SOURCE`**

#### 2.1 Independent Official-Source Verification (`latloto.lv`)
Wave 2 sourced `lv_keno` (`2001-01-08` to `2026-12-06`, $n = 24{,}957$ draws across Morning `R`, Day `D`, and Evening `V` sessions) from `LotteryExtreme`. We cross-verified a stratified sample of **21 draws (420 ball values) spanning all 6 anomaly years (`2011–2016`)** directly against the **official VAS Latvijas Loto Keno archive** (`https://www.latloto.lv/lv/rezultati/keno/arhivs`, verification log archived at `data/raw/agent_w3_hardware_rng_and_forensics/latloto_lv_official_crosscheck.json`):

| Draw Date | Morning (`R`) Match | Day (`D`) Match | Evening (`V`) Match | Notes |
| :--- | :---: | :---: | :---: | :--- |
| `2011-05-10` | **20/20** | **20/20** | **20/20** | Exact match with `latloto.lv` |
| `2012-06-15` | **20/20** | **20/20** | **20/20** | Exact match with `latloto.lv` |
| `2012-11-20` | **20/20** | **20/20** | **20/20** | Exact match with `latloto.lv` |
| `2013-03-15` | **20/20** | **20/20** | **20/20** | Exact match with `latloto.lv` |
| `2014-06-15` | **20/20** | **20/20** | *Mirror dup of `D`* | Isolated single-row duplicate in `LotteryExtreme` (only duplicate across all 24,957 rows!) |
| `2015-07-01` | **20/20** | **20/20** | **20/20** | Exact match with `latloto.lv` |
| `2016-10-01` | **20/20** | **20/20** | **20/20** | Exact match with `latloto.lv` |

- **Exact match rate:** **20 / 21 draws (400 / 400 balls on non-duplicate draws = 100.0%)**.
- Removing the single isolated mirror duplicate (`lv_keno_2014-06-15_2`) leaves **$n = 6{,}549$ draws** in `2011–2016` with an exact Joe (1993) corrected statistic of **$\chi^2_{61} = 438.33$, $p = 1.78 \times 10^{-58}$** (confirming the duplicate had zero role in driving the anomaly).

#### 2.2 Mechanistic Signature: Cross-Session 10-Ball Block Depletion & 2016–2017 Hardware Replacement
Unlike random sampling noise, the `2011–2016` bias is **identically replicated across all three independent daily draw sessions** (`R`, `D`, `V`) and across **all six consecutive years**, then disappears instantaneously in **2017**:

- **Cross-session 62-ball frequency correlations (`2011–2016`):** $r(\text{R},\text{D}) = +0.658$ ($p = 6.2 \times 10^{-9}$), $r(\text{R},\text{V}) = +0.689$ ($p = 5.9 \times 10^{-10}$), $r(\text{D},\text{V}) = +0.678$ ($p = 1.4 \times 10^{-9}$). In contrast, during `2008–2010`, all three correlations hovered around $0.00$ (`-0.24` to `+0.18`).
- **Within-day & lag-1 overlap independence:** `R∩D = 6.52`, `D∩V = 6.51`, `R∩V = 6.45` (vs. theoretical $20^2/62 = 6.452$), ruling out draw-to-draw temporal stickiness.
- **10-Ball Block / Color-Group Profile (`2011–2016`, $n = 6{,}550$, expected `2,112.9` per ball):**

| Ball Block | Mean Count / Ball | Obs/Exp Ratio (`2012–2013` Peak) | Block $z$-Score (`2011–2016`) | `2017–2026` Post-Overhaul Obs/Exp |
| :--- | ---: | ---: | ---: | ---: |
| **`01–10`** | 2,177.7 | 1.048× | **$+5.42\sigma$** | 0.996× |
| **`11–20`** | 2,010.9 | **0.929×** | **$-8.53\sigma$** | 0.998× |
| **`21–30`** | 2,116.0 | 0.989× | $+0.26\sigma$ | 0.992× |
| **`31–40`** | 2,033.5 | **0.955×** | **$-6.64\sigma$** | 0.997× |
| **`41–50`** | 2,168.4 | 1.033× | **$+4.64\sigma$** | 1.014× |
| **`51–62`** | 2,161.2 | 1.040× | **$+4.43\sigma$** | 1.003× |

- **Hardware Alignment:** Official VAS *Latvijas Loto* rules confirm `Keno` uses physical mechanical lototrons and numbered balls at Meistaru iela 19, Riga (not software RNG), and Latvian press coverage (`la.lv`) explicitly documents that in **2016–2017** *Latvijas Loto* undertook a modernization of its Keno studio and **new draw machine hardware** — matching to the exact year the abrupt termination of the `11–20` / `31–40` depletion in `2017` (`2017` $\chi^2_{61} = 71.39, p = 0.171$; `2024` $p = 0.774$). Like China `cn_dlt` (Rack 5, 7-ball block), Latvia `lv_keno` exemplifies a **10-ball batch/color-group weight or aerodynamic discrepancy** in a pneumatic/mechanical ball set.

---

### Case 3 — Ivory Coast LONACI `ci_loto_bonheur_5_90` Digital Draws (`2023–2026`): The Repdigit-Diagonal Official-API Anomaly

**Verdict:** **`CONFIRMED_OFFICIAL_API_NEEDS_INVESTIGATION`**

#### 3.1 Official-API Provenance & Triple Control Benchmark
All `16,243` draws of `ci_loto_bonheur_5_90` (`2020-10-05` to `2026-12-22`) were retrieved directly from LONACI's **official public JSON API (`lotobonheur.ci`)** (archived raw in Wave 2 at `data/raw/agent_w2_apac_africa_expansion/ci/lonaci_loto_bonheur_all_months.json`). Each West African 5/90 draw yields **10 distinct balls without replacement from `1..90`**: 5 **Winning Numbers** (`WIN`) followed by 5 **Machine Numbers** (`MACH`, `0 / 6,176` overlap).

Comparing LONACI's Digital/Night draws (`2023–2026`) against **three independent control sets** eliminates any API-parsing or West-African-5/90-format artifact:

| Subset / Control | Draws ($n$) | Balls Tested | Exact $\chi^2_{89}$ | $p$-Value | Repdigits `{11,22,…,88}` Share *(exp. `8.89%`)* | Repdigit $z$ |
| :--- | ---: | :--- | ---: | ---: | ---: | ---: |
| **Control 1: LONACI Classic Physical Daytime** (`2020–2026`) | 9,113 | WIN (5/90) | 92.62 | **$0.375$** | **8.91%** | $+0.15$ |
| **Control 2: LONACI Digital Inaugural Year** (`2022`) | 764 | ALL-10 | 79.8 (WIN) | **$0.747$** | **8.61%** | $-0.85$ |
| **Control 3: Ghana NLA 5/90 Physical (9 games)** (`2015–2026`) | 5,457 | WIN (5/90) | 96.87 | **$0.267$** | **8.80%** | $-0.50$ |
| **LONACI Digital Draws (`2023–2026`) — WIN only** | 5,412 | WIN (5/90) | **342.8** | **$1.84 \times 10^{-31}$** | 10.49% | — |
| **LONACI Digital Draws (`2023–2026`) — MACH only** | 5,412 | MACH (5/90) | **223.3** | **$1.60 \times 10^{-13}$** | 10.01% | — |
| **LONACI Digital Draws (`2023–2026`) — ALL-10 Combined** | 5,412 | WIN + MACH (10/90) | **470.0** | **$3.76 \times 10^{-53}$** | **10.25%** | **$+11.12$** |
| **LONACI Special Weekend 1h & 3h (`2022–2026`)** | 932 | ALL-10 | — | — | **10.10%** | **$+4.10$** |
| *Preliminary: Dec 4–22, 2026 (`entryHash: sha256` era)* | *72* | *ALL-10* | — | — | ***8.47%*** | *$-0.40$* |

#### 3.2 Smoking-Gun Forensic Structure: Repdigit Diagonal + Shared Engine Across All 7 Night/Digital Slots
1. **Shared WIN & MACH Bias ($r = +0.549$):** Because `WIN` and `MACH` are disjoint draws from the same 90-ball pool, uniformity implies a slight *negative* correlation ($r \approx -0.059$). Instead, across `2023–2026` Digital draws, `WIN` and `MACH` 90-ball frequency vectors correlate at **$r = +0.5490$ ($p < 10^{-7}$)**, proving the exact same marginal non-uniformity governs all 10 drawn positions (`Pos 1` $\chi^2 = 211.0, p = 6.6 \times 10^{-12}$; repdigits elevated across `W1..W5` [`10.20%–10.86%`] and `M1..M4` [`10.03%–10.44%`]).
2. **Identical Signature Across ALL Seven Digital & Night Sub-Games:** Taking the core 90-ball ALL-10 vector of `Digital 21h / 23h / Reveil 7h` (pairwise $r = +0.31$ to $+0.38$), every other digital/night slot correlates strongly and positively with it: `Digital 22h` ($r = +0.508, p = 3.1 \times 10^{-7}$), `Digital Reveil 8h` ($r = +0.486, p = 1.2 \times 10^{-6}$), `Special Weekend 1h` ($r = +0.408, p = 6.6 \times 10^{-5}$), and `Special Weekend 3h` ($r = +0.301, p = 4.0 \times 10^{-3}$). Meanwhile, Classic daytime draws show zero correlation ($r = +0.094, p = 0.381$).
3. **The Repdigit Diagonal (`11, 22, 33, 44, 55, 66, 77, 88`) PLUS Non-Repdigit Structure (`19, 79, 90`):**
   - **Every single one of the 8 double-digit repdigits (`11–88`) ranks in the top 19 out of 90 balls**, and **6 of the top 9 balls overall** are repdigits: `88` (`743`, $+6.13\sigma$), `77` (`726`, $+5.39\sigma$), `33` (`710`, $+4.70\sigma$), `66` (`696`, $+4.09\sigma$), `44` (`696`, $+4.09\sigma$), `55` (`683`, $+3.53\sigma$), `22` (`651`, $+2.15\sigma$), `11` (`643`, $+1.80\sigma$) — averaging **`693.5`** appearances vs. `592.3` for non-repdigits (`+15.3%` excess, peaking at `10.92%` in `2025`, $z = +8.74\sigma$).
   - Crucially, **even after excluding all 8 repdigits**, the remaining 82 balls still strongly reject uniformity ($\chi^2_{81} \approx 325.1, p = 5.59 \times 10^{-31}$), led by `19` (`753`, $+6.56\sigma$), `79` (`710`, $+4.70\sigma$), and `90` (`707`, $+4.57\sigma$) vs. cold `73` (`502`, $-4.30\sigma$), `26` (`505`, $-4.17\sigma$), and `56` (`517`, $-3.65\sigma$).
   - Temporal lag-1 repeats in `Digital 21h` (`0.2517` vs. theoretical `0.2778`) confirm **draw-to-draw independence** (no copied or frozen states), isolating the issue to a **stationary non-uniform marginal generator** inside LONACI's digital draw engine active from **2023-Q2 through November 2026**.
4. **Preliminary Inflection on `2026-12-04` (`entryHash: sha256:...`):** Starting December 4, 2026, LONACI's official API began attaching cryptographic `entryHash` (`sha256:...`) and `seqNo` fields to Digital draws ($n = 72$ through Dec 22). In this preliminary 72-draw window, repdigit share returned to `8.47%` (expected `8.89%`, `b19 = 9`, `b88 = 9` vs. `9.4` expected). While $n = 72$ is too small for final confirmation, it is consistent with a late-2026 RNG/audit upgrade.
5. **Scientific Framing:** Without inspecting LONACI's proprietary source code or bet-slip distributions, empirical draw outcomes alone cannot distinguish between a flawed PRNG/seeding/digit-mapping implementation and any operational weighting mechanism. Accordingly, Lottery Atlas classifies this finding strictly as **`CONFIRMED_OFFICIAL_API_NEEDS_INVESTIGATION`** and recommends an independent GLI/BMM-standard cryptographic audit of the 2023–2026 digital draw engine.

---

### Case 4 — Australia `au_super_66` (Lotterywest / Tattersalls 6-Barrel Digit Game): Identical-Batch 6-Barrel Bias (`1990–2004`)

**Verdict:** **`CONFIRMED_DUAL_SOURCE`**

#### 4.1 Official-API & Independent Cross-Verification
`au_super_66` (`1986-11-08` Draw `#553` to `2026-12-19` Draw `#4739`, $n = 2{,}094$ weekly draws) comes directly from state-owned **Lotterywest's official CSV API** (`https://api.lotterywest.wa.gov.au/api/v1/games/2115/results-csv`), preserving exact ordered digits across all 6 independent barrels (`Winning Number 1..6`). We independently verified this official archive against two non-Lotterywest sources (archived at `data/raw/agent_w3_hardware_rng_and_forensics/au_super66_independent_crosscheck.json` & `aus_natlot_super66_2010.html`):

- **National Library of Australia Trove (*The Canberra Times*, 1991 & 1995):** Exact 6/6 matches on `1991-01-19` (`Draw #991`: `063666`) and `1991-04-20` (`Draw #1017`: `124552`), plus a 5/6 match on `1995-12-02` (`Draw #1499`: Lotterywest `542164` vs. Trove OCR `542161`, standard newsprint OCR `4`/`1` confusion).
- **`australia.national-lottery.com` (`2010` archive):** **26 / 26 draws (156 / 156 digits, 100.0%)** exact match with Lotterywest.

#### 4.2 Barrel-by-Barrel Dissection: All Six Independent Barrels Shared the Exact Same Bias
Super 66 draws one ball (`0–9`) sequentially from **six separate 10-ball mechanical barrels**. Testing each barrel independently across the three historical eras reveals an extraordinary shared-batch physical signature:

| Era (`Draws`) | Pooled $\chi^2_9$ ($p$) | Barrel 1 $\chi^2_9$ ($p$) | Barrel 2 $\chi^2_9$ ($p$) | Barrel 3 $\chi^2_9$ ($p$) | Barrel 4 $\chi^2_9$ ($p$) | Barrel 5 $\chi^2_9$ ($p$) | Barrel 6 $\chi^2_9$ ($p$) | Inter-Barrel Mean $r$ (Pos Pairs / 15) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| **`1986–1990`** ($n=217$) | 6.49 ($0.690$) | 9.87 ($0.361$) | 6.73 ($0.665$) | 11.43 ($0.247$) | 6.64 ($0.675$) | 14.66 ($0.101$) | 3.23 ($0.955$) | — |
| **`1991–2005`** ($n=783$) | **60.71 ($9.78 \times 10^{-10}$)** | **34.28 ($8.0 \times 10^{-5}$)** | **19.16 ($0.024$)** | 16.02 ($0.067$) | 14.59 ($0.103$) | **18.49 ($0.030$)** | **19.98 ($0.018$)** | **`+0.4007` (15 / 15 positive!)** |
| **`1990–2004`** *(peak, $n=783$)* | **67.34 ($5.05 \times 10^{-11}$)** | — | — | — | — | — | — | — |
| **`2006–2026`** ($n=1{,}094$) | **12.09 ($0.208$)** | 8.12 ($0.522$) | 22.84 ($0.007$) | 18.08 ($0.034$) | 8.12 ($0.522$) | 9.25 ($0.414$) | 3.75 ($0.927$) | **`+0.0599` (10 / 15 positive)** |

- **Universal Barrel Alignment (`1991–2005`, expected `78.3` per digit per barrel):**
  - **Digit `2`** exceeded expectation in **6 / 6 barrels** (`91, 98, 88, 93, 101, 99`; pooled `570` vs. `469.8`, $+21.3\%$).
  - **Digit `1`** exceeded expectation in **5 / 6 barrels** (`99, 89, 92, 73, 95, 87`; pooled `535`, $+13.9\%$).
  - **Digit `0`** fell below expectation in **6 / 6 barrels** (`64, 69, 61, 65, 66, 78`; pooled `403`, $-14.2\%$).
  - **Digit `8`** fell below expectation in **5 / 6 barrels** (`50, 62, 66, 71, 85, 69`; pooled `403`, $-14.2\%$).
- **Independence Checks:** Within-draw adjacent barrel matches (`0.5249` vs. `0.5000` theoretical) and lag-1 same-barrel repeats (`0.5665` vs. `0.6000`) confirm independent draws across barrels and weeks.
- **Physical Interpretation:** A single faulty mechanical barrel cannot explain **15 / 15 positive inter-barrel correlations ($r_{\text{mean}} = +0.401$)** across six physically separate chambers. Instead, all six barrels simultaneously loaded **identical 0–9 ball sets manufactured from the same batch/mold/ink process** — where digits with minimal ink/engraving mass (`1`, `2`) were subtly lighter/more readily captured than dense closed-loop digits (`0`, `8`) — persisting for ~14–15 years (`1990–2004`, dropping sharply in `2005` to `18.9%` `d1+d2` share) until ball-set/machine replacement restored textbook uniformity across **21 consecutive years (`2006–2026`, $p = 0.208$)**.

---

## 3. Global Hardware-Mechanism Dispersion Synthesis (`152` Flagship Games, `290` Tested Regimes)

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

## 4. Recommendations for Phase-3 Assembly, Zenodo Release & Public Web Atlas

1. **Publish all 4 Wave-2 anomalies with clear, tiered provenance badges:**
   - **`lt_jega` (`2006–2018`)**, **`lv_keno` (`2011–2016`)**, and **`au_super_66` (`1990–2004`)**: Publish as **`CONFIRMED_DUAL_SOURCE`** historical physical equipment anomalies (all three fully resolved in recent years: `lt_jega` post-2018 & RNG Jan 2025; `lv_keno` post-2017; `au_super_66` post-2005), alongside `cn_dlt` (`2007–2013`, explicitly crediting Zhang 2026).
   - **`ci_loto_bonheur_5_90` Digital (`2023–2026`)**: Publish as **`CONFIRMED_OFFICIAL_API_NEEDS_INVESTIGATION`** using neutral, strictly statistical framing (citing LONACI's own `lotobonheur.ci` API, clean Classic physical control $p = 0.375$, and preliminary post-Dec-4-2026 `entryHash` normalization).
2. **Data Hygiene Patch for Phase-3 DuckDB Build:** Flag/deduplicate the single isolated `LotteryExtreme` copy-paste row `lv_keno_2014-06-15_2` (which duplicated `2014-06-15` session `D` into session `V`, verified against official `latloto.lv`).
3. **Regime-Level Hardware Joins:** Incorporate `draw_hardware_and_rng.csv` into Phase-3 DuckDB assembly so downstream econometric & statistical notebooks can compare pre- vs. post-RNG transitions directly in **Canada (`2019-05-14`)**, **South Africa (`2017-09-08/09`)**, **Illinois (`2015-10-01`)**, **France FDJ Keno (`2020`)**, **Lithuania Jėga (`2025-01-21`)**, and **Italy Lotto Venus (`2005–2009`)**.
