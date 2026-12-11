# UMSU Data Science Tracks & Bab 3 Skeleton

Reference matrix encoded from `Template-Proposal.docx` (Program Studi Sains Data, FIKTI UMSU). Select **one primary track** matching the research contribution and output; other tracks may act as supporting approaches.

---

## 1. Five Data Science Tracks (`Tabel.1`, `Tabel 2.3`, `Tabel B.1`)

| Track | Primary Focus & Output (`Tabel.1`) | Required Evaluation Indicators (`Tabel 2.3`) | Minimal Feasibility Evidence (`Tabel B.1`) | Bab 3.1 Pipeline Stages & 3.3.4 Validation Focus |
|---|---|---|---|---|
| **Data Science Engineering** | Engineering data acquisition, integration, transformation, validation, and data workflows (*data pipeline*). **Output:** runnable and testable data architecture/pipeline. | Data completeness, consistency, validity, pipeline success rate, latency, throughput, error recovery, and maintainability. | Pipeline diagram, source/target schema, validation rules, quality and performance test scenarios. | **3.1:** Source -> ingestion -> cleaning/validation -> transformation -> storage -> orchestration -> quality/performance testing.<br>**3.3.4:** Compare baseline/manual workflow vs. new pipeline on quality, latency, throughput, and recovery. |
| **Data Science Analyst** | Descriptive, exploratory, inferential analysis, segmentation, finding communication, and decision support. **Output:** evidence-based findings, analysis report, and/or dashboard. | Effect size, confidence intervals, assumption-checked hypothesis tests, silhouette/DBI (if clustering), dashboard readability, and insight usefulness. | Analytical questions, variable definitions, statistical/EDA design, interpretation and validation plan. | **3.1:** Research questions -> data -> data audit -> EDA -> statistical/segmentation analysis -> validation -> insight & visualization.<br>**3.3.4:** Validate statistical assumptions, uncertainty, cluster stability, and insight alignment with questions. |
| **Big Data Analytics** | Processing high-volume, high-velocity, or high-variety data with distributed computing methods. **Output:** large-scale analytics pipeline and performance benchmarks. | Execution time, speedup, scale-up, throughput, CPU/RAM utilization, and computational cost or efficiency across varying data sizes. | Data scale characteristics, test environment specs, workload variation design, and performance metrics. | **3.1:** Data characteristics -> partition/cluster design -> distributed processing -> scale experiments -> benchmark -> analysis.<br>**3.3.4:** Test multiple data volume scales and worker/node configurations with documented hardware. |
| **Machine Learning Solution Architect** | End-to-end ML solution design from data to integration, deployment, service testing, and monitoring. **Output:** architecture design and operational ML prototype. | Model metrics (F1/AUC/MAE/RMSE per task), inference latency, error rate, test uptime, and data/model drift monitoring. | Service architecture diagram, data/model flow, deployment plan, integration testing, and monitoring. | **3.1:** Requirements -> data & features -> training -> validation -> packaging -> serving/API -> integration test -> monitoring.<br>**3.3.4:** Combine model metrics with endpoint/API tests, service latency, reliability, and observability. |
| **Data Science Specialist** | Deep development or application of Data Science techniques for a specific domain or problem type. **Output:** domain-relevant model/method and empirical proof. | Task-matched metrics: accuracy/F1/AUC (classification), MAE/RMSE (regression), IoU (segmentation), and relevant domain metrics. | Domain method justification, baseline, validation protocol, domain metrics, and error analysis. | **3.1:** Domain problem -> data & labels -> preprocessing -> model/baseline -> experiments -> interpretation & robustness testing.<br>**3.3.4:** Test simple baseline models, domain-appropriate validation, ablation/sensitivity, and error analysis. |

---

## 2. Exact UMSU Bab 3 Section Skeleton

Every Bab 3 methodology draft must map cleanly into these numbered sections (numbered cross-references only; never positional `"di atas/di bawah"`):

### `3.1 Prosedur dan Arsitektur Penelitian` (`Gambar 3.1`)
- End-to-end research flowchart/pipeline covering problem framing, literature review, data acquisition, data quality assurance, method/architecture design, experiment/implementation, evaluation, analysis, and conclusion.
- Must depict the track-specific stages in Section 1 and reference **Gambar 3.1** by number.

### `3.2 Data Penelitian`
Describe primary/secondary type, verifiable source, collection window, volume, granularity, format, target/labels, class imbalance (if any), access rights, and representativeness limits.
- **`3.2.1 Alat dan Instrumen`** — Hardware (CPU/RAM/GPU, worker/node configuration), software platforms, languages, libraries with exact versions, APIs/sensors/databases needed for replication.
- **`3.2.2 Parameter, Variabel, dan Definisi Operasional` (`Tabel 3.1`)** — Unit of analysis, features/independent variables, target/dependent variables, processing parameters, and evaluation measures formatted in **Tabel 3.1** (`Variabel/Parameter | Definisi Operasional | Tipe/Satuan | Sumber/Metode Ukur`).
- **`3.2.3 Kualitas, Tata Kelola, dan Etika Data`** — Planned checks for missing values, duplicates, outliers, inconsistencies, sampling bias, and leakage risk; for personal/internal/external data: anonymization (UU No. 27/2022 PDP), written access authorization/IRB/licensing, access limits, retention, and split-before-transform protocol.

### `3.3 Analisis dan Perancangan Penelitian`
- **`3.3.1 Analisis Masalah dan Kondisi Awal`** — Current workflow/analytical baseline, observed bottlenecks, root causes, stakeholders, and simple initial benchmark.
- **`3.3.2 Analisis Kebutuhan`** — Functional/non-functional requirements (only if building software/services) OR analytical/experimental requirements (data characteristics, label quality, sample size, compute, interpretability, security, stakeholder reporting needs).
- **`3.3.3 Rancangan Metode, Model, atau Arsitektur`** — Operational execution design: leak-free split strategy, preprocessing inside training folds, EDA/feature engineering, model/architecture/pipeline components, hyperparameter tuning scope (validation/CV only), and design rationale without claiming superiority prior to testing.
- **`3.3.4 Skenario Eksperimen, Pengujian, dan Validasi`** — Comparison against simple interpretable baselines, ablation/sensitivity scenarios, randomness/seed control, hardware/load conditions, quantitative/qualitative metrics (`Tabel 2.3`), and statistical significance/effect-size tests on a held-out test set.

### `3.4 Jadwal Penelitian` (`Tabel 3.2`)
- Realistic timeline aligned with academic calendar, data/hardware availability, and permits, presented in **Tabel 3.2** (literature & proposal, sempro & revision, data acquisition/audit, method design, experiments/evaluation, thesis writing, defense).

### `3.5 Luaran dan Bukti Ketercapaian`
- Concrete deliverables (technical artifacts, experiment logs, permitted shareable data/notebooks, configs, documentation, models/dashboards, evaluation comparison tables) and verification evidence, separating mandatory outcomes answering *Rumusan Masalah* from optional extensions.
