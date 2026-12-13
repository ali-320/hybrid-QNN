"""Generate all 4 FYDP Mid-Defense Word (.docx) documents fitted to the NUST SEECS Rubric.

Produces:
1. `SRS_and_Literature_Review.docx`
2. `System_Design_Specification.docx`
3. `Test_Plan.docx`
4. `Mid_Defense_Implementation_Report.docx`

Embeds all compiled UML diagrams and empirical benchmark plots with professional formatting.
"""

from __future__ import annotations

import os
from pathlib import Path
import sys

import docx
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

DOCS_DIR = Path(__file__).resolve().parent.parent
LATEX_SRC = DOCS_DIR / "latex_src"
FIG_DIR = LATEX_SRC / "figures"
UML_DIR = DOCS_DIR / "uml" / "compiled_png"

# Color Palette
COLOR_NAVY = RGBColor(27, 54, 93)      # #1B365D - NUST Deep Navy
COLOR_TEAL = RGBColor(47, 127, 122)    # #2F7F7A - Slate Teal
COLOR_COPPER = RGBColor(184, 115, 51)  # #B87333 - Warm Copper
COLOR_DARK = RGBColor(34, 34, 34)      # #222222 - Text Charcoal
COLOR_MUTED = RGBColor(100, 110, 120)  # #646E78 - Caption / Secondary
HEX_HEADER_BG = "1B365D"               # Navy table header
HEX_ZEBRA_BG = "F7FAFC"                # Soft alternating row
HEX_CALLOUT_BG = "F0F4F8"              # Callout box fill
HEX_BORDER = "CBD5E1"                  # Slate light border


def set_cell_background(cell, fill_hex: str) -> None:
    """Set background color of a table cell."""
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tc_pr.append(shd)


def set_cell_margins(cell, top=100, bottom=100, left=150, right=150) -> None:
    """Set inner padding for table cell in twips (1 pt = 20 twips)."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tc_pr.append(tc_mar)


def set_table_borders(table) -> None:
    """Apply clean subtle borders to a table."""
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
        f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="{HEX_HEADER_BG}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{HEX_BORDER}"/>'
        f'<w:insideV w:val="none"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'</w:tblBorders>'
    )
    tbl_pr.append(borders)


def build_all_documents() -> None:
    """Build all 4 Mid-Defense Word documents."""
    import sys
    scripts_dir = Path(__file__).resolve().parent
    if str(scripts_dir) not in sys.path:
        sys.path.insert(0, str(scripts_dir))

    from build_srs_doc import build_srs_literature_review
    from build_sds_doc import build_system_design_specification
    from build_test_plan_doc import build_test_plan
    from build_mid_defense_report_doc import build_mid_defense_implementation_report

    print("=" * 70)
    print("Generating FYDP Mid Defense Word Documents (.docx)")
    print("=" * 70)
    build_srs_literature_review()
    build_system_design_specification()
    build_test_plan()
    build_mid_defense_implementation_report()
    print("=" * 70)
    print("All 4 Word Documents successfully generated in 'Non Coding/Mid defence docs/'")
    print("=" * 70)


if __name__ == "__main__":
    build_all_documents()



def create_base_document() -> docx.Document:
    """Initialize document with standard typography and margins."""
    doc = docx.Document()
    for section in doc.sections:
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        section.different_first_page_header_footer = True

    # Configure Normal Style
    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10.5)
    normal_style.font.color.rgb = COLOR_DARK
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(4)

    return doc


def add_cover_page(
    doc: docx.Document,
    title: str,
    subtitle: str,
    doc_type: str,
    version: str = "Version 1.0 (Mid Defense Baseline)",
) -> None:
    """Generate an executive NUST-SEECS compliant cover page."""
    # NUST Logo
    logo_path = FIG_DIR / "nust_logo.png"
    if logo_path.exists():
        p_logo = doc.add_paragraph()
        p_logo.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_logo.paragraph_format.space_before = Pt(10)
        p_logo.paragraph_format.space_after = Pt(20)
        run_logo = p_logo.add_run()
        run_logo.add_picture(str(logo_path), width=Inches(2.5))

    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_inst.paragraph_format.space_after = Pt(2)
    r_inst1 = p_inst.add_run("School of Electrical Engineering and Computer Science (SEECS)\n")
    r_inst1.bold = True
    r_inst1.font.size = Pt(12)
    r_inst1.font.color.rgb = COLOR_NAVY
    r_inst2 = p_inst.add_run("National University of Sciences and Technology (NUST), Islamabad")
    r_inst2.font.size = Pt(11)
    r_inst2.font.color.rgb = COLOR_MUTED

    p_div = doc.add_paragraph()
    p_div.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_div.paragraph_format.space_after = Pt(36)
    p_div.add_run("—" * 28).font.color.rgb = COLOR_COPPER

    # Document Title & Subtitle
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_after = Pt(8)
    r_title = p_title.add_run(title)
    r_title.bold = True
    r_title.font.size = Pt(22)
    r_title.font.color.rgb = COLOR_NAVY

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(14)
    r_sub = p_sub.add_run(subtitle)
    r_sub.font.size = Pt(13)
    r_sub.font.color.rgb = COLOR_TEAL

    p_badge = doc.add_paragraph()
    p_badge.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_badge.paragraph_format.space_after = Pt(45)
    r_badge = p_badge.add_run(f"Final Year Design Project (FYDP-I) • {doc_type}")
    r_badge.bold = True
    r_badge.font.size = Pt(11)
    r_badge.font.color.rgb = COLOR_COPPER

    # Metadata Table
    table = doc.add_table(rows=6, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    col_widths = [Inches(2.2), Inches(3.8)]

    meta_items = [
        ("Project Title:", "Quantum-Aided Drug Discovery: A Deconvoluted Benchmarking Framework"),
        ("Project Code / Repo:", "BESE-2K23-FYP / https://github.com/ali-320/hybrid-QNN"),
        ("Student Investigators:", "Syed Hadi (BSSE-12) • Team Lead & Cheminformatics\nAli Raza (BSSE-12) • Quantum Circuits & Parity\nCo-Researcher (BSSE-12) • Evaluation & Testing"),
        ("Supervisor:", "Dr. Faisal Shafait (Professor & Dean, SEECS)"),
        ("Target Academic Window:", "FYDP Mid Defense (Weeks 14–15, Fall 2026 Semester)"),
        ("Rubric PLO Alignment:", "PLO 2 (Requirements), PLO 3 (Design), PLO 4 (Testing),\nPLO 5 (Code), PLO 10 (Docs), PLO 11 (Execution), GA-7 (Quality)"),
    ]

    for row_idx, (label, val) in enumerate(meta_items):
        row = table.rows[row_idx]
        for c_idx, width in enumerate(col_widths):
            row.cells[c_idx].width = width
            set_cell_margins(row.cells[c_idx], top=80, bottom=80, left=100, right=100)

        # Label cell
        cell_lbl = row.cells[0]
        set_cell_background(cell_lbl, HEX_ZEBRA_BG)
        p_l = cell_lbl.paragraphs[0]
        r_l = p_l.add_run(label)
        r_l.bold = True
        r_l.font.size = Pt(9.5)
        r_l.font.color.rgb = COLOR_NAVY

        # Value cell
        cell_val = row.cells[1]
        p_v = cell_val.paragraphs[0]
        r_v = p_v.add_run(val)
        r_v.font.size = Pt(9.5)
        r_v.font.color.rgb = COLOR_DARK

    set_table_borders(table)

    p_foot = doc.add_paragraph()
    p_foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_foot.paragraph_format.space_before = Pt(30)
    r_foot = p_foot.add_run(version)
    r_foot.italic = True
    r_foot.font.size = Pt(9)
    r_foot.font.color.rgb = COLOR_MUTED

    doc.add_page_break()


def add_heading_1(doc: docx.Document, text: str) -> None:
    """Add styled Level 1 Heading."""
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(16)
    h.paragraph_format.space_after = Pt(6)
    h.paragraph_format.keep_with_next = True
    run = h.add_run(text)
    run.bold = True
    run.font.size = Pt(15)
    run.font.color.rgb = COLOR_NAVY


def add_heading_2(doc: docx.Document, text: str) -> None:
    """Add styled Level 2 Heading."""
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(12)
    h.paragraph_format.space_after = Pt(4)
    h.paragraph_format.keep_with_next = True
    run = h.add_run(text)
    run.bold = True
    run.font.size = Pt(12.5)
    run.font.color.rgb = COLOR_TEAL


def add_heading_3(doc: docx.Document, text: str) -> None:
    """Add styled Level 3 Heading."""
    h = doc.add_paragraph()
    h.paragraph_format.space_before = Pt(8)
    h.paragraph_format.space_after = Pt(2)
    h.paragraph_format.keep_with_next = True
    run = h.add_run(text)
    run.bold = True
    run.italic = True
    run.font.size = Pt(11)
    run.font.color.rgb = COLOR_DARK


def add_callout(doc: docx.Document, title: str, text: str, border_color_hex: str = HEX_HEADER_BG) -> None:
    """Add an executive styled callout box with a colored left accent border."""
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    cell.width = Inches(6.5)
    set_cell_background(cell, HEX_CALLOUT_BG)
    set_cell_margins(cell, top=120, bottom=120, left=180, right=150)

    # Apply thick left border
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'<w:left w:val="single" w:sz="24" w:space="0" w:color="{border_color_hex}"/>'
        f'<w:top w:val="none"/>'
        f'<w:bottom w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'</w:tcBorders>'
    )
    tc_pr.append(borders)

    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    r_t = p.add_run(f"■ {title}\n")
    r_t.bold = True
    r_t.font.size = Pt(10)
    r_t.font.color.rgb = COLOR_NAVY

    r_b = p.add_run(text)
    r_b.font.size = Pt(9.5)
    r_b.font.color.rgb = COLOR_DARK

    doc.add_paragraph().paragraph_format.space_before = Pt(4)


def add_figure(
    doc: docx.Document,
    img_path: Path,
    caption: str,
    width_inches: float = 6.0,
    figure_num: int = 1,
) -> None:
    """Add centered image with formal academic caption."""
    if not img_path.exists():
        p_err = doc.add_paragraph(f"[Image Missing: {img_path.name}]")
        p_err.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return

    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(10)
    p_img.paragraph_format.space_after = Pt(4)
    run_img = p_img.add_run()
    run_img.add_picture(str(img_path), width=Inches(width_inches))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(12)
    p_cap.paragraph_format.keep_with_next = True
    r_num = p_cap.add_run(f"Figure {figure_num}: ")
    r_num.bold = True
    r_num.font.size = Pt(9.5)
    r_num.font.color.rgb = COLOR_NAVY
    r_txt = p_cap.add_run(caption)
    r_txt.italic = True
    r_txt.font.size = Pt(9.5)
    r_txt.font.color.rgb = COLOR_MUTED


def add_custom_table(
    doc: docx.Document,
    headers: list[str],
    rows_data: list[list[str]],
    col_widths: list[float] | None = None,
    table_num: int = 1,
    caption: str = "",
) -> None:
    """Add a beautifully styled table with formal caption and zebra striping."""
    if caption:
        p_cap = doc.add_paragraph()
        p_cap.paragraph_format.space_before = Pt(10)
        p_cap.paragraph_format.space_after = Pt(4)
        p_cap.paragraph_format.keep_with_next = True
        r_num = p_cap.add_run(f"Table {table_num}: ")
        r_num.bold = True
        r_num.font.size = Pt(9.5)
        r_num.font.color.rgb = COLOR_NAVY
        r_txt = p_cap.add_run(caption)
        r_txt.italic = True
        r_txt.font.size = Pt(9.5)
        r_txt.font.color.rgb = COLOR_MUTED

    num_rows = len(rows_data) + 1
    num_cols = len(headers)
    table = doc.add_table(rows=num_rows, cols=num_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Format Header Row
    header_row = table.rows[0]
    header_tr = header_row._tr.get_or_add_trPr()
    header_tr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))

    for col_idx, h_text in enumerate(headers):
        cell = header_row.cells[col_idx]
        set_cell_background(cell, HEX_HEADER_BG)
        set_cell_margins(cell, top=100, bottom=100, left=120, right=120)
        if col_widths and col_idx < len(col_widths):
            cell.width = Inches(col_widths[col_idx])
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(h_text)
        r.bold = True
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(255, 255, 255)

    # Format Data Rows
    for row_idx, r_data in enumerate(rows_data):
        row = table.rows[row_idx + 1]
        is_even = (row_idx % 2 == 1)
        bg_hex = HEX_ZEBRA_BG if is_even else "FFFFFF"

        for col_idx, cell_value in enumerate(r_data):
            cell = row.cells[col_idx]
            set_cell_background(cell, bg_hex)
            set_cell_margins(cell, top=80, bottom=80, left=120, right=120)
            if col_widths and col_idx < len(col_widths):
                cell.width = Inches(col_widths[col_idx])
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(cell_value)
            r.font.size = Pt(9)
            r.font.color.rgb = COLOR_DARK

    set_table_borders(table)
    doc.add_paragraph().paragraph_format.space_before = Pt(4)
