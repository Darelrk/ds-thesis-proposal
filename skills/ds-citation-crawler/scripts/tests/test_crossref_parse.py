import json
import sys
from pathlib import Path

import pytest
import requests

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "citation-management" / "scripts"))

import search_crossref  # noqa: E402
from search_crossref import parse_crossref_response, to_bibtex  # noqa: E402

FIXTURE = Path(__file__).parent / "fixtures" / "crossref_works.json"


class _FakeResponse:
    """Minimal stand-in for ``requests.Response`` used by the HTTP tests."""

    def __init__(self, status_code: int, payload: dict | None = None, headers: dict | None = None):
        self.status_code = status_code
        self._payload = payload or {}
        self.headers = headers or {}

    def json(self) -> dict:
        return self._payload

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise requests.exceptions.HTTPError(response=self)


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
    # The MDPI item carries a licence, so it is open access and says why.
    assert first["is_open_access"] is True
    assert first["license"] == "http://creativecommons.org/licenses/by/4.0/"
    # The Elsevier item carries none: absence of evidence must not become
    # "open access", which is what the previous hard-coded False/True flip did.
    elsevier = records[1]
    assert elsevier["is_open_access"] is False
    assert elsevier["license"] == ""


def test_publisher_terms_licence_is_not_open_access():
    # Crossref's `license` array also carries TDM/terms links; Wiley publishes
    # one for subscription articles, so presence alone is not open access.
    record = parse_crossref_response([{
        "DOI": "10.1002/suco.202000103",
        "title": ["Brick dust concrete"],
        "license": [{"URL": "http://onlinelibrary.wiley.com/termsAndConditions#vor"}],
    }])[0]
    assert record["is_open_access"] is False
    assert record["oa_status"] == "publisher-terms"
    assert record["license"].startswith("http://onlinelibrary.wiley.com/")


def test_creative_commons_licence_is_open_access():
    record = parse_crossref_response([{
        "DOI": "10.3390/su12010001",
        "title": ["Teachers implementation"],
        "license": [{"URL": "https://creativecommons.org/licenses/by/4.0/"}],
    }])[0]
    assert record["is_open_access"] is True
    assert record["oa_status"] == "open"


def test_no_licence_is_closed():
    record = parse_crossref_response([{
        "DOI": "10.1016/j.jclepro.2020.123456",
        "title": ["Something"],
    }])[0]
    assert record["is_open_access"] is False
    assert record["oa_status"] == "closed"
    assert record["license"] == ""


def test_open_licence_is_preferred_over_publisher_terms():
    record = parse_crossref_response([{
        "DOI": "10.1234/mixed",
        "title": ["Mixed licences"],
        "license": [
            {"URL": "http://onlinelibrary.wiley.com/termsAndConditions#vor"},
            {"URL": "https://creativecommons.org/licenses/by-nc/4.0/"},
        ],
    }])[0]
    assert record["is_open_access"] is True
    assert record["license"] == "https://creativecommons.org/licenses/by-nc/4.0/"


def test_jats_markup_is_stripped_from_abstract():
    records = parse_crossref_response(_load())
    abstract = records[0]["abstract"]
    assert abstract.startswith("Predicting student dropout")
    assert "<" not in abstract and ">" not in abstract


def test_corporate_author_is_double_braced():
    items = [{
        "DOI": "10.1000/editorial",
        "title": ["Editorial"],
        "author": [{"name": "Surgical Journal Editors Group"}],
        "type": "journal-article",
    }]
    records = parse_crossref_response(items)
    assert records[0]["authors"] == "{{Surgical Journal Editors Group}}"
    rendered = to_bibtex(records)
    assert "{{Surgical Journal Editors Group}}" in rendered


def test_parse_skips_items_without_title_or_doi():
    items = [{"title": [""], "DOI": "10.1/x"}, {"title": ["Kept"], "DOI": "10.1/keep"}]
    records = parse_crossref_response(items)
    assert [r["doi"] for r in records] == ["10.1/keep"]


def test_parse_reports_skipped_count_without_changing_the_return_type():
    stats = {}
    parse_crossref_response(
        [{"title": [""], "DOI": "10.1/x"}, {"title": ["Kept"], "DOI": "10.1/keep"}],
        stats,
    )
    assert stats == {"skipped": 1}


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


def test_to_bibtex_carries_citations_and_open_access():
    from _common import parse_bibtex

    rendered = to_bibtex(parse_crossref_response(_load()))
    first = parse_bibtex(rendered)[0]["fields"]
    assert first["citations"] == "92"
    assert first["is_open_access"] == "True"
    assert first["license"] == "http://creativecommons.org/licenses/by/4.0/"


def test_duplicate_records_receive_distinct_keys():
    from _common import parse_bibtex

    item = {
        "DOI": "10.1/one",
        "title": ["Student Dropout Prediction"],
        "author": [{"given": "Sangyun", "family": "Kim"}],
        "issued": {"date-parts": [[2023]]},
    }
    records = parse_crossref_response([item, dict(item, DOI="10.1/two")])
    keys = [entry["key"] for entry in parse_bibtex(to_bibtex(records))]
    assert len(keys) == 2
    assert len(set(keys)) == 2


def test_rows_are_clamped_to_crossref_maximum(monkeypatch):
    captured = {}

    def fake_get(session, url, params):
        captured.update(params)
        return _FakeResponse(200, {"message": {"total-results": 0, "items": []}})

    monkeypatch.setattr(search_crossref, "_get", fake_get)
    search_crossref.search("student dropout", limit=5000)
    assert captured["rows"] == "1000"


def test_reported_total_with_no_parseable_items_raises(monkeypatch):
    payload = {"message": {"total-results": 42, "items": [{"title": [""], "DOI": ""}]}}
    monkeypatch.setattr(
        search_crossref, "_get", lambda session, url, params: _FakeResponse(200, payload)
    )
    with pytest.raises(RuntimeError) as excinfo:
        search_crossref.search("student dropout", limit=2)
    assert "42 matches" in str(excinfo.value)


def test_retries_once_on_429_before_giving_up(monkeypatch):
    calls = []
    responses = [_FakeResponse(429), _FakeResponse(200, {"message": {"items": []}})]
    sleeps = []

    def fake_get(self, url, params=None, timeout=None):
        calls.append(url)
        return responses.pop(0)

    monkeypatch.setattr(requests.Session, "get", fake_get)
    monkeypatch.setattr(search_crossref.time, "sleep", sleeps.append)

    response = search_crossref._get(requests.Session(), search_crossref.API_URL, {})
    assert response.status_code == 200
    assert len(calls) == 2, "exactly one retry must happen"
    assert sleeps == [search_crossref._RETRY_AFTER_DEFAULT]


def test_second_429_is_reported_with_its_status(monkeypatch):
    def fake_get(self, url, params=None, timeout=None):
        return _FakeResponse(429)

    monkeypatch.setattr(requests.Session, "get", fake_get)
    monkeypatch.setattr(search_crossref.time, "sleep", lambda seconds: None)

    with pytest.raises(RuntimeError) as excinfo:
        search_crossref._get(requests.Session(), search_crossref.API_URL, {})
    assert "HTTP 429" in str(excinfo.value)
