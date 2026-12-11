# Bab 2 Checklist & UMSU Templates (`Template-Proposal.docx`)

Reference guide for **BAB II LANDASAN TEORI** aligned with `Template-Proposal.docx` (Prodi Sains Data, FIKTI UMSU).

---

## 1. Exact UMSU Bab 2 Section Skeleton

Never rename or reorder these five subchapters:
- `2.1 Studi Literatur dan Penelitian Terdahulu` (`Tabel 2.1`)
- `2.2 Analisis Research Gap dan Kontribusi Penelitian` (`Tabel 2.2` pattern)
- `2.3 Dasar Teori dan Konsep Inti`
- `2.4 Metode, Algoritma, dan/atau Arsitektur yang Digunakan` (`Gambar 2.1`, `[EQNUM:(2.x)]`)
- `2.5 Metode Pengujian dan Evaluasi` (`Tabel 2.3` indicators, split/leakage/statistical test rationale)

---

## 2. `2.1` Comparative SOTA & `Tabel 2.1` Layout

Synthesize **last-5-years studies (`year >= research_year - 5`)** comparatively across dataset traits, experimental setup, baselines, metrics, and limitations (never include `> 5`-year papers in `Tabel 2.1`, and never list disconnected summaries). Place the caption **ABOVE** the zero-color black-and-white table (`#000000` borders, no shading, `*et al.*` italicized):

**Tabel 2.1 Matriks Penelitian Terdahulu**

| Penulis (Tahun) | Data/Objek | Metode & Evaluasi | Temuan & Kelemahan |
|---|---|---|---|
| *Author et al.* (2024) | Sumber, volume, periode | Metode, *baseline*, metrik | Hasil terlapor, keterbatasan terukur |

> Respect `[FULL-TEXT]` vs. `[ABSTRACT-ONLY]` boundaries from `ds-citation-crawler`: never infer hyperparameters, split ratios, or baselines from an abstract alone, and never leave `[Sitasi: ...]` placeholders.

---

## 3. `2.2` Gap & Contribution Patterns (`Template-Proposal.docx` `Tabel 2.2`)

Every gap must trace directly to documented weaknesses in `Tabel 2.1`—never write `"belum pernah dilakukan"`:

| Bidang Keilmuan | Pola Celah dari Literatur (`Tabel 2.2`) | Contoh Kontribusi Terukur |
|---|---|---|
| **Data Science Engineering** | Pemeriksaan kualitas dan pemrosesan data belum terotomasi | Rancangan *pipeline* serta pengujian *error rate* dan waktu proses |
| **Data Science Analyst** | Analisis faktor belum cukup dijelaskan atau tervalidasi | Analisis inferensial/segmentasi dengan interpretasi dan validasi |
| **Big Data Analytics** | *Benchmark* skala/konfigurasi komputasi belum memadai | Eksperimen *throughput*, *speedup*, dan efisiensi sumber daya |
| **Machine Learning Solution Architect** | Model belum diuji sebagai layanan operasional | Arsitektur *serving*, integrasi API, *monitoring*, dan pengujian |
| **Data Science Specialist** | Metode tertentu belum diuji pada karakteristik domain | Perbandingan model dan analisis kesalahan/ketahanan |

---

## 4. `2.3–2.4` Core Theory, Native Equations `[EQNUM:(2.x)]` & `Gambar 2.1`

- **`2.3` Track-Scoped Theory Only:** Explain only concepts used in Bab 3 (`ETL/ELT`/validasi untuk Engineering; statistika inferensial/segmentasi untuk Analyst; partisi/komputasi terdistribusi untuk Big Data; *feature pipeline*/*serving*/MLOps untuk ML Architect; metode domain spesifik untuk Specialist). Strip textbook filler (`"Python adalah bahasa pemrograman..."`).
- **`2.4` Method Logic, No Naked Methods & `Gambar 2.1`:** Every named algorithm, resampling technique, XAI method, metric, or statistical test (e.g., `XGBoost`, `SMOTE`, `SHAP`, `MCC`, `McNemar`) MUST be clearly explained (what it is and how it works in `2.3`/`2.4`/`2.5`) AND cited with a verified `<= 5`-year peer-reviewed reference from `ds-citation-crawler` (if an advisor allows the older origin paper, tag it `[SEMINAL >5TH]` and always pair it with a `<= 5`-year study). Generate `Gambar 2.1` via `../diagram-design/SKILL.md`, cite by number (`Gambar 2.1`), and place the caption **below** the figure.
- **Native Equation Format (`[EQNUM:(2.x)]`):** Every mathematical formula must use LaTeX `$$...$$` for OMML compilation, numbered sequentially, and followed by `Keterangan :`:

```markdown
Evaluasi kesalahan prediksi dapat dilakukan menggunakan *Mean Absolute Error* (MAE), sebagaimana ditunjukkan pada Persamaan (2.1).

$$
\text{MAE} = \frac{1}{n} \sum_{i=1}^{n} |y_i - \hat{y}_i|
$$

[EQNUM:(2.1)]

Keterangan :

$\text{MAE}$ : rata-rata kesalahan absolut

$y_i$ : nilai aktual ke-$i$

$\hat{y}_i$ : nilai prediksi ke-$i$

$n$ : jumlah pengamatan
```

---

## 5. `2.5` Evaluation Indicators (`Template-Proposal.docx` `Tabel 2.3`)

Justify metric formulas, *baseline* comparisons, leak-free split strategy (e.g., *time-based split* for time series), *cross-validation*, statistical tests, and sensitivity analysis:

| Bidang Keilmuan | Indikator Evaluasi yang Relevan (`Tabel 2.3`) |
|---|---|
| **Data Science Engineering** | *Data completeness*, *consistency*, *validity*, *pipeline success rate*, *latency*, *throughput*, pemulihan *error*, kemudahan pemeliharaan |
| **Data Science Analyst** | Ukuran efek, interval kepercayaan, uji hipotesis sesuai asumsi, *silhouette*/*DBI* (jika *clustering*), keterbacaan *dashboard*, kegunaan *insight* |
| **Big Data Analytics** | *Execution time*, *speedup*, *scale-up*, *throughput*, penggunaan CPU/RAM, efisiensi komputasi pada variasi ukuran data |
| **Machine Learning Solution Architect** | Metrik model (*F1*/*AUC*/*MAE*/*RMSE* sesuai tugas), *latency inference*, *error rate*, *uptime* uji, *monitoring* *data*/*model drift* |
| **Data Science Specialist** | Metrik sesuai masalah: *accuracy*/*F1*/*PR-AUC*/*MCC* (klasifikasi), *MAE*/*RMSE* (regresi), *IoU* (segmentasi), serta metrik domain relevan |

---

## 6. UMSU PUEBI & Hygiene Pre-Submission Check

- [ ] Exact UMSU headings `2.1`–`2.5` (no `Kerangka Pemikiran` or textbook filler).
- [ ] **5-Year Citation Window:** 100% of `Tabel 2.1` / `2.2` citations are within the **last 5 years (`year >= research_year - 5`)**; `2.3–2.5` method citations prioritize `<= 5`-year verified studies.
- [ ] **No Naked Methods:** Every named algorithm, resampling technique, XAI method, metric, and statistical test (`XGBoost`, `SMOTE`, `SHAP`, etc.) has both a clear theoretical explanation and a verified citation.
- [ ] All `Tabel 2.1` entries verified via `ds-citation-crawler` with zero `[Sitasi: ...]` placeholders or `[ABSTRACT-ONLY]` overreach.
- [ ] Table captions **above** zero-color tables; `Gambar 2.1` caption **below** figure; numbered cross-refs only (zero `"di atas/di bawah"`).
- [ ] All formulas in LaTeX `$$...$$` + `[EQNUM:(2.x)]` + `Keterangan :`.
- [ ] English words (except titles and standalone acronyms/tools) and `*et al.*` italicized; zero `-` reduplications (`masing-masing`, `faktor-faktor`, `data-data`).
