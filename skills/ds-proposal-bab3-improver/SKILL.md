---
name: ds-proposal-bab3-improver
description: Use when creating Bab 3 (Metodologi Penelitian) from Bab 1-2 or improving an existing Bab 3 draft in a Data Science thesis proposal.
---

# Data Science Bab 3 Methodology Builder & Improver

Create or upgrade Bab 3 (`3.1–3.5`) to DS rigor aligned with UMSU, without fabricating results or bracket placeholders.

**BUNDLED TOOLS:** Local `scripts/` (`missingness_leakage_audit.py`, `assumption_checks.py`, `power.py`, `simulate_power.py`), `references/` (`ds-tracks-matrix.md`, `design_types.md`, `test_selection_guide.md`, `diagram-spec-guide.md`), plus siblings `ds-legal-data-crawling` (data crawling) and `ds-citation-crawler` (citations).

**MODES:** **Create Mode** generates UMSU `3.1–3.5` from Bab 1–2, Golden Thread, and `references/ds-tracks-matrix.md`; **Improvise Mode** upgrades an existing Bab 3 draft.

## 5 Mandatory Passes

### 1. Track, UMSU Structure & Golden Thread Lock
1. Map draft to **one primary DS track** in `references/ds-tracks-matrix.md`.
2. Structure into `3.1`–`3.5` (`Gambar 3.1`, `Tabel 3.1` variables, `Tabel 3.2` schedule).
3. Verify `3.2.3` governance: access permits/licenses, UU PDP anonymization, and ethics for internal/external data.
4. Lock **Golden Thread**: every *Rumusan Masalah* maps to a Bab 3 method, baseline, and `Tabel 2.3` metric.

### 2. Leak-Free Split & Preprocessing Order
1. Enforce **split-first**: `temporal` (time series), `group` (entity/session snapshots), `stratified` (static IID).
2. Fit scalers, imputers, feature selectors, and oversamplers (`SMOTE`) inside training folds only; transform validation/test afterward.
3. Tune hyperparameters on validation/CV only; keep test data untouched until final evaluation.

### 3. Baselines, Ablation & Method Rigor
1. Require simple interpretable baselines (Naive/ARIMA, Logistic Regression, single-node script) before complex models.
2. **No Naked Methods:** Explain every named method, oversampler, metric, or test (`XGBoost`, `SMOTE`, `McNemar`) and cite a verified `<= 5`-year paper via `../ds-citation-crawler/SKILL.md`.
3. Include ablation design, reproducibility (seeds, library versions in `3.2.1`), imbalance-aware metrics (F1/PR-AUC/MCC), paired tests, effect sizes, and power (`scripts/assumption_checks.py`, `scripts/power.py`, `scripts/simulate_power.py`, `references/test_selection_guide.md`).

### 4. Pre-Research Result Guard
1. Strip premature outcome metrics (e.g., `"achieves 94.2% accuracy"`) and unproven superiority claims.
2. Separate verified baseline/pilot facts (with provenance) from planned evaluation scenarios.
3. Never leave `[...]` placeholders in prose; collect open items in **Student Decisions Needed**.

### 5. Bab 3.1 Diagram (`Gambar 3.1`) & UMSU Hygiene
Emit `Gambar 3.1` via `references/diagram-spec-guide.md` and `../diagram-design/SKILL.md`. In Indonesian prose, italicize English words (except titles) and `*et al.*`, place table captions **above** zero-color tables, and write formulas in `$$...$$` (`[EQNUM:(3.x)]` + `Keterangan :`).

## Red Flags — STOP

- Random splits on time-series/grouped data or pre-split `SMOTE`/scaling
- Complex models without simple baselines or statistical tests
- Premature pilot accuracy or `[...]` placeholders in prose
- Missing `3.2.3` governance, permits, or anonymization

## Rationalizations Table

| Excuse | Reality |
|---|---|
| "Simple baselines waste space" | Without simple baselines, complex-model gains are unproven. |
| "Metrics suffice; skip statistical tests" | Differences without significance/effect size fail Sempro rigor. |
| "Keep 94.2% pilot accuracy" | Pre-research outcomes violate proposal integrity; strip or cite provenance. |
| "Public/company data skips `3.2.3`" | Every dataset needs license/permit, privacy, and leakage controls. |
| "Leave `[...]` for later" | Placeholders break readiness; move open items to **Student Decisions Needed**. |
