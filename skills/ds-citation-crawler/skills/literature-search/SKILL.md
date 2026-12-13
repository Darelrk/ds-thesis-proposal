---
name: literature-search
description: >
  Searches academic papers through bundled Python adapters for Crossref,
  OpenAlex, PubMed, Garuda (Indonesian SINTA journals), Google Scholar
  (optional), and arXiv Atom feeds, returning metadata (authors, venue, year,
  citations, abstract, PDF link) and BibTeX. Use when the user asks to find
  papers / literature / publications / preprints / references on a topic,
  search for related work, look up a specific paper by title or DOI or arXiv
  ID, find recent SOTA / state-of-the-art work, or survey a research area.
---

# Literature Search

Systematic, multi-engine academic paper search.

## When to Use

- User asks "find papers about X"
- User needs related work for a new project
- User wants to know the state of the art on a topic
- User asks for papers from a specific venue/author/year

## Engine Selection

Choose engines based on the search goal:

Only the engines named below are bundled. Everything else is external
tooling or reference documentation — not runnable from this package.

| Goal | Primary Engine (bundled) | Supplementary (bundled) |
|------|--------------------------|-------------------------|
| **Broad topic survey** | `search_crossref.py` | `search_openalex.py` |
| **Latest preprints** | `arxiv_atom.py` (parses a fetched Atom feed) | — |
| **Specific paper by title** | `search_crossref.py` | `doi_to_bibtex.py` (by DOI) |
| **Papers by an author** | `search_openalex.py` (name in the query; no author filter) | — |
| **Indonesian journals (SINTA)** | `search_garuda.py` | — |
| **Biomedical / health** | `search_pubmed.py` | — |
| **Citation counts** | `search_openalex.py` | `search_google_scholar.py` (optional, often blocked) |

Sources with **no bundled adapter** — Semantic Scholar, Tavily, Exa, Gemini
deep research, AMiner, Twitter/X, Reddit, GitHub code search, PMC, Europe PMC,
bioRxiv, medRxiv, CORE, Unpaywall, OpenCitations, PubTator3, Zenodo, Figshare,
ROR, BioStudies, DOAJ — are documented in `references/*.md` for manual API use.
Those files are documentation, not code.

## Workflow

### Step 1: Understand the Query

Before searching, clarify:
- **Scope**: Broad survey vs. specific subtopic
- **Recency**: All time vs. last N years vs. latest only
- **Venue preference**: Top-tier only? Specific conference?
- **Quantity**: Top 5 vs. comprehensive survey
- **Depth**: Quick list vs. deep research with synthesis

### Step 2: Select Search Strategy

**Quick search (single engine):**
For simple, well-defined queries. Use `search_crossref.py`, `search_openalex.py`, or `search_garuda.py` directly.

**Multi-engine search (2-3 engines in parallel):**
For broader topics. Run Crossref + OpenAlex + Garuda simultaneously, then deduplicate (Step 4).

**Deep research (synthesis):**
No bundled engine. Gemini deep research, Tavily, and Exa require external tools/accounts. Without them, read the top papers yourself and synthesize across the bundled results.

### Step 3: Execute Search

Run these from the `ds-citation-crawler/` skill directory.

```bash
# Crossref — broad international coverage, no API key
python skills/citation-management/scripts/search_crossref.py "query" --limit 20 --year-start 2021

# Garuda — Indonesian journals (SINTA), returns legal publisher PDF links
python skills/literature-search/scripts/search_garuda.py "query" --limit 20 --year-start 2021

# OpenAlex — citation counts + open-access locations
python skills/citation-management/scripts/search_openalex.py "query" --limit 20 --year-start 2021

# PubMed — biomedical only
python skills/citation-management/scripts/search_pubmed.py "query" --limit 20

# Google Scholar — needs scholarly + bibtexparser<2; a network block prints
# "Blocked:" and exits 3, distinct from a query with no hits (exit 1)
python skills/citation-management/scripts/search_google_scholar.py "query" --limit 10

# DOI → BibTeX for a DOI you already have
python skills/citation-management/scripts/doi_to_bibtex.py 10.3390/app132112004
```

### Step 4: Deduplicate & Rank

Merge results across engines:
1. Deduplicate by title similarity (fuzzy match, >90% = same paper)
2. Rank by: citation count × recency × venue tier × relevance
3. Flag if a paper appears in multiple engines (higher confidence)

### Step 5: Present Results

Format as a ranked list with key metadata:

```
1. **[Title]** (Venue Year, Citations: N)
   Authors: [First author] et al.
   TL;DR: [1 sentence]
   Why relevant: [connection to user's query]

2. ...
```

Before pasting an exported `.bib` into LaTeX, run `python skills/citation-management/scripts/format_bibtex.py <file>.bib --rekey --deduplicate`: it normalises page ranges, DOI prefixes and author separators, rekeys colliding citation keys, removes duplicate entries, and escapes `& % # _` in prose fields while leaving `doi`/`url` and `$math$` untouched.

### Step 6: Deep Dive (Optional)

If user wants to go deeper on any paper:
- Switch to paper-reading skill
- Or add to a Zotero reading queue (if the `zotero-management` skill is installed)

## Search Tips

- **Use specific terminology**: "multi-agent reinforcement learning" > "MARL" > "agents working together"
- **Combine with a venue**: put the journal or venue name in the query; the bundled adapters have no separate venue filter
- **Check citation chains**: A highly-cited paper's references and citers are often gold
- **Cross-lingual**: For Indonesian sources, try both Indonesian and English queries
- **Date filter for SOTA**: pass `--year-start` on Crossref/OpenAlex/Garuda; arXiv's Atom feed is ordered by last update, so sort the parsed records yourself
- **Synthesis is manual**: no bundled deep-research engine — read the top papers and synthesize, or plug in an external Gemini/Tavily/Exa account

## Quality Signals

When ranking, weight these signals:
- **Citation count**: High for established work, less meaningful for papers < 6 months old
- **Venue tier**: ACL/EMNLP/NeurIPS/ICML > workshops > arXiv-only
- **Author reputation**: Check if senior authors are established in the field
- **Code availability**: Papers with code are more verifiable
- **Reproducibility**: Clear methodology sections and experimental details


---

## Cakupan API: adaptor vs dokumentasi

Package ini membundel **enam pencari yang dapat dijalankan** (semua path relatif terhadap direktori `ds-citation-crawler/`):

- `skills/citation-management/scripts/search_crossref.py` — Crossref
- `skills/citation-management/scripts/search_openalex.py` — OpenAlex (sitasi + lokasi OA)
- `skills/citation-management/scripts/search_pubmed.py` — PubMed (biomedis)
- `skills/citation-management/scripts/search_google_scholar.py` — Google Scholar (opsional)
- `skills/citation-management/scripts/doi_to_bibtex.py` — DOI → BibTeX
- `skills/literature-search/scripts/search_garuda.py` — Garuda (jurnal SINTA)

Di luar itu, `skills/literature-search/references/` berisi **18 catatan API**
(PubMed, PMC, Europe PMC, bioRxiv, medRxiv, arXiv, OpenAlex, Crossref, Semantic
Scholar, CORE, Unpaywall, OpenCitations, PubTator3, Zenodo, Figshare, ROR,
BioStudies, DOAJ). Itu dokumentasi untuk sumber yang **belum punya adaptor
terbundel** — bukan kode yang bisa dijalankan.

Skrip pembantu (memproses XML/JSON yang sudah diunduh, bukan pencari):

```bash
python skills/literature-search/scripts/arxiv_atom.py --help      # Atom arXiv -> JSON
python skills/literature-search/scripts/jats_to_text.py --help    # JATS XML -> teks per bagian
python skills/literature-search/scripts/openalex_abstract.py --help  # inverted index -> abstrak
python skills/literature-search/scripts/paginate.py --help        # paginasi API (Crossref, OpenAlex, dll.)
```

Gunakan lapisan ini ketika engine utama tidak menemukan sumber, atau ketika butuh full-text JATS untuk `paper-reading`.
