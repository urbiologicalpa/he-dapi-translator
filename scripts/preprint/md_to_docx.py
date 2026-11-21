import re, sys
from pathlib import Path
from docx import Document
from docx.shared import Pt, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image

src = Path(sys.argv[1]); dst = Path(sys.argv[2])
base = src.parent
text = src.read_text(encoding='utf-8')

doc = Document()
sec = doc.sections[0]
sec.page_width = Inches(8.5); sec.page_height = Inches(11)
for m in ('left_margin','right_margin','top_margin','bottom_margin'):
    setattr(sec, m, Inches(1.0))

styles = doc.styles
normal = styles['Normal']
normal.font.name = 'Times New Roman'; normal.font.size = Pt(10.5)
normal.paragraph_format.line_spacing = 1.12
normal.paragraph_format.space_after = Pt(4)

def add_runs(par, s, base_size=None, base_bold=False, base_italic=False):
    # inline **bold**, *italic*, `code`, and [text](url)
    s = s.replace('\\*','*')
    token = re.compile(r'(\*\*.+?\*\*|\*[^*]+?\*|`[^`]+?`|\[[^\]]+\]\([^)]+\))')
    pos = 0
    for m in token.finditer(s):
        if m.start() > pos:
            r = par.add_run(s[pos:m.start()]); r.font.name='Times New Roman'
            r.bold = base_bold; r.italic = base_italic
            if base_size: r.font.size = Pt(base_size)
        t = m.group(0)
        if t.startswith('**'):
            r = par.add_run(t[2:-2]); r.bold = True; r.italic = base_italic
        elif t.startswith('`'):
            r = par.add_run(t[1:-1]); r.font.name = 'Courier New'; r.font.size = Pt(9)
            r.bold = base_bold; r.italic = base_italic
        elif t.startswith('['):
            mm = re.match(r'\[([^\]]+)\]\(([^)]+)\)', t)
            r = par.add_run(mm.group(1)); r.italic = True
        else:
            r = par.add_run(t[1:-1]); r.italic = True; r.bold = base_bold
        if base_size and r.font.size is None: r.font.size = Pt(base_size)
        pos = m.end()
    if pos < len(s):
        r = par.add_run(s[pos:]); r.font.name='Times New Roman'
        r.bold = base_bold; r.italic = base_italic
        if base_size: r.font.size = Pt(base_size)

def set_cell_bg(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement('w:shd'); shd.set(qn('w:val'),'clear'); shd.set(qn('w:color'),'auto'); shd.set(qn('w:fill'),hexcolor)
    tcPr.append(shd)

def add_page_number_footer():
    footer = sec.footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run('Preprint — research use only — page ')
    r.font.name='Times New Roman'; r.font.size=Pt(8.5); r.italic=True; r.font.color.rgb=RGBColor(0x55,0x55,0x55)
    fld1 = OxmlElement('w:fldChar'); fld1.set(qn('w:fldCharType'),'begin')
    instr = OxmlElement('w:instrText'); instr.set(qn('xml:space'),'preserve'); instr.text=' PAGE '
    fld2 = OxmlElement('w:fldChar'); fld2.set(qn('w:fldCharType'),'end')
    run = p.add_run(); run.font.name='Times New Roman'; run.font.size=Pt(8.5)
    run._r.append(fld1); run._r.append(instr); run._r.append(fld2)

add_page_number_footer()

lines = text.splitlines()
i = 0
seen_title = False
in_abstract = False
in_refs = False

def is_table_start(idx):
    if idx+1 >= len(lines): return False
    return lines[idx].strip().startswith('|') and re.match(r'^\|[\s:|-]+\|$', lines[idx+1].strip())

def split_row(row):
    row = row.strip().strip('|')
    return [c.strip() for c in row.split('|')]

while i < len(lines):
    line = lines[i].rstrip()
    stripped = line.strip()
    if not stripped:
        i += 1; continue
    if stripped == '---':
        i += 1; continue

    if stripped.startswith('!['):
        m = re.match(r'!\[([^\]]*)\]\(([^)]+)\)', stripped)
        if m:
            img = (base / m.group(2)).resolve()
            if img.exists():
                p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(2)
                run = p.add_run()
                width = 6.0
                try:
                    with Image.open(img) as im:
                        w,h = im.size
                        if h/w > 1.3: width = 4.2
                except Exception: pass
                run.add_picture(str(img), width=Inches(width))
                # accessibility description
                docPr = run._r.xpath('.//wp:docPr')[0] if run._r.xpath('.//wp:docPr') else None
                if docPr is not None: docPr.set('descr', m.group(1))
        i += 1; continue

    if stripped.startswith('# '):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(10)
        r = p.add_run(stripped[2:]); r.bold = True; r.font.size = Pt(18); r.font.name='Times New Roman'
        seen_title = True
        i += 1; continue

    if stripped.startswith('## '):
        h = stripped[3:].strip()
        in_abstract = h.lower() == 'abstract'
        in_refs = h.lower() == 'references'
        if h.lower().startswith('appendix'):
            doc.add_page_break()
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(12); p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(h); r.bold = True; r.font.size = Pt(13); r.font.name='Times New Roman'
        i += 1; continue

    if stripped.startswith('### '):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(stripped[4:].strip()); r.bold = True; r.font.size = Pt(11); r.font.name='Times New Roman'
        i += 1; continue

    if is_table_start(i):
        header = split_row(lines[i]); i += 2
        rows = []
        while i < len(lines) and lines[i].strip().startswith('|'):
            rows.append(split_row(lines[i])); i += 1
        ncols = len(header)
        table = doc.add_table(rows=1, cols=ncols)
        table.style = 'Table Grid'
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = True
        cell_pt = 7.5 if ncols >= 8 else 8.5
        hdr = table.rows[0].cells
        for c,h in enumerate(header):
            hdr[c].text = ''
            p = hdr[c].paragraphs[0]
            add_runs(p, h, base_size=cell_pt, base_bold=True)
            p.paragraph_format.space_after = Pt(1)
            set_cell_bg(hdr[c], 'E8E8E8')
        for row in rows:
            cells = table.add_row().cells
            for c in range(ncols):
                val = row[c] if c < len(row) else ''
                p = cells[c].paragraphs[0]
                add_runs(p, val, base_size=cell_pt)
                p.paragraph_format.space_after = Pt(1)
        # repeat header row
        trPr = table.rows[0]._tr.get_or_add_trPr()
        tblHeader = OxmlElement('w:tblHeader'); tblHeader.set(qn('w:val'),'true'); trPr.append(tblHeader)
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
        continue

    if stripped.startswith('> '):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.3); p.paragraph_format.right_indent = Inches(0.3)
        add_runs(p, stripped[2:], base_size=9.5, base_italic=True)
        i += 1; continue

    m = re.match(r'^\s*[-*]\s+(.*)$', line)
    if m:
        p = doc.add_paragraph(style='List Bullet')
        p.paragraph_format.space_after = Pt(2)
        add_runs(p, m.group(1))
        i += 1; continue

    m = re.match(r'^\s*(\d+)\.\s+(.*)$', line)
    if m:
        p = doc.add_paragraph(style='List Number')
        p.paragraph_format.space_after = Pt(2)
        add_runs(p, m.group(2))
        i += 1; continue

    # paragraph: join consecutive non-special lines
    j = i
    parts = [lines[j].strip()]
    j += 1
    while j < len(lines):
        s = lines[j].strip()
        if (not s or s.startswith('#') or s.startswith('|') or s.startswith('![')
            or s.startswith('> ') or s == '---' or re.match(r'^\s*[-*]\s+', lines[j])
            or re.match(r'^\s*\d+\.\s+', lines[j])):
            break
        parts.append(s); j += 1
    para_text = ' '.join(parts)
    p = doc.add_paragraph()
    if in_abstract:
        p.paragraph_format.left_indent = Inches(0.25); p.paragraph_format.right_indent = Inches(0.25)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif seen_title and (para_text.startswith('**Authors:**') or para_text.startswith('**Affiliation:**') or para_text.startswith('**Date:**') or para_text.startswith('**Status:**')):
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_runs(p, para_text, base_size=10.5)
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        add_runs(p, para_text)
    i = j

# core properties
cp = doc.core_properties
cp.title = 'Bidirectional Virtual Staining of H&E and DAPI: An Evidence-Gated Study with Negative Results and a Research-Use Toolkit'
cp.author = 'B. K.'
cp.subject = 'Virtual staining; H&E; DAPI; evaluation; negative results'
cp.keywords = 'virtual staining; H&E; DAPI; immunofluorescence; nuclei detection; reproducibility'
cp.comments = 'Preprint draft, research use only.'

dst.parent.mkdir(parents=True, exist_ok=True)
doc.save(dst)
print('saved', dst, dst.stat().st_size)
