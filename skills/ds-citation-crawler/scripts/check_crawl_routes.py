#!/usr/bin/env python3
"""Diagnostic audit for ds-citation-crawler: checks offline deps and live crawl routes.

Classifies each scholarly portal/API as OK, AUTH_REQUIRED, RATE_LIMITED,
BLOCKED, DEAD, or DEPENDENCY_CONFLICT without bypassing access controls.
"""
from __future__ import annotations

import argparse
import importlib
import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

import requests

HERE = Path(__file__).resolve().parent
SKILL_ROOT = HERE.parent

KNOWN_BLOCKED_ROUTES = [
    {
        "route": "garuda.kemdikbud.go.id",
        "status": "DEAD",
        "cause": "Pre-2025 Kemdikbud host no longer resolves",
        "fallback": "search_garuda.py (garuda.kemdiktisaintek.go.id)",
    },
    {
        "route": "sinta.kemdikbud.go.id",
        "status": "DEAD",
        "cause": "Pre-2025 Kemdikbud host no longer resolves",
        "fallback": "search_garuda.py (garuda.kemdiktisaintek.go.id)",
    },
    {
        "route": "sinta.kemdiktisaintek.go.id",
        "status": "BLOCKED",
        "cause": "HTTP 403 Access Denied (direct and via r.jina.ai)",
        "fallback": "search_garuda.py + OJS download_pdf.py --url",
    },
    {
        "route": "scholar.google.com",
        "status": "BLOCKED",
        "cause": "Anonymous scraping returns CAPTCHA/empty body (exit 3) + scholarly requires bibtexparser<2",
        "fallback": "search_crossref.py + search_openalex.py + search_garuda.py",
    },
    {
        "route": "sciencedirect.com",
        "status": "BLOCKED",
        "cause": "HTTP 403 / Cloudflare WAF (direct and via r.jina.ai)",
        "fallback": "OpenAlex/Unpaywall OA check or paper-fulltext-harvest TDM API keys",
    },
    {
        "route": "ieeexplore.ieee.org",
        "status": "BLOCKED",
        "cause": "HTTP 202 AWS WAF challenge",
        "fallback": "arXiv/OA version via OpenAlex or manual campus access",
    },
    {
        "route": "onlinelibrary.wiley.com",
        "status": "BLOCKED",
        "cause": "HTTP 403 Cloudflare WAF + subscription paywall",
        "fallback": "OpenAlex/Unpaywall OA check or WILEY_TDM_TOKEN + campus IP",
    },
    {
        "route": "tandfonline.com",
        "status": "BLOCKED",
        "cause": "HTTP 403 Cloudflare WAF + subscription paywall",
        "fallback": "OpenAlex/Unpaywall OA check or manual campus access",
    },
    {
        "route": "api.semanticscholar.org (keyless)",
        "status": "RATE_LIMITED",
        "cause": "HTTP 429 on unauthenticated shared quota",
        "fallback": "Crossref + OpenAlex + retry/API key",
    },
    {
        "route": "api.unpaywall.org (without email)",
        "status": "AUTH_REQUIRED",
        "cause": "HTTP 422 when --email or UNPAYWALL_EMAIL is unset",
        "fallback": "Pass --email your@email.ac.id or set UNPAYWALL_EMAIL",
    },
]

LIVE_PROBES = [
    ("crossref_api", "https://api.crossref.org/works?query=machine+learning&rows=1"),
    ("openalex_api", "https://api.openalex.org/works?search=machine+learning&per-page=1"),
    ("pubmed_api", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi?db=pubmed&term=xgboost&retmax=1&retmode=json"),
    ("garuda_kemdiktisaintek", "https://garuda.kemdiktisaintek.go.id/"),
    ("arxiv_atom_api", "https://export.arxiv.org/api/query?search_query=all:xgboost&max_results=1"),
    ("europepmc_api", "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=xgboost&format=json&pageSize=1"),
    ("doaj_api", "https://doaj.org/api/search/articles/xgboost?pageSize=1"),
    ("unpaywall_no_email", "https://api.unpaywall.org/v2/10.3390/app132112004"),
    ("semantic_scholar_api", "https://api.semanticscholar.org/graph/v1/paper/search?query=xgboost&limit=1"),
    ("sinta_kemdiktisaintek", "https://sinta.kemdiktisaintek.go.id/"),
    ("sciencedirect", "https://www.sciencedirect.com/science/article/pii/S0742051X19313459"),
    ("ieee_xplore", "https://ieeexplore.ieee.org/document/9123456"),
    ("wiley_library", "https://onlinelibrary.wiley.com/doi/10.1002/suco.202000103"),
    ("tandfonline", "https://www.tandfonline.com/doi/full/10.1080/01443410.2026.2762794"),
]


def classify_probe(status_code: int | None, headers: dict[str, Any], body_text: str) -> str:
    """Classify HTTP probe output cleanly into OK/AUTH_REQUIRED/RATE_LIMITED/BLOCKED/DEAD."""
    if status_code is None:
        return "DEAD"
    low_body = (body_text or "")[:8192].lower()
    low_hdrs = {str(k).lower(): str(v).lower() for k, v in (headers or {}).items()}
    if status_code == 429:
        return "RATE_LIMITED"
    if status_code == 422:
        return "AUTH_REQUIRED"
    if (
        status_code in (401, 403)
        or "cf-mitigated" in low_hdrs
        or "x-amzn-waf-action" in low_hdrs
        or (status_code == 202 and ("awswaf" in low_body or not low_body.strip()))
        or any(m in low_body for m in ("just a moment", "attention required", "access denied", "are you a robot", "captcha"))
    ):
        return "BLOCKED"
    if 200 <= status_code < 300:
        return "OK"
    return f"HTTP_{status_code}"


def collect_offline_checks() -> dict[str, Any]:
    """Audit bundled script availability and local Python environment readiness."""
    scripts = {
        "search_crossref": (SKILL_ROOT / "skills/citation-management/scripts/search_crossref.py").is_file(),
        "search_openalex": (SKILL_ROOT / "skills/citation-management/scripts/search_openalex.py").is_file(),
        "search_pubmed": (SKILL_ROOT / "skills/citation-management/scripts/search_pubmed.py").is_file(),
        "search_garuda": (SKILL_ROOT / "skills/literature-search/scripts/search_garuda.py").is_file(),
        "doi_to_bibtex": (SKILL_ROOT / "skills/citation-management/scripts/doi_to_bibtex.py").is_file(),
        "validate_citations": (SKILL_ROOT / "skills/citation-management/scripts/validate_citations.py").is_file(),
        "format_bibtex": (SKILL_ROOT / "skills/citation-management/scripts/format_bibtex.py").is_file(),
        "download_pdf": (HERE / "download_pdf.py").is_file(),
        "build_literature_manifest": (HERE / "build_literature_manifest.py").is_file(),
        "retraction_check": (HERE / "retraction_check.py").is_file(),
    }

    pdf_extractors = {
        "fitz": importlib.util.find_spec("fitz") is not None,
        "pypdf": importlib.util.find_spec("pypdf") is not None,
        "pdftotext": shutil.which("pdftotext") is not None,
    }

    scholar_status = "OK"
    try:
        import scholarly  # noqa: F401
    except Exception as exc:
        scholar_status = f"DEPENDENCY_CONFLICT: {exc}"

    return {
        "environment": {
            "python": sys.version.split()[0],
            "unpaywall_email_set": bool(os.environ.get("UNPAYWALL_EMAIL")),
            "pdf_extractors": pdf_extractors,
            "google_scholar_dependency": scholar_status,
            "bundled_scripts_ok": all(scripts.values()),
            "scripts": scripts,
        },
        "known_blocked_routes": KNOWN_BLOCKED_ROUTES,
    }


def run_online_probes() -> list[dict[str, Any]]:
    """Probe each external route once and classify live accessibility."""
    session = requests.Session()
    session.headers.update({"User-Agent": "ds-citation-crawler/1.1 (route-diagnostic)"})
    out: list[dict[str, Any]] = []
    for name, url in LIVE_PROBES:
        try:
            resp = session.get(url, timeout=15, allow_redirects=True)
            status = classify_probe(resp.status_code, dict(resp.headers), resp.text)
            out.append({"name": name, "url": url, "http_status": resp.status_code, "status": status})
        except Exception as exc:
            out.append({"name": name, "url": url, "http_status": None, "status": "DEAD", "error": f"{type(exc).__name__}: {exc}"})
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description="Diagnose ds-citation-crawler dependencies and blocked/working crawl routes.")
    parser.add_argument("--online", action="store_true", help="Run live HTTP probes against scholarly APIs and portals.")
    parser.add_argument("--json", action="store_true", help="Print JSON output.")
    args = parser.parse_args()

    payload = collect_offline_checks()
    if args.online:
        payload["live_probes"] = run_online_probes()

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
    else:
        env = payload["environment"]
        print(f"Python {env['python']} | Bundled scripts OK={env['bundled_scripts_ok']} | UNPAYWALL_EMAIL={env['unpaywall_email_set']}")
        print(f"PDF extractors: {env['pdf_extractors']}")
        print(f"Google Scholar module: {env['google_scholar_dependency']}")
        print("\nKnown Blocked / Gated / Dead Routes:")
        for row in payload["known_blocked_routes"]:
            print(f"  - [{row['status']}] {row['route']} -> {row['cause']} | Fallback: {row['fallback']}")
        if "live_probes" in payload:
            print("\nLive Route Probes:")
            for row in payload["live_probes"]:
                print(f"  - [{row['status']}] {row['name']} (HTTP {row['http_status']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
