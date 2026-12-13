"""Google Scholar answers a block with HTTP 200 and an empty page.

Without a classifier the CLI printed "No results found" and exited 1, which
reads like "your query has no papers" instead of "Google refused this
network". These tests pin the distinction and the exit contract.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "citation-management" / "scripts"))

from search_google_scholar import classify_scholar_page  # noqa: E402

RESULTS_PAGE = '<div class="gs_ri"><h3 class="gs_rt"><a href="/x">A paper</a></h3></div>'
CAPTCHA_PAGE = (
    "<html><body><form id=\"captcha-form\" action=\"index\">"
    "Our systems have detected unusual traffic from your computer network."
    "</form></body></html>"
)
EMPTY_PAGE = "<html><body></body></html>"


def test_results_page_is_ok():
    assert classify_scholar_page(RESULTS_PAGE) == "ok"


def test_captcha_page_is_detected():
    assert classify_scholar_page(CAPTCHA_PAGE) == "captcha"


def test_short_page_without_results_is_empty():
    assert classify_scholar_page(EMPTY_PAGE) == "empty"


def test_no_results_marker_is_ok_but_empty():
    page = "<html><body><p>did not match any articles</p></body></html>"
    assert classify_scholar_page(page) == "ok"
