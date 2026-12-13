import sys
from pathlib import Path

import pytest

CRAWLER_ROOT = Path(__file__).resolve().parents[2]
CM_SCRIPTS = CRAWLER_ROOT / "skills" / "citation-management" / "scripts"
sys.path.insert(0, str(CM_SCRIPTS))


def test_crossref_rejects_unusable_200_and_bad_items(monkeypatch):
    import search_crossref

    class FakeResp:
        def __init__(self, payload):
            self._payload = payload

        def json(self):
            return self._payload

    monkeypatch.setattr(search_crossref, "_get", lambda *a, **k: FakeResp({}))
    with pytest.raises(RuntimeError, match="unusable"):
        search_crossref.search("xgboost", limit=5)

    monkeypatch.setattr(search_crossref, "_get", lambda *a, **k: FakeResp({"status": "error"}))
    with pytest.raises(RuntimeError, match="message.items"):
        search_crossref.search("xgboost", limit=5)

    stats = {}
    recs = search_crossref.parse_crossref_response(
        [
            "not-a-dict",
            {"title": [None], "DOI": "10.1/null"},
            {"title": ["Valid Paper"], "DOI": "10.1/ok", "author": [{"family": "Doe", "given": "Jane"}], "issued": {"date-parts": [[2024]]}},
        ],
        stats=stats,
    )
    assert len(recs) == 1
    assert recs[0]["doi"] == "10.1/ok"
    assert stats["skipped"] == 2


def test_openalex_rejects_unusable_200_and_handles_null_authorship(monkeypatch):
    import search_openalex

    class FakeResp:
        def __init__(self, payload):
            self._payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    searcher = search_openalex.OpenAlexSearcher()
    monkeypatch.setattr(searcher.session, "get", lambda *a, **k: FakeResp({}))
    with pytest.raises(RuntimeError, match="unusable"):
        searcher.search("xgboost", max_results=2)

    monkeypatch.setattr(searcher.session, "get", lambda *a, **k: FakeResp({"meta": {"count": 1}, "results": "bad"}))
    with pytest.raises(RuntimeError, match="results"):
        searcher.search("xgboost", max_results=2)

    norm = searcher._normalise({
        "id": "https://openalex.org/W1",
        "title": "Test",
        "authorships": [None, {"author": None}, {"author": {"display_name": "Ada Lovelace"}}],
        "publication_year": 2024,
    })
    assert norm["authors"] == "Ada Lovelace"


def test_validate_citations_normalizes_typography_and_catches_doi_title_mismatch(monkeypatch, tmp_path):
    import validate_citations

    assert validate_citations.titles_match(
        "“XGBoost–SMOTE” for Credit—Risk",
        '"XGBoost-SMOTE" for Credit-Risk',
    )
    assert validate_citations.titles_match(
        "R.A.G. Systems for Indonesian Law",
        "RAG Systems for Indonesian Law",
    )
    assert not validate_citations.titles_match(
        "Attention Is All You Need",
        "Attention Is All Not What You Need Today For Images",
    )
    assert not validate_citations.titles_match(
        "Completely Unrelated Biology Study",
        "XGBoost Credit Risk Prediction",
    )

    bib_file = tmp_path / "refs.bib"
    bib_file.write_text(
        '@article{match2024,\n  author={Doe, Jane},\n  title={“XGBoost–SMOTE” for Credit—Risk},\n  journal={JDS},\n  year={2024},\n  doi={10.1/match}\n}\n'
        '@article{wrong2024,\n  author={Smith, Bob},\n  title={XGBoost Credit Risk Prediction},\n  journal={JDS},\n  year={2024},\n  doi={10.1/wrong}\n}\n'
        '@article{unavail2024,\n  author={Lee, Kim},\n  title={Unreachable Index Study},\n  journal={JDS},\n  year={2024},\n  doi={10.1/unavail}\n}\n',
        encoding="utf-8",
    )

    validator = validate_citations.CitationValidator()

    def fake_verify(doi):
        if doi == "10.1/match":
            return True, {"title": '"XGBoost-SMOTE" for Credit-Risk', "year": "2024", "authors": "Jane Doe"}
        if doi == "10.1/wrong":
            return True, {"title": "Deep Sea Coral Genetics in Pacific Reefs", "year": "2024", "authors": "Other"}
        return None, None

    monkeypatch.setattr(validator, "verify_doi", fake_verify)
    report = validator.validate_file(str(bib_file), check_dois=True)
    err_types = [(e["entry"], e["type"]) for e in report["errors"] if "entry" in e]
    warn_types = [(w["entry"], w["type"]) for w in report["warnings"] if "entry" in w]

    assert ("wrong2024", "doi_title_mismatch") in err_types
    assert ("match2024", "doi_title_mismatch") not in err_types
    assert ("unavail2024", "doi_unverified") in warn_types
    assert ("unavail2024", "doi_title_mismatch") not in err_types
