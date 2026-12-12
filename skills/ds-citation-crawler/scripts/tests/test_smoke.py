import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from smoke_test import STAGES, run_stage  # noqa: E402


def test_stage_list_is_non_empty_and_named():
    assert STAGES
    assert all(stage["name"] for stage in STAGES)
    names = [stage["name"] for stage in STAGES]
    assert names[0] == "offline_parsers"
    assert "crossref_search" in names
    assert "oa_download" in names


def test_offline_stage_reports_pass_or_skip():
    stage = next(s for s in STAGES if s["name"] == "offline_parsers")
    result = run_stage(stage, offline=True)
    assert result["status"] in {"PASS", "SKIP"}
    assert result["name"] == "offline_parsers"


def test_offline_mode_skips_network_stages():
    stage = next(s for s in STAGES if s["name"] == "crossref_search")
    result = run_stage(stage, offline=True)
    assert result["status"] == "SKIP"
    assert result["detail"] == "online stage"
