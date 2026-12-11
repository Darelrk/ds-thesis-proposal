# Title Anatomy, KBBI Audit, Track Risk Checklists & Starter Research Notes

Reference companion for `ds-proposal-title-deconstructor` aligned with UMSU Prodi Sains Data (`Template-Proposal.docx`, `Lampiran B`, and `Tabel B.1`).

---

## 0. KBBI Lexical & *Kata Baku* Check (`scripts/kbbi_lookup.py`)

Run `python scripts/kbbi_lookup.py --title "<judul>"` first to verify Indonesian terms against **KBBI**:
- Present a concise table (`Kata Kunci Judul | Status Baku | Arti KBBI / Rujukan Ilmiah | Catatan Ujian Sempro`).
- Flag non-baku forms immediately (`analisa` -> `analisis`, `resiko` -> `risiko`, `metoda` -> `metode`, `sistim` -> `sistem`, `tehnik` -> `teknik`, `obyek` -> `objek`).
- Separate Indonesian KBBI terms from English/technical terms (`IndoBERT`, `SMOTE`, `XGBoost`, *mobile banking*) so the student knows which terms are defined via KBBI vs. Bab 2 scientific literature.

---

## 1. Five-Column Title Anatomy Table

Break every candidate or assigned thesis title into these 5 explicit columns before drafting Bab 1:

| `Object/Domain` | `Core Problem` | `Primary DS Method` | `Implied Baseline/Comparison` | `Target Output/Metric` |
|---|---|---|---|---|
| Specific entity, dataset/platform, language, and timeframe (e.g., ulasan aplikasi mobile Indonesia 2024) | Measurable analytical/engineering bottleneck (e.g., ketimpangan kelas sentimen, peramalan permintaan, latensi pipeline) | Exact algorithm, architecture, or pipeline family named in title (e.g., IndoBERT + SMOTE, XGBoost + SHAP, Spark ETL) | >=1 simple interpretable comparator or existing workflow (e.g., TF-IDF + Logistic Regression, Naive Bayes, single-node script) | Task-matched metric & deliverable (e.g., Macro-F1 / PR-AUC, MAE/RMSE, speedup/throughput, API latency) |

### Common Hidden Technical Incompatibilities to Flag Early

- **Resampling (`SMOTE`/ADASYN) on text/images:** `SMOTE` operates on continuous numeric feature vectors (TF-IDF or dense embeddings), never raw token strings—and must fit **only inside training folds** after splitting.
- **Sequence models (`LSTM`/`GRU`/Temporal Transformer) on non-sequential rows:** Requires explicit time ordering or token sequences; tabular cross-sectional data without temporal dependence should use tree ensembles (`XGBoost`/`LightGBM`) or justified baselines.
- **Pretrained LLMs/Transformers (`IndoBERT`/`RoBERTa`) + traditional resampling:** Mixing frozen vs. fine-tuned embeddings with oversampling changes the training pipeline; clarify whether embeddings are extracted first or class-weighted loss is used instead.
- **"Analisis Faktor Dominan" without XAI/Statistical Inference:** Asking for dominant factors in `RM` requires explicit interpretability (`SHAP`, permutation importance, regression coefficients, or statistical tests) in Bab 2 & Bab 3.
- **Real-time / Deployment claims (`Dashboard`, `REST API`, `Monitoring`) on `Specialist` scope:** Either lock `Machine Learning Solution Architect` with latency/uptime tests (`Tabel B.1`) or narrow the title to offline modeling (`Data Science Specialist`).

---

## 2. UMSU DS Track Lock & Per-Track Risk Checklist

Lock **1 primary track** (`Tabel.1` / `Tabel B.1`) and check all 5 risk classes:

### A. Track Selection & `Tabel B.1` Minimal Sempro Evidence

| UMSU DS Track | Primary Output (`Tabel.1`) | `Tabel B.1` Minimal Evidence Required in Proposal |
|---|---|---|
| **Data Science Engineering** | Runnable, testable data architecture / ETL-ELT pipeline | Pipeline diagram (`Gambar 3.1`), source/target schema, validation rules, quality & performance test scenarios |
| **Data Science Analyst** | Evidence-based analytical findings, report, and/or dashboard | Analytical questions, operational variable definitions (`3.2.2`), statistical/EDA design, validation & interpretation plan |
| **Big Data Analytics** | Large-scale distributed analytics pipeline & benchmarks | Data scale characteristics, cluster/node specs (`3.2.1`), workload variation design, speedup/scale-up metrics |
| **Machine Learning Solution Architect** | End-to-end ML architecture & operational serving prototype | Service architecture diagram, data/model flow, deployment plan, integration test plan, drift monitoring design |
| **Data Science Specialist** | Domain-adapted DS model/method & empirical evaluation | Domain method justification, simple baseline, leak-free validation protocol, domain metrics, error/robustness plan |

### B. Per-Track 5-Class Risk Audit Checklist

| Risk Class | Engineering | Analyst | Big Data | ML Architect | Specialist |
|---|---|---|---|---|---|
| **1. Legal/ToS & UU PDP No. 27/2022** | Source API/DB access permits; PII masking at ingestion; schema retention policy | Written org data permit; anonymization of demographic/survey IDs | Distributed log/stream PII stripping; cluster storage governance | API auth, consent, PII scrubbing before inference logging | `robots.txt`/ToS compliance; salted SHA-256 ID hashing; open dataset fallback |
| **2. Data Leakage & Split Traps** | Backfill vs. live stream cutoff; idempotent deduplication across partitions | Exploratory peeking vs. confirmatory test holdout; multiple-testing correction | Partition skew leaking entity IDs across train/test or benchmark shards | Feature store point-in-time joins; train-only scalers saved in serving artifact | Temporal/group split (no random split on time/users); split-before-fit (`SMOTE`/TF-IDF) |
| **3. Labeling & Ground-Truth Validity** | Schema contract & golden-record validation rules | Operational construct definitions; survey/coding reliability | Ground-truth bottleneck on high-volume streams; weak-label noise | Feedback-loop label delay & drift ground-truth collection | Proxy label mismatch (e.g., 1–5 stars vs. sentiment); Cohen's Kappa protocol |
| **4. Compute/Hardware & Reproducibility** | Docker/orchestrator versions; retry/backfill determinism | Exact statistical library versions (`scipy`, `statsmodels`), random seeds | Single-node vs. multi-node hardware parity; memory/shuffle spills | Container specs, GPU/CPU inference budget, pinned model artifact hash | VRAM/RAM limits for transformers/CV; exact HuggingFace/checkpoint IDs & seeds |
| **5. Scope Creep & Baseline Fairness** | Comparing new pipeline vs. existing manual/script baseline on identical volume | Limiting hypotheses to `RM` count; reporting effect sizes & CIs | Isolating data-size/node scaling variables from model tuning | Deferring multi-region HA if prototype scope; identical test set vs. offline baseline | >=1 simple interpretable baseline; equal hyperparameter search budget |

---

## 3. Starter Research Notes & Advisor Meeting Checklist (`What to Note Down`)

Copy and maintain this structured log from Day 1 so every Bab 1–3 decision stays traceable:

```yaml
decisions_confirmed:
  tentative_title_id: ""
  tentative_title_en: ""
  primary_umsu_track: "" # Engineering | Analyst | Big Data | ML Architect | Specialist
  core_object_and_period: ""
  primary_method_and_baselines: [] # include >=1 simple interpretable baseline
  primary_and_secondary_metrics: []
  scope_exclusions: [] # what will NOT be built/tested

dataset_provenance_stats:
  primary_source_name_and_url: ""
  access_method_and_license: "" # official API / open dataset / org letter; robots.txt & ToS checked
  fallback_open_dataset: "" # Kaggle / HuggingFace / Zenodo / BPS fallback if primary fails
  uu_pdp_27_2022_pii_fields_to_hash_or_drop: []
  expected_sample_size_and_granularity: ""
  class_distribution_or_missingness_notes: ""

annotation_rules: # fill if supervised/semi-supervised labeling is needed
  label_schema_and_definitions: ""
  proxy_label_risks: "" # e.g., rating != sentiment
  annotator_count_and_kappa_target: "" # e.g., >=2 annotators, Cohen's Kappa >= 0.75
  tie_breaker_protocol: ""

experiment_repro_log:
  hardware_environment: "" # CPU, RAM, GPU/VRAM, Colab/Kaggle/local
  software_and_checkpoint_ids: [] # exact library versions + pretrained model IDs
  split_strategy: "" # temporal / group / stratified + train-val-test ratio
  leakage_guards: [] # split-before-fit rules
  random_seed_policy: "" # e.g., seeds [42, 123, 456] + statistical test

advisor_questions_to_ask_now:
  - "Apakah track utama yang disetujui untuk judul ini adalah [TRACK] dengan bukti minimal Tabel B.1 berupa [DELIVERABLE]?"
  - "Apakah sumber data [SOURCE] dan fallback dataset [FALLBACK] dapat disetujui secara legal/akses untuk Bab 3?"
  - "Apakah baseline pembanding [BASELINE] dan metrik evaluasi utama [METRIC] sudah sesuai ekspektasi Prodi?"
  - "Jika menggunakan pelabelan manual/proxy, apakah aturan anotasi dan target Cohen's Kappa sudah memadai?"
  - "Apakah batasan komputasi/perangkat keras [HARDWARE] dan cakupan eksperimen realistis untuk tenggat Sempro?"
```
