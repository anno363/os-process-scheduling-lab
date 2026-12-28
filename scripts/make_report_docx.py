#!/usr/bin/env python3
"""把 docs/实验报告.md 转成适合提交的 Word 报告（需要 python-docx）。

用法：
    python scripts/make_report_docx.py
输出：
    docs/实验报告.docx
"""
from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
MD_PATH = ROOT / "docs" / "实验报告.md"
OUT = ROOT / "docs" / "实验报告.docx"

BODY_FONT = "宋体"
HEAD_FONT = "微软雅黑"
MONO_FONT = "Consolas"
INK = RGBColor(0x1F, 0x29, 0x37)
MUTED = RGBColor(0x59, 0x67, 0x78)
BLUE = RGBColor(0x1F, 0x4E, 0x79)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def set_font(run, size=10.5, bold=False, color=INK, font=BODY_FONT, italic=False):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), font)
    rfonts.set(qn("w:ascii"), font)
    rfonts.set(qn("w:hAnsi"), font)


def shade(element, fill):
    tcPr = element._tc.get_or_add_tcPr() if hasattr(element, "_tc") else element._p.get_or_add_pPr()
    shd = tcPr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tcPr.append(shd)
    shd.set(qn("w:fill"), fill)
    shd.set(qn("w:val"), "clear")


def add_inline(paragraph, text, size=10.5, color=INK, base_bold=False):
    pattern = re.compile(r"(\*\*.+?\*\*|`[^`]+`|\$[^$]+\$|\[[^\]]+\]\([^)]+\))")
    position = 0
    for match in pattern.finditer(text):
        if match.start() > position:
            run = paragraph.add_run(text[position : match.start()])
            set_font(run, size=size, color=color, bold=base_bold)
        token = match.group(0)
        if token.startswith("**"):
            run = paragraph.add_run(token[2:-2])
            set_font(run, size=size, color=color, bold=True)
        elif token.startswith("`"):
            run = paragraph.add_run(token[1:-1])
            set_font(run, size=size - 0.5, color=RGBColor(0x1D, 0x4E, 0xD8), font=MONO_FONT)
        elif token.startswith("$"):
            run = paragraph.add_run(token[1:-1])
            set_font(run, size=size, color=color, font="Cambria Math", italic=True)
        elif token.startswith("["):
            label = token[1 : token.index("]")]
            run = paragraph.add_run(label)
            set_font(run, size=size, color=RGBColor(0x1D, 0x4E, 0xD8), bold=base_bold)
        position = match.end()
    if position < len(text):
        run = paragraph.add_run(text[position:])
        set_font(run, size=size, color=color, bold=base_bold)


def add_bottom_border(paragraph, color="1F4E79", size="8"):
    pPr = paragraph._p.get_or_add_pPr()
    borders = pPr.find(qn("w:pBdr"))
    if borders is None:
        borders = OxmlElement("w:pBdr")
        pPr.append(borders)
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), size)
    bottom.set(qn("w:space"), "3")
    bottom.set(qn("w:color"), color)
    borders.append(bottom)


def add_shading(paragraph, fill="F3F6FA"):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run("操作系统原理课内实践 · 题目一　　")
    set_font(run, size=8, color=MUTED)
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    set_font(run, size=8, color=MUTED)


def split_table_row(line):
    line = line.strip()
    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]
    return [cell.strip() for cell in line.split("|")]


def is_table_start(lines, index):
    if index + 1 >= len(lines) or not lines[index].strip().startswith("|"):
        return False
    return bool(re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[index + 1]))


def table_alignments(separator):
    cells = split_table_row(separator)
    result = []
    for cell in cells:
        if cell.endswith(":"):
            result.append(WD_ALIGN_PARAGRAPH.RIGHT)
        elif cell.startswith(":"):
            result.append(WD_ALIGN_PARAGRAPH.CENTER)
        else:
            result.append(WD_ALIGN_PARAGRAPH.LEFT)
    return result


def add_table(document, rows, alignments):
    columns = len(rows[0])
    table = document.add_table(rows=len(rows), cols=columns)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    for row_index, row in enumerate(rows):
        for column_index in range(columns):
            cell = table.cell(row_index, column_index)
            cell.text = ""
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if row_index == 0 else alignments[column_index]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.0
            value = row[column_index] if column_index < len(row) else ""
            add_inline(
                p,
                value,
                size=8.4,
                color=WHITE if row_index == 0 else INK,
                base_bold=(row_index == 0),
            )
            if row_index == 0:
                cell._tc.get_or_add_tcPr()
                shd = OxmlElement("w:shd")
                shd.set(qn("w:val"), "clear")
                shd.set(qn("w:fill"), "1F4E79")
                cell._tc.get_or_add_tcPr().append(shd)
            else:
                cell._tc.get_or_add_tcPr()
                shd = OxmlElement("w:shd")
                shd.set(qn("w:val"), "clear")
                shd.set(qn("w:fill"), "FFFFFF" if row_index % 2 == 1 else "F3F6FA")
                cell._tc.get_or_add_tcPr().append(shd)
    # repeat header row and keep rows from splitting
    trPr = table.rows[0]._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    trPr.append(header)
    for row in table.rows:
        trPr = row._tr.get_or_add_trPr()
        cant = OxmlElement("w:cantSplit")
        cant.set(qn("w:val"), "true")
        trPr.append(cant)
    # Keep the table on one page when possible (avoids an orphan header row).
    for row in table.rows[:-1]:
        for cell in row.cells:
            for paragraph in cell.paragraphs:
                paragraph.paragraph_format.keep_with_next = True
    return table


def add_code_block(document, lines):
    table = document.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = True
    cell = table.cell(0, 0)
    cell.text = ""
    shade(cell, "F3F6FA")
    cell.paragraphs[0].text = ""
    for index, line in enumerate(lines):
        p = cell.paragraphs[0] if index == 0 else cell.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(line)
        set_font(run, size=8.6, color=RGBColor(0x24, 0x32, 0x43), font=MONO_FONT)
    # light border
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "D9E2F3")
        borders.append(el)
    tblPr.append(borders)
    return table


def build():
    text = MD_PATH.read_text(encoding="utf-8")
    lines = text.splitlines()
    document = Document()

    section = document.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.1)
    section.right_margin = Cm(2.0)
    section.top_margin = Cm(1.9)
    section.bottom_margin = Cm(1.7)

    normal = document.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(10.2)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), BODY_FONT)
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.35

    footer = section.footer.paragraphs[0]
    add_page_number(footer)

    index = 0
    title_done = False
    while index < len(lines):
        line = lines[index].rstrip()
        stripped = line.strip()

        if not stripped:
            index += 1
            continue

        if stripped.startswith("```"):
            index += 1
            code_lines = []
            while index < len(lines) and not lines[index].strip().startswith("```"):
                code_lines.append(lines[index].rstrip())
                index += 1
            index += 1
            add_code_block(document, code_lines)
            document.add_paragraph().paragraph_format.space_after = Pt(2)
            continue

        if stripped.startswith("|") and is_table_start(lines, index):
            header = split_table_row(lines[index])
            separator = lines[index + 1]
            alignments = table_alignments(separator)
            rows = [header]
            index += 2
            while index < len(lines) and lines[index].strip().startswith("|"):
                if not re.match(r"^\s*\|?[\s:|-]+\|?\s*$", lines[index]):
                    rows.append(split_table_row(lines[index]))
                index += 1
            add_table(document, rows, alignments)
            document.add_paragraph().paragraph_format.space_after = Pt(2)
            continue

        if stripped.startswith("> "):
            quote_lines = []
            while index < len(lines) and lines[index].strip().startswith(">"):
                value = lines[index].strip()[1:].strip()
                if value:
                    quote_lines.append(value)
                index += 1
            paragraph = document.add_paragraph()
            paragraph.paragraph_format.left_indent = Cm(0.5)
            paragraph.paragraph_format.right_indent = Cm(0.2)
            paragraph.paragraph_format.space_before = Pt(3)
            paragraph.paragraph_format.space_after = Pt(5)
            add_shading(paragraph, "EEF5FF")
            for run_text in quote_lines:
                if paragraph.text:
                    paragraph.add_run("\n")
                add_inline(paragraph, run_text, size=10.2, color=RGBColor(0x1F, 0x3A, 0x5F))
            continue

        if stripped.startswith(("**课程**", "**题目**", "**模型**", "**实现**")):
            p = document.add_paragraph()
            p.paragraph_format.space_after = Pt(1)
            p.paragraph_format.line_spacing = 1.15
            add_inline(p, stripped, size=9.4, color=MUTED)
            index += 1
            continue

        if stripped.startswith("### "):
            p = document.add_paragraph()
            p.paragraph_format.space_before = Pt(9)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(stripped[4:])
            set_font(run, size=11.2, bold=True, color=BLUE, font=HEAD_FONT)
            index += 1
            continue

        if stripped.startswith("## "):
            p = document.add_paragraph()
            p.paragraph_format.space_before = Pt(13)
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.keep_with_next = True
            run = p.add_run(stripped[3:])
            set_font(run, size=13.6, bold=True, color=BLUE, font=HEAD_FONT)
            add_bottom_border(p, color="D6E4F0", size="4")
            index += 1
            continue

        if stripped.startswith("# "):
            p = document.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(4)
            run = p.add_run(stripped[2:])
            set_font(run, size=19, bold=True, color=BLUE, font=HEAD_FONT)
            add_bottom_border(p, color="1F4E79", size="12")
            # group information placeholder under title
            info = document.add_paragraph()
            info.alignment = WD_ALIGN_PARAGRAPH.CENTER
            info.paragraph_format.space_after = Pt(4)
            run = info.add_run("组号：________　　成员：________________________________　　日期：________")
            set_font(run, size=8.6, color=MUTED)
            index += 1
            title_done = True
            continue

        if stripped.startswith("- ") or stripped.startswith("* "):
            items = []
            while index < len(lines) and (lines[index].strip().startswith("- ") or lines[index].strip().startswith("* ")):
                items.append(lines[index].strip()[2:])
                index += 1
            for item in items:
                p = document.add_paragraph(style="List Bullet")
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.3
                add_inline(p, item, size=10.2)
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while index < len(lines) and re.match(r"^\d+\.\s+", lines[index].strip()):
                items.append(re.sub(r"^\d+\.\s+", "", lines[index].strip()))
                index += 1
            for number, item in enumerate(items, start=1):
                p = document.add_paragraph()
                p.paragraph_format.left_indent = Cm(0.7)
                p.paragraph_format.first_line_indent = Cm(-0.7)
                p.paragraph_format.space_after = Pt(2)
                p.paragraph_format.line_spacing = 1.3
                number_run = p.add_run(f"{number}. ")
                set_font(number_run, size=10.2)
                add_inline(p, item, size=10.2)
            continue

        if stripped == "---":
            index += 1
            continue

        # Normal paragraph: gather soft-wrapped lines until a blank/structural line.
        paragraph_lines = []
        while index < len(lines):
            current = lines[index].strip()
            if not current:
                break
            if (
                current.startswith("#")
                or current.startswith("|")
                or current.startswith(">")
                or current.startswith("```")
                or current.startswith("- ")
                or current.startswith("* ")
                or re.match(r"^\d+\.\s+", current)
                or current == "---"
            ):
                break
            paragraph_lines.append(current)
            index += 1
        if paragraph_lines:
            p = document.add_paragraph()
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.line_spacing = 1.35
            add_inline(p, " ".join(paragraph_lines), size=10.2)
        continue

    document.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
