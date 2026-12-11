---
name: thesis-polisher
description: Use when polishing, formatting, language-checking, syncing APA 7 citations, or exporting a Data Science thesis proposal or manuscript to UMSU-compliant DOCX or PDF.
---

# Thesis Polisher

## Overview

Polish Indonesian or English Data Science thesis drafts to PUEBI/academic standards, synchronize APA 7 references, and compile UMSU-compliant DOCX/PDF outputs using the bundled Pandoc/Typst engine.

**BUNDLED TOOLS & SUB-SKILL (self-contained):** Uses local `resources/` and `scripts/` (`report-doctor.py`, `resources/presets/umsu-ds-skripsi.yml`, `make-reference-docx.py`, `resources/build-docx.sh`, `resources/build.sh`, `postprocess-prodi-docx.py`, `finalize-docx.py`, `docx-pagenum.py`, `lint_manuscript.py`, `check_acronyms.py`, `check_consistency.py`, `check_references.py`, `scripts/office/validate.py`), `references/sempro-slides-guide.md`, and sibling `../ds-citation-crawler/SKILL.md` (for missing keys).

## Four Polishing Passes

### 1. PUEBI / Academic Register (`ID` / `EN`)
Apply `references/puebi-and-template-rules.md`:
- Italicize **every** English word/phrase in Indonesian prose, tables, captions, and legends—**except titles** (cover/chapter/subchapter headings, bibliography titles) and standalone acronyms/tool names (`XGBoost`, `SHAP`, `API`, `Python`).
- Always italicize `*et al.*` in citations (via `resources/apa.csl` and `postprocess-prodi-docx.py`).
- Remove slang/first-person pronouns, use comma decimals (`0,001`), and eliminate hyphenated Indonesian reduplications (`masing-masing` -> `setiap`/`tiap`, `faktor-faktor` -> `berbagai faktor`, `data-data` -> `data`).

### 2. Structure, Zero-Color Tables, TOC & Native Equations
- Replace positional pointers (`di atas`, `di bawah ini`) with `Tabel X.Y`, `Gambar X.Y`, `Persamaan (X.Y)`.
- Place **table captions ABOVE** zero-color tables (black `#000000` borders/text, zero shading) and **figure captions BELOW** figures.
- Enforce native Word **TOC fields** (`DAFTAR ISI`, `DAFTAR TABEL`, `DAFTAR GAMBAR` via `docx.lua`) and native Word **OMML Equations** (`$$...$$` + `[EQNUM:(X.Y)]` + `Keterangan :`).

### 3. Citation & Asset Health Gate
Run local `scripts/report-doctor.py`, `scripts/lint_manuscript.py`, `scripts/check_consistency.py`, and `scripts/check_references.py` when files exist. Convert `(Author, Year)` to Pandoc citekeys (`[@key]` / `@key`). Never invent BibTeX (`@smith2024`)—flag `[MISSING BIBTEX: route to ../ds-citation-crawler/SKILL.md]`.

### 4. UMSU Build & Validation
Do **not** tell users to set 1.5 spacing, 4-4-3-3 margins, or manual Word breaks. Use `preset: "umsu-ds-skripsi"` (**A4, Times New Roman 12 pt, 2.0 spacing, margins 3/3/4/3 cm, black text**), compile via `resources/build-docx.sh` (or `build.sh`), and validate with `python scripts/office/validate.py`.

## Red Flags — STOP

- Recommending 1.5 spacing or 4-4-3-3 margins instead of UMSU `3-3-4-3` + `2.0`
- Leaving any English phrase (except titles) or `et al.` unitalicized, or using Indonesian `-` reduplications (`masing-masing`, `faktor-faktor`)
- Colored tables, table captions below tables, static Daftar Isi (non-TOC), or plain-text formulas (non-OMML)
- Fabricating BibTeX for unresolved `@key`

## Rationalizations Table

| Excuse | Reality |
|---|---|
| "Standard skripsi uses 1.5 spacing and 4-4-3-3" | UMSU `Template-Proposal.docx` requires 2.0 spacing and 3-3-4-3 cm. Use `umsu-ds-skripsi`. |
| "Just tell the user to tweak Word breaks manually" | Bundled `build-docx.sh` + `finalize-docx.py` + `docx-pagenum.py` automates it. |
| "I'll stub `@smith2024` in `references.bib` to pass build" | Stubbing violates citation integrity. Flag and route to `ds-citation-crawler`. |
