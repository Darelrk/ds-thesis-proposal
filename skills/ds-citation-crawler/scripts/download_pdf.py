#!/usr/bin/env python3
"""Legal Open-Access & SINTA/OJS PDF downloader + Markdown extractor.

Resolves DOIs, BibTeX files, arXiv IDs, or journal landing URLs to open-access
PDFs via OpenAlex, Unpaywall (optional email), Semantic Scholar, Crossref,
arXiv, and HTML `citation_pdf_url` / OJS download links without bypassing
paywalls or anti-bot controls. Extracted text is saved as Markdown (`.md`).
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Iterable, Optional
from urllib.parse import urljoin, urlparse

import requests

USER_AGENT = "ds-citation-crawler/1.1 (academic-oa-pdf-fetcher)"
TIMEOUT = 25
MIN_PDF_BYTES = 10_240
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


def fetch_json(session: requests.Session, url: str, params: Optional[dict] = None) -> Optional[dict]:
    """Perform a polite GET request returning parsed JSON or None on failure."""
    try:
        resp = session.get(url, params=params, timeout=TIMEOUT)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        return None
    return None


def extract_html_pdf_links(session: requests.Session, page_url: str) -> list[str]:
    """Extract citation_pdf_url or OJS article/download links from a landing page."""
    found: list[str] = []
    try:
        resp = session.get(page_url, timeout=TIMEOUT, allow_redirects=True)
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


def discover_oa_candidates(
    session: requests.Session,
    doi: Optional[str],
    url: Optional[str],
    email: Optional[str],
) -> list[str]:
    """Collect candidate OA PDF URLs in priority order without bypassing paywalls."""
    candidates: list[str] = []

    for source in (doi or "", url or ""):
        arxiv_id = extract_arxiv_id(source)
        if arxiv_id:
            candidates.append(f"https://arxiv.org/pdf/{arxiv_id}.pdf")

    if doi:
        clean_doi = normalize_doi(doi)
        if email:
            up = fetch_json(session, f"https://api.unpaywall.org/v2/{clean_doi}", {"email": email})
            if up:
                best = up.get("best_oa_location") or {}
                if best.get("url_for_pdf"):
                    candidates.append(best["url_for_pdf"])
                for loc in up.get("oa_locations") or []:
                    if loc.get("url_for_pdf"):
                        candidates.append(loc["url_for_pdf"])

        oa = fetch_json(session, f"https://api.openalex.org/works/https://doi.org/{clean_doi}")
        if oa:
            best = oa.get("best_oa_location") or {}
            if best.get("pdf_url"):
                candidates.append(best["pdf_url"])
            for loc in oa.get("locations") or []:
                if loc.get("pdf_url"):
                    candidates.append(loc["pdf_url"])

        s2 = fetch_json(
            session,
            f"https://api.semanticscholar.org/graph/v1/paper/DOI:{clean_doi}",
            {"fields": "openAccessPdf"},
        )
        if s2 and (s2.get("openAccessPdf") or {}).get("url"):
            candidates.append(s2["openAccessPdf"]["url"])

        cr = fetch_json(session, f"https://api.crossref.org/works/{clean_doi}")
        if cr:
            msg = cr.get("message") or {}
            for link in msg.get("link") or []:
                if "pdf" in (link.get("content-type") or "").lower() and link.get("URL"):
                    candidates.append(link["URL"])
            if not url and msg.get("URL"):
                url = msg["URL"]

    landing = url or (f"https://doi.org/{normalize_doi(doi)}" if doi else None)
    if landing:
        if landing.lower().endswith(".pdf"):
            candidates.append(landing)
        else:
            candidates.extend(extract_html_pdf_links(session, landing))

    seen: set[str] = set()
    unique: list[str] = []
    for c in candidates:
        if c and c not in seen:
            seen.add(c)
            unique.append(c)
    return unique


def try_download_pdf(session: requests.Session, pdf_url: str, target_path: Path) -> bool:
    """Download URL and validate %PDF header and minimum file size."""
    try:
        resp = session.get(pdf_url, timeout=TIMEOUT, allow_redirects=True)
        if resp.status_code != 200:
            return False
        data = resp.content
        if len(data) < MIN_PDF_BYTES or data[:4] != b"%PDF":
            return False
        target_path.parent.mkdir(parents=True, exist_ok=True)
        target_path.write_bytes(data)
        return True
    except Exception:
        return False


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


def process_targets(
    targets: Iterable[dict[str, Optional[str]]],
    output_dir: Path,
    email: Optional[str],
    overwrite: bool,
    extract_md: bool,
) -> list[dict]:
    """Retrieve OA PDFs and optionally extract full text to Markdown (.md)."""
    session = requests.Session()
    session.headers.update({"User-Agent": USER_AGENT, "Accept": "application/pdf,text/html,application/json"})
    extracted_dir = output_dir / "extracted"
    results: list[dict] = []

    for idx, item in enumerate(targets, 1):
        doi = item.get("doi")
        url = item.get("url")
        label = item.get("label") or (normalize_doi(doi) if doi else None) or urlparse(url or "").path or f"paper_{idx}"
        stem = safe_stem(label)
        out_path = output_dir / f"{stem}.pdf"
        md_path = extracted_dir / f"{stem}.md"

        status = "downloaded"
        downloaded_from = None
        if out_path.exists() and not overwrite and out_path.read_bytes()[:4] == b"%PDF":
            status = "already_exists"
        else:
            candidates = discover_oa_candidates(session, doi, url, email)
            for cand in candidates:
                if try_download_pdf(session, cand, out_path):
                    downloaded_from = cand
                    break
            if not downloaded_from:
                results.append({
                    "label": label,
                    "doi": doi,
                    "status": "oa_not_found_or_paywalled",
                    "candidates_checked": len(candidates),
                    "provenance_tag": "[ABSTRACT-ONLY]",
                })
                continue

        record: dict = {
            "label": label,
            "doi": doi,
            "status": status,
            "pdf_path": str(out_path),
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

        results.append(record)
    return results


def main() -> None:
    parser = argparse.ArgumentParser(description="Download Open-Access & SINTA/OJS PDFs and extract to Markdown (.md).")
    parser.add_argument("--doi", action="append", default=[], help="DOI to fetch (repeatable)")
    parser.add_argument("--url", action="append", default=[], help="Direct paper/OJS/arXiv URL to fetch (repeatable)")
    parser.add_argument("--bib", type=Path, help="BibTeX file containing entries with doi/url fields")
    parser.add_argument("-o", "--output-dir", type=Path, default=Path("literature_pdfs"), help="Output directory for PDFs")
    parser.add_argument("--email", default=os.environ.get("UNPAYWALL_EMAIL"), help="Email for Unpaywall API")
    parser.add_argument("--overwrite", action="store_true", help="Re-download existing PDFs")
    parser.add_argument("--no-extract", action="store_true", help="Skip extracting PDFs to extracted/*.md")
    args = parser.parse_args()

    targets: list[dict[str, Optional[str]]] = []
    for d in args.doi:
        targets.append({"label": normalize_doi(d), "doi": d, "url": None})
    for u in args.url:
        targets.append({"label": None, "doi": None, "url": u})
    if args.bib:
        targets.extend(parse_bib_targets(args.bib))

    if not targets:
        parser.error("Provide at least one --doi, --url, or --bib")

    report = process_targets(targets, args.output_dir, args.email, args.overwrite, extract_md=not args.no_extract)
    print(json.dumps(report, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
