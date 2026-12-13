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
Use Jina Reader (`curl -s "https://r.jina.ai/<URL>"`), `gh` CLI if installed, and scripts in `skills/citation-management/scripts/` + `skills/literature-search/scripts/`. If offline, output `[NEEDS VERIFICATION]` templates.

### 2. Dual-Track Discovery (Max 3 Queries per Bucket)

| Target Source | Primary Tooling |
|---|---|
| International ML/DS papers | `python skills/citation-management/scripts/search_openalex.py "<query>" --year-start <research_year-5> --limit 15 --format bibtex` and `skills/literature-search/scripts/` (`arxiv_atom.py`, `openalex_abstract.py`) |
| International journals | `search_crossref.py` (breadth) + `search_openalex.py` (citations/OA) |
| Indonesian SINTA journals | `search_garuda.py`, then `download_pdf.py --url <pdf_url>` |
| Indonesian SINTA/Garuda & official reports | Jina Reader (`curl -s "https://r.jina.ai/<garuda-or-ojs-search-url>"`) for SINTA/Garuda/OJS pages; `python skills/citation-management/scripts/search_google_scholar.py "<query>" --year-start <research_year-5> --limit 15` when `scholarly` + `bibtexparser<2` are installed and Google is not blocking (never bypass paywalls/CAPTCHAs) |
| Datasets & software | `gh search repos "<query>"` (if `gh` installed) + license/version pages via Jina Reader |

### 3. Mandatory DOI & BibTeX Verification
Resolve DOIs (`doi_to_bibtex.py`), extract metadata (`extract_metadata.py`), and validate via `python skills/citation-management/scripts/validate_citations.py <file.bib> --check-dois`. Keep genuinely undated docs as `n.d.` / `t.t.`. Before pasting a generated `.bib` into LaTeX, run `python skills/citation-management/scripts/format_bibtex.py <file.bib> --rekey --deduplicate`: it normalises page ranges, DOI prefixes and author separators, rekeys colliding citation keys and drops duplicate entries, and escapes `& % # _` in prose fields (titles, journals, authors) while leaving `doi`/`url` and `$math$` untouched.

### 4. Legal OA/SINTA PDF Download & Markdown Extraction
Run `python scripts/download_pdf.py --bib references.bib -o literature_pdfs` (or `--doi` / `--url`).
- Downloads legal OA/arXiv/SINTA-OJS PDFs (`%PDF` validated) to `literature_pdfs/<stem>.pdf` and extracts full text to `literature_pdfs/extracted/<stem>.md`, where `<stem>` is `safe_stem(label)` — the DOI for `--doi` targets, the citekey for `--bib` entries.
- If `oa_not_found_or_paywalled`, run **1 replacement search** for comparable Open-Access papers (`search_openalex.py`); if retained without PDF, tag `[ABSTRACT-ONLY]` and restrict claims strictly to the abstract. (Use `skills/paper-fulltext-harvest/` only if user supplies institutional TDM keys.)
- Run `python scripts/build_literature_manifest.py --bib references.bib --pdf-dir literature_pdfs` so `Tabel 2.1` reads from the manifest instead of being filled by hand.

### 5. SOTA Matrix Output (`Tabel 2.1`)
Follow `skills/paper-reading/SKILL.md` and `skills/related-work-survey/SKILL.md`. Deliver verified `.bib`, `Tabel 2.1` (`Penulis (Tahun) | Data/Objek | Metode & Evaluasi | Temuan & Kelemahan`), PDF/Markdown paths, and read-depth log (`[FULL-TEXT]`, `[ABSTRACT-ONLY]`, `[STATIC-CODE]`).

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
