#!/usr/bin/env python3
"""Legal Open-Access & SINTA/OJS PDF downloader + Markdown extractor.

Resolves DOIs, BibTeX files, arXiv IDs, or journal landing URLs to open-access
PDFs via OpenAlex, Unpaywall (optional email), Semantic Scholar, Crossref,
arXiv, and HTML `citation_pdf_url` / OJS download links without bypassing
paywalls or anti-bot controls. Extracted text is saved as Markdown (`.md`).
"""
from __future__ import annotations

import argparse
import difflib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Iterable, Optional
from urllib.parse import urljoin, urlparse

import requests

USER_AGENT = "ds-citation-crawler/1.1 (academic-oa-pdf-fetcher)"
TIMEOUT = 25
MIN_PDF_BYTES = 10_240
RETRY_ATTEMPTS = 3
# Three attempts means two waits; the third value would only be reached by a
# fourth attempt, so it is not listed.
RETRY_BACKOFF = (1, 2)
RETRYABLE_STATUS = {429}
REPORT_FILENAME = "_download_report.json"
SAFE_NAME_RE = re.compile(r"[^0-9A-Za-z._-]+")
BIB_ENTRY_RE = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,(.+?)\n\s*\}", re.S)
DOI_FIELD_RE = re.compile(r"\bdoi\s*=\s*[\{\"]([^\}\"]+)[\}\"]", re.I)
URL_FIELD_RE = re.compile(r"\burl\s*=\s*[\{\"]([^\}\"]+)[\}\"]", re.I)
META_PDF_RE = re.compile(
    r'<meta[^>]+name=["\']citation_pdf_url["\'][^>]+content=["\']([^"\']+)["\']',
    re.I,
)
META_PDF_REV_RE = re.compile(
    r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+name=["\']citation_pdf_url["\']',
    re.I,
)
OJS_DL_RE = re.compile(r'href=["\']([^"\']*/article/download/[^"\']+)["\']', re.I)
OJS_VIEW_GALLEY_RE = re.compile(
    r'href=["\']([^"\']*/article/view/(\d+)/(\d+))["\']',
    re.I,
)


def safe_stem(raw: str) -> str:
    """Return a filesystem-safe filename stem."""
    cleaned = SAFE_NAME_RE.sub("_", raw).strip("._")
    return (cleaned or "paper")[:120]


def normalize_doi(raw: str) -> str:
    """Strip common URL prefixes from a DOI string."""
    val = raw.strip()
    for prefix in ("https://doi.org/", "http://doi.org/", "http://dx.doi.org/", "https://dx.doi.org/", "doi:"):
        if val.lower().startswith(prefix):
            val = val[len(prefix):]
    return val.strip()


def extract_arxiv_id(text: str) -> Optional[str]:
    """Extract an arXiv identifier from a URL, DOI, or bare ID."""
    m = re.search(r"arxiv\.org/(?:abs|pdf)/([0-9]{4}\.[0-9]{4,5}(?:v\d+)?)", text, re.I)
    if m:
        return m.group(1)
    m = re.search(r"10\.48550/arXiv\.([0-9]{4}\.[0-9]{4,5}(?:v\d+)?)", text, re.I)
    return m.group(1) if m else None


_S2_LOCK = threading.Lock()
_S2_LAST_REQUEST = 0.0


def _s2_headers() -> dict[str, str]:
    """Return optional Semantic Scholar API key header if S2_API_KEY is set."""
    key = (os.environ.get("S2_API_KEY") or "").strip()
    return {"x-api-key": key} if key else {}


def _s2_min_interval() -> float:
    """Rate interval (0.1s with S2_API_KEY, 1.0s unauthenticated per S2 docs)."""
    return 0.1 if (os.environ.get("S2_API_KEY") or "").strip() else 1.0


def _pace_s2() -> None:
    """Serialize Semantic Scholar calls across threads to prevent burst 429s."""
    global _S2_LAST_REQUEST
    interval = _s2_min_interval()
    with _S2_LOCK:
        now = time.monotonic()
        wait = interval - (now - _S2_LAST_REQUEST)
        if wait > 0:
            time.sleep(wait)
        _S2_LAST_REQUEST = time.monotonic()


def _normalize_title_match(title: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", (title or "").lower()))


def find_arxiv_preprint_by_title(session: requests.Session, title: Optional[str]) -> Optional[str]:
    """Search arXiv Atom API by exact normalized title as a legal OA preprint fallback."""
    norm_query = _normalize_title_match(title or "")
    if len(norm_query.split()) < 4:
        return None
    try:
        resp = get_with_retry(
            session,
            "https://export.arxiv.org/api/query",
            params={"search_query": f'ti:"{title.strip()}"', "max_results": "3"},
        )
        if resp.status_code != 200:
            return None
        root = ET.fromstring(resp.text)
    except Exception:
        return None
    ns = {"a": "http://www.w3.org/2005/Atom"}
    for entry in root.findall("a:entry", ns):
        entry_title = _normalize_title_match(entry.findtext("a:title", default="", namespaces=ns))
        if not entry_title:
            continue
        if entry_title == norm_query or difflib.SequenceMatcher(None, norm_query, entry_title).ratio() >= 0.92:
            raw_id = entry.findtext("a:id", default="", namespaces=ns)
            arxiv_id = extract_arxiv_id(raw_id)
            if arxiv_id:
                return f"https://arxiv.org/pdf/{arxiv_id}.pdf"
    return None


def get_with_retry(
    session: requests.Session,
    url: str,
    params: Optional[dict] = None,
    allow_redirects: bool = True,
    headers: Optional[dict] = None,
) -> requests.Response:
    """GET a URL, retrying transient failures only.

    Retries 429, 5xx, timeouts, and connection errors up to RETRY_ATTEMPTS
    times, waiting 1s then 2s between attempts. Client errors such as 403/404
    are returned immediately and never retried.
    """
    last_exc: Optional[Exception] = None
    last_resp: Optional[requests.Response] = None
    for attempt in range(RETRY_ATTEMPTS):
        if attempt:
            time.sleep(RETRY_BACKOFF[min(attempt - 1, len(RETRY_BACKOFF) - 1)])
        if "api.semanticscholar.org" in url:
            _pace_s2()
            s2_hdrs = _s2_headers()
            headers = {**(headers or {}), **s2_hdrs} if s2_hdrs else headers
        try:
            req_kwargs = {"params": params, "timeout": TIMEOUT, "allow_redirects": allow_redirects}
            if headers:
                req_kwargs["headers"] = headers
            resp = session.get(url, **req_kwargs)
        except (requests.Timeout, requests.ConnectionError) as exc:
            last_exc = exc
            continue
        if resp.status_code in RETRYABLE_STATUS or 500 <= resp.status_code < 600:
            last_resp = resp
            last_exc = None
            continue
        return resp
    if last_resp is not None:
        return last_resp
    if last_exc is not None:
        raise last_exc
    raise RuntimeError(f"GET {url} failed without a response")


def classify_http_failure(
    status_code: Optional[int],
    headers: Optional[dict],
    body: bytes | str = b"",
) -> str:
    """Classify an unsuccessful HTTP/PDF attempt without bypassing controls."""
    hdrs = {str(k).lower(): str(v).lower() for k, v in (headers or {}).items()}
    if isinstance(body, bytes):
        text = body[:8192].decode("utf-8", errors="ignore").lower()
    else:
        text = (body or "")[:8192].lower()

    if status_code == 429:
        return "rate_limited_429"
    if "cf-mitigated" in hdrs or (
        "cloudflare" in text and ("just a moment" in text or "attention required" in text or status_code == 403)
    ):
        return "waf_cloudflare"
    if (
        "x-amzn-waf-action" in hdrs
        or "aws-waf" in str(hdrs)
        or "awswaf" in text
        or (status_code == 202 and ("challenge" in text or not text.strip()))
    ):
        return "waf_aws"
    if any(marker in text for marker in ("are you a robot", "captcha", "unusual traffic", "sorry/index")):
        return "captcha"
    if status_code in (401, 402, 451) or any(
        marker in text for marker in ("sign in to purchase", "institutional sign in", "purchase full text", "subscribe to access", "paywall")
    ):
        return "paywall_or_login"
    if status_code == 403 or "access denied" in text:
        return "http_403_access_denied"
    if status_code in (404, 410):
        return "not_found"
    if status_code == 422:
        return "auth_or_param_required_422"
    if status_code is not None and 500 <= status_code < 600:
        return "server_error_5xx"
    if status_code == 200:
        return "not_pdf"
    return f"http_{status_code}" if status_code is not None else "network_error"


def fetch_json_with_status(
    session: requests.Session,
    url: str,
    params: Optional[dict] = None,
) -> tuple[Optional[dict], str]:
    """Perform a polite GET request returning ``(payload, diagnostic_status)``.

    Rejects unusable HTTP 200 bodies (non-dict, empty ``{}``, or ``{"error": ...}``)
    so silent API errors are reported instead of treated as missing papers.
    """
    try:
        resp = get_with_retry(session, url, params=params)
    except Exception:
        return None, "network_error"
    if resp.status_code == 429:
        return None, "rate_limited_429"
    if resp.status_code == 404:
        return None, "not_found"
    if resp.status_code != 200:
        return None, classify_http_failure(resp.status_code, getattr(resp, "headers", {}), getattr(resp, "content", b""))
    try:
        data = resp.json()
    except Exception:
        return None, "unusable_200"
    if not isinstance(data, dict) or not data or ("error" in data and len(data) <= 2):
        return None, "unusable_200"
    return data, "ok"


def fetch_json(session: requests.Session, url: str, params: Optional[dict] = None) -> Optional[dict]:
    """Perform a polite GET request returning parsed JSON or None on failure."""
    data, _ = fetch_json_with_status(session, url, params=params)
    return data


def extract_html_pdf_links(session: requests.Session, page_url: str) -> list[str]:
    """Extract citation_pdf_url or OJS article/download links from a landing page."""
    found: list[str] = []
    try:
        resp = get_with_retry(session, page_url, allow_redirects=True)
        if resp.status_code != 200:
            return found
        ctype = (resp.headers.get("content-type") or "").lower()
        if "pdf" in ctype or resp.content[:4] == b"%PDF":
            return [resp.url]
        body = resp.text[:300_000]
        for rx in (META_PDF_RE, META_PDF_REV_RE, OJS_DL_RE):
            for match in rx.findall(body):
                found.append(urljoin(resp.url, html.unescape(match)))
        for view_url, art_id, galley_id in OJS_VIEW_GALLEY_RE.findall(body):
            dl_rel = re.sub(rf"/article/view/{art_id}/{galley_id}.*$", f"/article/download/{art_id}/{galley_id}", html.unescape(view_url))
            found.append(urljoin(resp.url, dl_rel))
    except Exception:
        return found
    return found


def merge_candidates(
    unpaywall: Optional[dict],
    openalex: Optional[dict],
    semantic_scholar: Optional[dict],
    crossref: Optional[dict],
) -> list[dict[str, str]]:
    """Merge OA candidates in priority order, de-duplicated by URL.

    Each candidate is ``{'url', 'license', 'source'}``. The license is carried
    so a manifest can record what the download was permitted under.
    """
    merged: list[dict[str, str]] = []
    seen: set[str] = set()

    def add(url: Optional[str], license_: str, source: str) -> None:
        if not url or not url.startswith("http") or url in seen:
            return
        seen.add(url)
        merged.append({"url": url, "license": license_ or "", "source": source})

    if unpaywall:
        best = unpaywall.get("best_oa_location") or {}
        add(best.get("url_for_pdf"), best.get("license", ""), "unpaywall")
        for location in unpaywall.get("oa_locations") or []:
            add(location.get("url_for_pdf"), location.get("license", ""), "unpaywall")

    if openalex:
        best = openalex.get("best_oa_location") or {}
        add(best.get("pdf_url"), best.get("license", ""), "openalex")
        for location in openalex.get("locations") or []:
            add(location.get("pdf_url"), location.get("license", ""), "openalex")

    if semantic_scholar:
        add((semantic_scholar.get("openAccessPdf") or {}).get("url"), "", "semantic_scholar")
        arxiv_ext = ((semantic_scholar.get("externalIds") or {}).get("ArXiv") or "").strip()
        if arxiv_ext:
            add(f"https://arxiv.org/pdf/{arxiv_ext}.pdf", "", "semantic_scholar_arxiv")

    if crossref:
        for link in (crossref.get("message") or {}).get("link") or []:
            if "pdf" in (link.get("content-type") or "").lower():
                add(link.get("URL"), "", "crossref")

    return merged


def _metadata_from(unpaywall: Optional[dict], openalex: Optional[dict]) -> dict[str, str]:
    """Licence and OA status from the two sources that report them.

    Without ``--email`` Unpaywall is skipped, so OpenAlex must supply
    ``oa_status`` as well; reading only its ``best_oa_location`` left the
    manifest column permanently blank in the default run.
    """
    up_best = (unpaywall or {}).get("best_oa_location") or {}
    oa_best = (openalex or {}).get("best_oa_location") or {}
    oa_open = (openalex or {}).get("open_access") or {}
    return {
        "license": up_best.get("license") or oa_best.get("license") or "",
        "oa_status": (
            (unpaywall or {}).get("oa_status")
            or oa_open.get("oa_status")
            or ""
        ),
    }


def resolve_oa_metadata(
    session: requests.Session,
    doi: Optional[str],
    email: Optional[str],
) -> dict[str, str]:
    """Fetch licence/OA status for a DOI without resolving PDF candidates.

    A paper already on disk still needs this: without it, a batch re-run
    without ``--overwrite`` blanks the licence on every existing record.
    """
    if not doi:
        return {"license": "", "oa_status": ""}
    clean_doi = normalize_doi(doi)
    unpaywall = (
        fetch_json(session, f"https://api.unpaywall.org/v2/{clean_doi}", {"email": email})
        if email
        else None
    )
    openalex = fetch_json(session, f"https://api.openalex.org/works/https://doi.org/{clean_doi}")
    return _metadata_from(unpaywall, openalex)


def discover_oa_candidates_detailed(
    session: requests.Session,
    doi: Optional[str],
    url: Optional[str],
    email: Optional[str],
) -> tuple[list[dict[str, str]], dict[str, str], dict[str, str]]:
    """Collect OA candidates, metadata, and per-source diagnostics."""
    unpaywall: Optional[dict] = None
    openalex: Optional[dict] = None
    semantic_scholar: Optional[dict] = None
    crossref: Optional[dict] = None
    source_diag: dict[str, str] = {}

    if doi:
        clean_doi = normalize_doi(doi)
        if email:
            unpaywall, source_diag["unpaywall"] = fetch_json_with_status(
                session, f"https://api.unpaywall.org/v2/{clean_doi}", {"email": email}
            )
        else:
            source_diag["unpaywall"] = "skipped_no_email"
        openalex, source_diag["openalex"] = fetch_json_with_status(
            session, f"https://api.openalex.org/works/https://doi.org/{clean_doi}"
        )
        semantic_scholar, source_diag["semantic_scholar"] = fetch_json_with_status(
            session,
            f"https://api.semanticscholar.org/graph/v1/paper/DOI:{clean_doi}",
            {"fields": "openAccessPdf,externalIds,isOpenAccess"},
        )
        crossref, source_diag["crossref"] = fetch_json_with_status(
            session, f"https://api.crossref.org/works/{clean_doi}"
        )
        if not url and crossref:
            msg = crossref.get("message") or {}
            if msg.get("URL"):
                url = msg["URL"]

    candidates = merge_candidates(unpaywall, openalex, semantic_scholar, crossref)

    metadata = _metadata_from(unpaywall, openalex)

    extra: list[str] = []
    for source in (doi or "", url or ""):
        arxiv_id = extract_arxiv_id(source)
        if arxiv_id:
            extra.append(f"https://arxiv.org/pdf/{arxiv_id}.pdf")

    if not candidates and (openalex or crossref):
        raw_titles = ((crossref or {}).get("message") or {}).get("title") or []
        fallback_title = (openalex or {}).get("title") or (raw_titles[0] if raw_titles else None)
        arxiv_fallback = find_arxiv_preprint_by_title(session, fallback_title)
        if arxiv_fallback:
            extra.append(arxiv_fallback)

    # Probe every OA location the aggregators report, including landing pages
    # whose PDF link is not exposed in the API payload.
    for record in (unpaywall, openalex):
        if not record:
            continue
        oa_url = (record.get("open_access") or {}).get("oa_url")
        if oa_url:
            extra.append(oa_url)
        locations = [record.get("best_oa_location") or {}]
        locations.extend(record.get("oa_locations") or record.get("locations") or [])
        for location in locations:
            landing_url = location.get("landing_page_url") or location.get("url_for_landing_page")
            if landing_url:
                extra.append(landing_url)

    landing = url or (f"https://doi.org/{normalize_doi(doi)}" if doi else None)
    if landing:
        if landing.lower().endswith(".pdf"):
            extra.append(landing)
        else:
            extra.extend(extract_html_pdf_links(session, landing))

    seen = {candidate["url"] for candidate in candidates}
    for extra_url in extra:
        if extra_url and extra_url not in seen:
            seen.add(extra_url)
            candidates.append({"url": extra_url, "license": "", "source": "landing"})

    return candidates, metadata, source_diag


def discover_oa_candidates(
    session: requests.Session,
    doi: Optional[str],
    url: Optional[str],
    email: Optional[str],
) -> tuple[list[dict[str, str]], dict[str, str]]:
    """Collect candidate OA PDF URLs and metadata without bypassing paywalls."""
    candidates, metadata, _ = discover_oa_candidates_detailed(session, doi, url, email)
    return candidates, metadata


def attempt_download_pdf(
    session: requests.Session,
    pdf_url: str,
    target_path: Path,
) -> tuple[bool, dict]:
    """Download URL, validate %PDF, and return ``(ok, attempt_diagnostic)``."""
    try:
        resp = get_with_retry(session, pdf_url, allow_redirects=True)
    except Exception as exc:
        return False, {"url": pdf_url, "http_status": None, "reason": f"network_error:{type(exc).__name__}"}

    code = resp.status_code
    data = getattr(resp, "content", b"") or b""
    hdrs = getattr(resp, "headers", {}) or {}
    if code != 200:
        return False, {"url": pdf_url, "http_status": code, "reason": classify_http_failure(code, hdrs, data)}
    if data[:4] != b"%PDF":
        return False, {"url": pdf_url, "http_status": code, "reason": classify_http_failure(code, hdrs, data)}
    if len(data) < MIN_PDF_BYTES:
        return False, {"url": pdf_url, "http_status": code, "reason": "pdf_too_small"}

    target_path.parent.mkdir(parents=True, exist_ok=True)
    target_path.write_bytes(data)
    return True, {"url": pdf_url, "http_status": code, "reason": "pdf_ok"}


def try_download_pdf(session: requests.Session, pdf_url: str, target_path: Path) -> bool:
    """Download URL and validate %PDF header and minimum file size."""
    ok, _ = attempt_download_pdf(session, pdf_url, target_path)
    return ok


def _extract_pages_text(pdf_path: Path) -> tuple[str, list[str]]:
    """Extract per-page text using fitz blocks, pypdf, or pdftotext fallback."""
    try:
        import fitz  # type: ignore
        with fitz.open(str(pdf_path)) as doc:
            pages = []
            for page in doc:
                blocks = page.get_text("blocks")
                # Filter text blocks (type 0), preserving reading order
                text_blocks = [b[4].strip() for b in blocks if len(b) >= 5 and b[6] == 0 and b[4].strip()]
                pages.append("\n\n".join(text_blocks))
            return "fitz", pages
    except Exception:
        pass

    try:
        from pypdf import PdfReader  # type: ignore
        reader = PdfReader(str(pdf_path))
        return "pypdf", [(page.extract_text() or "").strip() for page in reader.pages]
    except Exception:
        pass

    pdftotext_bin = shutil.which("pdftotext")
    if pdftotext_bin:
        proc = subprocess.run(
            [pdftotext_bin, str(pdf_path), "-"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            pages = [p.strip() for p in proc.stdout.split("\f") if p.strip()]
            return "pdftotext", pages

    raise RuntimeError("No PDF text extractor available (install pymupdf or pypdf).")


def _norm_header_line(line: str) -> str:
    """Normalize digits in candidate header/footer lines for frequency matching."""
    return re.sub(r"\d+", "#", " ".join(line.split())).strip()


def _strip_running_headers_footers(pages: list[str]) -> tuple[list[str], int]:
    """Remove repeated running headers/footers that appear across >=3 pages."""
    if len(pages) < 3:
        return pages, 0

    freq: dict[str, int] = {}
    for p in pages:
        lines = [ln.strip() for ln in p.splitlines() if ln.strip()]
        edge_lines = lines[:7] + lines[-5:]
        seen_on_page = {_norm_header_line(ln) for ln in edge_lines if len(ln) <= 140}
        for key in seen_on_page:
            freq[key] = freq.get(key, 0) + 1

    threshold = max(3, len(pages) // 3)
    repeated = {k for k, cnt in freq.items() if cnt >= threshold}
    if not repeated:
        return pages, 0

    cleaned_pages: list[str] = []
    removed = 0
    for p in pages:
        kept_blocks: list[str] = []
        for blk in p.split("\n\n"):
            kept_lines: list[str] = []
            for ln in blk.splitlines():
                if len(ln.strip()) <= 140 and _norm_header_line(ln) in repeated:
                    removed += 1
                    continue
                kept_lines.append(ln)
            if kept_lines:
                kept_blocks.append("\n".join(kept_lines))
        cleaned_pages.append("\n\n".join(kept_blocks))
    return cleaned_pages, removed


SECTION_HEADING_RE = re.compile(
    r"^((?:\d+\.\d+(?:\.\d+)*\.?|\d+\.))\s+([A-Z][A-Za-z0-9 ,:/()\-–—]{2,90})$"
)
ORPHAN_BULLET_RE = re.compile(r"^[•●▪◦]\s*$")
ORPHAN_NUM_RE = re.compile(r"^(\d+\.)\s*$")


def _clean_page_to_markdown(page_text: str) -> tuple[str, int, int]:
    """Dehyphenate line breaks, unwrap prose blocks, merge bullets, promote headings."""
    dehyphen_count = 0
    headings_promoted = 0
    raw_blocks = [b.strip() for b in page_text.split("\n\n") if b.strip()]
    out_blocks: list[str] = []
    pending_prefix: Optional[str] = None

    for blk in raw_blocks:
        if ORPHAN_BULLET_RE.match(blk):
            pending_prefix = "- "
            continue
        if ORPHAN_NUM_RE.match(blk):
            pending_prefix = f"{blk.strip()} "
            continue

        # Normalize soft line-break hyphenation (e.g., "sam-\npling" -> "sampling")
        def _rejoin_hyphen(m: re.Match[str]) -> str:
            nonlocal dehyphen_count
            dehyphen_count += 1
            return f"{m.group(1)}{m.group(2)}"

        blk = re.sub(r"([A-Za-z]{2,})-\s*\n\s*([a-z]{2,})", _rejoin_hyphen, blk)
        lines = [ln.strip() for ln in blk.splitlines() if ln.strip()]
        if not lines:
            continue

        # Keep table-like / multi-column numeric blocks or equation lines line-separated
        is_short_multiline = len(lines) >= 3 and sum(len(l) for l in lines) / len(lines) < 35
        if is_short_multiline:
            joined = "\n".join(lines)
        else:
            joined = " ".join(lines)
            joined = re.sub(r"\s{2,}", " ", joined).strip()

        if pending_prefix:
            joined = f"{pending_prefix}{joined}"
            pending_prefix = None
        elif joined.startswith("• "):
            joined = f"- {joined[2:]}"

        hm = SECTION_HEADING_RE.match(joined)
        if hm and not joined.endswith(".") and len(joined.split()) <= 14:
            depth = min(4, 2 + hm.group(1).rstrip(".").count("."))
            joined = f"{'#' * depth} {joined}"
            headings_promoted += 1

        out_blocks.append(joined)

    return "\n\n".join(out_blocks), dehyphen_count, headings_promoted


def extract_pdf_to_markdown(
    pdf_path: Path,
    md_path: Path,
    label: str,
    doi: Optional[str],
    source_url: Optional[str],
) -> dict[str, object]:
    """Write cleaned extracted PDF text to Markdown; return quality telemetry."""
    extractor, raw_pages = _extract_pages_text(pdf_path)
    pages, headers_stripped = _strip_running_headers_footers(raw_pages)

    total_dehyphen = 0
    total_headings = 0
    lines = [
        f"# {label}",
        "",
        f"- **Citekey/Label:** `{label}`",
        f"- **DOI:** `{doi or 'N/A'}`",
        f"- **Source PDF:** `{source_url or pdf_path.name}`",
        "- **Provenance:** `[FULL-TEXT]`",
        f"- **Extractor:** `{extractor}` ({len(pages)} pages)",
        "",
    ]
    for idx, page_text in enumerate(pages, 1):
        cleaned, dh, hp = _clean_page_to_markdown(page_text)
        total_dehyphen += dh
        total_headings += hp
        lines.append(f"## Page {idx}")
        lines.append("")
        lines.append(cleaned if cleaned else "*(No extractable text on this page)*")
        lines.append("")

    content = "\n".join(lines)
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(content, encoding="utf-8")
    return {
        "extractor": extractor,
        "pages": len(pages),
        "extracted_chars": len(content),
        "headers_stripped": headers_stripped,
        "dehyphenated": total_dehyphen,
        "headings_promoted": total_headings,
    }


def parse_bib_targets(bib_path: Path) -> list[dict[str, Optional[str]]]:
    """Extract citekey, DOI, and URL targets from a BibTeX file."""
    text = bib_path.read_text(encoding="utf-8", errors="ignore")
    items: list[dict[str, Optional[str]]] = []
    for key, body in BIB_ENTRY_RE.findall(text):
        doi_m = DOI_FIELD_RE.search(body)
        url_m = URL_FIELD_RE.search(body)
        items.append({
            "label": key.strip(),
            "doi": doi_m.group(1).strip() if doi_m else None,
            "url": url_m.group(1).strip() if url_m else None,
        })
    return items


def _build_session() -> requests.Session:
    """Create a polite HTTP session with crawler headers."""
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/pdf,text/html,application/json"})
    return session


_BLOCK_PRIORITY = (
    "waf_cloudflare",
    "waf_aws",
    "captcha",
    "paywall_or_login",
    "http_403_access_denied",
    "rate_limited_429",
    "auth_or_param_required_422",
)


def choose_blocked_reason(attempts: list[dict]) -> str:
    """Select the clearest root block cause across candidate download attempts."""
    if not attempts:
        return "no_oa_candidates"
    reasons = [str(a.get("reason") or "") for a in attempts]
    for preferred in _BLOCK_PRIORITY:
        if preferred in reasons:
            return preferred
    for reason in reasons:
        if reason and reason not in {"not_found", "not_pdf"}:
            return reason
    return reasons[0] or "no_oa_candidates"


def _process_target(
    session: requests.Session,
    idx: int,
    item: dict[str, Optional[str]],
    output_dir: Path,
    extracted_dir: Path,
    email: Optional[str],
    overwrite: bool,
    extract_md: bool,
) -> dict:
    """Resolve and download one target, returning its result record."""
    doi = item.get("doi")
    url = item.get("url")
    label = item.get("label") or (normalize_doi(doi) if doi else None) or urlparse(url or "").path or f"paper_{idx}"
    stem = safe_stem(label)
    out_path = output_dir / f"{stem}.pdf"
    md_path = extracted_dir / f"{stem}.md"

    status = "downloaded"
    downloaded_from = None
    metadata: dict[str, str] = {"license": "", "oa_status": ""}

    if out_path.exists() and not overwrite and out_path.read_bytes()[:4] == b"%PDF":
        status = "already_exists"
        metadata = resolve_oa_metadata(session, doi, email)
    else:
        candidates, metadata, source_diag = discover_oa_candidates_detailed(session, doi, url, email)
        attempts: list[dict] = []
        for candidate in candidates:
            ok, diag = attempt_download_pdf(session, candidate["url"], out_path)
            diag["source"] = candidate.get("source", "")
            attempts.append(diag)
            if ok:
                downloaded_from = candidate["url"]
                break
        if not downloaded_from:
            blocked_reason = choose_blocked_reason(attempts)
            return {
                "label": label,
                "doi": doi,
                "status": "oa_not_found_or_paywalled",
                "blocked_reason": blocked_reason,
                "candidates_checked": len(candidates),
                "source_diagnostics": source_diag,
                "attempts": attempts,
                "license": metadata["license"],
                "oa_status": metadata["oa_status"],
                "provenance_tag": "[ABSTRACT-ONLY]",
            }

    record: dict = {
        "label": label,
        "doi": doi,
        "status": status,
        "pdf_path": str(out_path),
        "license": metadata["license"],
        "oa_status": metadata["oa_status"],
        "provenance_tag": "[FULL-TEXT]",
    }
    if downloaded_from:
        record["source_url"] = downloaded_from

    if extract_md:
        try:
            stats = extract_pdf_to_markdown(
                out_path, md_path, label, doi, downloaded_from
            )
            record["extracted_md"] = str(md_path)
            record.update(stats)
        except Exception as exc:
            record["extract_error"] = str(exc)

    return record


def process_targets(
    targets: Iterable[dict[str, Optional[str]]],
    output_dir: Path,
    email: Optional[str],
    overwrite: bool,
    extract_md: bool,
    parallel: int = 1,
) -> list[dict]:
    """Retrieve OA PDFs and optionally extract full text to Markdown (.md)."""
    target_list = list(targets)
    extracted_dir = output_dir / "extracted"

    if parallel > 1:
        def _run(pair: tuple[int, dict[str, Optional[str]]]) -> dict:
            idx, item = pair
            return _process_target(
                _build_session(), idx, item, output_dir, extracted_dir, email, overwrite, extract_md
            )

        with ThreadPoolExecutor(max_workers=parallel) as executor:
            results = list(executor.map(_run, enumerate(target_list, 1)))
    else:
        session = _build_session()
        results = [
            _process_target(session, idx, item, output_dir, extracted_dir, email, overwrite, extract_md)
            for idx, item in enumerate(target_list, 1)
        ]

    write_download_report(results, output_dir)
    return results


def write_download_report(records: list[dict], output_dir: Path) -> Path:
    """Persist per-target download metadata next to the PDFs.

    The manifest builder reads this so licence and OA status reach ``Tabel
    2.1``; without it those columns could only ever be filled by hand.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    path = output_dir / REPORT_FILENAME
    entries = [
        {
            "stem": safe_stem(record.get("label", "")),
            "doi": (record.get("doi") or "").lower(),
            **record,
        }
        for record in records
        if record.get("label")
    ]
    path.write_text(json.dumps(entries, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def parse_doi_file(doi_file: Path) -> list[dict[str, Optional[str]]]:
    """Read one DOI per line; ignore blanks/comments and tab-separated extras."""
    items: list[dict[str, Optional[str]]] = []
    for line in doi_file.read_text(encoding="utf-8", errors="ignore").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        doi_value = stripped.split("\t", 1)[0].strip()
        if not doi_value:
            continue
        items.append({"label": normalize_doi(doi_value), "doi": doi_value, "url": None})
    return items


def main() -> None:
    parser = argparse.ArgumentParser(description="Download Open-Access & SINTA/OJS PDFs and extract to Markdown (.md).")
    parser.add_argument("--doi", action="append", default=[], help="DOI to fetch (repeatable)")
    parser.add_argument("--url", action="append", default=[], help="Direct paper/OJS/arXiv URL to fetch (repeatable)")
    parser.add_argument("--bib", type=Path, help="BibTeX file containing entries with doi/url fields")
    parser.add_argument("--doi-file", type=Path, help="Text file with one DOI per line (blank and # lines ignored)")
    parser.add_argument("-o", "--output-dir", type=Path, default=Path("literature_pdfs"), help="Output directory for PDFs")
    parser.add_argument("--email", default=os.environ.get("UNPAYWALL_EMAIL"), help="Email for Unpaywall API")
    parser.add_argument("--overwrite", action="store_true", help="Re-download existing PDFs")
    parser.add_argument("--no-extract", action="store_true", help="Skip extracting PDFs to extracted/*.md")
    parser.add_argument("--parallel", type=int, default=1, help="Process this many targets concurrently (default: 1)")
    args = parser.parse_args()

    targets: list[dict[str, Optional[str]]] = []
    for d in args.doi:
        targets.append({"label": normalize_doi(d), "doi": d, "url": None})
    if args.doi_file:
        targets.extend(parse_doi_file(args.doi_file))
    for u in args.url:
        targets.append({"label": None, "doi": None, "url": u})
    if args.bib:
        targets.extend(parse_bib_targets(args.bib))

    if not targets:
        parser.error("Provide at least one --doi, --doi-file, --url, or --bib")

    report = process_targets(
        targets,
        args.output_dir,
        args.email,
        args.overwrite,
        extract_md=not args.no_extract,
        parallel=max(1, args.parallel),
    )
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
