#!/usr/bin/env python3
"""Generate editable, positioned LaTeX from the supplied PDF.

Requires PyMuPDF: python -m pip install pymupdf
"""
from pathlib import Path
import pymupdf

ROOT = Path(__file__).resolve().parent
PDF = ROOT / 'main (32).pdf'
ASSETS = ROOT / 'report_assets'
ASSETS.mkdir(exist_ok=True)

def tex(s):
    repl = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '$': r'\$',
            '&': r'\&', '#': r'\#', '%': r'\%', '_': r'\_', '^': r'\textasciicircum{}',
            '~': r'\textasciitilde{}'}
    return ''.join(repl.get(c, c) for c in s)

def dim(x):
    return f'{x:.2f}pt'

def xy(point):
    return f'([xshift={dim(point.x)},yshift=-{dim(point.y)}]current page.north west)'

def tikz_rgb(color):
    if color is None:
        return 'none'
    r, g, b = (round(max(0, min(1, c)) * 255) for c in color[:3])
    return f'{{rgb,255:red,{r};green,{g};blue,{b}}}'

def drawing_path(drawing):
    stroke = tikz_rgb(drawing.get('color'))
    fill = tikz_rgb(drawing.get('fill'))
    width = max(0.05, drawing.get('width') or 0.4)
    parts = []
    for item in drawing['items']:
        kind = item[0]
        if kind == 'l':
            parts.append(f'{xy(item[1])}--{xy(item[2])}')
        elif kind == 'c':
            parts.append(f'{xy(item[1])}..controls {xy(item[2])} and {xy(item[3])}..{xy(item[4])}')
        elif kind == 're':
            r = item[1]
            parts.append(f'{xy(pymupdf.Point(r.x0,r.y0))}rectangle {xy(pymupdf.Point(r.x1,r.y1))}')
    if not parts:
        return ''
    if drawing.get('closePath'):
        parts[-1] += '--cycle'
    attrs = [f'draw={stroke}', f'fill={fill}', f'line width={dim(width)}']
    return f"\\path[{','.join(attrs)}] " + ' '.join(parts) + ';\n'

def main():
    doc = pymupdf.open(PDF)
    out = [r'''% Generated editable reconstruction from main (32).pdf.
% Regenerate with: python rebuild_report.py
% Text is editable LaTeX; raster images extracted from the PDF are in report_assets/.
% Run with XeLaTeX (Unicode support required).
\documentclass{article}
\usepackage[a4paper,margin=0pt]{geometry}
\usepackage{fontspec}
\usepackage{graphicx}
\usepackage{tikz}
\usepackage{eso-pic}
\pagestyle{empty}
\setlength{\parindent}{0pt}
\begin{document}
''']
    for pi, page in enumerate(doc):
        out.append(r'\null\thispagestyle{empty}\begin{tikzpicture}[remember picture,overlay]'+'\n')
        # The diagram page is supplied as a new user-approved figure; do not
        # redraw the old diagram's vector frame/path behind it.
        if pi != 34:
            # Redraw the PDF's vector paths as native TikZ paths (editable in LaTeX).
            for drawing in page.get_drawings():
                out.append(drawing_path(drawing))
        blocks = page.get_text('dict')['blocks']
        for bi, b in enumerate(blocks):
            x0,y0,x1,y1 = b['bbox']
            if b['type'] == 1:
                if pi == 34:
                    name = 'use_case_diagram_updated.png'
                else:
                    name = f'p{pi+1:03d}_img{bi:02d}.png'
                    pix = pymupdf.Pixmap(b['image'])
                    if pix.n - pix.alpha > 3:
                        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
                    pix.save(ASSETS / name)
                out.append(f'\\node[anchor=north west,inner sep=0pt] at ([xshift={dim(x0)},yshift=-{dim(y0)}]current page.north west) {{\\includegraphics[width={dim(x1-x0)},height={dim(y1-y0)}]{{report_assets/{name}}}}};\n')
                continue
            for line in b.get('lines', []):
                for span in line.get('spans', []):
                    text = span.get('text', '')
                    sx0, sy0, sx1, sy1 = span['bbox']
                    # The two pending rows in the supplied example are now complete.
                    # This PDF table is on physical page 31 (zero-based page 30).
                    if pi == 30 and sy0 > 690:
                        continue  # replace the outdated Completed/Pending legend below
                    if pi == 30 and text == 'Pending':
                        text = 'Completed'
                    if not text.strip():
                        continue
                    size = span.get('size', 10)
                    font = span.get('font', '').lower()
                    styling = (r'\bfseries ' if ('bold' in font or 'black' in font) else '')
                    styling += (r'\itshape ' if ('italic' in font or 'oblique' in font) else '')
                    if 'mono' in font or 'courier' in font:
                        styling += r'\ttfamily '
                    color = tikz_rgb(((span.get('color', 0) >> 16 & 255) / 255,
                                      (span.get('color', 0) >> 8 & 255) / 255,
                                      (span.get('color', 0) & 255) / 255))
                    out.append(f'\\node[anchor=north west,inner sep=0pt,outer sep=0pt,text={color}] at ([xshift={dim(sx0)},yshift=-{dim(sy0)}]current page.north west) {{\\fontsize{{{size:.2f}pt}}{{{size*1.12:.2f}pt}}\\selectfont {styling}{tex(text)}}};\n')
        if pi == 30:
            legend = r'Status Legend: All functional requirements are completed.'
            out.append(f'\\node[anchor=north west,inner sep=0pt,text=black] at ([xshift=90.00pt,yshift=-697.67pt]current page.north west) {{\\fontsize{{9.96pt}}{{11.16pt}}\\selectfont {tex(legend)}}};\n')
        out.append(r'\end{tikzpicture}\newpage'+'\n')
    out.append(r'\end{document}'+'\n')
    (ROOT / 'main.tex').write_text(''.join(out), encoding='utf-8')
    print(f'Wrote main.tex for {len(doc)} pages; extracted image assets to {ASSETS}')

if __name__ == '__main__':
    main()
