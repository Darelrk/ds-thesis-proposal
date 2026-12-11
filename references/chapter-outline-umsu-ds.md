# UMSU Data Science Proposal Outline (BAB I–III) & Golden Thread Ledger

Reference structure aligned with bundled `Template-Proposal.docx` (Prodi Sains Data, FIKTI UMSU).

## 1. Five Data Science Tracks

Select one primary track (others may serve as supporting approaches):
1. **Data Science Engineering** — Data acquisition, integration, transformation, validation, and data pipeline architecture.
2. **Data Science Analyst** — Descriptive, exploratory, inferential analysis, segmentation, insight communication, decision support.
3. **Big Data Analytics** — High-volume/velocity/variety distributed processing, scalability, throughput, speedup benchmarks.
4. **Machine Learning Solution Architect** — End-to-end ML pipeline, model serving, REST API/CI-CD/MLOps, latency, monitoring.
5. **Data Science Specialist** — Deep domain modeling/comparison (tabular, NLP, vision, time-series, anomaly, causal/XAI) with empirical proof.

## 2. Exact Chapter Outline (BAB I–III)

- **BAB I PENDAHULUAN**
  - `1.1` Latar Belakang Masalah (measurable phenomenon + verified sources)
  - `1.2` Rumusan Masalah (2–3 specific, testable questions aligned with track)
  - `1.3` Batasan Masalah (object, data source/period/license, methods/tools, baselines/scope)
  - `1.4` Tujuan Penelitian (operational verbs mapped 1-to-1 to Rumusan Masalah)
  - `1.5` Manfaat Penelitian (theoretical, practical, technical—no unproven claims)
- **BAB II LANDASAN TEORI**
  - `2.1` Studi Literatur dan Penelitian Terdahulu (`Tabel 2.1 Matriks Penelitian Terdahulu`: `Penulis (Tahun) | Data/Objek | Metode & Evaluasi | Temuan & Kelemahan`)
  - `2.2` Analisis Research Gap dan Kontribusi Penelitian (gap proven by `2.1`, testable contribution)
  - `2.3` Dasar Teori dan Konsep Inti (only concepts used in Bab 3)
  - `2.4` Metode, Algoritma, dan/atau Arsitektur yang Digunakan (formulas/pseudocode/conceptual `Gambar 2.1`)
  - `2.5` Metode Pengujian dan Evaluasi (metrics matching track per `Template-Proposal.docx` `Tabel 2.3` + split/leakage/statistical test rationale)
- **BAB III METODOLOGI PENELITIAN**
  - `3.1` Prosedur dan Arsitektur Penelitian (`Gambar 3.1` research pipeline)
  - `3.2` Data Penelitian (`3.2.1` Alat & Instrumen, `3.2.2` Parameter/Variabel/Definisi Operasional `Tabel 3.1`, `3.2.3` Kualitas, Tata Kelola, dan Etika Data / UU PDP)
  - `3.3` Analisis dan Perancangan Penelitian (`3.3.1` Masalah & Kondisi Awal, `3.3.2` Kebutuhan, `3.3.3` Rancangan Metode/Model/Arsitektur, `3.3.4` Skenario Eksperimen, Pengujian, dan Validasi)
  - `3.4` Jadwal Penelitian (`Tabel 3.2`)
  - `3.5` Luaran dan Bukti Ketercapaian

## 3. Golden Thread Ledger Template

Maintain this mapping across every transition (zero orphan rows):

| ID | Rumusan Masalah (1.2) | Tujuan (1.4) | Research Gap (2.2) | Dataset & Variables (3.2) | Method & Baselines (3.3) | Metrics & Statistical Tests (2.5 / 3.3.4) |
|---|---|---|---|---|---|---|
| RM-1 | ... | ... | ... | ... | ... | ... |

## 4. Mandatory UMSU Formatting Invariants

- **English & Citation Italics:** Italicize every English word/phrase in Indonesian prose, tables, and captions **except titles** (cover/chapter/subchapter titles and bibliography titles) and standalone acronyms/tool names; always italicize `*et al.*`.
- **No Indonesian `-` Reduplication:** Avoid `kata ulang` using `-` (`masing-masing` -> `setiap`/`tiap`, `faktor-faktor` -> `berbagai faktor`, `langkah-langkah` -> `tahapan`, `data-data` -> `data`).
- **Tables:** Place `Tabel X.Y ...` caption **above** the table; **zero color** (black borders, unshaded cells, black text).
- **Daftar Isi:** Must use a native Word **TOC** field (`TOC \o "1-3" \h \z \u`), plus TOC fields for `DAFTAR TABEL` and `DAFTAR GAMBAR`.
- **Formulas / Equations:** Must use LaTeX (`$$...$$` + `[EQNUM:(X.Y)]` + `Keterangan :`, and `$...$` inline) compiling to native Word **Equation** OMML (`m:oMathPara`).
- **5-Year Citation Recency (`<= 5 tahun` dari waktu penelitian):** All empirical evidence (`1.1`), `Tabel 2.1` SOTA studies, and method evaluations MUST come from the **last 5 years relative to `research_year`** (`year >= research_year - 5`, e.g., `2021–2026` for 2026 research). For foundational methods, prefer verified `<= 5`-year peer-reviewed explanations/surveys (only tag an older origin paper `[SEMINAL >5TH]` alongside a `<= 5`-year source if advisor allows).
- **Every Method Explained & Cited (`No Naked Methods`):** Every named algorithm, technique, metric, or test (`XGBoost`, `SMOTE`, `SHAP`, `IndoBERT`, `McNemar`, etc.) mentioned in Bab 1, 2, or 3 MUST include a clear explanation of what it is AND a verified `<= 5`-year citation (`ds-citation-crawler`).
