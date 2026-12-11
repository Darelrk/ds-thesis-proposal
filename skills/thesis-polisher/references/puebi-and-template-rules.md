# PUEBI, Academic Register, and UMSU Template Rules

Reference rules derived from bundled `Template-Proposal.docx` (UMSU Prodi Sains Data).

## 1. UMSU Prodi Sains Data Page & Typography (`resources/presets/umsu-ds-skripsi.yml`)

- **Paper size:** A4 (`11906 x 16838` dxa).
- **Margins:** Top **3 cm** (`1701` dxa), Bottom **3 cm** (`1701` dxa), Left **4 cm** (`2268` dxa), Right **3 cm** (`1701` dxa).
- **Body font:** Times New Roman **12 pt**, justified, **2.0 line spacing** (`w:line="480"`), first-line indent `1.25 cm`, **100% black (`#000000`)**—zero blue template notes or blue hyperlinks.
- **Headings:**
  - `Heading 1` (`BAB I` / `PENDAHULUAN`): 14 pt bold, centered, black; front matter (`DAFTAR ISI`, etc.) uses lowerRoman pages (`i, ii...`) and `BAB I` restarts Arabic pages (`1, 2...`) via `finalize-docx.py` + `docx-pagenum.py`.
  - `Heading 2` (`1.1`) & `Heading 3` (`3.2.1`): 12 pt bold, left-aligned, black.
- **Citation style:** APA 7th edition (`resources/apa.csl` with `<et-al font-style="italic"/>` + `references.bib`).
- **Daftar Isi / Daftar Tabel / Daftar Gambar (MANDATORY Word TOC):** Never type a static manual table of contents. `DAFTAR ISI` (`TOC \o "1-3" \h \z \u`), `DAFTAR TABEL` (`TOC \c "Tabel" \h \z`), and `DAFTAR GAMBAR` (`TOC \c "Gambar" \h \z`) MUST be real Word TOC fields generated via `docx.lua` (`daftar_tabel: true`, `daftar_gambar: true` in `metadata.yml`) with `<w:updateFields w:val="true"/>`.

## 2. PUEBI / EYD V Rules (Indonesian Academic Prose)

- **EVERY English word/phrase EXCEPT titles MUST be italicized:** In Indonesian proposal body text, tables, captions, and legends, italicize **all** English words and phrases (`*dataset*`, `*baseline*`, `*hyperparameter*`, `*learning rate*`, `*data leakage*`, `*machine learning*`, `*overfitting*`, `*cross-validation*`, `*fallback plan*`, `*Long Short-Term Memory*`, `*error*`).
  - **Exceptions (do NOT italicize):** (1) Proposal/cover title, chapter titles (`BAB I–III`), and subchapter headings; (2) cited paper/book titles inside Daftar Pustaka; (3) standalone official acronyms/proper tool names (`XGBoost`, `LSTM`, `SHAP`, `API`, `CSV`, `Python`).
- **Citations `et al.` MUST be italicized:** Always italicize `*et al.*` in manual prose (`Rahman *et al.* (2024)`), and rely on `resources/apa.csl` (`<et-al font-style="italic"/>`) + `postprocess-prodi-docx.py` (`italicize_et_al_in_paragraph`) so every compiled Word citation italicizes `et al.`.
- **Formal register & Zero Indonesian Reduplication (`-`):** Replace colloquialisms and first-person pronouns (`kita pakai` -> `digunakan`, `gak akurat` -> `tidak akurat`). **Avoid hyphenated Indonesian reduplications (`kata ulang` using `-`)** such as `masing-masing` (-> `tiap` / `setiap`), `faktor-faktor` (-> `berbagai faktor` / `faktor`), `metode-metode` (-> `beragam metode`), `langkah-langkah` (-> `tahapan`), `data-data` (-> `data`), `variabel-variabel` (-> `variabel`), and `nilai-nilai` (-> `nilai`).
- **Decimal separator:** Use comma `,` in Indonesian prose (`0,001`) unless inside code/identifiers (`lr = 0.001`).

## 3. Tables (Zero Color, Caption Above), Figures & Native Word Equations

- **Zero-color tables (MANDATORY):** Tables MUST NOT contain any colored header fills, zebra striping, colored borders, or colored text. Use pure black (`#000000`) single borders, transparent/white cells, and black text only (enforced automatically by `make-reference-docx.py` and `postprocess-prodi-docx.py` `strip_table_colors`).
- **Table caption placement (MANDATORY):** Write `Tabel X.Y ...` **ABOVE** the table (the table sits immediately below the `Tabel X.Y` caption line—never place a table title below the table).
- **Figure caption placement:** Write `Gambar X.Y ...` **BELOW** the image/diagram.
- **No positional pointers:** Never write `di atas`, `di bawah ini`, or `sebagai berikut` to point to a table or figure. Always use numbered references (`Tabel 3.1`, `Gambar 3.1`, `Persamaan (3.1)`) in prose *before* the element appears.
- **Native Word Equations (MANDATORY):** ALL mathematical formulas and equations MUST be written in LaTeX math (`$$...$$` for display equations, `$...$` for inline math) so Pandoc compiles them into native Word Equation OMML (`m:oMathPara` / `m:oMath`)—**NEVER** plain ASCII/Unicode text (`MAE = 1/n * sum(...)`) or pasted formula images. Follow every display `$$...$$` immediately with `[EQNUM:(X.Y)]` and a `Keterangan :` symbol legend:

```markdown
Evaluasi kesalahan prediksi dihitung dengan Persamaan (3.1):

$$
\text{MAE} = \frac{1}{n}\sum_{i=1}^{n} |y_i - \hat{y}_i|
$$

[EQNUM:(3.1)]

Keterangan :

$\text{MAE}$ : *Mean Absolute Error*

$n$ : Jumlah data uji

$y_i$ : Nilai aktual observasi ke-$i$

$\hat{y}_i$ : Nilai prediksi observasi ke-$i$
```

`postprocess-prodi-docx.py` merges the display OMML math with `(3.1)` into a centered-equation + right-aligned-number line (`Equation Line`), aligns `Keterangan :` (`Equation Legend`), and normalizes Pandoc `Body Text` / `First Paragraph` styles to `Normal`.

## 4. Bundled Build & Health Pipeline

1. **Citation & asset check:** `python scripts/report-doctor.py` + bundled `scripts/lint_manuscript.py`, `scripts/check_acronyms.py`, `scripts/check_consistency.py`, `scripts/check_references.py`.
2. **Reference DOCX (when regenerating):** `pandoc --print-default-data-file reference.docx > ref-default.docx` -> `python scripts/make-reference-docx.py ref-default.docx reference.docx`.
3. **DOCX / PDF build:** Use `umsu-ds-skripsi` in `metadata.yml`, run `bash resources/build-docx.sh` (runs Pandoc + `postprocess-prodi-docx.py` + `finalize-docx.py` + `docx-pagenum.py`) or `bash resources/build.sh` for Typst PDF.
4. **XML validation:** Run `python scripts/office/validate.py <output.docx>`.
