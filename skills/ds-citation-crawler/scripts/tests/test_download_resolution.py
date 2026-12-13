import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from download_pdf import _metadata_from, merge_candidates  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def test_openalex_oa_status_is_carried():
    # Unpaywall is skipped without --email, so OpenAlex is the only source of
    # oa_status in the default run; leaving it out blanked the manifest column.
    openalex = {
        "open_access": {"oa_status": "gold"},
        "best_oa_location": {"license": "cc-by"},
    }
    assert _metadata_from(None, openalex) == {"license": "cc-by", "oa_status": "gold"}


def test_unpaywall_status_wins_over_openalex():
    unpaywall = {"oa_status": "hybrid", "best_oa_location": {"license": "cc-by"}}
    openalex = {
        "open_access": {"oa_status": "gold"},
        "best_oa_location": {"license": "cc-by"},
    }
    assert _metadata_from(unpaywall, openalex)["oa_status"] == "hybrid"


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


def test_merge_uses_semantic_scholar_and_rejects_non_pdf_crossref_links():
    s2 = {"openAccessPdf": {"url": "https://example.org/s2.pdf"}}
    crossref = {
        "message": {
            "link": [
                {"URL": "https://example.org/article.xml", "content-type": "text/xml"},
                {"URL": "https://example.org/cr.pdf", "content-type": "application/pdf"},
            ]
        }
    }
    merged = merge_candidates(None, None, s2, crossref)
    assert [c["url"] for c in merged] == [
        "https://example.org/s2.pdf",
        "https://example.org/cr.pdf",
    ]
    assert [c["source"] for c in merged] == ["semantic_scholar", "crossref"]


def test_resolve_oa_metadata_prefers_unpaywall_licence(monkeypatch):
    import download_pdf

    payloads = {
        "unpaywall": {"oa_status": "gold", "best_oa_location": {"license": "cc-by"}},
        "openalex": {"best_oa_location": {"license": "cc-by-nc"}},
    }

    def fake_fetch_json(session, url, params=None):
        return payloads["unpaywall" if "unpaywall" in url else "openalex"]

    monkeypatch.setattr(download_pdf, "fetch_json", fake_fetch_json)
    metadata = download_pdf.resolve_oa_metadata(object(), "10.1/x", "a@b.c")
    assert metadata == {"license": "cc-by", "oa_status": "gold"}


def test_resolve_oa_metadata_falls_back_to_openalex_licence(monkeypatch):
    import download_pdf

    def fake_fetch_json(session, url, params=None):
        return {"best_oa_location": {"license": "cc-by-nd"}} if "openalex" in url else None

    monkeypatch.setattr(download_pdf, "fetch_json", fake_fetch_json)
    metadata = download_pdf.resolve_oa_metadata(object(), "10.1/x", "")
    assert metadata == {"license": "cc-by-nd", "oa_status": ""}


def test_landing_page_is_never_saved_as_pdf(monkeypatch, tmp_path):
    import download_pdf

    class FakeResponse:
        status_code = 200
        content = b"<html><body>landing page, not a pdf</body></html>" * 600

    monkeypatch.setattr(download_pdf, "get_with_retry", lambda *a, **k: FakeResponse())
    target = tmp_path / "out" / "paper.pdf"
    assert download_pdf.try_download_pdf(object(), "https://example.org/landing", target) is False
    assert not target.exists()


def test_doi_file_ignores_comments_and_extra_columns(tmp_path):
    import download_pdf

    source = tmp_path / "dois.txt"
    source.write_text(
        "# comment line\n\n10.1234/abc\tSome Title\n  https://doi.org/10.5555/XYZ\textra\n",
        encoding="utf-8",
    )
    items = download_pdf.parse_doi_file(source)
    assert [item["doi"] for item in items] == [
        "10.1234/abc",
        "https://doi.org/10.5555/XYZ",
    ]
