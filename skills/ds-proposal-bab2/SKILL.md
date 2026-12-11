---
name: ds-proposal-bab2
description: Use when creating Bab 2 (Landasan Teori) from Bab 1 or improving an existing Bab 2 draft in a Data Science thesis proposal.
---

# Data Science Bab 2 Builder & Improver

Draft or upgrade Bab 2 (`2.1–2.5`) to UMSU Prodi Sains Data standards with verified full-text literature, native OMML equations, and track-aligned evaluation.

**MODES:** **Create Mode** drafts Bab 2 from Bab 1 + Golden Thread; **Improvise Mode** upgrades an existing Bab 2.

**REFERENCES & SIBLINGS:** Uses `../../references/chapter-outline-umsu-ds.md`, `references/bab2-checklist.md`, `../ds-citation-crawler/SKILL.md` (mandatory for `2.1` + PDF-to-Markdown `[FULL-TEXT]` extraction), and `../diagram-design/SKILL.md` (`Gambar 2.1`).

## 5 Mandatory Passes

### 1. Exact UMSU `2.1–2.5` Structure & Golden Thread Lock
Never use generic headings (`2.2 Kerangka Pemikiran`, `2.3 Landasan Teori`). Enforce exact UMSU sections: `2.1 Studi Literatur dan Penelitian Terdahulu`, `2.2 Analisis Research Gap dan Kontribusi Penelitian`, `2.3 Dasar Teori dan Konsep Inti`, `2.4 Metode, Algoritma, dan/atau Arsitektur yang Digunakan`, `2.5 Metode Pengujian dan Evaluasi`.

### 2. `2.1` Verified SOTA Synthesis (`Tabel 2.1`)
Route crawling + PDF `.md` extraction through `../ds-citation-crawler/SKILL.md`, enforcing **100% last-5-years sources (`year >= research_year - 5`)** in `2.1`. Write comparative synthesis plus **`Tabel 2.1 Matriks Penelitian Terdahulu`** (`Penulis (Tahun) | Data/Objek | Metode & Evaluasi | Temuan & Kelemahan`), caption **ABOVE** zero-color table, `*et al.*` italicized, zero `[ABSTRACT-ONLY]` overreach, and zero `[Sitasi: ...]` placeholders.

### 3. `2.2` Proven Research Gap & Contribution
Anchor gaps directly to documented weaknesses in `Tabel 2.1` (`Tabel 2.2` pattern); forbid `"belum pernah dilakukan"`. State testable, measurable contributions.

### 4. `2.3–2.4` Core Theory, Native Equations & `Gambar 2.1`
Include **only** concepts used in Bab 3 (strip textbook filler like `"Python adalah..."`). **No Naked Methods:** every algorithm, resampling, XAI, metric, or statistical test (`XGBoost`, `SMOTE`, `SHAP`, `MCC`, etc.) MUST be explicitly explained AND cited with a verified `<= 5`-year reference via `ds-citation-crawler` (optional `[SEMINAL >5TH]` only alongside a `<= 5`-year source). Write formulas in LaTeX `$$...$$` OMML (`[EQNUM:(2.x)]` + `Keterangan :`). Emit `Gambar 2.1` via `../diagram-design/SKILL.md` (caption **below** figure).

### 5. `2.5` Track-Aligned Evaluation & UMSU Hygiene
Match metrics to declared track (`Tabel 2.3`, e.g., `PR-AUC`/`F1`/`MCC` + baseline + split/leakage/statistical test rationale). Italicize every English term except titles and acronyms/tools, remove `-` reduplications (`masing-masing`, `faktor-faktor`, `data-data`), and replace `"di atas/di bawah"` with numbered cross-refs.

## Red Flags — STOP

- Non-UMSU headings (`Kerangka Pemikiran`) or textbook Python filler
- `"belum pernah dilakukan"` or `[Sitasi: ...]` placeholders
- Plain-text formulas instead of `$$...$$` `[EQNUM:(2.x)]`
- `[ABSTRACT-ONLY]` overreach or unitalicized English/`et al.`

## Rationalizations Table

| Excuse | Reality |
|---|---|
| "Use `2.2 Kerangka Pemikiran`" | UMSU mandates `2.1`–`2.5` with `2.2 Analisis Research Gap`. |
| "Claim `"belum pernah dilakukan"`" | Prove gaps from `Tabel 2.1` weaknesses, never unsupported claims. |
| "Add `"Python adalah..."` for length" | Keep only `2.3` concepts actually used in Bab 3. |
| "Write plain-text `MAE = ...`" | Word requires LaTeX `$$...$$` + `[EQNUM:(2.x)]` + `Keterangan :`. |
