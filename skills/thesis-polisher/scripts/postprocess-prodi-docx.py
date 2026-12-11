"""Pre-Word OOXML post-processor using python-docx and lxml.

Preserves all native Word namespaces and relationships while:
1. Merging display math paragraphs followed by `[EQNUM:(2.x)]` into a single
   centered-equation + right-aligned-number paragraph matching Template-Proposal.docx.
2. Formatting `Keterangan :` and symbol legend paragraphs with aligned tabs
   and zero first-line indent.
3. Normalizing Pandoc `Body Text` / `First Paragraph` styles to `Normal`.
"""
from __future__ import annotations

import copy
import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Pt


def ensure_style(doc: Document, name: str) -> None:
    if name in [s.name for s in doc.styles]:
        return
    st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    st.base_style = doc.styles["Normal"]
    st.font.name = "Times New Roman"
    st.font.size = Pt(12)


def make_tnr_rpr(sz: str = "24") -> OxmlElement:
    rpr = OxmlElement("w:rPr")
    rf = OxmlElement("w:rFonts")
    rf.set(qn("w:ascii"), "Times New Roman")
    rf.set(qn("w:hAnsi"), "Times New Roman")
    rf.set(qn("w:cs"), "Times New Roman")
    rpr.append(rf)
    for tag in ("w:sz", "w:szCs"):
        el = OxmlElement(tag)
        el.set(qn("w:val"), sz)
        rpr.append(el)
    return rpr


def make_tab_run() -> OxmlElement:
    r = OxmlElement("w:r")
    r.append(make_tnr_rpr("24"))
    r.append(OxmlElement("w:tab"))
    return r


def make_text_run(text: str, sz: str = "24") -> OxmlElement:
    r = OxmlElement("w:r")
    r.append(make_tnr_rpr(sz))
    t = OxmlElement("w:t")
    t.set(qn("xml:space"), "preserve")
    t.text = text
    r.append(t)
    return r


def set_eq_ppr(p_el: OxmlElement, style_id: str) -> None:
    ppr = p_el.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p_el.insert(0, ppr)
    for tag in ("w:pStyle", "w:tabs", "w:ind", "w:spacing", "w:jc"):
        old = ppr.find(qn(tag))
        if old is not None:
            ppr.remove(old)
    ps = OxmlElement("w:pStyle")
    ps.set(qn("w:val"), style_id)
    ppr.append(ps)

    tabs = OxmlElement("w:tabs")
    for val, pos in (("center", "3968"), ("right", "7937")):
        tb = OxmlElement("w:tab")
        tb.set(qn("w:val"), val)
        tb.set(qn("w:pos"), pos)
        tabs.append(tb)
    ppr.append(tabs)

    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), "100")
    sp.set(qn("w:after"), "100")
    sp.set(qn("w:line"), "240")
    sp.set(qn("w:lineRule"), "auto")
    ppr.append(sp)

    ind = OxmlElement("w:ind")
    ind.set(qn("w:left"), "0")
    ind.set(qn("w:firstLine"), "0")
    ppr.append(ind)

    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), "left")
    ppr.append(jc)


def set_legend_ppr(p_el: OxmlElement, style_id: str, is_header: bool) -> None:
    ppr = p_el.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p_el.insert(0, ppr)
    for tag in ("w:pStyle", "w:tabs", "w:ind", "w:spacing", "w:jc"):
        old = ppr.find(qn(tag))
        if old is not None:
            ppr.remove(old)
    ps = OxmlElement("w:pStyle")
    ps.set(qn("w:val"), style_id)
    ppr.append(ps)

    if not is_header:
        tabs = OxmlElement("w:tabs")
        tb = OxmlElement("w:tab")
        tb.set(qn("w:val"), "left")
        tb.set(qn("w:pos"), "1417")
        tabs.append(tb)
        ppr.append(tabs)

    sp = OxmlElement("w:spacing")
    sp.set(qn("w:before"), "40" if is_header else "0")
    sp.set(qn("w:after"), "0")
    sp.set(qn("w:line"), "360")
    sp.set(qn("w:lineRule"), "auto")
    ppr.append(sp)

    ind = OxmlElement("w:ind")
    if not is_header:
        ind.set(qn("w:left"), "1540")
        ind.set(qn("w:hanging"), "1540")
    else:
        ind.set(qn("w:left"), "0")
        ind.set(qn("w:firstLine"), "0")
    ppr.append(ind)

    jc = OxmlElement("w:jc")
    jc.set(qn("w:val"), "left")
    ppr.append(jc)


def p_all_text(p_el: OxmlElement) -> str:
    parts = []
    for el in p_el.iter():
        if el.tag in (qn("w:t"), qn("m:t")) and el.text:
            parts.append(el.text)
    return "".join(parts).strip()


def strip_table_colors(doc: Document) -> int:
    """Ensure every table has no background fill/shading and pure black borders/text."""
    stripped = 0
    for tbl in doc.tables:
        tbl_el = tbl._tbl
        for shd in list(tbl_el.iter(qn("w:shd"))):
            parent = shd.getparent()
            if parent is not None:
                parent.remove(shd)
                stripped += 1
        for borders_tag in ("w:tblBorders", "w:tcBorders"):
            for borders in tbl_el.iter(qn(borders_tag)):
                for edge in list(borders):
                    val = edge.get(qn("w:val"))
                    if val and val != "none":
                        edge.set(qn("w:color"), "000000")
        for rpr in tbl_el.iter(qn("w:rPr")):
            col = rpr.find(qn("w:color"))
            if col is None:
                col = OxmlElement("w:color")
                rpr.append(col)
            col.set(qn("w:val"), "000000")
    return stripped


def _ensure_italic_rpr(r_el: OxmlElement) -> None:
    rpr = r_el.find(qn("w:rPr"))
    if rpr is None:
        rpr = OxmlElement("w:rPr")
        r_el.insert(0, rpr)
    for tag in ("w:i", "w:iCs"):
        if rpr.find(qn(tag)) is None:
            rpr.append(OxmlElement(tag))


def italicize_et_al_in_paragraph(p_el: OxmlElement) -> int:
    """Split any non-italic run containing 'et al.' so 'et al.' is italicized."""
    fixed = 0
    for r_el in list(p_el):
        if r_el.tag != qn("w:r"):
            continue
        t_els = r_el.findall(qn("w:t"))
        if len(t_els) != 1 or not t_els[0].text:
            continue
        txt = t_els[0].text
        if "et al." not in txt:
            continue
        rpr = r_el.find(qn("w:rPr"))
        if rpr is not None and rpr.find(qn("w:i")) is not None:
            continue
        parts = re.split(r"(et al\.)", txt)
        idx = list(p_el).index(r_el)
        p_el.remove(r_el)
        for part in parts:
            if not part:
                continue
            new_r = copy.deepcopy(r_el)
            new_t = new_r.find(qn("w:t"))
            new_t.set(qn("xml:space"), "preserve")
            new_t.text = part
            if part == "et al.":
                _ensure_italic_rpr(new_r)
                fixed += 1
            p_el.insert(idx, new_r)
            idx += 1
    return fixed


def main() -> None:
    path = Path(sys.argv[1])
    out_path = Path(sys.argv[2]) if len(sys.argv) > 2 else path
    doc = Document(str(path))

    ensure_style(doc, "Equation Line")
    ensure_style(doc, "Equation Legend")
    eq_style_id = doc.styles["Equation Line"].style_id
    leg_style_id = doc.styles["Equation Legend"].style_id
    normal_style = doc.styles["Normal"]

    # 1. Normalize Body Text / First Paragraph to Normal
    for p in doc.paragraphs:
        if p.style is not None and p.style.name in ("Body Text", "First Paragraph"):
            p.style = normal_style

    # 2. Merge display equations with following [EQNUM:(2.x)] paragraph
    paras = list(doc.paragraphs)
    remove_idx: set[int] = set()
    eq_merged = 0
    for i, p in enumerate(paras):
        if i in remove_idx:
            continue
        omp = p._p.find(qn("m:oMathPara"))
        if omp is None:
            continue
        if i + 1 < len(paras):
            nxt_txt = paras[i + 1].text.strip()
            m = re.fullmatch(r"\[EQNUM:(\(\d+\.\d+\))\]", nxt_txt)
            if m:
                eq_num = m.group(1)
                omaths = [copy.deepcopy(x) for x in omp.findall(qn("m:oMath"))]
                p_el = p._p
                ppr = p_el.find(qn("w:pPr"))
                for ch in list(p_el):
                    if ch is not ppr:
                        p_el.remove(ch)
                set_eq_ppr(p_el, eq_style_id)
                p_el.append(make_tab_run())
                for om in omaths:
                    p_el.append(om)
                p_el.append(make_tab_run())
                p_el.append(make_text_run(eq_num, "24"))
                remove_idx.add(i + 1)
                eq_merged += 1

    for idx in sorted(remove_idx, reverse=True):
        el = paras[idx]._p
        el.getparent().remove(el)

    unmerged_eqnum = [
        p.text.strip() for p in doc.paragraphs
        if re.fullmatch(r"\[EQNUM:(\(\d+\.\d+\))\]", p.text.strip())
    ]
    if unmerged_eqnum:
        print(f"[WARN] Non-OMML equation markers left unmerged (must use $$...$$): {unmerged_eqnum}")

    # 3. Format Keterangan : and legend lines
    in_legend = False
    for p in doc.paragraphs:
        txt = p_all_text(p._p)
        if txt == "Keterangan :":
            in_legend = True
            set_legend_ppr(p._p, leg_style_id, is_header=True)
            continue
        if in_legend:
            has_math = p._p.find(qn("m:oMath")) is not None
            if has_math and " : " in txt and len(txt) < 180:
                set_legend_ppr(p._p, leg_style_id, is_header=False)
                for r in list(p._p):
                    if r.tag != qn("w:r"):
                        continue
                    t = r.find(qn("w:t"))
                    if t is not None and t.text and ":" in t.text:
                        before, after = t.text.split(":", 1)
                        t.text = ":" + after
                        idx_r = list(p._p).index(r)
                        p._p.insert(idx_r, make_tab_run())
                        if before.strip():
                            p._p.insert(idx_r, make_text_run(before.strip(), "24"))
                        break
            else:
                in_legend = False

    # 4. Enforce zero-color tables (black borders & text, no shading) and italicize 'et al.'
    shd_removed = strip_table_colors(doc)
    et_al_fixed = 0
    for p in doc.paragraphs:
        et_al_fixed += italicize_et_al_in_paragraph(p._p)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for cp in cell.paragraphs:
                    et_al_fixed += italicize_et_al_in_paragraph(cp._p)

    doc.save(str(out_path))
    print(f"[OK] postprocess-prodi-docx -> {out_path} (eq={eq_merged}, shd_removed={shd_removed}, et_al_italicized={et_al_fixed})")


if __name__ == "__main__":
    main()
