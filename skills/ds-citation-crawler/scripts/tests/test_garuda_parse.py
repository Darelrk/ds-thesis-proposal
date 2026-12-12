import sys
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "literature-search" / "scripts"))

import search_garuda  # noqa: E402
from search_garuda import parse_garuda_html  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures" / "garuda_documents.html"


class _FakeResponse:
    """Minimal stand-in for ``requests.Response`` used by the HTTP tests."""

    def __init__(self, status_code: int, text: str = "", headers: dict | None = None):
        self.status_code = status_code
        self.text = text
        self.headers = headers or {}

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(response=self)


def _block(journal_line: str) -> str:
    return (
        '<div class="article-item">'
        '<a class="title-article" href="/documents/detail/1">'
        "<xmp>Some Title About Dropout</xmp></a>"
        f'<xmp class="subtitle-article"> {journal_line} </xmp>'
        "</div>"
    )


def test_parses_each_article_item():
    records = parse_garuda_html(FIXTURE.read_text(encoding="utf-8"))
    assert len(records) == 2
    first = records[0]
    assert first["title"] == "Comparing Correlation-Based Feature Selection and Symmetrical Uncertainty for Student Dropout Prediction"
    assert first["journal"] == "Jurnal RESTI (Rekayasa Sistem dan Teknologi Informasi)"
    assert first["year"] == "2024"
    assert first["doi"] == "10.29207/resti.v8i4.5911"
    assert first["pdf_url"].endswith("/download/5911/959")
    assert first["authors"].startswith("Haryono Setiadi")
    assert first["source"] == "garuda"


def test_journal_name_extracted_from_real_garuda_subtitles():
    # Each subtitle is copied verbatim from a Garuda result. The journal name
    # may itself contain a colon (MATAAZIR) and parenthesised words (RESTI), so
    # cutting at the first colon or the first "(" corrupts it.
    lines = [
        "MATAAZIR: Jurnal Administrasi dan Manajemen Pendidikan Vol. 6 No. 2 (2025): Edisi Juli-Desember 2025",
        "Koneksi Vol 3, No 1 (2020): April 2020",
        "Jurnal Kesehatan Vol 9 No 02 (2025)",
        "Jurnal RESTI (Rekayasa Sistem dan Teknologi Informasi) Vol 8 No 4 (2024): August 2024",
    ]
    records = parse_garuda_html("".join(_block(line) for line in lines))
    assert [record["journal"] for record in records] == [
        "MATAAZIR: Jurnal Administrasi dan Manajemen Pendidikan",
        "Koneksi",
        "Jurnal Kesehatan",
        "Jurnal RESTI (Rekayasa Sistem dan Teknologi Informasi)",
    ]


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


def test_empty_first_page_raises_instead_of_returning_no_results(monkeypatch):
    # HTTP 200 with zero article blocks means the query was blocked or the
    # markup changed. Returning [] would surface as "No results found" (exit 1)
    # and let a student believe the literature does not exist.
    monkeypatch.setattr(
        requests.Session,
        "get",
        lambda self, *args, **kwargs: _FakeResponse(200, "<html><body>nothing</body></html>"),
    )
    with pytest.raises(RuntimeError) as excinfo:
        search_garuda.search("pendidikan", limit=3, max_pages=1)
    assert "no article blocks" in str(excinfo.value)


def test_explicit_zero_total_is_a_real_miss(monkeypatch):
    # A page that says "Total Record : 0" did answer the query; it just found
    # nothing, so it must stay an empty list rather than a RuntimeError.
    monkeypatch.setattr(
        requests.Session,
        "get",
        lambda self, *args, **kwargs: _FakeResponse(
            200, "<p>Total Record : 0</p>"
        ),
    )
    assert search_garuda.search("tiada hasil", limit=3, max_pages=1) == []


def test_duplicate_records_receive_distinct_keys():
    from _common import parse_bibtex

    record = {
        "authors": "Haryono Setiadi",
        "year": "2024",
        "title": "Comparing Feature Selection Methods",
        "journal": "Jurnal RESTI",
        "doi": "10.29207/resti.v8i4.5911",
        "url": "https://example.org/1",
        "citations": 0,
        "is_open_access": True,
    }
    rendered = search_garuda.to_bibtex([record, dict(record, doi="10.29207/resti.v8i4.5912")])
    keys = [entry["key"] for entry in parse_bibtex(rendered)]
    assert len(keys) == 2
    assert len(set(keys)) == 2


def test_retries_once_on_429_before_giving_up(monkeypatch):
    calls = []
    responses = [_FakeResponse(429), _FakeResponse(200, "ok")]
    sleeps = []

    def fake_get(self, url, params=None, timeout=None):
        calls.append(url)
        return responses.pop(0)

    monkeypatch.setattr(requests.Session, "get", fake_get)
    monkeypatch.setattr(search_garuda.time, "sleep", sleeps.append)

    response = search_garuda._get(requests.Session(), "https://garuda.example/documents", {"q": "x"})
    assert response.status_code == 200
    assert len(calls) == 2, "exactly one retry must happen"
    assert sleeps == [search_garuda._RETRY_AFTER_DEFAULT]


def test_limit_below_one_exits_with_an_error(monkeypatch):
    monkeypatch.setattr(
        sys,
        "argv",
        ["search_garuda.py", "pendidikan", "--limit", "0"],
    )
    with pytest.raises(SystemExit) as excinfo:
        search_garuda.main()
    assert excinfo.value.code == 2
