# Thesis Diagram & Pipeline Specification Guide

Plan and render methodology flowcharts, system architectures, and conceptual frameworks directly as self-contained vector graphics (SVG/Graphviz/Mermaid/Python `matplotlib`)—never using AI image-generation models (which distort labels).

## Workflow

1. **Extract from Bab 2/3 text:** Define nodes (`process`, `data`, `gate`, `decision`), edges (`solid` data flow, `dashed` feedback/fallback), hierarchy boxes (e.g., `Split-First Gate`, `Training-Fold-Only Scope`), layout direction (`L->R` or `T->B`), concise labels, and numbered caption (`Gambar 2.1 ...` or `Gambar 3.1 ...`, placed **below** the figure).
2. **Render via bundled `diagram-design`:** Hand off the structured spec to sibling `../diagram-design/SKILL.md` to emit clean HTML/SVG/PNG diagrams (with clean thesis-friendly palette/Times-compatible labels and caption `Gambar 2.1 ...` / `Gambar 3.1 ...` placed **below** the diagram).
3. **Verify alignment:** Match node labels, variable symbols, and step names verbatim with surrounding Bab 3 prose. For Sempro slide decks, consult `../../thesis-polisher/references/sempro-slides-guide.md`.
