import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "citation-management" / "scripts"))

from search_crossref import parse_crossref_response, to_bibtex  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures" / "crossref_works.json"


def _load():
    payload = json.loads(FIXTURE.read_text(encoding="utf-8"))
    return payload["message"]["items"]


def test_parse_returns_normalised_records():
    records = parse_crossref_response(_load())
    assert len(records) == 2
    first = records[0]
    assert first["doi"] == "10.3390/app132112004"
    assert first["source"] == "crossref"
    assert first["title"].startswith("A Study on Dropout Prediction")
    assert first["journal"] == "Applied Sciences"
    assert first["year"] == "2023"
    assert first["authors"] == "Choong-Hee Cho and Yang Woo Yu and Hyeon Gyu Kim"
    assert first["is_open_access"] is False


def test_parse_skips_items_without_title_or_doi():
    items = [{"title": [""], "DOI": "10.1/x"}, {"title": ["Kept"], "DOI": "10.1/keep"}]
    records = parse_crossref_response(items)
    assert [r["doi"] for r in records] == ["10.1/keep"]


def test_parse_skips_item_with_missing_doi():
    items = [{"title": ["No DOI here"]}, {"title": ["Kept"], "DOI": "10.1/keep"}]
    records = parse_crossref_response(items)
    assert [r["doi"] for r in records] == ["10.1/keep"]


def test_to_bibtex_is_parseable():
    from _common import parse_bibtex

    records = parse_crossref_response(_load())
    rendered = to_bibtex(records)
    entries = parse_bibtex(rendered)
    assert len(entries) == 2
    assert all(e["fields"].get("doi") for e in entries)
