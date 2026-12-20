# Mazdoor Link report — editable LaTeX reconstruction

`main.tex` is a generated reconstruction of the 208-page `main (32).pdf` report. Text is emitted as individually positioned LaTeX nodes with per-span font size, bold/italic, typewriter and color styling. PDF vector paths are translated into native TikZ paths, and 63 embedded raster images are extracted under `report_assets/`.

## Regenerate

Requires Python 3 and PyMuPDF (`python -m pip install pymupdf`):

```sh
python rebuild_report.py
```

Compile with XeLaTeX and the `fontspec`, `geometry`, `graphicx`, and `tikz` packages:

```sh
xelatex main.tex
```

## Fidelity notes

This is a reconstruction, not the original source. The PDF did not include its source LaTeX or original font files. TikZ paths and extracted images are editable/reusable, but font substitution, text extraction, and PDF-to-TikZ path translation can shift or alter some details. Compare the compiled output against the supplied PDF and adjust before treating it as an exact replacement. There is no LaTeX compiler in the current workspace, so compilation has not yet been verified here.

Recent user-requested changes: the FR-W07 and FR-G01 status cells are changed from Pending to Completed, the old status legend is replaced with an all-complete legend, and the supplied updated use-case diagram is used on the Figure 2.1 page (`report_assets/use_case_diagram_updated.png`).
