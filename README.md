# Mazdoor Link report — editable LaTeX reconstruction

`main.tex` is generated from the 208-page `main (32).pdf`. It positions extracted text as individually editable LaTeX nodes, redraws PDF vector paths as TikZ, and stores extracted raster images in `report_assets/`.

The running page header and top rule are relocated to the footer by `rebuild_report.py`, except printed pages 20–73 and 136–190, which retain the reference PDF's header placement for the sections being matched. The requirements table has FR-W07 and FR-G01 marked Completed, and Figure 2.1 uses the supplied updated diagram. The 32 SSD figures (Figures 2.2–2.33), domain model (Figure 2.34), software architecture diagram (Figure 3.1), class diagram (Figure 3.2), system-design sequence diagrams (Figures 3.3–3.8), and ERD (Figure 3.9) are inserted as high-resolution crops rendered directly from their source PDF pages, rather than being redrawn from approximate TikZ paths.

## Regenerate

Requires Python 3 and PyMuPDF:

```sh
python -m pip install pymupdf
python rebuild_report.py
xelatex main.tex
```

Compile with XeLaTeX and `fontspec`, `geometry`, `graphicx`, and `tikz`. This is a reconstruction, not the original source. Font substitution and coordinate/vector translation may still affect visual fidelity; compare the compiled PDF with the reference. A LaTeX compiler is not available in this workspace, so compilation must be checked separately.
