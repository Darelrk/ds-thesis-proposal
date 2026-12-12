import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from download_pdf import merge_candidates  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def test_merge_orders_sources_and_dedupes():
    unpaywall = json.loads((FIXTURES / "unpaywall.json").read_text(encoding="utf-8"))
    openalex = json.loads((FIXTURES / "openalex_work.json").read_text(encoding="utf-8"))
    merged = merge_candidates(unpaywall, openalex, None, None)
    urls = [candidate["url"] for candidate in merged]
    assert urls[0].endswith("pdf")
    assert len(urls) == len(set(urls))
    assert merged[0]["license"] == "cc-by"


def test_merge_returns_empty_without_sources():
    assert merge_candidates(None, None, None, None) == []
