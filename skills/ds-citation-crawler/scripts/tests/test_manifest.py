import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from build_literature_manifest import build_rows, write_manifest  # noqa: E402

BIB = """
@article{Kim2023student,
  author = {Sangyun Kim and Eu-Teum Choi},
  title = {Student Dropout Prediction},
  journal = {Applied Sciences},
  year = {2023},
  doi = {10.3390/app13106275}
}

@article{Kruger2023explainable,
  author = {João Gabriel Corrêa Krüger},
  title = {An explainable approach},
  journal = {Expert Systems with Applications},
  year = {2019},
  doi = {10.1016/j.eswa.2023.120933}
}
"""


def test_marks_fulltext_only_when_markdown_exists(tmp_path):
    bib = tmp_path / "references.bib"
    bib.write_text(BIB, encoding="utf-8")
    pdf_dir = tmp_path / "pdfs"
    (pdf_dir / "extracted").mkdir(parents=True)
    (pdf_dir / "10.3390_app13106275.pdf").write_bytes(b"%PDF-1.4")
    (pdf_dir / "extracted" / "10.3390_app13106275.md").write_text("# text", encoding="utf-8")

    rows = build_rows(bib, pdf_dir)
    by_key = {row["citekey"]: row for row in rows}
    assert by_key["Kim2023student"]["provenance_tag"] == "[FULL-TEXT]"
    assert by_key["Kruger2023explainable"]["provenance_tag"] == "[ABSTRACT-ONLY]"
    assert by_key["Kruger2023explainable"]["md_path"] == ""


def test_rows_sorted_by_year_desc_then_key(tmp_path):
    bib = tmp_path / "references.bib"
    bib.write_text(BIB, encoding="utf-8")
    rows = build_rows(bib, tmp_path)
    assert [r["year"] for r in rows] == ["2023", "2019"]


def test_csv_header_matches_spec(tmp_path):
    bib = tmp_path / "references.bib"
    bib.write_text(BIB, encoding="utf-8")
    out = tmp_path / "manifest.csv"
    write_manifest(build_rows(bib, tmp_path), out)
    header = next(csv.reader(out.read_text(encoding="utf-8").splitlines()))
    assert header == [
        "citekey", "doi", "title", "authors", "journal", "year", "citations",
        "is_open_access", "license", "oa_status", "provenance_tag", "pdf_path",
        "md_path", "pages", "source",
    ]
