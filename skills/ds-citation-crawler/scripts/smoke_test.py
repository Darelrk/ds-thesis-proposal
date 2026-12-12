#!/usr/bin/env python3
"""Staged install smoke test for the ds-citation-crawler skill bundle.

Runs the bundled parsers, citation validator, Crossref search, Open-Access PDF
downloader and manifest builder in order so a broken install fails loudly
instead of silently producing a thin bibliography.

Usage:
    python scripts/smoke_test.py            # every stage (network included)
    python scripts/smoke_test.py --offline  # offline stages only
    python scripts/smoke_test.py --json     # machine-readable results
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
BUNDLE = SKILL / "skills"

VALIDATE = BUNDLE / "citation-management" / "scripts" / "validate_citations.py"
SEARCH_CROSSREF = BUNDLE / "citation-management" / "scripts" / "search_crossref.py"
DOWNLOAD_PDF = HERE / "download_pdf.py"
BUILD_MANIFEST = HERE / "build_literature_manifest.py"

SAMPLE_DOI = "10.3390/app132112004"
SAMPLE_BIB = f"""@article{{smoke2023,
  author = {{Example, Alice}},
  title = {{A Smoke Test Article}},
  journal = {{Applied Sciences}},
  year = {{2023}},
  doi = {{{SAMPLE_DOI}}}
}}
"""

TIMEOUT_SECONDS = 300
TAIL_CHARS = 400

STAGES: List[Dict[str, Any]] = [
    {"name": "offline_parsers", "kind": "local", "offline": True},
    {"name": "bibtex_validation", "kind": "local", "offline": False},
    {"name": "crossref_search", "kind": "network", "offline": False},
    {"name": "oa_download", "kind": "network", "offline": False},
    {"name": "manifest", "kind": "local", "offline": False},
]


def _run(command: Sequence[Any], cwd: Path) -> Tuple[int, str]:
    """Run ``command`` in ``cwd`` and return (returncode, output tail)."""
    try:
        completed = subprocess.run(
            [str(part) for part in command],
            cwd=str(cwd),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return 124, f"timed out after {TIMEOUT_SECONDS}s"
    except OSError as error:
        return 127, f"{type(error).__name__}: {error}"
    tail = (completed.stdout + completed.stderr)[-TAIL_CHARS:]
    return completed.returncode, tail


def _write_bib(directory: Path) -> Path:
    bib = directory / "smoke.bib"
    bib.write_text(SAMPLE_BIB, encoding="utf-8")
    return bib


def _stage_offline_parsers() -> Tuple[bool, str]:
    basetemp = Path(tempfile.mkdtemp(prefix="dscrawl-smoke-")) / "pytest"
    code, tail = _run(
        [
            sys.executable,
            "-m",
            "pytest",
            "scripts/tests",
            "-q",
            "--basetemp",
            basetemp,
            "-k",
            "parse or manifest or resolution",
        ],
        cwd=SKILL,
    )
    return code == 0, tail


def _stage_bibtex_validation() -> Tuple[bool, str]:
    workdir = Path(tempfile.mkdtemp(prefix="dscrawl-smoke-"))
    bib = _write_bib(workdir)
    code, tail = _run(
        [sys.executable, VALIDATE, bib, "--check-dois"],
        cwd=SKILL,
    )
    # 0 = clean, 1 = findings; anything else means the validator crashed.
    return code in (0, 1), tail


def _stage_crossref_search() -> Tuple[bool, str]:
    workdir = Path(tempfile.mkdtemp(prefix="dscrawl-smoke-"))
    output = workdir / "smoke.bib"
    code, tail = _run(
        [
            sys.executable,
            SEARCH_CROSSREF,
            "student dropout prediction",
            "--limit",
            "1",
            "--format",
            "bibtex",
            "-o",
            output,
        ],
        cwd=SKILL,
    )
    if code != 0:
        return False, tail
    if not output.exists():
        return False, f"no output file at {output}\n{tail}"
    text = output.read_text(encoding="utf-8", errors="replace").lstrip()
    if not text.startswith("@"):
        return False, f"output does not look like BibTeX: {text[:200]!r}\n{tail}"
    return True, tail


def _stage_oa_download() -> Tuple[bool, str]:
    workdir = Path(tempfile.mkdtemp(prefix="dscrawl-smoke-"))
    code, tail = _run(
        [
            sys.executable,
            DOWNLOAD_PDF,
            "--doi",
            SAMPLE_DOI,
            "-o",
            workdir,
            "--email",
            "smoke@example.com",
        ],
        cwd=SKILL,
    )
    if code != 0:
        return False, tail
    pdfs = sorted(workdir.glob("*.pdf"))
    if not pdfs:
        return False, f"no PDF written to {workdir}\n{tail}"
    return True, tail


def _stage_manifest() -> Tuple[bool, str]:
    workdir = Path(tempfile.mkdtemp(prefix="dscrawl-smoke-"))
    bib = _write_bib(workdir)
    manifest = workdir / "m.csv"
    code, tail = _run(
        [
            sys.executable,
            BUILD_MANIFEST,
            "--bib",
            bib,
            "--pdf-dir",
            workdir,
            "-o",
            manifest,
        ],
        cwd=SKILL,
    )
    if code != 0:
        return False, tail
    if not manifest.exists():
        return False, f"no manifest written to {manifest}\n{tail}"
    return True, tail


_RUNNERS = {
    "offline_parsers": _stage_offline_parsers,
    "bibtex_validation": _stage_bibtex_validation,
    "crossref_search": _stage_crossref_search,
    "oa_download": _stage_oa_download,
    "manifest": _stage_manifest,
}


def run_stage(stage: Dict[str, Any], offline: bool = False) -> Dict[str, str]:
    """Run one stage and return {"name", "status", "detail"}."""
    name = stage["name"]
    if offline and not stage.get("offline", False):
        return {"name": name, "status": "SKIP", "detail": "online stage"}

    runner = _RUNNERS.get(name)
    if runner is None:
        return {"name": name, "status": "FAIL", "detail": f"unknown stage: {name}"}

    passed, detail = runner()
    return {
        "name": name,
        "status": "PASS" if passed else "FAIL",
        "detail": detail,
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Smoke-test a ds-citation-crawler install stage by stage.",
        epilog="Exit code 1 means at least one stage failed.",
    )
    parser.add_argument(
        "--offline",
        action="store_true",
        help="Skip stages that need network access",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit the stage results as a JSON array",
    )
    args = parser.parse_args(argv)

    results = [run_stage(stage, offline=args.offline) for stage in STAGES]

    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for result in results:
            print(f"{result['status']} {result['name']}")
            if result["status"] == "FAIL" and result["detail"]:
                for line in result["detail"].splitlines():
                    print(f"    {line}")

    return 1 if any(result["status"] == "FAIL" for result in results) else 0


if __name__ == "__main__":
    sys.exit(main())
