---
name: ds-legal-data-crawling
description: Use when designing, justifying, or documenting web scraping, social media harvesting, or API data acquisition in a Data Science thesis methodology.
---

# Legal & Ethical Data Crawling

## Overview

Design compliant, privacy-preserving, reproducible data acquisition protocols for Bab 3 of a Data Science thesis proposal.

**REQUIRED SUB-SKILL:** Use sibling `../ds-citation-crawler/SKILL.md` (bundled `../ds-citation-crawler/skills/citation-management/scripts/doi_to_bibtex.py` and `validate_citations.py`) to verify dataset/tool metadata and BibTeX. See `references/bab3-crawling-checklist.md` for Bab 3 templates.

## The Iron Law

```
NO BYPASSING ACCESS CONTROLS, NO UNANONYMIZED PII, NO UNCITED DATA SOURCES
```

Never circumvent access controls, persist identifiable personal data, or omit citations for sources or tools.

## Mandatory 4-Gate Protocol

### 1. Legal & Access Gate
1. Prioritize official APIs or open datasets (BPS, Kaggle, HuggingFace, Zenodo, UCI).
2. Inspect `robots.txt` and platform ToS before drafting code.
3. **Hard Refusal:** Strictly refuse CAPTCHA, Cloudflare/anti-bot, proxy-evasion, or login-wall bypasses.

### 2. Privacy Gate (UU No. 27/2022 PDP & Ethics)
1. Strip or one-way hash (salted SHA-256) direct and quasi-identifiers (usernames, account IDs, phone numbers, exact ages/locations) **at ingestion**.
2. Never store raw PII.
3. Document written permission or IRB approval for non-public data.

### 3. Reproducible Protocol for Bab 3 (UMSU 3.2.1–3.2.3 & 3.3.3)
Specify:
- Target endpoints/sources, query filters, and collection time window.
- Polite `User-Agent`, rate-limiting, and exponential backoff on HTTP 429/5xx.
- Deterministic deduplication and separate raw-vs-clean storage schemas.
- Explicit **Fallback Plan** (e.g., approved open benchmark dataset or official API tier) if endpoints break.

### 4. Mandatory Attribution
Require APA 7 + BibTeX (`@dataset`, `@software`, `@misc` with version, access date, license e.g. CC BY 4.0) for the platform, dataset, and crawling libraries (`requests`, `playwright`, official SDKs).

## Red Flags — STOP

- Skipping `robots.txt` or ToS checks, or bypassing Cloudflare/CAPTCHAs/login walls
- Keeping raw usernames, ages, or granular timestamps "just in case"
- Omitting a fallback plan when scraping live endpoints
- Omitting dataset, platform/API, or crawling library citations

## Rationalizations Table

| Excuse | Reality |
|---|---|
| "Bypass login/Cloudflare just for research" | Academic intent never overrides ToS or access controls. Use official APIs or open datasets. |
| "Keep usernames/ages now, anonymize later" | Raw PII on disk violates UU No. 27/2022 PDP. Strip or hash at ingestion. |
| "Site works today, skip fallback plan" | Live endpoints break mid-thesis. Sempro examiners require a pre-approved fallback source. |
| "Everyone knows `requests`/Kaggle, skip citing" | Uncited tools/datasets fail reproducibility audits. Cite every source and library. |
