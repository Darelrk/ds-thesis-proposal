import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "literature-search" / "scripts"))

from search_garuda import parse_garuda_html  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures" / "garuda_documents.html"


def test_parses_each_article_item():
    records = parse_garuda_html(FIXTURE.read_text(encoding="utf-8"))
    assert len(records) == 2
    first = records[0]
    assert first["title"] == "Comparing Correlation-Based Feature Selection and Symmetrical Uncertainty for Student Dropout Prediction"
    assert first["journal"].startswith("Jurnal RESTI")
    assert first["year"] == "2024"
    assert first["doi"] == "10.29207/resti.v8i4.5911"
    assert first["pdf_url"].endswith("/download/5911/959")
    assert first["authors"].startswith("Haryono Setiadi")
    assert first["source"] == "garuda"


def test_missing_year_and_doi_degrade_to_empty_strings():
    html = '<div class="article-item"><a class="title-article" href="/documents/detail/1"><xmp>Only Title</xmp></a></div>'
    records = parse_garuda_html(html)
    assert records[0]["year"] == ""
    assert records[0]["doi"] == ""


def test_total_record_probe():
    from search_garuda import parse_total_records

    html = '<p class="pagination-info">Page 1 of 2 | Total Record : 20</p>'
    assert parse_total_records(html) == 20


def test_last_item_without_trailing_divider_is_not_dropped():
    # Regression: `_ITEM.findall(html) or _ITEM_SOLO.findall(html)` kept only
    # the terminated blocks, silently losing the final hit on a partial page.
    truncated = FIXTURE.read_text(encoding="utf-8").rsplit(
        '<div class="ui divider"></div>', 1
    )[0]
    assert len(parse_garuda_html(truncated)) == 2
