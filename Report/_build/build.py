"""Build Literature_Review.docx and Project_Report.docx in the friend's template format."""
import re, sys
from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).parent))
from refs import REFS
from lit import lit_blocks, FIG
import report_ch as R

OUT = Path(__file__).resolve().parents[1]
LOGO = "C:/Users/DHANUSH/AppData/Local/Temp/claude/cfa1960a69528119/f56de2f7-5fde-4fbd-9162-fe9b3dba58fb/scratchpad/media/image1.png"
TITLE = "SPECTRAL FORENSICS: MULTI-AGENT ATTRIBUTION OF GENUINE AND SPURIOUS CHANGES IN HYPERSPECTRAL IMAGERY"
TEAM = [("BL.SC.U4AIE25252", "Yash Shroti"), ("BL.SC.U4AIE25245", "Sree Sai Charan"), ("BL.SC.U4AIE25261", "Dhanush Nallam")]
FONT = "Times New Roman"
CFG = {"body": 12, "ls": 1.15, "after": 6, "figscale": 1.0, "cap": 10, "tab": 9.5}
import json
PAGES = {}


# ---------------------------------------------------------------- low-level helpers
def set_font(run, size=None, bold=None, italic=None):
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    if size: run.font.size = Pt(size)
    if bold is not None: run.bold = bold
    if italic is not None: run.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)


def style_setup(doc, chapter_mode):
    st = doc.styles
    n = st["Normal"]; n.font.name = FONT; n.font.size = Pt(CFG["body"])
    n.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
    n.paragraph_format.space_after = Pt(CFG["after"]); n.paragraph_format.line_spacing = CFG["ls"]
    for name, size, align, pb in (("Heading 1", 14 if chapter_mode else 13, WD_ALIGN_PARAGRAPH.CENTER if chapter_mode else WD_ALIGN_PARAGRAPH.LEFT, chapter_mode),
                                  ("Heading 2", CFG["body"], WD_ALIGN_PARAGRAPH.LEFT, False)):
        s = st[name]; s.font.name = FONT; s.font.size = Pt(size); s.font.bold = True; s.font.italic = False
        s.font.color.rgb = RGBColor(0, 0, 0); s.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)
        rf = s.element.rPr.rFonts
        for att in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            if rf.get(qn(att)) is not None: del rf.attrib[qn(att)]
        rf.set(qn("w:ascii"), FONT); rf.set(qn("w:hAnsi"), FONT); rf.set(qn("w:cs"), FONT)
        pf = s.paragraph_format; pf.alignment = align; pf.page_break_before = pb
        pf.space_before = Pt(0 if pb else 12); pf.space_after = Pt(8 if pb else 6); pf.keep_with_next = True
    from docx.enum.style import WD_STYLE_TYPE
    for name, bold, size, align in (("FigCaption", False, CFG["cap"], WD_ALIGN_PARAGRAPH.CENTER), ("TabCaption", True, CFG["cap"], WD_ALIGN_PARAGRAPH.CENTER),
                                    ("FrontHead", True, 14, WD_ALIGN_PARAGRAPH.CENTER), ("TOCHead", True, 14, WD_ALIGN_PARAGRAPH.CENTER)):
        s = st.add_style(name, WD_STYLE_TYPE.PARAGRAPH); s.base_style = n
        s.font.name = FONT; s.font.size = Pt(size); s.font.bold = bold
        s.paragraph_format.alignment = align; s.paragraph_format.space_after = Pt(6)
        if name == "TabCaption": s.paragraph_format.keep_with_next = True; s.paragraph_format.space_before = Pt(8)
        if name == "FigCaption": s.paragraph_format.space_after = Pt(10)
        if name in ("FrontHead", "TOCHead"): s.paragraph_format.space_after = Pt(10)


def add_field(par, instr, placeholder="", size=None):
    def r(kind):
        run = par.add_run(); set_font(run, size)
        e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), kind); run._r.append(e); return run
    r("begin")
    run = par.add_run(); set_font(run, size)
    t = OxmlElement("w:instrText"); t.set(qn("xml:space"), "preserve"); t.text = f" {instr} "; run._r.append(t)
    r("separate")
    run = par.add_run(placeholder); set_font(run, size)
    r("end")


def footer_pagenum(section, fmt, start=None):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    for r_ in list(p.runs): r_._r.getparent().remove(r_._r)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(p, "PAGE", "1", 11)
    pg = section._sectPr.find(qn("w:pgNumType"))
    if pg is None: pg = OxmlElement("w:pgNumType"); section._sectPr.append(pg)
    pg.set(qn("w:fmt"), fmt)
    if start is not None: pg.set(qn("w:start"), str(start))


def page_setup(section):
    section.page_width, section.page_height = Cm(21.59), Cm(27.94)
    section.left_margin = section.right_margin = Cm(2.54)
    section.top_margin = section.bottom_margin = Cm(2.54)


def par(doc, text="", size=None, bold=False, italic=False, align=None, after=None, before=None, style=None, keep=False):
    p = doc.add_paragraph(style=style)
    if text:
        run = p.add_run(text); set_font(run, size or CFG["body"], bold, italic)
    if align is not None: p.alignment = align
    if after is not None: p.paragraph_format.space_after = Pt(after)
    if before is not None: p.paragraph_format.space_before = Pt(before)
    if keep: p.paragraph_format.keep_with_next = True
    return p


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr(); sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), fill); tcPr.append(sh)


# ---------------------------------------------------------------- numbering and citations
class Numbering:
    def __init__(self, units, chapter_mode):
        """units: list of (chapter_no, blocks)."""
        self.cite, self.labels, self.chapter_mode = {}, {}, chapter_mode
        cnt = {"tab": 0, "fig": 0}
        for ch, blocks in units:
            if chapter_mode: cnt = {"tab": 0, "fig": 0}
            for b in blocks:
                if b[0] in ("table", "fig"):
                    k = "tab" if b[0] == "table" else "fig"; cnt[k] += 1
                    self.labels[f"{k}:{b[1]}"] = f"{ch}.{cnt[k]}" if chapter_mode else str(cnt[k])
                for text in self._texts(b):
                    for m in re.finditer(r"@(\w+)", text):
                        self.cite.setdefault(m.group(1), len(self.cite) + 1)

    @staticmethod
    def _texts(b):
        if b[0] in ("p", "eq", "h1"): return [b[1]]
        if b[0] == "ol": return list(b[1])
        if b[0] == "table": return [b[2]] + [c for row in b[4] for c in row]
        if b[0] == "fig": return [b[3]]
        return []

    def fmt(self, text):
        def cite(m):
            keys = re.findall(r"@(\w+)", m.group(1))
            return ", ".join(f"[{self.cite[k]}]" for k in keys)
        text = re.sub(r"\[(@[^\]]+)\]", cite, text)
        def lab(m):
            kind, key = m.group(1), m.group(2)
            return self.labels[f"{kind}:{key}"]
        return re.sub(r"\{(tab|fig):(\w+)\}", lab, text)


# ---------------------------------------------------------------- block renderer
def render(doc, units, num, chapter_mode, chapter_titles):
    words = 0
    for ch, blocks in units:
        sec_no = 0
        if chapter_mode and ch in chapter_titles:
            doc.add_paragraph(f"CHAPTER {ch} – {chapter_titles[ch]}", style="Heading 1")
        for b in blocks:
            kind = b[0]
            if kind == "h1":
                sec_no += 1
                label = f"{ch}.{sec_no} " if chapter_mode else f"{sec_no}. "
                doc.add_paragraph(label + b[1], style="Heading 2" if chapter_mode else "Heading 1")
            elif kind == "p":
                t = num.fmt(b[1]); words += len(t.split())
                p = par(doc, t, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
            elif kind == "eq":
                par(doc, b[1], italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, before=2, after=8, keep=False)
            elif kind == "ol":
                for i, item in enumerate(b[1], 1):
                    t = num.fmt(item); words += len(t.split())
                    p = par(doc, f"{i}.\t{t}", align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=3)
                    p.paragraph_format.left_indent = Inches(0.4); p.paragraph_format.first_line_indent = Inches(-0.3)
                    p.paragraph_format.tab_stops.add_tab_stop(Inches(0.4))
            elif kind == "table":
                _, key, cap, header, rows, widths = b
                lab = num.labels[f"tab:{key}"]
                doc.add_paragraph(f"Table {lab}: {num.fmt(cap)}", style="TabCaption")
                tbl = doc.add_table(rows=1, cols=len(header)); tbl.style = "Table Grid"; tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
                tbl.autofit = False
                total = sum(widths); scale = 6.4 / total if total > 6.4 else 1.0
                ws = [w * scale for w in widths]
                for j, h in enumerate(header):
                    c = tbl.rows[0].cells[j]; c.text = ""; shade(c, "D9E2EC")
                    r_ = c.paragraphs[0].add_run(h); set_font(r_, CFG["tab"], True)
                    c.paragraphs[0].paragraph_format.space_after = Pt(2); c.paragraphs[0].paragraph_format.line_spacing = 1.0
                trPr = tbl.rows[0]._tr.get_or_add_trPr(); th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
                for row in rows:
                    cells = tbl.add_row().cells
                    for j, v in enumerate(row):
                        t = num.fmt(v); words += len(t.split())
                        cells[j].text = ""; pp = cells[j].paragraphs[0]
                        set_font(pp.add_run(t), CFG["tab"])
                        pp.paragraph_format.space_after = Pt(2); pp.paragraph_format.line_spacing = 1.0
                for row in tbl.rows:
                    cant = OxmlElement("w:cantSplit"); cant.set(qn("w:val"), "true"); row._tr.get_or_add_trPr().append(cant)
                    for j, c in enumerate(row.cells): c.width = Inches(ws[j])
                for row in tbl.rows[:-1]:
                    for c in row.cells:
                        for pp in c.paragraphs: pp.paragraph_format.keep_with_next = True
                sp = par(doc, "", after=0); sp.paragraph_format.line_spacing = Pt(4); sp.paragraph_format.space_before = Pt(0)
                set_font(sp.add_run(" "), 2)
            elif kind == "fig":
                _, key, path, cap, width = b
                lab = num.labels[f"fig:{key}"]
                p = par(doc, align=WD_ALIGN_PARAGRAPH.CENTER, after=2, keep=True)
                p.paragraph_format.line_spacing = 1.0
                p.add_run().add_picture(path, width=Inches(min(width, 6.2) * CFG['figscale']))
                doc.add_paragraph(f"Figure {lab}: {num.fmt(cap)}", style="FigCaption")
    return words


def references(doc, num, heading_style, size=11):
    items = sorted(num.cite.items(), key=lambda kv: kv[1])
    for key, n in items:
        p = par(doc, f"[{n}]\t{REFS[key]}", size=size, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=4)
        p.paragraph_format.left_indent = Inches(0.45); p.paragraph_format.first_line_indent = Inches(-0.45)
        p.paragraph_format.tab_stops.add_tab_stop(Inches(0.45))
        p.paragraph_format.line_spacing = 1.0
    return len(items)


# ---------------------------------------------------------------- cover
def cover(doc, heading, subtitle_lines):
    p = par(doc, align=WD_ALIGN_PARAGRAPH.CENTER, after=14); p.add_run().add_picture(LOGO, width=Inches(3.0))
    par(doc, heading, 18, True, align=WD_ALIGN_PARAGRAPH.CENTER, after=14)
    for text, size, bold in subtitle_lines:
        par(doc, text, size, bold, align=WD_ALIGN_PARAGRAPH.CENTER, after=6)
    par(doc, "Submitted by", 14, True, align=WD_ALIGN_PARAGRAPH.CENTER, before=10, after=8)
    t = doc.add_table(rows=0, cols=2); t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for roll, name in TEAM:
        cells = t.add_row().cells
        for c, txt in zip(cells, (roll, name)):
            c.text = ""; set_font(c.paragraphs[0].add_run(txt), 12); c.paragraphs[0].paragraph_format.space_after = Pt(6)
        cells[0].width = Inches(2.3); cells[1].width = Inches(2.6)
    par(doc, "as part of the course completion for", 13, True, align=WD_ALIGN_PARAGRAPH.CENTER, before=14, after=4)
    par(doc, "22AIE201 – Fundamentals of Artificial Intelligence", 13, True, align=WD_ALIGN_PARAGRAPH.CENTER, after=10)
    par(doc, "BACHELOR OF TECHNOLOGY", 14, True, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    par(doc, "IN", 12, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)
    par(doc, "COMPUTER SCIENCE AND ENGINEERING (AI)", 13, True, align=WD_ALIGN_PARAGRAPH.CENTER, after=16)
    for line in ("AMRITA SCHOOL OF COMPUTING, BENGALURU", "AMRITA VISHWA VIDYAPEETHAM", "BENGALURU 560 035", "DECEMBER 2026"):
        par(doc, line, 12, align=WD_ALIGN_PARAGRAPH.CENTER, after=2)


ACK = [
    "The satisfaction that accompanies successful completion of any task would be incomplete without mention of the people who made it possible, and whose constant encouragement and guidance have been a source of inspiration throughout the course of this project work.",
    "We offer our sincere pranams at the lotus feet of “AMMA,” MATA AMRITANANDAMAYI DEVI, who showered her blessings upon us throughout the course of this project work.",
    "We owe our gratitude to Prof. Manoj P., Director, Amrita Vishwa Vidyapeetham Bengaluru Campus. We would like to place our heartfelt gratitude to Dr. Gopalakrishnan E.A., Principal, Amrita School of Computing and Amrita School of Artificial Intelligence, Bengaluru, for his valuable support and inspiration.",
    "It is a great pleasure to express our gratitude and indebtedness to our project guide Dr. Manju Khanna, Department of Computer Science, Amrita School of Computing, Bengaluru, for valuable guidance, encouragement, moral support and affection throughout the project work.",
    "We would also like to thank the project panel members for their suggestions, encouragement and moral support during the project work, and all faculty members for their academic support. Finally, we are forever grateful to our parents, who have loved, supported and encouraged us in all our endeavours.",
]


# ---------------------------------------------------------------- Literature review
def build_lit():
    doc = Document(); style_setup(doc, chapter_mode=False); page_setup(doc.sections[0])
    cover(doc, "LITERATURE REVIEW", [("SPECTRAL FORENSICS: MULTI-AGENT ATTRIBUTION OF GENUINE AND SPURIOUS CHANGES IN HYPERSPECTRAL IMAGERY", 14, True),
                                    ("Hyperspectral change detection, SAM and CVA, multi-scale wavelets, graph-based spatial context, noise handling and multi-agent symbolic AI", 12, False)])
    sec = doc.add_section(WD_SECTION.NEW_PAGE); page_setup(sec); footer_pagenum(sec, "decimal", 1)
    units = [(0, lit_blocks())]
    num = Numbering(units, chapter_mode=False)
    doc.add_paragraph("LITERATURE REVIEW", style="FrontHead")
    words = render(doc, units, num, False, {})
    doc.add_paragraph("REFERENCES", style="Heading 1")
    n = references(doc, num, "Heading 1")
    doc.save(OUT / "Literature_Review.docx")
    return words, n


# ---------------------------------------------------------------- Project report
def roman(n):
    vals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]; out = ""
    for v, r in vals:
        while n >= v: out += r; n -= v
    return out


def toc_line(doc, text, page, level=0, bold=False, size=None):
    from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(0 if level else 2); p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.left_indent = Inches(0.3 * level + 0.0); p.paragraph_format.right_indent = Inches(0.0)
    p.paragraph_format.tab_stops.add_tab_stop(Inches(6.45), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    set_font(p.add_run(f"{text}	{page}"), size or (10 if level else 11), bold)


def build_report():
    CFG.update({"body": 11, "ls": 1.05, "after": 5, "figscale": 0.82, "cap": 9.5, "tab": 9})
    doc = Document(); style_setup(doc, chapter_mode=True); page_setup(doc.sections[0])
    units = [(1, R.intro_blocks()), (2, lit_blocks()), (3, R.reqs_blocks()), (4, R.design_blocks()), (5, R.impl_blocks()),
             (6, R.test_blocks()), (7, R.results_blocks()), (8, R.conclusion_blocks())]
    titles = {1: "INTRODUCTION", 2: "LITERATURE SURVEY", 3: "SYSTEM REQUIREMENTS AND ANALYSIS", 4: "SYSTEM DESIGN",
              5: "SYSTEM IMPLEMENTATION", 6: "SYSTEM TESTING", 7: "RESULTS AND ANALYSIS", 8: "CONCLUSION AND FUTURE SCOPE"}
    num = Numbering(units, chapter_mode=True)
    # entries for the static contents lists
    toc, figs, tabs = [], [], []
    for ch, blocks in units:
        toc.append(("Heading 1", f"CHAPTER {ch} – {titles[ch]}"))
        k = 0
        for b in blocks:
            if b[0] == "h1": k += 1; toc.append(("Heading 2", f"{ch}.{k} {b[1]}"))
            elif b[0] == "fig": figs.append(f"Figure {num.labels['fig:' + b[1]]}: {num.fmt(b[3])}")
            elif b[0] == "table": tabs.append(f"Table {num.labels['tab:' + b[1]]}: {num.fmt(b[2])}")
    toc.append(("Heading 1", "REFERENCES"))

    def pg(style, text, front=False):
        v = PAGES.get((style, text))
        if v is None: return "0"
        return roman(v) if front else str(v)

    cover(doc, TITLE, [("A PROJECT REPORT", 14, False)])
    sec = doc.add_section(WD_SECTION.NEW_PAGE); page_setup(sec); footer_pagenum(sec, "lowerRoman", 1)
    doc.add_paragraph("ACKNOWLEDGEMENTS", style="FrontHead")
    for t in ACK: par(doc, t, align=WD_ALIGN_PARAGRAPH.JUSTIFY, after=8)
    doc.add_paragraph("ABSTRACT", style="FrontHead").paragraph_format.page_break_before = True
    par(doc, R.ABSTRACT, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    p = par(doc, align=WD_ALIGN_PARAGRAPH.JUSTIFY); set_font(p.add_run("Keywords: "), 11, True); set_font(p.add_run(R.KEYWORDS), 11, False, True)
    doc.add_paragraph("TABLE OF CONTENTS", style="TOCHead").paragraph_format.page_break_before = True
    p = par(doc, "Page No.", 11, True, align=WD_ALIGN_PARAGRAPH.RIGHT); p.paragraph_format.space_after = Pt(2)
    toc_line(doc, "ACKNOWLEDGEMENTS", pg("FrontHead", "ACKNOWLEDGEMENTS", True), 0, True)
    toc_line(doc, "ABSTRACT", pg("FrontHead", "ABSTRACT", True), 0, True)
    toc_line(doc, "LIST OF FIGURES", pg("TOCHead", "LIST OF FIGURES", True), 0, True)
    toc_line(doc, "LIST OF TABLES", pg("TOCHead", "LIST OF TABLES", True), 0, True)
    for style, text in toc:
        toc_line(doc, text, pg(style, text), 0 if style == "Heading 1" else 1, style == "Heading 1")
    doc.add_paragraph("LIST OF FIGURES", style="TOCHead").paragraph_format.page_break_before = True
    for t in figs: toc_line(doc, t, pg("FigCaption", t), 0, False, 10)
    doc.add_paragraph("LIST OF TABLES", style="TOCHead").paragraph_format.space_before = Pt(18)
    for t in tabs: toc_line(doc, t, pg("TabCaption", t), 0, False, 10)
    sec = doc.add_section(WD_SECTION.NEW_PAGE); page_setup(sec); footer_pagenum(sec, "decimal", 1)
    words = render(doc, units, num, True, titles)
    doc.add_paragraph("REFERENCES", style="Heading 1")
    n = references(doc, num, "Heading 1")
    doc.save(OUT / "Project_Report.docx")
    return words, n


def load_pages(path):
    PAGES.clear()
    if not Path(path).exists(): return
    for r in json.load(open(path, encoding="utf-8-sig")):
        PAGES.setdefault((r["style"], r["text"]), int(r["adj"]))


if __name__ == "__main__":
    if len(sys.argv) > 1: load_pages(sys.argv[1])
    print("lit", build_lit()); print("report", build_report())
