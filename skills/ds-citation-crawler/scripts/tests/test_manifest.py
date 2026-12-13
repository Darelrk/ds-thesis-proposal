import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from build_literature_manifest import build_rows, main, write_manifest  # noqa: E402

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
    # Both artifacts present -> FULL-TEXT.
    (pdf_dir / "10.3390_app13106275.pdf").write_bytes(b"%PDF-1.4")
    (pdf_dir / "extracted" / "10.3390_app13106275.md").write_text("# text", encoding="utf-8")
    # PDF but no extracted Markdown -> must stay ABSTRACT-ONLY. Without this
    # row, an implementation keying provenance off the PDF alone would pass.
    (pdf_dir / "10.1016_j.eswa.2023.120933.pdf").write_bytes(b"%PDF-1.4")

    rows = build_rows(bib, pdf_dir)
    by_key = {row["citekey"]: row for row in rows}
    assert by_key["Kim2023student"]["provenance_tag"] == "[FULL-TEXT]"
    assert by_key["Kim2023student"]["md_path"] != ""
    assert by_key["Kruger2023explainable"]["provenance_tag"] == "[ABSTRACT-ONLY]"
    assert by_key["Kruger2023explainable"]["md_path"] == ""
    assert by_key["Kruger2023explainable"]["pdf_path"] != ""


def test_rows_sorted_by_year_desc_then_key(tmp_path):
    # Alphabetical order here would be Alpha2019b, Beta2024c, Zebra2024a, so
    # this fixture separates year-desc from citekey-ascending and also pins the
    # same-year tie-break (Beta2024c before Zebra2024a).
    bib = tmp_path / "sort.bib"
    bib.write_text(
        """
@article{Zebra2024a, title = {Z}, author = {A}, year = {2024}}
@article{Alpha2019b, title = {A}, author = {A}, year = {2019}}
@article{Beta2024c, title = {B}, author = {A}, year = {2024}}
""",
        encoding="utf-8",
    )
    rows = build_rows(bib, tmp_path)
    assert [r["citekey"] for r in rows] == ["Beta2024c", "Zebra2024a", "Alpha2019b"]


def test_csv_header_matches_spec(tmp_path):
    bib = tmp_path / "references.bib"
    bib.write_text(BIB, encoding="utf-8")
    out = tmp_path / "manifest.csv"
    write_manifest(build_rows(bib, tmp_path), out)
    header = next(csv.reader(out.read_text(encoding="utf-8-sig").splitlines()))
    assert header == [
        "citekey", "doi", "title", "authors", "journal", "year", "citations",
        "is_open_access", "license", "oa_status", "provenance_tag", "pdf_path",
        "md_path", "pages", "source",
    ]


def test_csv_carries_a_utf8_bom_for_excel(tmp_path):
    bib = tmp_path / "references.bib"
    bib.write_text(BIB, encoding="utf-8")
    out = tmp_path / "manifest.csv"
    write_manifest(build_rows(bib, tmp_path), out)
    assert out.read_bytes()[:3] == b"\xef\xbb\xbf"


def test_json_manifest_stays_bom_free(tmp_path):
    bib = tmp_path / "references.bib"
    bib.write_text(BIB, encoding="utf-8")
    out = tmp_path / "manifest.json"
    write_manifest(build_rows(bib, tmp_path), out)
    assert out.read_bytes()[:1] == b"["


def test_download_report_fills_licence_and_oa_status(tmp_path):
    bib = tmp_path / "references.bib"
    bib.write_text(BIB, encoding="utf-8")
    (tmp_path / "_download_report.json").write_text(
        json.dumps(
            [
                {
                    "stem": "10.3390_app13106275",
                    "doi": "10.3390/app13106275",
                    "license": "cc-by",
                    "oa_status": "gold",
                    "source_url": "https://www.mdpi.com/2076-3417/13/21/12075/pdf",
                    "pages": 16,
                    "status": "downloaded",
                }
            ]
        ),
        encoding="utf-8",
    )
    rows = build_rows(bib, tmp_path)
    kim = next(row for row in rows if row["citekey"] == "Kim2023student")
    assert kim["license"] == "cc-by"
    assert kim["oa_status"] == "gold"
    assert kim["pages"] == "16"
    assert kim["source"].endswith("pdf")


def test_download_report_implies_open_access_when_bib_is_silent(tmp_path):
    bib = tmp_path / "references.bib"
    bib.write_text(BIB, encoding="utf-8")
    (tmp_path / "_download_report.json").write_text(
        json.dumps([{
            "stem": "10.3390_app13106275",
            "doi": "10.3390/app13106275",
            "license": "cc-by",
            "oa_status": "gold",
            "status": "downloaded",
        }]),
        encoding="utf-8",
    )
    rows = build_rows(bib, tmp_path)
    kim = next(row for row in rows if row["citekey"] == "Kim2023student")
    # A PDF we could legally fetch is evidence of open access, even when the
    # .bib itself carries no is_open_access field.
    assert kim["is_open_access"] == "True"


def test_malformed_download_report_is_ignored(tmp_path):
    bib = tmp_path / "references.bib"
    bib.write_text(BIB, encoding="utf-8")
    (tmp_path / "_download_report.json").write_text("{not json", encoding="utf-8")
    rows = build_rows(bib, tmp_path)
    assert rows  # still builds; a corrupt report must not abort the manifest
    assert all(row["license"] == "" for row in rows)


def test_pdf_and_markdown_are_resolved_independently(tmp_path):
    # A DOI-named PDF with a citekey-named extract is one full text. The old
    # implementation stopped at the first stem with ANY artifact and returned
    # (pdf, None), so this row degraded to [ABSTRACT-ONLY].
    bib = tmp_path / "references.bib"
    bib.write_text(BIB, encoding="utf-8")
    pdf_dir = tmp_path / "pdfs"
    (pdf_dir / "extracted").mkdir(parents=True)
    (pdf_dir / "10.3390_app13106275.pdf").write_bytes(b"%PDF-1.4")
    (pdf_dir / "extracted" / "Kim2023student.md").write_text("# text", encoding="utf-8")

    rows = {row["citekey"]: row for row in build_rows(bib, pdf_dir)}
    kim = rows["Kim2023student"]
    assert kim["pdf_path"].endswith("10.3390_app13106275.pdf")
    assert kim["md_path"].endswith("Kim2023student.md")
    assert kim["provenance_tag"] == "[FULL-TEXT]"


def test_safe_stem_mirrors_download_pdf():
    import download_pdf

    from _crawler_common import safe_stem

    # download_pdf.py normalises a DOI before naming the file, so a URL-form
    # DOI lands on the same stem as the bare DOI.
    assert safe_stem("https://doi.org/10.3390/app132112004") == "10.3390_app132112004"
    for raw in ("10.3390/app13106275", "Kruger2023explainable", "doi:10.1/x"):
        expected = download_pdf.safe_stem(download_pdf.normalize_doi(raw))
        assert safe_stem(raw) == expected, raw


def test_safe_stem_truncates_a_130_char_doi():
    import download_pdf

    from _crawler_common import safe_stem

    long_doi = "10.1234/" + "a" * 140
    assert len(safe_stem(long_doi)) == 120
    assert safe_stem(long_doi) == download_pdf.safe_stem(long_doi)


def test_zero_rows_from_a_file_with_entries_exits_non_zero(tmp_path, monkeypatch):
    bib = tmp_path / "broken.bib"
    # Unterminated entry: the parser walks to the end of the file and gives up.
    bib.write_text("@article{broken, title = {Unclosed}\n", encoding="utf-8")
    out = tmp_path / "manifest.csv"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_literature_manifest.py",
            "--bib", str(bib),
            "--pdf-dir", str(tmp_path),
            "-o", str(out),
        ],
    )
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code != 0
    assert str(bib) in str(excinfo.value)
    assert not out.exists()


def test_non_utf8_bibliography_exits_with_a_hint(tmp_path, monkeypatch):
    bib = tmp_path / "legacy.bib"
    bib.write_bytes(
        "@article{a, author = {Müller}, title = {Café study}, year = {2020}}".encode("cp1252")
    )
    out = tmp_path / "manifest.csv"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "build_literature_manifest.py",
            "--bib", str(bib),
            "--pdf-dir", str(tmp_path),
            "-o", str(out),
        ],
    )
    with pytest.raises(SystemExit) as excinfo:
        main()
    assert excinfo.value.code != 0
    assert "UTF-8" in str(excinfo.value)
