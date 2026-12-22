# Mazdoor Link report — editable LaTeX reconstruction

`main.tex` is generated from the 208-page `main (32).pdf`. It positions extracted text as individually editable LaTeX nodes, redraws PDF vector paths as TikZ, and stores extracted raster images in `report_assets/`.

The running page header and top rule are relocated to the footer by `rebuild_report.py`. The requirements table has FR-W07 and FR-G01 marked Completed, and Figure 2.1 uses the supplied updated diagram.

## Regenerate

Requires Python 3 and PyMuPDF:

```sh
python -m pip install pymupdf
python rebuild_report.py
xelatex main.tex
```

Compile with XeLaTeX and `fontspec`, `geometry`, `graphicx`, and `tikz`. This is a reconstruction, not the original source. Font substitution and coordinate/vector translation may still affect visual fidelity; compare the compiled PDF with the reference. A LaTeX compiler is not available in this workspace, so compilation must be checked separately.
