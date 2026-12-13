import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))


def test_classify_http_failure_detects_waf_captcha_paywall_and_429():
    import download_pdf

    assert download_pdf.classify_http_failure(
        403, {"cf-mitigated": "challenge"}, b"<html>Just a moment... Cloudflare</html>"
    ) == "waf_cloudflare"
    assert download_pdf.classify_http_failure(
        202, {"x-amzn-waf-action": "challenge"}, b"<html>awswaf</html>"
    ) == "waf_aws"
    assert download_pdf.classify_http_failure(
        200, {"content-type": "text/html"}, b"<html>Are you a robot? CAPTCHA required</html>"
    ) == "captcha"
    assert download_pdf.classify_http_failure(
        200, {"content-type": "text/html"}, b"<html>Institutional Sign in to purchase full text</html>"
    ) == "paywall_or_login"
    assert download_pdf.classify_http_failure(429, {}, b"Too Many Requests") == "rate_limited_429"
    assert download_pdf.classify_http_failure(
        200, {"content-type": "text/html"}, b"<html><body>Plain article landing page</body></html>"
    ) == "not_pdf"


def test_fetch_json_with_status_flags_unusable_200_and_429(monkeypatch):
    import download_pdf

    class FakeResp:
        def __init__(self, code, payload):
            self.status_code = code
            self._payload = payload
            self.headers = {"content-type": "application/json"}
            self.content = json.dumps(payload).encode("utf-8")
            self.text = self.content.decode("utf-8")

        def json(self):
            return self._payload

    monkeypatch.setattr(download_pdf, "get_with_retry", lambda *a, **k: FakeResp(200, {}))
    data, status = download_pdf.fetch_json_with_status(object(), "https://api.crossref.org/works/10.1/x")
    assert data is None
    assert status == "unusable_200"

    monkeypatch.setattr(download_pdf, "get_with_retry", lambda *a, **k: FakeResp(429, {"message": "rate limit"}))
    data, status = download_pdf.fetch_json_with_status(object(), "https://api.semanticscholar.org/graph/v1/paper/DOI:10.1/x")
    assert data is None
    assert status == "rate_limited_429"


def test_process_target_records_blocked_attempts_and_source_diagnostics(monkeypatch, tmp_path):
    import download_pdf

    class FakeResp:
        def __init__(self, code, headers=None, body=b""):
            self.status_code = code
            self.headers = headers or {}
            self.content = body
            self.text = body.decode("utf-8", errors="ignore")
            self.url = "https://onlinelibrary.wiley.com/doi/pdf/10.1002/x"

    def fake_fetch(session, url, params=None):
        if "openalex" in url:
            return {
                "title": "Test Paper",
                "open_access": {"oa_status": "closed"},
                "best_oa_location": {},
                "locations": [{"pdf_url": "https://onlinelibrary.wiley.com/doi/pdf/10.1002/x"}],
            }, "ok"
        if "semanticscholar" in url:
            return None, "rate_limited_429"
        if "crossref" in url:
            return {"message": {"DOI": "10.1002/x"}}, "ok"
        return None, "not_found"

    monkeypatch.setattr(download_pdf, "fetch_json_with_status", fake_fetch)
    monkeypatch.setattr(
        download_pdf,
        "get_with_retry",
        lambda *a, **k: FakeResp(403, {"cf-mitigated": "challenge"}, b"Cloudflare"),
    )

    report = download_pdf.process_targets(
        [{"label": "wiley2024", "doi": "10.1002/x", "url": None}],
        output_dir=tmp_path / "pdfs",
        email=None,
        overwrite=True,
        extract_md=False,
    )
    rec = report[0]
    assert rec["status"] == "oa_not_found_or_paywalled"
    assert rec["blocked_reason"] == "waf_cloudflare"
    assert rec["source_diagnostics"]["unpaywall"] == "skipped_no_email"
    assert rec["source_diagnostics"]["semantic_scholar"] == "rate_limited_429"
    assert rec["attempts"][0]["reason"] == "waf_cloudflare"
    saved = json.loads((tmp_path / "pdfs" / "_download_report.json").read_text(encoding="utf-8"))
    assert saved[0]["blocked_reason"] == "waf_cloudflare"


def test_retraction_check_distinguishes_retracted_disputed_reinstated_clean_and_unknown():
    import retraction_check

    assert retraction_check.classify_retraction(
        openalex={"title": "A", "is_retracted": True},
        crossref={"message": {"DOI": "10.1/a", "update-to": [{"type": "retraction", "updated": {"date-parts": [[2025, 1, 10]]}}]}},
    )["status"] == "retracted"

    assert retraction_check.classify_retraction(
        openalex={"title": "B", "is_retracted": True},
        crossref={"message": {"DOI": "10.1/b"}},
    )["status"] == "disputed"

    assert retraction_check.classify_retraction(
        openalex={"title": "C", "is_retracted": False},
        crossref={"message": {
            "DOI": "10.1/c",
            "update-to": [
                {"type": "retraction", "updated": {"date-parts": [[2023, 1, 1]]}},
                {"type": "reinstatement", "updated": {"date-parts": [[2024, 5, 1]]}},
            ],
        }},
    )["status"] == "reinstated"

    assert retraction_check.classify_retraction(
        openalex={"title": "D", "is_retracted": False},
        crossref={"message": {"DOI": "10.1/d"}},
    )["status"] == "not_retracted"

    # Unknown must never collapse to not_retracted
    assert retraction_check.classify_retraction(
        openalex={"title": "E"},
        crossref=None,
    )["status"] == "unknown"


def test_choose_blocked_reason_prioritizes_waf_over_tdm_400():
    import download_pdf

    attempts = [
        {"url": "https://api.wiley.com/onlinelibrary/tdm/v1/articles/x", "http_status": 400, "reason": "http_400"},
        {"url": "https://onlinelibrary.wiley.com/doi/pdf/x", "http_status": 403, "reason": "waf_cloudflare"},
    ]
    assert download_pdf.choose_blocked_reason(attempts) == "waf_cloudflare"


def test_check_crawl_routes_offline_and_probe_classifier():
    import check_crawl_routes

    assert check_crawl_routes.classify_probe(403, {}, "Access Denied") == "BLOCKED"
    assert check_crawl_routes.classify_probe(202, {"x-amzn-waf-action": "challenge"}, "") == "BLOCKED"
    assert check_crawl_routes.classify_probe(429, {}, "rate limit") == "RATE_LIMITED"
    assert check_crawl_routes.classify_probe(422, {}, "email required") == "AUTH_REQUIRED"
    assert check_crawl_routes.classify_probe(200, {}, '{"results": []}') == "OK"

    report = check_crawl_routes.collect_offline_checks()
    assert "environment" in report
    assert "known_blocked_routes" in report
    assert any("sinta.kemdiktisaintek.go.id" in r["route"] for r in report["known_blocked_routes"])


def test_merge_candidates_uses_s2_arxiv_external_id():
    import download_pdf

    s2 = {"openAccessPdf": None, "externalIds": {"ArXiv": "2401.12345"}}
    merged = download_pdf.merge_candidates(None, None, s2, None)
    assert any(c["url"] == "https://arxiv.org/pdf/2401.12345.pdf" and c["source"] == "semantic_scholar_arxiv" for c in merged)


def test_s2_headers_and_pacing_prevent_parallel_burst(monkeypatch):
    import download_pdf

    monkeypatch.setenv("S2_API_KEY", "test-key-123")
    assert download_pdf._s2_headers() == {"x-api-key": "test-key-123"}
    assert download_pdf._s2_min_interval() == 0.1

    monkeypatch.delenv("S2_API_KEY", raising=False)
    assert download_pdf._s2_headers() == {}
    assert download_pdf._s2_min_interval() == 1.0


def test_arxiv_preprint_fallback_requires_strict_title_match(monkeypatch):
    import download_pdf

    atom_xml = """<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>http://arxiv.org/abs/2402.09999v1</id>
        <title>XGBoost and SMOTE for Credit Scoring</title>
        <link title="pdf" href="http://arxiv.org/pdf/2402.09999v1" rel="related" type="application/pdf"/>
      </entry>
    </feed>"""

    class FakeResp:
        status_code = 200
        text = atom_xml
        content = atom_xml.encode("utf-8")

    monkeypatch.setattr(download_pdf, "get_with_retry", lambda *a, **k: FakeResp())
    hit = download_pdf.find_arxiv_preprint_by_title(object(), "XGBoost and SMOTE for Credit Scoring")
    assert hit == "https://arxiv.org/pdf/2402.09999v1.pdf"

    miss = download_pdf.find_arxiv_preprint_by_title(object(), "Completely Different Quantum Optics Paper")
    assert miss is None
