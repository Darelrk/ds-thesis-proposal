# Bab 1 Checklist & UMSU Templates (`Template-Proposal.docx`)

Reference guide for **BAB I PENDAHULUAN** aligned with `Template-Proposal.docx` (Prodi Sains Data, FIKTI UMSU).

---

## 1. `1.1 Latar Belakang Masalah` (4-Layer Funnel, 4–7 Paragraphs)

Build 4–7 connected paragraphs without filler or off-topic generalities:

1. **Layer 1 — Konteks Makro & Bukti Awal Terverifikasi:** Real-world context supported by verifiable official reports (BPS, OJK, BI, Kemenkes) or peer-reviewed studies from the **last 5 years (`year >= research_year - 5`)** via `ds-citation-crawler`. Never write unsourced percentages (e.g., `"merugikan 30%"`).
2. **Layer 2 — Masalah Spesifik Domain (`Tabel 1.1`):** Anchor the concrete bottleneck to the selected track:

| Bidang Keilmuan | Masalah yang Perlu Dibuktikan (`Template-Proposal.docx` `Tabel 1.1`) |
|---|---|
| **Data Science Engineering** | Masalah kualitas, interoperabilitas, ketepatan waktu, integritas, dan keandalan penyediaan data. |
| **Data Science Analyst** | Kesenjangan pemahaman pola atau faktor yang memengaruhi suatu fenomena dan kebutuhan keputusan berbasis data. |
| **Big Data Analytics** | Kendala waktu proses, volume, biaya komputasi, skala, atau kemampuan menangani data bertumbuh. |
| **Machine Learning Solution Architect** | Kesenjangan antara model eksperimen dan solusi *machine learning* yang dapat diintegrasikan, dipantau, serta digunakan. |
| **Data Science Specialist** | Keterbatasan akurasi, generalisasi, interpretabilitas, atau kesesuaian metode untuk domain khusus. |

3. **Layer 3 — Ringkasan & Keterbatasan Penelitian Terdahulu:** Briefly synthesize prior methods and their documented limitations (respect `[FULL-TEXT]` vs. `[ABSTRACT-ONLY]` boundaries).
4. **Layer 4 — Solusi Usulan & Fokus Terukur:** State the selected DS method/architecture, briefly explain what every named method/technique does with a verified foundational citation via `ds-citation-crawler` (e.g., explain *XGBoost* + cite Chen & Guestrin, 2016; explain *SMOTE* + cite Chawla *et al.*, 2002), state expected measurable contribution, and lock the primary UMSU DS track—with **zero pre-research accuracy/error claims**.

---

## 2. `1.2 Rumusan Masalah` (`Tabel 1.2` Per-Track Patterns)

Write **2–3 specific, testable questions** matched to the object, data, and track (do not copy all examples verbatim):

| Bidang Keilmuan | Contoh Arah Pertanyaan Penelitian (`Template-Proposal.docx` `Tabel 1.2`) |
|---|---|
| **Data Science Engineering** | Bagaimana rancangan *data pipeline* memengaruhi kelengkapan, konsistensi, dan latensi pemrosesan data dibanding proses awal? |
| **Data Science Analyst** | Pola atau faktor apa yang dominan dalam data, dan seberapa kuat bukti statistik yang mendukung interpretasinya? |
| **Big Data Analytics** | Bagaimana perubahan volume data dan jumlah *node*/*worker* memengaruhi waktu proses, *throughput*, dan skalabilitas? |
| **Machine Learning Solution Architect** | Bagaimana model *machine learning* diintegrasikan ke layanan dan dipantau tanpa mengabaikan kinerja prediksi serta latensi sistem? |
| **Data Science Specialist** | Metode mana yang lebih sesuai bagi masalah spesifik, dan apakah peningkatannya konsisten terhadap *baseline*? |

---

## 3. `1.3 Batasan Masalah` (4 Mandatory Items)

Every `1.3` must explicitly specify all four bullet points from `Template-Proposal.docx`:
1. **Objek penelitian dan konteks penerapan:** organisasi, domain, atau wilayah cakupan.
2. **Sumber, periode, format, volume, serta ketentuan akses dan lisensi data:** portal/instansi sumber, rentang waktu, format berkas, ukuran dataset, dan izin/UU PDP.
3. **Metode, perangkat lunak, perangkat keras, parameter, serta asumsi yang diteliti:** algoritma/arsitektur utama, pustaka, spesifikasi komputasi, dan batasan asumsi.
4. ***Baseline* pembanding, kriteria evaluasi, dan aspek di luar cakupan:** pembanding sederhana, metrik evaluasi target, serta hal yang sengaja tidak dikerjakan.

---

## 4. `1.4 Tujuan Penelitian` (1-to-1 Operational Verbs)

Map every `1.4` item 1-to-1 to a `1.2` question using measurable operational verbs matching the task type:
- **Engineering:** *Merancang*, *mengimplementasikan*, dan *menguji* keandalan/latensi *data pipeline* dibanding alur manual.
- **Analyst:** *Mengidentifikasi* pola/faktor dominan dan *menguji* signifikansi statistik serta stabilitas segmentasi.
- **Big Data:** *Membangun* alur pemrosesan terdistribusi dan *mengevaluasi* *speedup*, *scale-up*, dan *throughput* lintas variasi beban.
- **ML Architect:** *Mengembangkan* layanan inferensi model berbasis API dan *mengevaluasi* latensi serta pemantauan *drift*.
- **Specialist:** *Membandingkan* kinerja metode usulan terhadap *baseline* sederhana pada metrik domain spesifik serta *menganalisis* kesalahan/interpretabilitas model.

---

## 5. `1.5 Manfaat Penelitian` (Strictly Scoped)

Organize into three grounded dimensions without speculative business-ROI promises:
- **Manfaat Teoritis:** Pengayaan bukti empiris, perbandingan metode, atau pemahaman domain pada literatur Sains Data.
- **Manfaat Praktis:** Dukungan keputusan atau perbaikan alur kerja berbasis bukti terukur bagi mitra/pengguna.
- **Manfaat Teknis:** Peningkatan kualitas data, keterulangan (*reproducibility*), efisiensi komputasi, atau prototipe/model terdokumentasi.

---

## 6. UMSU PUEBI & Hygiene Pre-Submission Check

- [ ] **1 Primary Track Locked** and consistent from `1.1` through `1.5`.
- [ ] **5-Year Citation Window:** All Bab 1 empirical, problem, and prior-work citations fall within the **last 5 years (`year >= research_year - 5`)**.
- [ ] **Zero Unsourced Stats / Zero Pre-Research Results** (`"akurasi 95%"`, `"30% kerugian"` removed or verified via `ds-citation-crawler`).
- [ ] **No Naked Methods:** Every named algorithm, resampling technique, XAI method, or tool (`XGBoost`, `SMOTE`, `SHAP`, `IndoBERT`) is briefly explained AND paired with a verified `<= 5`-year citation (optional `[SEMINAL >5TH]` only alongside a `<= 5`-year source if advisor allows).
- [ ] **Exact 1-to-1 Golden Thread** linking every `1.2` RM to a `1.4` Tujuan and `1.3` scope.
- [ ] **English Italics:** Every English word/phrase in Indonesian prose italicized (e.g., *machine learning*, *data pipeline*, *baseline*, *throughput*), except titles and standalone acronyms/tools (`XGBoost`, `SHAP`, `API`).
- [ ] **Citation Italics:** Every `*et al.*` italicized.
- [ ] **No Indonesian `-` Reduplications:** Replace `fitur-fitur` -> `berbagai fitur`, `faktor-faktor` -> `berbagai faktor`, `masing-masing` -> `setiap`/`tiap`, `data-data` -> `data`.
- [ ] **Zero `[...]` Placeholders in Prose:** Any unresolved data/parameter item moved to **Student Decisions Needed**.
