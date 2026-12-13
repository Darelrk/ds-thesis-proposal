"""LaTeX escaping for BibTeX prose fields.

`& % # _` are markup to TeX: a raw `%` comments out the rest of the line when
the .bib is compiled, `&` breaks alignment, `_` enters math mode and `#` is a
macro parameter. A thesis title such as "R&D at 40%" therefore produces a
.bib that builds into a broken bibliography, not an error message.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "skills" / "citation-management" / "scripts"))

from _common import (  # noqa: E402
    escape_latex,
    parse_bibtex,
    render_entry,
)


def test_escapes_the_four_bibtex_breaking_characters():
    assert escape_latex("R&D at 40% for C# and model_v2") == (
        r"R\&D at 40\% for C\# and model\_v2"
    )


def test_already_escaped_text_is_left_alone():
    escaped = r"R\&D at 40\%"
    assert escape_latex(escaped) == escaped
    assert escape_latex(escape_latex("R&D 40%")) == escape_latex("R&D 40%")


def test_math_spans_are_not_escaped():
    assert escape_latex("score $x_1 + y_2$ vs 50%") == r"score $x_1 + y_2$ vs 50\%"


def test_render_entry_escapes_prose_fields_but_not_doi_or_url():
    rendered = render_entry(
        "article",
        "kim2023rd",
        {
            "title": "R&D at 40%",
            "journal": "Journal of A&B",
            "author": "Kim, Sangyun",
            "doi": "10.1000/ab_cd",
            "url": "https://example.org/a_b?x=1&y=2",
        },
    )
    assert r"R\&D at 40\%" in rendered
    assert r"Journal of A\&B" in rendered
    assert "10.1000/ab_cd" in rendered
    assert "https://example.org/a_b?x=1&y=2" in rendered


def test_escaped_entry_round_trips_through_the_parser():
    rendered = render_entry(
        "article",
        "kim2023rd",
        {"title": "R&D at 40%", "author": "Kim, Sangyun", "year": "2023"},
    )
    entries = parse_bibtex(rendered)
    assert len(entries) == 1
    assert entries[0]["fields"]["title"] == r"R\&D at 40\%"
