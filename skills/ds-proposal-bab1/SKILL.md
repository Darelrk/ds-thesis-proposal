---
name: ds-proposal-bab1
description: Use when creating Bab 1 (Pendahuluan) from scratch/title or improving an existing Bab 1 draft in a Data Science thesis proposal.
---

# Data Science Bab 1 Builder & Improver

Draft or upgrade Bab 1 (`1.1–1.5`) to UMSU Prodi Sains Data standards without fabricated stats or placeholders.

**MODES:** **Create Mode** drafts Bab 1 from scratch/title (`../../references/idea_evaluation.md`, `../../references/hypothesis_quality_criteria.md`); **Improvise Mode** upgrades an existing Bab 1.

**REFERENCES & SIBLING:** Uses `../../references/chapter-outline-umsu-ds.md`, `references/bab1-checklist.md`, and `../ds-citation-crawler/SKILL.md` (verified evidence in `1.1`).

## 5 Mandatory Passes

### 1. Track & Topic Lock
Lock **1 primary UMSU DS track** (`Data Science Engineering`, `Data Science Analyst`, `Big Data Analytics`, `Machine Learning Solution Architect`, `Data Science Specialist`) and verify data feasibility via `idea_evaluation.md` and `hypothesis_quality_criteria.md`.

### 2. `1.1` Latar Belakang (Funnel + Verified Evidence)
Write 4–7 paragraphs (`references/bab1-checklist.md`): (1) macro/official stats, (2) domain bottleneck, (3) methodological gap, (4) proposed DS approach. Verify all claims via `../ds-citation-crawler/SKILL.md` (`[FULL-TEXT]` vs. `[ABSTRACT-ONLY]`), enforce **citations within the last 5 years (`year >= research_year - 5`)**, **zero fabricated numbers**, and **zero pre-research performance claims** (e.g., `"akurasi 95%"`). **No Naked Methods:** every named algorithm, technique, or tool (`XGBoost`, `SMOTE`, `SHAP`, `IndoBERT`) MUST be briefly explained (1–2 sentences) AND paired with a verified `<= 5`-year citation (or `[SEMINAL >5TH]` alongside a `<= 5`-year study if permitted).

### 3. `1.2–1.5` Strict 1-to-1 Alignment
- **`1.2` Rumusan Masalah:** 2–3 testable track-aligned questions (no hyphenated reduplications like `fitur-fitur`/`faktor-faktor`).
- **`1.3` Batasan Masalah:** 4 explicit items (object/context, data source/period/volume/license, methods/tools/assumptions, baselines/evaluation/exclusions).
- **`1.4` Tujuan Penelitian:** Operational verbs mapped 1-to-1 to every `1.2` RM, matching target type (classification vs. regression vs. engineering vs. benchmark).
- **`1.5` Manfaat Penelitian:** Theoretical, practical, technical—strictly scoped (no unproven business-ROI claims).

### 4. Golden Thread & Clean Output
Emit/update the Golden Thread Ledger (`1.2 <-> 1.4 <-> ...`). Move unresolved parameters into **Student Decisions Needed**—never leave `[...]` placeholders in prose.

### 5. UMSU Hygiene
Italicize **every** English word/phrase in Indonesian prose except titles and standalone acronyms/tools (`XGBoost`, `SHAP`, `API`), italicize `*et al.*`, and remove hyphenated Indonesian reduplications (`masing-masing`, `faktor-faktor`, `fitur-fitur`, `data-data`).

## Red Flags — STOP

- Unsourced stats (`"merugikan 30%"`) or pre-research claims (`"akurasi 95%"`)
- Orphan `1.2`–`1.4` pairs or `[...]` placeholders in prose
- `fitur-fitur`/`faktor-faktor` or unitalicized English words

## Rationalizations Table

| Excuse | Reality |
|---|---|
| "Keep `"akurasi 95%"` or `"30% kerugian"` for impact" | Unsourced or pre-research numbers fail Sempro; verify via `ds-citation-crawler` or cut. |
| "Skip 1-to-1 `1.2`–`1.4` mapping" | Orphan RM-Tujuan pairs break the Golden Thread. |
| "Leave `[jumlah sampel]` in prose" | Placeholders break readiness; move open items to **Student Decisions Needed**. |
| "Use `fitur-fitur` and skip English italics" | UMSU bans `-` reduplications and requires italicized English terms plus `*et al.*`. |
