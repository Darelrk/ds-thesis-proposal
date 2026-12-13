---
name: ds-citation-crawler
description: Use when crawling, discovering, downloading journal PDFs, extracting full text, or verifying literature, SINTA/Indonesian journals, international papers, official statistics (BPS/OJK/BI), datasets, or BibTeX entries for a Data Science thesis.
---

# Data Science Citation Crawler

## Overview

Discover references, download legal Open-Access / SINTA OJS PDFs to Markdown (`.md`), and verify BibTeX with zero fabricated metadata.

**BUNDLED SKILLS (inside `skills/`):** `skills/literature-search/`, `skills/citation-management/`, `skills/paper-fulltext-harvest/`, `skills/paper-reading/`, and `skills/related-work-survey/`.

## The Iron Law

```
NO UNVERIFIED CITATION, NO STALE (>5Y) SOTA, NO PAYWALL BYPASS, NO ABSTRACT-OVERREACH
```

Never guess DOIs, years, or findings from memory, never cite `> 5`-year empirical/SOTA sources, never bypass paywalls/CAPTCHAs, and never claim full-paper details from an abstract alone.

**5-Year Recency (`research_year - 5`):** Default queries (`--year-start <research_year-5>`) and `Tabel 2.1`/`1.1` MUST be `<= 5` years old (e.g., `2021–2026` for 2026). For **No Naked Methods**, prefer verified `<= 5`-year studies; tag older origin papers `[SEMINAL >5TH]` only alongside a `<= 5`-year paper.

## Workflow

### 1. Check Available Channels First
Run `python scripts/check_crawl_routes.py` (`--online` to probe live hosts) and review `references/crawl-routes-status.md`. Never scrape blocked portals (`sinta.kemdiktisaintek.go.id` HTTP 403, `*.kemdikbud.go.id` dead, `scholar.google.com` CAPTCHA, `sciencedirect`/`wiley`/`tandfonline` Cloudflare, `ieeexplore` AWS WAF). If offline, output `[NEEDS VERIFICATION]`.

### 2. Dual-Track Discovery (Max 3 Queries per Bucket)

| Target Source | Primary Tooling |
|---|---|
| International ML/DS papers | `python skills/citation-management/scripts/search_crossref.py "<q>" --year-start <research_year-5> --format bibtex` + `search_openalex.py` |
| Indonesian SINTA journals | `python skills/literature-search/scripts/search_garuda.py "<q>" --year-start <research_year-5>` (do **not** crawl SINTA `403` directly) |
| Official reports & datasets | Jina Reader (`curl -s "https://r.jina.ai/<bps-ojk-bi-url>"`) + `gh search repos "<q>"` |

### 3. Verify DOIs, Format & Retractions
1. Resolve/validate DOIs (`doi_to_bibtex.py`, `validate_citations.py <file.bib> --check-dois`) and clean LaTeX (`format_bibtex.py <file.bib> --rekey --deduplicate`).
2. Check retractions via `python scripts/retraction_check.py --bib <file.bib>` (flags `retracted`/`disputed`, preserves `unknown`).

### 4. Legal OA/OJS PDF Download & Manifest
Run `python scripts/download_pdf.py --bib references.bib -o literature_pdfs --email <your-email>` (sets Unpaywall access; avoids silent `422` skip).
- Saves legal OA PDFs to `literature_pdfs/<stem>.pdf` and extracted Markdown to `literature_pdfs/extracted/<stem>.md`.
- Failed targets record exact `blocked_reason`, `source_diagnostics`, and `attempts` in `_download_report.json`; run **1** OA replacement search or tag `[ABSTRACT-ONLY]`. (Use `skills/paper-fulltext-harvest/` only with institutional TDM keys.)
- Run `python scripts/build_literature_manifest.py --bib references.bib --pdf-dir literature_pdfs` to feed `Tabel 2.1`.

### 5. SOTA Matrix Output (`Tabel 2.1`)
Follow `skills/paper-reading/SKILL.md` and `skills/related-work-survey/SKILL.md`. Deliver verified `.bib`, `Tabel 2.1`, manifest CSV/JSON, PDF/Markdown paths, and read-depth log (`[FULL-TEXT]`, `[ABSTRACT-ONLY]`, `[STATIC-CODE]`).

## Red Flags — STOP

- Spinning >3 searches, omitting `--year-start <research_year-5>`, or putting `> 5`-year papers in `Tabel 2.1`
- Outputting unverified DOIs or bypassing paywalls/logins
- Claiming unread full-text hyperparameters or splits under `[ABSTRACT-ONLY]`

## Rationalizations Table

| Excuse | Reality |
|---|---|
| "Sempro is in 1 hour, estimate the DOI/pages" | Fake DOIs fail Sempro checks. Mark `[NEEDS VERIFICATION]`. |
| "PDF is paywalled, cite the hyperparameters anyway" | Find an OA replacement or restrict claims strictly to `[ABSTRACT-ONLY]`. |
| "Validate `references.bib` later" | Unvalidated entries corrupt Bab 1–3. Validate before drafting. |
