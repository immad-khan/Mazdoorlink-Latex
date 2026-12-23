#!/usr/bin/env python3
"""Generate editable, positioned LaTeX from the supplied PDF.

Requires PyMuPDF: python -m pip install pymupdf
"""
from pathlib import Path
import re
import pymupdf

ROOT = Path(__file__).resolve().parent
PDF = ROOT / 'main (32).pdf'
ASSETS = ROOT / 'report_assets'
ASSETS.mkdir(exist_ok=True)

# These three items are kept as high-resolution source-PDF crops because the
# PDF's table/chart styling is not faithfully reproduced by the generic TikZ pass.
REFERENCE_CROPS = {
    20: ('table_1_1_reference.png', (90.0, 136.0, 523.3, 382.0)),
    26: ('figure_1_1_reference.png', (90.0, 400.0, 523.3, 623.0)),
    28: ('figure_1_2_reference.png', (90.0, 284.0, 523.3, 553.0)),
}

def tex(s):
    repl = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '$': r'\$',
            '&': r'\&', '#': r'\#', '%': r'\%', '_': r'\_', '^': r'\textasciicircum{}',
            '~': r'\textasciitilde{}'}
    return ''.join(repl.get(c, c) for c in s)

def dim(x):
    return f'{x:.2f}pt'

def xy(point, mirror_height=None):
    y = point.y if mirror_height is None else mirror_height - point.y
    return f'([xshift={dim(point.x)},yshift=-{dim(y)}]current page.north west)'

def tikz_rgb(color):
    if color is None:
        return 'none'
    r, g, b = (round(max(0, min(1, c)) * 255) for c in color[:3])
    return f'{{rgb,255:red,{r};green,{g};blue,{b}}}'

def drawing_path(drawing, mirror_height=None):
    """Render a PDF vector drawing; mirror_height moves a header rule to footer."""
    stroke = tikz_rgb(drawing.get('color'))
    fill = tikz_rgb(drawing.get('fill'))
    width = max(0.05, drawing.get('width') or 0.4)
    parts = []
    for item in drawing['items']:
        kind = item[0]
        if kind == 'l':
            parts.append(f'{xy(item[1], mirror_height)}--{xy(item[2], mirror_height)}')
        elif kind == 'c':
            parts.append(f'{xy(item[1], mirror_height)}..controls {xy(item[2], mirror_height)} and {xy(item[3], mirror_height)}..{xy(item[4], mirror_height)}')
        elif kind == 're':
            r = item[1]
            parts.append(f'{xy(pymupdf.Point(r.x0,r.y0), mirror_height)}rectangle {xy(pymupdf.Point(r.x1,r.y1), mirror_height)}')
    if not parts:
        return ''
    if drawing.get('closePath'):
        parts[-1] += '--cycle'
    attrs = [f'draw={stroke}', f'fill={fill}', f'line width={dim(width)}']
    return f"\\path[{','.join(attrs)}] " + ' '.join(parts) + ';\n'

HEADING_RE = re.compile(
    r'^\s*(?:Chapter\s+\d+|\d+\.\d+(?:\.\d+)?\s+[A-Z]|\d+\s+[A-Z]|'
    r'Use Case\s+\d+\s*:|UC-\d{2}\s*:|SSD\s+\d+\s*:|'
    r'Sequence Diagram\s+\d+|UI Screen\s+\d+\s*:|Snippet\s+\d+\s*:|'
    r'(?:Figure|Table)\s+[\d.]+\s*:|'
    r'(?:Table of Contents|List of Tables|List of Figures|Bibliography|'
    r'Approval Certificate|Acknowledgements|Dedication|Declaration|'
    r'Requirements Specification and Analysis|System Design|Software Development|'
    r'Software Testing|Introduction|Executive Summary)\s*$)',
    re.IGNORECASE,
)
FIELD_HEADING_RE = re.compile(
    r'^\s*(?:Use Case ID|Use Case Name|Created By|Date Created|Date Updated|'
    r'Actors|Description|Trigger|Preconditions|Postconditions|Post Conditions|'
    r'Normal Flow|Alternative Flows|Alternative Flow|Exceptions|Actor|System)\s*:?$',
    re.IGNORECASE,
)

def is_heading_line(text, size):
    return size >= 12.5 or bool(HEADING_RE.match(text)) or bool(FIELD_HEADING_RE.match(text))

def module_for_page(page_number):
    """Map physical PDF page numbers to maintainable source modules."""
    if page_number <= 14:
        return 'frontmatter'
    if page_number <= 28:
        return 'chapter1_introduction'
    if page_number <= 121:
        return 'chapter2_requirements'
    if page_number <= 149:
        return 'chapter3_design'
    if page_number <= 158:
        return 'chapter4_development'
    if page_number <= 204:
        return 'chapter5_testing'
    if page_number == 205:
        return 'chapter6_deployment'
    return 'backmatter'

def main():
    doc = pymupdf.open(PDF)
    module_pages = {}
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
        page_start = len(out)
        crop_spec = REFERENCE_CROPS.get(pi + 1)
        crop_rect = pymupdf.Rect(crop_spec[1]) if crop_spec else None
        out.append(r'\null\thispagestyle{empty}\begin{tikzpicture}[remember picture,overlay]'+'\n')
        # Redraw the PDF's vector paths as native TikZ paths. This includes
        # relocating each running header rule to the corresponding footer.
        for drawing in page.get_drawings():
            box = drawing['rect']
            if crop_rect is not None and box.intersects(crop_rect):
                continue
            # For printed pages 20-73, preserve the reference PDF's header
            # placement exactly; other pages use the requested footer layout.
            preserve_pdf_header = (1 <= pi <= 13) or (33 <= pi <= 203)
            is_header_rule = (
                not preserve_pdf_header
                and abs(box.y1 - box.y0) < 1.0
                and (40 <= box.y0 <= 60 or (pi == 1 and 85 <= box.y0 <= 100))
                and box.width >= 300
            )
            out.append(drawing_path(
                drawing,
                mirror_height=page.rect.height if is_header_rule else None,
            ))
        blocks = page.get_text('dict')['blocks']
        for bi, b in enumerate(blocks):
            x0,y0,x1,y1 = b['bbox']
            if b['type'] == 1:
                if pi == 34:
                    name = 'use_case_diagram_updated.png'
                elif 88 <= pi <= 119 or pi in (120, 127, 129, 131, 132, 133, 134, 135, 136, 138) or 158 <= pi <= 203:
                    # These figures are rendered as exact crops from source
                    # PDF pages, not approximated as TikZ paths.
                    exact_figure_names = {
                        120: 'domain_model_page_121.png',
                        127: 'software_architecture_page_128.png',
                        129: 'class_diagram_page_130.png',
                        131: 'system_design_sd_page_132.png',
                        132: 'system_design_sd_page_133.png',
                        133: 'system_design_sd_page_134.png',
                        134: 'system_design_sd_page_135.png',
                        135: 'system_design_sd_page_136.png',
                        136: 'system_design_sd_page_137.png',
                        138: 'erd_page_139.png',
                    }
                    if pi <= 119:
                        name = f'ssd_page_{pi+1:03d}.png'
                    elif pi in exact_figure_names:
                        name = exact_figure_names[pi]
                    else:
                        name = f'project_page_{pi+1:03d}_image_{bi:02d}.png'
                    clip = pymupdf.Rect(x0, y0, x1, y1)
                    pix = page.get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=clip, alpha=False)
                    pix.save(ASSETS / name)
                else:
                    name = f'p{pi+1:03d}_img{bi:02d}.png'
                    pix = pymupdf.Pixmap(b['image'])
                    if pix.n - pix.alpha > 3:
                        pix = pymupdf.Pixmap(pymupdf.csRGB, pix)
                    pix.save(ASSETS / name)
                out.append(f'\\node[anchor=north west,inner sep=0pt] at ([xshift={dim(x0)},yshift=-{dim(y0)}]current page.north west) {{\\includegraphics[width={dim(x1-x0)},height={dim(y1-y0)}]{{report_assets/{name}}}}};\n')
                continue
            for line in b.get('lines', []):
                line_spans = line.get('spans', [])
                line_text = ''.join(span.get('text', '') for span in line_spans).strip()
                line_size = max((span.get('size', 10) for span in line_spans), default=10)
                line_y0 = line.get('bbox', (0, 999, 0, 0))[1]
                preserve_pdf_header = (1 <= pi <= 13) or (33 <= pi <= 203)
                is_heading = is_heading_line(line_text, line_size) or (preserve_pdf_header and line_y0 < 55)
                for span in line_spans:
                    text = span.get('text', '')
                    sx0, sy0, sx1, sy1 = span['bbox']
                    if crop_rect is not None and pymupdf.Rect(sx0, sy0, sx1, sy1).intersects(crop_rect):
                        continue
                    # Move running header/page-number text into the footer.
                    # Keep glyphs upright and retain their horizontal alignment.
                    preserve_pdf_header = (1 <= pi <= 13) or (33 <= pi <= 203)
                    is_running_head = not preserve_pdf_header and sy0 < 55 and sy1 < 60
                    is_page_two_number = (not preserve_pdf_header) and pi == 1 and text.strip() == 'ii' and sy0 < 100
                    if is_running_head or is_page_two_number:
                        sy0 = page.rect.height - sy1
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
                    styling = (r'\bfseries ' if ('bold' in font or 'black' in font or is_heading) else '')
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
        if crop_spec:
            name, coords = crop_spec
            crop = pymupdf.Rect(coords)
            pix = page.get_pixmap(matrix=pymupdf.Matrix(3, 3), clip=crop, alpha=False)
            pix.save(ASSETS / name)
            out.append(f'\\node[anchor=north west,inner sep=0pt] at ([xshift={dim(crop.x0)},yshift=-{dim(crop.y0)}]current page.north west) {{\\includegraphics[width={dim(crop.width)},height={dim(crop.height)}]{{report_assets/{name}}}}};\n')
        out.append(r'\end{tikzpicture}\newpage'+'\n')
        module = module_for_page(pi + 1)
        module_pages.setdefault(module, []).append(''.join(out[page_start:]))
        del out[page_start:]

    module_order = [
        'frontmatter', 'chapter1_introduction', 'chapter2_requirements',
        'chapter3_design', 'chapter4_development', 'chapter5_testing',
        'chapter6_deployment', 'backmatter',
    ]
    chapters_dir = ROOT / 'chapters'
    chapters_dir.mkdir(exist_ok=True)
    all_pages_source = ''
    input_lines = []
    for module in module_order:
        content = ''.join(module_pages.get(module, []))
        (chapters_dir / f'{module}.tex').write_text(content, encoding='utf-8')
        all_pages_source += content
        input_lines.append(f'\\input{{chapters/{module}}}')

    tex_source = ''.join(out) + '\n'.join(input_lines) + '\n' + r'\end{document}' + '\n'
    (ROOT / 'main.tex').write_text(tex_source, encoding='utf-8')

    # Drop stale generated images no longer referenced by the current document.
    used_assets = set(re.findall(r'\\includegraphics(?:\[[^]]*\])?\{([^{}]+)\}', all_pages_source))
    for asset in ASSETS.iterdir():
        if asset.is_file() and asset.suffix.lower() in {'.png', '.jpg', '.jpeg'}:
            relative = asset.relative_to(ROOT).as_posix()
            if relative not in used_assets:
                asset.unlink()

    print(f'Wrote main.tex for {len(doc)} pages; synchronized image assets in {ASSETS}')

if __name__ == '__main__':
    main()
