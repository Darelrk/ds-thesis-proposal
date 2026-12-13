# Crawl Routes Status & Blocked-Path Registry

Live-verified reference of working, auth-gated, rate-limited, dead, and blocked scholarly crawl routes for `ds-citation-crawler`. Run `python scripts/check_crawl_routes.py --online` anytime to re-check live host accessibility.

---

## 1. Working Legal Routes (`OK`)

| Source / Route | Script / Endpoint | HTTP Status | Purpose & Scope |
|---|---|---|---|
| **Crossref API** | `skills/citation-management/scripts/search_crossref.py` & `doi_to_bibtex.py` | `200 OK` | International coverage, BibTeX export, license/OA detection |
| **OpenAlex API** | `skills/citation-management/scripts/search_openalex.py` | `200 OK` | Citation counts, `--year-start`, OA PDF locations |
| **Garuda (Kemdiktisaintek)** | `skills/literature-search/scripts/search_garuda.py` (`garuda.kemdiktisaintek.go.id`) | `200 OK` | Indonesian SINTA-indexed journals, DOIs, direct publisher OJS PDFs |
| **PubMed E-utilities** | `skills/citation-management/scripts/search_pubmed.py` | `200 OK` | Biomedical / health datasets & clinical DS literature |
| **arXiv Atom & PDF** | `https://export.arxiv.org/api/query` & `https://arxiv.org/pdf/<id>.pdf` | `200 PDF_OK` | Latest ML/AI preprints and legal full-text PDFs |
| **MDPI Open Access** | `https://www.mdpi.com/.../pdf` via `download_pdf.py` | `200 PDF_OK` | Direct legal OA PDF + `fitz` Markdown extraction |
| **BPS / OJK / Bank Indonesia** | `bps.go.id`, `ojk.go.id`, `bi.go.id` (or `r.jina.ai/...`) | `200 OK` | Official Indonesian macro/sector statistics for Bab 1.1 |
| **DOAJ & Europe PMC APIs** | `doaj.org/api`, `ebi.ac.uk/europepmc/webservices/rest` | `200 OK` | Documented REST APIs (reference guides in `literature-search/references/`) |

---

## 2. Gated or Rate-Limited Routes (`AUTH_REQUIRED` / `RATE_LIMITED`)

| Route | Observed Status | Cause | Resolution / Best Practice |
|---|---|---|---|
| **`api.unpaywall.org`** | `HTTP 422` without email (`200 OK` with email) | Requires `email` query parameter per Unpaywall API policy | Pass `--email your@email.ac.id` or export `UNPAYWALL_EMAIL` when running `download_pdf.py` |
| **`api.semanticscholar.org` (keyless)** | `HTTP 429` | Anonymous shared rate limit triggers quickly | Handled cleanly via `source_diagnostics.semantic_scholar`; falls back to OpenAlex/Crossref |
| **`paper-fulltext-harvest` (`auto_paper_download`)** | Requires `.env` + campus IP + WoS `savedrecs.xls` | Institutional TDM keys (`ELSEVIER_API_KEY`, `ELSEVIER_INSTTOKEN`, `WILEY_TDM_TOKEN`) require institutional subscription IP allowlist | Use `download_pdf.py` for OA; only use `auto_paper_download` if student has university TDM access & `savedrecs` |

---

## 3. Blocked or Dead Routes (`BLOCKED` / `DEAD` — Never Bypass)

Never bypass WAFs, CAPTCHAs, or paywalls. Route cleanly to legal fallbacks or tag `[ABSTRACT-ONLY]`:

| Route | Observed Status | Cause | Legal Fallback |
|---|---|---|---|
| **`garuda.kemdikbud.go.id`** | `ProxyError / DNS DEAD` | Old pre-2025 Kemdikbud host shut down | Already fixed: use `search_garuda.py` (`garuda.kemdiktisaintek.go.id`) |
| **`sinta.kemdikbud.go.id`** | `ProxyError / DNS DEAD` | Old pre-2025 Kemdikbud host shut down | Use `search_garuda.py` |
| **`sinta.kemdiktisaintek.go.id`** | `HTTP 403 ACCESS_DENIED` (direct & `r.jina.ai`) | Portal actively blocks automated crawlers/readers | Do **not** curl/Jina SINTA directly; search Indonesian journals via `search_garuda.py` |
| **`scholar.google.com`** | `exit 1` (`bibtexparser>=2` mismatch) or `exit 3` (`Blocked` / CAPTCHA) | `scholarly` incompatible with `bibtexparser 2.1.0`, and anonymous scraping returns empty/CAPTCHA page | Use `search_crossref.py` + `search_openalex.py` + `search_garuda.py` |
| **`sciencedirect.com` (Elsevier)** | `HTTP 403` / `Cloudflare WAF` (direct & `r.jina.ai`) | Anti-bot WAF + paywall on non-OA articles | Check OA copy via OpenAlex/Unpaywall (`download_pdf.py`), use institutional TDM key, or export manual campus PDF |
| **`ieeexplore.ieee.org` (IEEE)** | `HTTP 202 WAF_AWS` | AWS WAF challenge + paywall | Check OA/author preprint (`arXiv` via OpenAlex) or download manually via campus library |
| **`onlinelibrary.wiley.com` (Wiley)** | `HTTP 403 WAF_CLOUDFLARE` | Cloudflare challenge + paywall | Check OA via OpenAlex/Unpaywall, use `WILEY_TDM_TOKEN` on campus IP, or manual campus access |
| **`tandfonline.com` (Taylor & Francis)** | `HTTP 403 WAF_CLOUDFLARE` | Cloudflare challenge + paywall | Check OA via OpenAlex/Unpaywall or manual campus access |

---

## 4. Per-Target Block Tracking (`_download_report.json`)

When `download_pdf.py` cannot obtain a legal PDF, it records:
- `status`: `"oa_not_found_or_paywalled"`
- `blocked_reason`: dominant cause (`waf_cloudflare`, `waf_aws`, `captcha`, `paywall_or_login`, `http_403_access_denied`, `rate_limited_429`, `not_pdf`, `no_oa_candidates`)
- `source_diagnostics`: status of `unpaywall` (`ok` / `skipped_no_email` / `rate_limited_429`), `openalex`, `semantic_scholar`, `crossref`
- `attempts`: candidate-by-candidate URL, source, HTTP status, and failure reason
