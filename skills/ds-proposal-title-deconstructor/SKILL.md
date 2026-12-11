---
name: ds-proposal-title-deconstructor
description: Use when a student just received or chose a Data Science thesis title and needs to dissect its components, roadmap, technical/legal risks, and research notes before writing Bab 1-3.
---

# Data Science Thesis Title Deconstructor

Dissect a thesis title into a feasibility-checked blueprint before writing Bab 1–3 (UMSU Sains Data standards).

**REFERENCES, SCRIPT & SIBLINGS (no external paths):** Uses `scripts/kbbi_lookup.py`, `../../references/chapter-outline-umsu-ds.md`, `../../references/idea_evaluation.md`, `references/title-anatomy-and-notes.md`. Routes to `../ds-legal-data-crawling/SKILL.md`, `../ds-citation-crawler/SKILL.md`, `../ds-proposal-bab1/SKILL.md`, `../ds-proposal-bab2/SKILL.md`, `../ds-proposal-bab3-improver/SKILL.md`.

Respond in the user's language (`ID`/`EN`), using UMSU PUEBI italics on English terms (except titles) and zero `-` reduplications (`faktor-faktor`, `masing-masing`).

## 5 Mandatory Deconstruction Outputs

### 1. Title Anatomy, KBBI Audit & UMSU Track Lock
- **KBBI Lookup (`python scripts/kbbi_lookup.py --title "<judul>"`):** Retrieve verified **KBBI** definitions for each Indonesian keyword in the title, flag non-baku spellings (e.g., `analisa` -> `analisis`, `resiko` -> `risiko`), and separate foreign/technical terms (`IndoBERT`, `SMOTE`). Never guess KBBI definitions if offline (mark `[NEEDS KBBI VERIFICATION]`).
- **Title Anatomy & Track:** Split the title into 5 components (`references/title-anatomy-and-notes.md`): `Object/Domain`, `Core Problem`, `Primary DS Method`, `Implied Baseline/Comparison`, `Target Output/Metric`. Lock **1 UMSU DS track** (`Engineering`, `Analyst`, `Big Data`, `ML Architect`, `Specialist`) + `Tabel B.1` evidence and expose hidden technical gaps early (e.g., SMOTE requires vector embeddings, not raw text).

### 2. Golden Thread Seed (`RM -> Tujuan -> Bab 2 -> Bab 3 -> Metrik`)
Draft 2–3 starter *Rumusan Masalah*, 1-to-1 operational *Tujuan*, and metrics derived from the title via `chapter-outline-umsu-ds.md` and `idea_evaluation.md` (zero pre-research performance claims).

### 3. What You Must Know & Do Next (Roadmap)
Sequence: Title Check -> Data Governance (`ds-legal-data-crawling` if scraping/API/PII) -> `ds-citation-crawler` (5–10 SOTA papers + `.md` full-text) -> `ds-proposal-bab1` -> `ds-proposal-bab2` -> `ds-proposal-bab3-improver` -> `ds-proposal-auditor` -> `thesis-polisher`.

### 4. Anticipated Obstacles & Risk Mitigations
Audit 5 risk classes (`references/title-anatomy-and-notes.md`):
- **Legal/ToS & UU PDP No. 27/2022:** `robots.txt`/ToS, PII hashing/permits, fallback open dataset.
- **Data Leakage & Split Traps:** Temporal/group splits; split-before-fit (`SMOTE`/scaling).
- **Labeling/Ground-Truth Validity:** Star-rating vs. sentiment mismatch; Cohen's Kappa.
- **Compute/Hardware & Reproducibility:** GPU/RAM limits, checkpoint IDs, fixed seeds.
- **Scope Creep / Baseline Fairness:** >=1 simple interpretable baseline, equal tuning budget.

### 5. Starter Research Notes & Advisor Question Log (`What to Note Down`)
Emit the **Research Log Template** (`decisions_confirmed`, `dataset_provenance_stats`, `annotation_rules`, `experiment_repro_log`, `advisor_questions_to_ask_now`) from `references/title-anatomy-and-notes.md`.

## Red Flags — STOP

- Drafting Bab 1 prose without auditing title feasibility or hidden technical gaps
- Skipping ToS/UU PDP No. 27/2022 risks, baseline identification, or advisor questions

## Rationalizations Table

| Excuse | Reality |
|---|---|
| "Title approved; draft Bab 1 now" | Mismatches (SMOTE on raw text) break Bab 3. Audit anatomy first. |
| "Handle scraping/UU PDP in Bab 3" | Blocked APIs or raw PII force late pivots. Verify legality now. |
| "Title names one model; skip baselines" | Sempro `Tabel B.1` requires fair baselines. Lock comparators now. |
| "Skip notes and advisor question list" | Unlogged scope/label rules cause Bab 1–3 drift. Keep the log now. |
