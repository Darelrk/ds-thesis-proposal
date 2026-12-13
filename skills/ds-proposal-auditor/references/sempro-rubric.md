# UMSU Sempro Audit Rubric & Examiner Question Bank

Reference rubric encoded from bundled `Template-Proposal.docx` (Program Studi Sains Data, FIKTI UMSU) for auditing Data Science thesis proposals (Bab I–III) before *Seminar Proposal* (Sempro).

---

## 1. UMSU `Lampiran B`: 10-Point Proposal Feasibility Checklist

Audit every item below against the manuscript. Missing mandatory items trigger `NEEDS REVISION` or `BLOCKER` as indicated.

| # | Checklist Item (`Lampiran B` Exact Criteria) | Audit Target & Minimum Pass Bar | Severity if Failed |
|---|---|---|---|
| 1 | **Judul, satu bidang utama, objek, dan kontribusi sesuai dengan ruang lingkup Sains Data.** | Cover/Bab I declares **one primary DS track**, specific object, and measurable DS contribution. | `BLOCKER` if out-of-scope or missing track/object |
| 2 | **Latar belakang dilengkapi masalah terukur dan sumber rujukan yang relevan.** | Bab 1.1 presents quantified problem evidence, prior-work limits, and verified academic citations within the **last 5 years (`year >= research_year - 5`)**. | `NEEDS REVISION` (or `BLOCKER` if zero citations or stale `> 5`-year stats) |
| 3 | **Rumusan masalah, tujuan, dan indikator keberhasilan saling terhubung.** | Every *Rumusan Masalah* (`RM`) maps 1:1 to *Tujuan* (`1.4`), Bab 2 theory, Bab 3 method, and evaluation metric (`1.4` / `2.5` / `3.3.4`). | `BLOCKER` if any orphan RM or mismatched target type |
| 4 | **Tinjauan pustaka membandingkan penelitian terdahulu dan mendukung *research gap*.** | `Tabel 2.1` compares **100% last-5-years studies (`year >= research_year - 5`)** critically (data, methods, metrics, limitations—never `> 5`-year SOTA or summary lists); Bab 2.2 proves the gap. | `BLOCKER` if any `Tabel 2.1` citation exceeds 5 years or gap unsubstantiated |
| 5 | **Pemilihan metode/arsitektur/algoritma dapat dijelaskan secara ilmiah.** | **No Naked Methods:** Bab 1, 2.3–2.4 & 3.3.3 define **every** named algorithm, resampling technique, XAI tool, metric, and statistical test (`XGBoost`, `SMOTE`, `SHAP`, etc.) with a verified `<= 5`-year citation (`ds-citation-crawler`; optional `[SEMINAL >5TH]` only alongside a `<= 5`-year source) and scientific justification. | `BLOCKER` if any named method lacks explanation, verified citation, or recency |
| 6 | **Sumber, hak akses, karakteristik, dan kualitas data dijelaskan.** | Bab 3.2 specifies primary/secondary source, period, volume, granularity, target/labels, class balance, license/permission, and quality audit plan. | `BLOCKER` if access rights/source unstated or fabricated |
| 7 | **Desain *split data*, *baseline*, skenario eksperimen, dan metrik dijelaskan.** | Bab 3.3.3–3.3.4 define leak-free split (temporal/group/stratified), ≥1 simple interpretable baseline, experiment protocol, and task-matched metrics. | `BLOCKER` if leakage present, no baseline, or wrong metric |
| 8 | **Potensi *data leakage*, bias, privasi, dan reproduksibilitas dipertimbangkan.** | Bab 3.2.1 & 3.2.3 enforce split-before-fit, seed/version logging, sampling-bias awareness, and UU No. 27/2022 PDP anonymization/IRB for human/health/personal data. | `BLOCKER` if unmitigated leakage or raw PII/health data risk |
| 9 | **Luaran dan bukti ketercapaian dinyatakan dengan jelas dan realistis.** | Bab 3.5 distinguishes mandatory deliverables answering RM from optional extras, with concrete verification evidence and realistic schedule (`3.4`). **Zero pre-research outcome numbers.** | `BLOCKER` if Bab 3 contains fabricated/unexecuted results (`MAE = 0.08`, `94.2%`) |
| 10 | **Tabel, gambar, kutipan, dan daftar pustaka mengikuti format yang konsisten.** | Numbered cross-references (`Tabel X.Y`, `Gambar X.Y`, `Persamaan (X.Y)` + `Keterangan :`); **table captions placed ABOVE tables** (figures below); **zero positional references** (`"di atas"`, `"di bawah"`, `"berikut ini"`); **zero-color tables** (pure black borders/text, no shading); **all English terms (except titles) & `*et al.*` italicized**; **zero Indonesian `-` reduplications** (`masing-masing`, `faktor-faktor`, `data-data`); **native Word TOC** for `DAFTAR ISI`; **native OMML equations** (`$$...$$`); APA 7 consistency; A4, TNR 12pt, 2.0 spacing, 3-3-4-3 cm margins. | `NEEDS REVISION` (or `BLOCKER` if unverified/fake DOIs) |

---

## 2. UMSU `Tabel B.1`: Per-Track Minimal Feasibility Evidence

Check the proposal against its declared **primary track** (from `Template-Proposal.docx` `Tabel.1`, `Tabel 2.3`, and `Tabel B.1`):

| Track | Primary Focus & Required Output (`Tabel.1`) | Minimal Evidence Required in Proposal (`Tabel B.1`) | Mandatory Evaluation Indicators (`Tabel 2.3` / `3.3.4`) |
|---|---|---|---|
| **Data Science Engineering** | Data acquisition, integration, transformation, validation, and *data pipeline* workflows. **Output:** runnable, testable data architecture/pipeline. | Pipeline diagram (`Gambar 3.1`), source/target schema, validation rules, quality & performance test scenarios. | Data completeness, consistency, validity, pipeline success rate, latency, throughput, error recovery, maintainability; baseline vs. new pipeline comparison. |
| **Data Science Analyst** | Descriptive, exploratory, inferential analysis, segmentation, communication, and decision support. **Output:** evidence-based findings, report, and/or dashboard. | Analytical questions, operational variable definitions (`3.2.2`), statistical/EDA design, interpretation & validation plan. | Effect size, confidence intervals, assumption-checked hypothesis tests, silhouette/DBI (clustering), dashboard readability, insight usefulness. |
| **Big Data Analytics** | Processing high-volume/velocity/variety data with distributed computing. **Output:** large-scale analytics pipeline and performance benchmarks. | Data scale characteristics, compute/cluster test environment specs (`3.2.1`), workload variation design, performance metrics. | Execution time, speedup, scale-up, throughput, CPU/RAM usage, compute efficiency across varying data volumes & worker/node counts vs. single-node baseline. |
| **Machine Learning Solution Architect** | End-to-end ML solution from data to integration, deployment, service testing, and monitoring. **Output:** architecture design & operational ML prototype. | Service architecture diagram, data/model flow, deployment plan, integration test plan, monitoring design. | Task model metrics (`F1`/`AUC`/`MAE`/`RMSE`), inference latency, error rate, test uptime, data/model drift monitoring. |
| **Data Science Specialist** | Deep development or domain adaptation of DS methods on a specific problem. **Output:** domain model/method and empirical proof. | Domain method justification, simple baseline, domain-appropriate validation protocol, domain metrics, error/robustness analysis plan. | Task-matched metrics (`Accuracy`/`F1`/`AUC` for classification; `MAE`/`RMSE`/`MAPE` for regression; `IoU` for segmentation) + statistical significance/ablation/XAI if claimed. |

---

## 3. Abstract-Only Overreach Matrix

Every cited paper carries an implicit or explicit read-depth tag (`[FULL-TEXT]` vs. `[ABSTRACT-ONLY]` vs. `[STATIC-CODE]`). Audit claims against what the verified source actually supports:

| Claim Category | Allowed under `[ABSTRACT-ONLY]` | Forbidden without `[FULL-TEXT]` (`BLOCKER` / Flag) |
|---|---|---|
| **Core Objective & Domain** | High-level research problem, dataset name/domain, and named primary model/approach stated in the abstract. | Claiming unstated domain scope, sub-cohorts, or inclusion/exclusion criteria. |
| **Hyperparameters & Architecture Details** | General architecture family named in abstract (e.g., "uses XGBoost" or "uses LSTM"). | Specific hyperparameters (`lr=0.001`, `max_depth=6`, `epochs=100`), layer counts, loss weights, or feature engineering steps not written in the abstract. |
| **Data Splits & Preprocessing** | Sample count or timeframe **only if** explicitly printed in the abstract. | Claiming specific train/val/test ratios (`80/20`), cross-validation folds (`10-fold CV`), SMOTE/imputation pipelines, or leakage controls not stated in the abstract. |
| **Baselines & Ablations** | Named baseline comparisons or headline metrics **verbatim** from the abstract. | Attributing undocumented baseline scores, intermediate table numbers, ablation drops, or statistical test p-values (`p < 0.05`) unseen in the abstract. |
| **Limitations / Gap Proof** | Limitations explicitly acknowledged in the abstract. | Inventing methodological flaws (e.g., "their paper ignored normalization") without reading the full text. |

### Source Verdict Discipline (`UNVERIFIABLE` vs. `FABRICATED` vs. `RETRACTED`)

- **`RETRACTED` / `DISPUTED` (`BLOCKER`):** Run `../ds-citation-crawler/scripts/retraction_check.py --bib <file.bib>`. Any cited work flagged `retracted` or `disputed` must be removed or replaced unless explicitly critiqued as retracted literature.
- **`UNVERIFIABLE` (`NEEDS REVISION`):** Crossref/OpenAlex/DataCite is unreachable (`timeout`, `HTTP 429/5xx`, unusable empty `200 {}`) or the document is an offline/non-DOI grey report (`[NEEDS VERIFICATION]`). **Never** label unreachable lookups as `FABRICATED`.
- **`FABRICATED` / `MISMATCH` (`BLOCKER`):** DOI returns `HTTP 404` across Crossref/DataCite/doi.org or resolves to a completely different paper title (`doi_title_mismatch`).

---

## 4. Sempro Examiner Question Bank (*Dosen Penguji*)

Select **5–8 probing questions** tailored to the proposal's track and audit findings, pairing each question with concrete defense guidance.

### A. Cross-Track Core Questions (All Proposals)
1. **Data Leakage & Split Integrity:** *"Di Bab 3 Anda melakukan scaling/imputasi/SMOTE—kapan tepatnya proses tersebut di-`fit` terhadap split data latih dan uji, dan mengapa split Anda aman dari kebocoran temporal atau entitas?"*
   - **Defense Point:** Show exact split-first order (`split -> fit on train fold only -> transform val/test`), citing temporal/group boundaries where applicable.
2. **Baseline Justification:** *"Mengapa Anda langsung memilih model/arsitektur kompleks ini; seberapa besar margin perbaikan minimal terhadap baseline sederhana (Naive/ARIMA/Logistic Regression/single-node) agar kontribusi dinyatakan bermakna?"*
   - **Defense Point:** Present the simple interpretable baseline in `3.3.4`, explain its failure mode on the domain data, and state paired comparison criteria.
3. **Statistical Significance & Reproducibility:** *"Jika selisih metrik antar model hanya 1–2%, bagaimana Anda membuktikan perbedaan itu signifikan secara statistik dan bukan kebetulan random seed?"*
   - **Defense Point:** Specify repeated runs/folds, fixed seeds, confidence intervals, and paired tests (e.g., McNemar, Wilcoxon signed-rank, Diebold-Mariano, or paired t-test with effect size).
4. **Data Governance, Licensing & UU PDP No. 27/2022:** *"Dari mana izin akses data ini diperoleh, bagaimana lisensinya, dan atribut pribadi/sensitif apa yang dihapus atau dianonimkan sebelum penyimpanan?"*
   - **Defense Point:** Cite written permission/open license (`CC BY`/ToS), explicit PII stripping/salted hashing at ingestion, and IRB/ethics clearance for health/human data.
5. **Feasibility, Risks & Fallback Plan:** *"Jika API/sumber data utama gagal diakses atau label tidak mencukupi dalam jadwal 6 bulan, apa rencana cadangan (*fallback*) Anda tanpa mengubah rumusan masalah?"*
   - **Defense Point:** Point to pre-vetted backup benchmark/open dataset and realistic `Tabel 3.3` milestones.
6. **Pre-Research Discipline:** *"Angka evaluasi di Bab 3 ini berasal dari studi literatur, uji coba awal terverifikasi, atau hasil yang belum dijalankan?"*
   - **Defense Point:** Never place unexecuted outcomes in Bab 3; separate cited prior benchmarks (`Tabel 2.1`) from planned experimental targets (`3.3.4`).

### B. Track-Specific Examiner Probes
- **Data Science Engineering:** *"Bagaimana skema validasi menangani *schema drift*, data duplikat, atau kegagalan parsial (*idempotency & retry*) pada pipeline ETL Anda, dan bagaimana latensi diukur terhadap proses manual?"*
- **Data Science Analyst:** *"Asumsi statistik apa yang harus dipenuhi sebelum uji hipotesis/segmentasi Anda valid, dan bagaimana Anda memvalidasi stabilitas klaster atau kegunaan *insight* bagi pengambil keputusan?"*
- **Big Data Analytics:** *"Pada skala data berapa pendekatan *single-node* benar-benar gagal sehingga *distributed computing* diperlukan, dan bagaimana spesifikasi node/worker dikontrol agar *speedup* dan *scale-up* adil?"*
- **Machine Learning Solution Architect:** *"Berapa target *inference latency* (p95/p99) dan *throughput* API saat melayani beban uji, serta mekanisme apa yang mendeteksi *data drift* atau *model drift* setelah deployment?"*
- **Data Science Specialist:** *"Jika Rumusan Masalah menanyakan faktor dominan atau ketahanan model, metode interpretabilitas (mis. SHAP/LIME/feature permutation) dan skenario *error analysis* apa yang membuktikannya?"*
