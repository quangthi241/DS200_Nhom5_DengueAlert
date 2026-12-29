"""Build ultra-clean, minimal, visual presentation for DengueAlert (DS200 Group 5)."""

from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
ASSETS = Path(__file__).resolve().parent / "assets"
LOGO = ROOT / "06_Report" / "figures" / "uit_logo.png"
OUT_PPTX = Path(__file__).resolve().parent / "DengueAlert_Nhom5.pptx"

FONT_MAIN = "DejaVu Sans"
FONT_MONO = "DejaVu Sans Mono"

SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)

# Color Palette
BG = RGBColor(0xF8, 0xFA, 0xFC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BORDER = RGBColor(0xE2, 0xE8, 0xF0)
DIVIDER = RGBColor(0xCB, 0xD5, 0xE1)

NAVY = RGBColor(0x0F, 0x17, 0x2A)
SLATE = RGBColor(0x33, 0x41, 0x55)
MUTED = RGBColor(0x64, 0x74, 0x8B)
LIGHT_SLATE = RGBColor(0xF1, 0xF5, 0xF9)

TEAL = RGBColor(0x0F, 0x76, 0x6E)
TEAL_BG = RGBColor(0xF0, 0xFD, 0xFA)
TEAL_BORDER = RGBColor(0x99, 0xF6, 0xE4)
TEAL_SOFT = RGBColor(0xCC, 0xFB, 0xF1)

BLUE = RGBColor(0x02, 0x84, 0xC7)
BLUE_BG = RGBColor(0xF0, 0xF9, 0xFF)
BLUE_BORDER = RGBColor(0xBA, 0xE6, 0xFD)

ORANGE = RGBColor(0xEA, 0x58, 0x0C)
ORANGE_BG = RGBColor(0xFF, 0xF7, 0xED)
ORANGE_BORDER = RGBColor(0xFE, 0xD7, 0xAA)

RED = RGBColor(0xDC, 0x26, 0x26)
RED_BG = RGBColor(0xFE, 0xF2, 0xF2)
RED_BORDER = RGBColor(0xFE, 0xCA, 0xCA)

PURPLE = RGBColor(0x6D, 0x28, 0xD9)
PURPLE_BG = RGBColor(0xF5, 0xF3, 0xFF)
PURPLE_BORDER = RGBColor(0xDD, 0xD6, 0xFE)


def set_slide_bg(slide, color=BG):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_rect(slide, x, y, w, h, fill_color=WHITE, border_color=None, border_pt=0.75, rounded=False):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    shp = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    if rounded:
        shp.adjustments[0] = 0.05
    if fill_color is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
    else:
        shp.fill.background()
    if border_color is not None:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_oval(slide, x, y, w, h, fill_color=TEAL, border_color=None, border_pt=0):
    shp = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(w), Inches(h))
    if fill_color is not None:
        shp.fill.solid()
        shp.fill.fore_color.rgb = fill_color
    else:
        shp.fill.background()
    if border_color is not None and border_pt > 0:
        shp.line.color.rgb = border_color
        shp.line.width = Pt(border_pt)
    else:
        shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_card(slide, x, y, w, h, fill_color=WHITE, border_color=BORDER, accent_color=None, accent_side="left"):
    card = add_rect(slide, x, y, w, h, fill_color=fill_color, border_color=border_color, border_pt=0.85, rounded=True)
    if accent_color is not None:
        if accent_side == "left":
            add_rect(slide, x + 0.01, y + 0.08, 0.06, h - 0.16, fill_color=accent_color, border_color=None)
        elif accent_side == "top":
            add_rect(slide, x + 0.08, y + 0.01, w - 0.16, 0.06, fill_color=accent_color, border_color=None)
    return card


def add_pill(slide, x, y, w, h, text, bg_color=TEAL_BG, border_color=TEAL_BORDER, text_color=TEAL,
             font_size=12.5, bold=True, font_name=FONT_MAIN):
    add_rect(slide, x, y, w, h, fill_color=bg_color, border_color=border_color, border_pt=0.85, rounded=True)
    add_textbox(slide, x + 0.06, y + 0.01, w - 0.12, h - 0.02, text, font_size=font_size,
                bold=bold, color=text_color, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE,
                font_name=font_name, margin_lr=0, margin_tb=0)


def add_textbox(slide, x, y, w, h, text="", font_size=14, bold=False, italic=False,
                color=NAVY, align=PP_ALIGN.LEFT, valign=MSO_ANCHOR.TOP, font_name=FONT_MAIN,
                margin_lr=0.04, margin_tb=0.02, line_spacing=1.15):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin_lr)
    tf.margin_right = Inches(margin_lr)
    tf.margin_top = Inches(margin_tb)
    tf.margin_bottom = Inches(margin_tb)
    if text:
        p = tf.paragraphs[0]
        p.alignment = align
        p.line_spacing = line_spacing
        r = p.add_run()
        r.text = text
        r.font.name = font_name
        r.font.size = Pt(font_size)
        r.font.bold = bold
        r.font.italic = italic
        r.font.color.rgb = color
    return tb


def add_rich_lines(slide, x, y, w, h, items, default_size=14.5, space_after=6, line_spacing=1.16,
                   valign=MSO_ANCHOR.TOP, margin_lr=0.04, margin_tb=0.02, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(margin_lr)
    tf.margin_right = Inches(margin_lr)
    tf.margin_top = Inches(margin_tb)
    tf.margin_bottom = Inches(margin_tb)
    for idx, segs in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        p.space_after = Pt(space_after)
        for seg in segs:
            txt = seg[0]
            bld = seg[1] if len(seg) > 1 else False
            col = seg[2] if len(seg) > 2 else SLATE
            sz = seg[3] if len(seg) > 3 and seg[3] is not None else default_size
            fn = seg[4] if len(seg) > 4 and seg[4] is not None else FONT_MAIN
            r = p.add_run()
            r.text = txt
            r.font.name = fn
            r.font.size = Pt(sz)
            r.font.bold = bld
            r.font.color.rgb = col
    return tb


def add_image_fit(slide, path, bx, by, bw, bh, align_x="center", align_y="center"):
    with Image.open(path) as im:
        iw, ih = im.size
    ratio = iw / ih
    box_ratio = bw / bh
    if ratio > box_ratio:
        w = bw
        h = bw / ratio
    else:
        h = bh
        w = bh * ratio
    x = bx + (bw - w) / 2 if align_x == "center" else (bx + (bw - w) if align_x == "right" else bx)
    y = by + (bh - h) / 2 if align_y == "center" else (by + (bh - h) if align_y == "bottom" else by)
    return slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))


def set_cell_border(cell, color_hex="CBD5E1", sz="6"):
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("lnL", "lnR", "lnT", "lnB"):
        for child in list(tcPr):
            if child.tag.endswith(tag):
                tcPr.remove(child)
        ln = OxmlElement(f"a:{tag}")
        ln.set("w", str(int(float(sz) * 12700 / 6)))
        ln.set("cap", "flat")
        ln.set("cmpd", "sng")
        ln.set("algn", "ctr")
        solidFill = OxmlElement("a:solidFill")
        srgbClr = OxmlElement("a:srgbClr")
        srgbClr.set("val", color_hex)
        solidFill.append(srgbClr)
        ln.append(solidFill)
        tcPr.append(ln)


def add_styled_table(slide, x, y, w, h, headers, rows, col_widths, alignments,
                     font_size=12, header_bg=NAVY, highlight_rows=None, row_height=None):
    highlight_rows = highlight_rows or {}
    n_rows = len(rows) + 1
    n_cols = len(headers)
    tbl_shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = tbl_shape.table
    tbl.first_row = True
    tbl.horz_banding = False
    for c_idx, cw in enumerate(col_widths):
        tbl.columns[c_idx].width = Inches(cw)

    if row_height is not None:
        tbl.rows[0].height = Inches(row_height)
    for c_idx, htext in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = header_bg
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Pt(6)
        cell.margin_right = Pt(6)
        cell.margin_top = Pt(3.5)
        cell.margin_bottom = Pt(3.5)
        set_cell_border(cell, "94A3B8", "5")
        tf = cell.text_frame
        tf.word_wrap = True
        p = tf.paragraphs[0]
        p.alignment = alignments[c_idx]
        r = p.add_run()
        r.text = htext
        r.font.name = FONT_MAIN
        r.font.size = Pt(font_size)
        r.font.bold = True
        r.font.color.rgb = WHITE

    for r_idx, row_vals in enumerate(rows):
        tbl_r = r_idx + 1
        if row_height is not None:
            tbl.rows[tbl_r].height = Inches(row_height)
        hl = highlight_rows.get(r_idx)
        bg = hl[0] if hl else (WHITE if r_idx % 2 == 0 else LIGHT_SLATE)
        txt_override = hl[1] if hl else None
        bold_row = hl[2] if hl else False
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(tbl_r, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Pt(6)
            cell.margin_right = Pt(6)
            cell.margin_top = Pt(3)
            cell.margin_bottom = Pt(3)
            set_cell_border(cell, "E2E8F0", "4")
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = alignments[c_idx]
            r = p.add_run()
            r.text = val
            r.font.name = FONT_MAIN
            r.font.size = Pt(font_size)
            r.font.bold = bold_row or (c_idx == 0 and hl is not None)
            r.font.color.rgb = txt_override if txt_override else (NAVY if c_idx == 0 else SLATE)
    return tbl_shape


def add_header_footer(slide, eyebrow, title, page_label, eyebrow_color=TEAL):
    set_slide_bg(slide, BG)
    add_rect(slide, 0, 0, 13.333, 0.06, fill_color=eyebrow_color)
    add_textbox(slide, 0.55, 0.16, 10.5, 0.24, eyebrow.upper(), font_size=10,
                bold=True, color=eyebrow_color, margin_lr=0, margin_tb=0)
    add_textbox(slide, 0.55, 0.41, 12.23, 0.52, title, font_size=20.0,
                bold=True, color=NAVY, margin_lr=0, margin_tb=0, line_spacing=1.10)
    add_rect(slide, 0.55, 1.02, 12.23, 0.015, fill_color=DIVIDER)
    add_rect(slide, 0.55, 6.96, 12.23, 0.012, fill_color=BORDER)
    add_textbox(slide, 0.55, 7.02, 7.0, 0.30, "DengueAlert · DS200.G11.CN2.TTNT · Nhóm 5",
                font_size=10, color=MUTED, margin_lr=0, margin_tb=0)
    add_textbox(slide, 10.2, 7.02, 2.58, 0.30, page_label, font_size=10,
                bold=True, color=SLATE, align=PP_ALIGN.RIGHT, margin_lr=0, margin_tb=0)


def set_notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def add_arrow_right(slide, x, y, w=0.28, h=0.20, color=SLATE):
    shp = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_arrow_down(slide, x, y, w=0.22, h=0.22, color=SLATE):
    shp = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    shp.shadow.inherit = False
    return shp


def add_kpi_card(slide, x, y, w, h, big_val, label, sub="", accent=TEAL, bg=WHITE):
    add_card(slide, x, y, w, h, fill_color=bg, border_color=BORDER, accent_color=accent, accent_side="top")
    val_sz = 20 if len(big_val) > 11 else 24
    add_textbox(slide, x + 0.16, y + 0.16, w - 0.32, 0.42, big_val, font_size=val_sz,
                bold=True, color=accent, margin_lr=0, margin_tb=0)
    add_textbox(slide, x + 0.16, y + 0.62, w - 0.32, 0.30, label, font_size=13.5,
                bold=True, color=NAVY, margin_lr=0, margin_tb=0)
    if sub:
        add_textbox(slide, x + 0.16, y + 0.92, w - 0.32, 0.28, sub, font_size=11.5,
                    color=MUTED, margin_lr=0, margin_tb=0)


# =============================================================================
# Build 18 Minimal & Clean Slides
# =============================================================================
def build():
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    blank = prs.slide_layouts[6]

    # -------------------------------------------------------------------------
    # SLIDE 1: Cover
    # -------------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_slide_bg(s1, BG)
    add_rect(s1, 0, 0, 0.32, 7.5, fill_color=NAVY)
    add_rect(s1, 0.32, 0, 0.10, 7.5, fill_color=TEAL)

    add_image_fit(s1, LOGO, 0.85, 0.48, 1.05, 1.05)
    add_rich_lines(s1, 2.05, 0.56, 9.0, 0.88, [
        [("ĐẠI HỌC QUỐC GIA TP.HCM · TRƯỜNG ĐH CÔNG NGHỆ THÔNG TIN", True, NAVY, 13)],
        [("Phân tích dữ liệu lớn · DS200.G11.CN2.TTNT", True, TEAL, 13)],
    ], space_after=6, margin_lr=0, margin_tb=0)

    add_pill(s1, 0.85, 1.84, 3.65, 0.36, "BẢO VỆ ĐỒ ÁN CUỐI KỲ · NHÓM 5",
             bg_color=TEAL_BG, border_color=TEAL_BORDER, text_color=TEAL, font_size=12)

    add_textbox(s1, 0.85, 2.38, 11.6, 0.84, "DengueAlert", font_size=48, bold=True, color=NAVY,
                margin_lr=0, margin_tb=0)
    add_textbox(s1, 0.85, 3.28, 11.4, 0.68,
                "Cảnh báo sớm vượt ngưỡng dịch sốt xuất huyết từ dữ liệu khí hậu\n"
                "Big Data & Học chuyển giao cho Việt Nam – Đông Nam Á",
                font_size=17.5, color=SLATE, margin_lr=0, margin_tb=0, line_spacing=1.25)

    add_rect(s1, 0.85, 4.18, 11.6, 0.02, fill_color=DIVIDER)

    members = [
        ("Trần Trọng Tấn", "25210334"),
        ("Lê Quang Thi", "25210337"),
        ("Vỏ Cẩm Thu", "25210342"),
        ("Nguyễn Quang Lâm", "25210289"),
    ]
    for i, (mname, mid) in enumerate(members):
        col = i % 2
        row = i // 2
        mx = 0.85 + col * 3.60
        my = 4.44 + row * 1.10
        add_card(s1, mx, my, 3.42, 0.92, fill_color=WHITE, border_color=BORDER, accent_color=TEAL)
        add_textbox(s1, mx + 0.22, my + 0.14, 3.00, 0.32, mname, font_size=15.5, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
        add_textbox(s1, mx + 0.22, my + 0.50, 3.00, 0.28, f"MSSV: {mid}", font_size=13, color=TEAL, bold=True, margin_lr=0, margin_tb=0)

    add_card(s1, 8.20, 4.44, 4.25, 2.02, fill_color=WHITE, border_color=BORDER, accent_color=NAVY)
    add_textbox(s1, 8.48, 4.60, 3.7, 0.28, "GIẢNG VIÊN HƯỚNG DẪN", font_size=11.5, bold=True, color=BLUE, margin_lr=0, margin_tb=0)
    add_textbox(s1, 8.48, 4.96, 3.7, 0.42, "Thầy Hà Minh Tân", font_size=20, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
    add_rect(s1, 8.48, 5.52, 3.65, 0.015, fill_color=BORDER)
    add_textbox(s1, 8.48, 5.74, 3.7, 0.34, "TP. Hồ Chí Minh · 12/2026", font_size=14, bold=True, color=SLATE, margin_lr=0, margin_tb=0)

    set_notes(s1,
        "[Trần Trọng Tấn · ~30s]\n"
        "Em chào thầy Hà Minh Tân và quý Hội đồng. Em là Trọng Tấn, đại diện Nhóm 5 gồm Thi, Thu, Lâm và em.\n"
        "Hôm nay tụi em xin trình bày đề tài DengueAlert — hệ thống cảnh báo sớm dịch sốt xuất huyết từ dữ liệu khí hậu.\n"
        "Đầu tiên bạn Lâm sẽ chia sẻ về bài toán thực tế."
    )

    # -------------------------------------------------------------------------
    # SLIDE 2: Problem Statement (Clean KPI + VS)
    # -------------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_header_footer(s2, "01 · Bối cảnh & Bài toán",
                      "CDC cần cảnh báo vượt ngưỡng sớm, không chỉ RMSE số ca", "2 / 17", TEAL)

    hooks = [
        ("~390 triệu", "ca nhiễm SXH / năm", "Việt Nam lưu hành theo mùa", RED),
        ("26–29°C", "đỉnh lây truyền Aedes", "Khí hậu trễ 1–3 tháng", ORANGE),
        ("2–4 tuần", "CDC cần báo trước", "Kịp điều động phun hóa chất", TEAL),
    ]
    for i, (hv, hl, hs, hc) in enumerate(hooks):
        hx = 0.55 + i * 4.14
        add_card(s2, hx, 1.32, 3.95, 1.56, fill_color=WHITE, border_color=BORDER, accent_color=hc, accent_side="top")
        add_textbox(s2, hx + 0.22, 1.50, 3.50, 0.50, hv, font_size=28, bold=True, color=hc, margin_lr=0, margin_tb=0)
        add_textbox(s2, hx + 0.22, 2.06, 3.50, 0.30, hl, font_size=15, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
        add_textbox(s2, hx + 0.22, 2.40, 3.50, 0.30, hs, font_size=13, color=MUTED, margin_lr=0, margin_tb=0)

    add_card(s2, 0.55, 3.22, 5.75, 3.26, fill_color=RED_BG, border_color=RED_BORDER, accent_color=RED)
    add_textbox(s2, 0.88, 3.44, 5.1, 0.38, "✕  CÁCH CŨ: ĐOÁN SỐ CA (RMSE)",
                font_size=16, bold=True, color=RED, margin_lr=0, margin_tb=0)
    add_rich_lines(s2, 0.88, 4.02, 5.1, 2.20, [
        [("• Chỉ đo sai số số lượng ", False, NAVY, 15.5), ("(812 vs 845 ca)", True, RED, 15.5)],
        [("• Không trả lời được: ", False, NAVY, 15.5), ("có báo kịp dịch không?", True, RED, 15.5)],
        [("• Mô hình đơn quốc gia → yếu nơi ít dữ liệu", False, NAVY, 15.5)],
    ], space_after=16, margin_lr=0, margin_tb=0)

    add_card(s2, 7.03, 3.22, 5.75, 3.26, fill_color=TEAL_BG, border_color=TEAL_BORDER, accent_color=TEAL)
    add_textbox(s2, 7.36, 3.44, 5.1, 0.38, "✓  DENGUEALERT: DỰ BÁO QUYẾT ĐỊNH",
                font_size=16, bold=True, color=TEAL, margin_lr=0, margin_tb=0)
    add_rich_lines(s2, 7.36, 4.02, 5.1, 2.20, [
        [("• Dự báo ", False, NAVY, 15.5), ("xác suất vượt ngưỡng trước 1–3 tháng", True, TEAL, 15.5)],
        [("• Đo đúng nhu cầu CDC: ", False, NAVY, 15.5), ("Lead time · Báo sai · Chi phí", True, TEAL, 15.5)],
        [("• Học chuyển giao + Spark xử lý ~40 GB khí hậu", False, NAVY, 15.5)],
    ], space_after=16, margin_lr=0, margin_tb=0)

    add_oval(s2, 6.30, 4.50, 0.72, 0.72, fill_color=NAVY, border_color=WHITE, border_pt=2.5)
    add_textbox(s2, 6.30, 4.50, 0.72, 0.72, "VS", font_size=15, bold=True, color=WHITE,
                align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin_lr=0, margin_tb=0)

    set_notes(s2,
        "[Nguyễn Quang Lâm · ~50s]\n"
        "Mỗi năm có ~390 triệu ca sốt xuất huyết, và muỗi nhạy nhất ở 26–29°C tạo độ trễ khí hậu 1–3 tháng để cảnh báo sớm.\n"
        "CDC tỉnh không cần đoán lệch 812 hay 845 ca — họ cần biết trước 2–4 tuần có vượt ngưỡng không để kịp phun thuốc.\n"
        "Nên tụi em bỏ cách đo RMSE cũ, chuyển sang dự báo xác suất vượt ngưỡng gắn trực tiếp với lead time và chi phí."
    )

    # -------------------------------------------------------------------------
    # SLIDE 3: Objectives & 3 Research Questions (Exactly per user feedback!)
    # -------------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_header_footer(s3, "02 · Mục tiêu & Câu hỏi nghiên cứu",
                      "Ba câu hỏi nghiên cứu gắn chặt bộ thí nghiệm", "3 / 17", TEAL)

    rqs = [
        ("01", "RQ1 · DỰ BÁO SỚM", "Khí hậu có vượt Baseline?",
         "Mô hình khí hậu dự báo vượt ngưỡng trước 1–3 tháng có thắng baseline mùa vụ?",
         "E1 · E2 · E4", TEAL, TEAL_BG, TEAL_BORDER),
        ("02", "RQ2 · CHUYỂN GIAO", "Nước lớn có giúp VN?",
         "Học chuyển giao từ Mỹ Latinh & Thái Lan có cải thiện cho VN và ĐNÁ? Mấy năm thì hết lợi?",
         "E3 (T0–T2)", BLUE, BLUE_BG, BLUE_BORDER),
        ("03", "RQ3 · BIG DATA", "Spark & Kafka tải sao?",
         "Parquet, pruning, broadcast join và streaming đạt tăng tốc và thông lượng bao nhiêu?",
         "S1 – S5", ORANGE, ORANGE_BG, ORANGE_BORDER),
    ]
    for i, (num, tag, qtitle, qdesc, exp_badge, col, bg_c, bd_c) in enumerate(rqs):
        cx = 0.55 + i * 4.14
        add_card(s3, cx, 1.55, 3.95, 4.70, fill_color=WHITE, border_color=BORDER, accent_color=col, accent_side="top")
        add_oval(s3, cx + 0.26, 1.86, 0.58, 0.58, fill_color=col)
        add_textbox(s3, cx + 0.26, 1.86, 0.58, 0.58, num, font_size=16, bold=True, color=WHITE,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin_lr=0, margin_tb=0)
        add_textbox(s3, cx + 0.96, 1.98, 2.75, 0.34, tag, font_size=14, bold=True, color=col, margin_lr=0, margin_tb=0)

        add_textbox(s3, cx + 0.26, 2.72, 3.43, 0.40, qtitle, font_size=16, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
        add_textbox(s3, cx + 0.26, 3.30, 3.43, 1.55, qdesc, font_size=15.5, color=SLATE, margin_lr=0, margin_tb=0, line_spacing=1.26)

        add_pill(s3, cx + 0.26, 5.26, 3.43, 0.46, exp_badge,
                 bg_color=bg_c, border_color=bd_c, text_color=col, font_size=14)

    set_notes(s3,
        "[Nguyễn Quang Lâm · ~45s]\n"
        "Đồ án trả lời 3 câu hỏi gắn với bộ thí nghiệm:\n"
        "RQ1: Khí hậu có thắng baseline mùa vụ không? (E1, E2, E4)\n"
        "RQ2: Học chuyển giao từ Mỹ Latinh và Thái Lan có giúp tỉnh Việt Nam và Đông Nam Á không? (E3)\n"
        "RQ3: Hệ thống Spark và Kafka mở rộng và chịu tải ra sao? (S1–S5)\n"
        "Mời bạn Tấn trình bày phần dữ liệu."
    )

    # -------------------------------------------------------------------------
    # SLIDE 4: Data & Audit E0
    # -------------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_header_footer(s4, "03 · Dữ liệu & Kiểm toán E0",
                      "Dữ liệu mở toàn cầu & Kiểm toán độ phủ E0", "4 / 17", BLUE)

    sources = [
        ("D1 · OpenDengue V1.3.1", "2,83M dòng · 128 nước", BLUE),
        ("D2–D3 · NOAA GHCN-Daily", "~40 GB CSV (1993–2024)", TEAL),
        ("D4 · NASA POWER", "Bù trạm thưa VN + độ ẩm", TEAL),
        ("D5 · geoBoundaries + E0", "64/64 tỉnh VN · 96% phủ · 117 onset", BLUE),
    ]
    for i, (st, sd, sc) in enumerate(sources):
        sy = 1.28 + i * 1.00
        add_card(s4, 0.55, sy, 5.45, 0.86, fill_color=WHITE, border_color=BORDER, accent_color=sc)
        add_textbox(s4, 0.80, sy + 0.10, 5.05, 0.28, st, font_size=14.5, bold=True, color=sc, margin_lr=0, margin_tb=0)
        add_textbox(s4, 0.80, sy + 0.44, 5.05, 0.30, sd, font_size=14, color=NAVY, margin_lr=0, margin_tb=0)

    add_card(s4, 0.55, 5.36, 5.45, 1.38, fill_color=RED_BG, border_color=RED, accent_color=RED)
    add_textbox(s4, 0.80, 5.48, 5.05, 0.30, "▲  GIỚI HẠN QUAN TRỌNG", font_size=14, bold=True, color=RED, margin_lr=0, margin_tb=0)
    add_textbox(s4, 0.80, 5.84, 5.05, 0.78,
                "Dữ liệu cấp tỉnh VN dừng ở năm 2010 → đánh giá hồi cứu (sau 2010 chỉ có toàn quốc).",
                font_size=14, bold=True, color=NAVY, margin_lr=0, margin_tb=0, line_spacing=1.18)

    add_card(s4, 6.22, 1.28, 6.56, 5.46, fill_color=WHITE, border_color=BORDER)
    add_textbox(s4, 6.44, 1.40, 6.12, 0.28, "ĐỘ PHỦ OPENDENGUE THEO NƯỚC × NĂM (E0)",
                font_size=13, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
    add_image_fit(s4, ASSETS / "fig_coverage.png", 6.38, 1.76, 6.24, 4.82)

    set_notes(s4,
        "[Trần Trọng Tấn · ~50s]\n"
        "Tụi em dùng 5 nguồn công khai: OpenDengue 2,83 triệu dòng, GHCN-Daily ~40 GB, NASA POWER bù trạm thưa ở VN và geoBoundaries.\n"
        "Kiểm toán E0 khớp đủ 64/64 tỉnh VN, độ phủ khí hậu 96%, tập test có 117 đợt khởi phát.\n"
        "Điểm cần minh bạch là số liệu cấp tỉnh VN dừng ở 2010, nên mọi đánh giá theo tỉnh là hồi cứu."
    )

    # -------------------------------------------------------------------------
    # SLIDE 5: End-to-End Architecture
    # -------------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_header_footer(s5, "04 · Kiến trúc hệ thống",
                      "Kiến trúc 4 tầng từ dữ liệu thô đến cảnh báo", "5 / 17", BLUE)

    cols = [
        (0.55, 2.55, "1. NGUỒN MỞ", SLATE, LIGHT_SLATE, BORDER),
        (3.40, 3.05, "2. SPARK BATCH", BLUE, BLUE_BG, BLUE_BORDER),
        (6.75, 2.85, "3. MÔ HÌNH", TEAL, TEAL_BG, TEAL_BORDER),
        (9.90, 2.88, "4. STREAMING", ORANGE, ORANGE_BG, ORANGE_BORDER),
    ]
    for cx, cw, ctitle, ccol, cbg, cbd in cols:
        add_card(s5, cx, 1.24, cw, 4.18, fill_color=cbg, border_color=cbd, accent_color=ccol, accent_side="top")
        add_textbox(s5, cx + 0.12, 1.38, cw - 0.24, 0.30, ctitle, font_size=12.5, bold=True, color=ccol,
                    align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)

    def arch_box(x, y, w, h, title, sub="", fill=WHITE, border=BORDER, title_col=NAVY):
        add_rect(s5, x, y, w, h, fill_color=fill, border_color=border, border_pt=0.95, rounded=True)
        add_textbox(s5, x + 0.08, y + 0.08, w - 0.16, 0.28, title, font_size=13, bold=True,
                    color=title_col, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
        add_textbox(s5, x + 0.08, y + 0.36, w - 0.16, h - 0.40, sub, font_size=11.5,
                    color=SLATE, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)

    arch_box(0.73, 1.82, 2.19, 0.72, "OpenDengue", "2,83M dòng")
    arch_box(0.73, 2.68, 2.19, 0.72, "GHCN-Daily", "~40 GB CSV")
    arch_box(0.73, 3.54, 2.19, 0.72, "NASA POWER", "Bù lưới + độ ẩm")
    arch_box(0.73, 4.40, 2.19, 0.72, "geoBoundaries", "Tâm 64 tỉnh VN")

    arch_box(3.58, 1.82, 2.69, 0.72, "Chuẩn hóa & Nhãn", "Theo tháng + kênh dịch", border=BLUE_BORDER, title_col=BLUE)
    arch_box(3.58, 2.68, 2.69, 0.72, "Parquet phân vùng", "Nén 20× theo năm/nước", border=BLUE_BORDER, title_col=BLUE)
    arch_box(3.58, 3.54, 2.69, 0.72, "Ghép KNN–IDW", "k=3 trạm, ≤150 km", border=BLUE_BORDER, title_col=BLUE)
    arch_box(3.58, 4.40, 2.69, 0.74, "Feature Store", "1,03M dòng Parquet", fill=WHITE, border=BLUE, title_col=NAVY)

    arch_box(6.93, 1.82, 2.49, 0.78, "LightGBM & T0–T2", "Nội địa + Chuyển giao", border=TEAL_BORDER, title_col=TEAL)
    arch_box(6.93, 2.74, 2.49, 0.78, "Cổng Val (05–06)", "Chốt ngưỡng & nguồn", fill=ORANGE_BG, border=ORANGE, title_col=ORANGE)
    arch_box(6.93, 3.66, 2.49, 0.78, "Test 1 lần & SHAP", "Đánh giá quyết định", border=TEAL_BORDER, title_col=TEAL)
    arch_box(6.93, 4.56, 2.49, 0.62, "Đóng gói T1", "Xuất sang Streaming", fill=WHITE, border=TEAL, title_col=NAVY)

    arch_box(10.08, 1.82, 2.52, 0.90, "Kafka (KRaft)", "Phát lại ca + thời tiết", border=ORANGE_BORDER, title_col=ORANGE)
    arch_box(10.08, 2.94, 2.52, 1.00, "Spark Streaming", "Chấm điểm thời gian thực", border=ORANGE_BORDER, title_col=ORANGE)
    arch_box(10.08, 4.16, 2.52, 1.02, "Streamlit UI", "5 tab trực quan", fill=WHITE, border=ORANGE, title_col=NAVY)

    add_arrow_right(s5, 3.11, 2.08, 0.28, 0.22, BLUE)
    add_arrow_right(s5, 3.11, 3.36, 0.28, 0.22, BLUE)
    add_arrow_right(s5, 6.46, 2.10, 0.28, 0.22, TEAL)
    add_arrow_right(s5, 6.46, 4.68, 0.28, 0.22, TEAL)
    add_arrow_right(s5, 9.61, 2.16, 0.28, 0.22, ORANGE)
    add_arrow_right(s5, 9.61, 3.32, 0.28, 0.22, ORANGE)

    add_card(s5, 0.55, 5.62, 12.23, 1.10, fill_color=TEAL_BG, border_color=TEAL, accent_color=TEAL)
    add_rich_lines(s5, 0.85, 5.86, 11.6, 0.62, [
        [("★  Dùng chung 1 hàm ", True, TEAL, 15.5), ("build_unit_features()", True, NAVY, 14.5, FONT_MONO),
         (" cho Test · Spark Batch · Streaming → không lệch train–serve", True, TEAL, 15.5)],
    ], space_after=0, valign=MSO_ANCHOR.MIDDLE, margin_lr=0, margin_tb=0)

    set_notes(s5,
        "[Trần Trọng Tấn · ~50s]\n"
        "Hệ thống gồm 4 tầng từ dữ liệu thô, qua Spark batch tạo kho đặc trưng 1,03 triệu dòng, "
        "qua cổng chọn Validation để chốt mô hình, rồi đẩy sang Kafka và Spark Streaming lên giao diện.\n"
        "Điểm kỹ thuật quan trọng nhất là cả 3 nơi (Test, Batch, Streaming) dùng chung 1 hàm build_unit_features() duy nhất nên không bị lệch đặc trưng."
    )

    # -------------------------------------------------------------------------
    # SLIDE 6: Label Definition & Leakage Prevention
    # -------------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_header_footer(s6, "05 · Định nghĩa nhãn & Chống rò rỉ",
                      "Định nghĩa nhãn dịch & Chống rò rỉ tương lai", "6 / 17", TEAL)

    add_card(s6, 0.55, 1.24, 5.95, 2.82, fill_color=WHITE, border_color=BORDER, accent_color=TEAL)
    add_textbox(s6, 0.80, 1.36, 5.45, 0.28, "ENDEMIC CHANNEL & KHỞI PHÁT (ONSET)",
                font_size=12.5, bold=True, color=TEAL, margin_lr=0, margin_tb=0)

    add_rect(s6, 0.80, 1.72, 5.45, 0.90, fill_color=TEAL_BG, border_color=TEAL_BORDER, rounded=True)
    add_textbox(s6, 0.90, 1.76, 5.25, 0.44, "θ = μ + 2σ", font_size=27, bold=True, color=TEAL,
                align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
    add_textbox(s6, 0.90, 2.24, 5.25, 0.28, "z = log(1 + ca) · K = 5 năm trước cùng tháng",
                font_size=12.5, color=NAVY, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)

    add_pill(s6, 0.80, 2.78, 5.45, 0.50, "Vượt ngưỡng:  z > θ  &  ca ≥ 10",
             bg_color=RED_BG, border_color=RED_BORDER, text_color=RED, font_size=14.5)
    add_pill(s6, 0.80, 3.40, 5.45, 0.50, "Khởi phát (onset):  tháng đầu từ 0 → 1",
             bg_color=ORANGE_BG, border_color=ORANGE_BORDER, text_color=ORANGE, font_size=14.5)

    add_card(s6, 6.72, 1.24, 6.06, 2.82, fill_color=WHITE, border_color=BORDER, accent_color=ORANGE)
    add_textbox(s6, 6.98, 1.36, 5.55, 0.28, "CHIA THỜI GIAN & KHÓA CỔNG --FINAL",
                font_size=12.5, bold=True, color=ORANGE, margin_lr=0, margin_tb=0)

    splits = [
        ("TRAIN", "1997–2004", "", BLUE_BG, BLUE, 6.98, 1.78),
        ("VAL", "2005–2006", "chốt τ_h", ORANGE_BG, ORANGE, 8.84, 1.78),
        ("TEST", "2007–2010", "117 onset", RED_BG, RED, 10.70, 1.84),
    ]
    for st, sy_txt, sy_sub, sbg, scol, sx, sw in splits:
        add_rect(s6, sx, 1.76, sw, 1.02, fill_color=sbg, border_color=scol, border_pt=1.2, rounded=True)
        add_textbox(s6, sx + 0.05, 1.82, sw - 0.10, 0.26, st, font_size=12.5, bold=True, color=scol,
                    align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
        add_textbox(s6, sx + 0.05, 2.12 if sy_sub else 2.22, sw - 0.10, 0.30, sy_txt, font_size=14, bold=True, color=NAVY,
                    align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
        if sy_sub:
            add_textbox(s6, sx + 0.05, 2.42, sw - 0.10, 0.26, sy_sub, font_size=12, bold=True, color=scol,
                        align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)

    add_pill(s6, 6.98, 2.98, 5.56, 0.44, "✓  test_no_leakage.py: kiểm tra tự động không rò rỉ",
             bg_color=TEAL_BG, border_color=TEAL_BORDER, text_color=TEAL, font_size=13)
    add_pill(s6, 6.98, 3.50, 5.56, 0.42, "✓  Khóa cổng --final: mở Test đúng 1 lần",
             bg_color=LIGHT_SLATE, border_color=BORDER, text_color=NAVY, font_size=13)

    add_card(s6, 0.55, 4.22, 12.23, 2.60, fill_color=WHITE, border_color=BORDER)
    add_textbox(s6, 0.80, 4.30, 11.7, 0.26, "TIMELINE CHỐNG RÒ RỈ TẠI GỐC DỰ BÁO t (TRỄ BÁO CÁO d = 1 THÁNG)",
                font_size=12.5, bold=True, color=NAVY, margin_lr=0, margin_tb=0)

    axis_y = 5.62
    add_rect(s6, 1.05, axis_y, 11.2, 0.03, fill_color=NAVY)
    ticks = ["t−4", "t−3", "t−2", "t−1", "t (gốc)", "t+1", "t+2", "t+3"]
    tick_xs = [1.45, 2.75, 4.05, 5.35, 6.65, 8.20, 9.60, 11.00]
    for lbl, tx in zip(ticks, tick_xs):
        add_rect(s6, tx, axis_y - 0.08, 0.03, 0.18, fill_color=NAVY)
        is_t = lbl.startswith("t (")
        add_textbox(s6, tx - 0.45, axis_y + 0.10, 0.95, 0.24, lbl, font_size=12,
                    bold=True, color=ORANGE if is_t else NAVY, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)

    add_rect(s6, 1.35, 4.70, 4.08, 0.44, fill_color=BLUE_BG, border_color=BLUE, border_pt=1.0, rounded=True)
    add_textbox(s6, 1.40, 4.73, 3.98, 0.38, "Số ca đã biết (≤ t − 1)", font_size=13, bold=True, color=BLUE,
                align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin_lr=0, margin_tb=0)

    add_rect(s6, 5.48, 4.70, 1.12, 0.44, fill_color=ORANGE_BG, border_color=ORANGE, border_pt=1.0, rounded=True)
    add_textbox(s6, 5.50, 4.71, 1.08, 0.42, "Trễ d = 1\n(chưa biết)", font_size=10.5, bold=True, color=ORANGE,
                align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin_lr=0, margin_tb=0, line_spacing=1.05)

    add_rect(s6, 1.35, 6.02, 5.26, 0.44, fill_color=TEAL_BG, border_color=TEAL, border_pt=1.0, rounded=True)
    add_textbox(s6, 1.40, 6.05, 5.16, 0.38, "Khí hậu đã biết (≤ t, lag 0..3 tháng)",
                font_size=13, bold=True, color=TEAL, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin_lr=0, margin_tb=0)

    add_rect(s6, 6.64, 4.60, 0.05, 1.88, fill_color=ORANGE)
    add_textbox(s6, 6.05, 6.48, 1.25, 0.24, "Gốc dự báo t", font_size=11, bold=True, color=ORANGE,
                align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)

    for h_idx, tx in enumerate([8.20, 9.60, 11.00], start=1):
        add_rect(s6, tx - 0.58, 4.70, 1.18, 0.44, fill_color=RED_BG, border_color=RED, border_pt=1.0, rounded=True)
        add_textbox(s6, tx - 0.56, 4.72, 1.14, 0.40, f"e_(t+{h_idx})  h={h_idx}", font_size=12, bold=True,
                    color=RED, align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin_lr=0, margin_tb=0)
    add_textbox(s6, 7.62, 5.18, 3.96, 0.26, "Nhãn dự báo tương lai (h = 1, 2, 3)",
                font_size=12, bold=True, color=RED, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)

    set_notes(s6,
        "[Vỏ Cẩm Thu · ~55s]\n"
        "Nhãn vượt ngưỡng dùng Endemic Channel (trung bình + 2 độ lệch chuẩn cùng tháng 5 năm trước, tối thiểu 10 ca).\n"
        "Chống rò rỉ theo timeline: tại cuối tháng t với độ trễ d=1, mô hình chỉ thấy ca tới t−1 và thời tiết tới t; kiểm thử tự động và chỉ mở Test 1 lần."
    )

    # -------------------------------------------------------------------------
    # SLIDE 7: Climate Join KNN-IDW & 4 Feature Groups (No dense monospace!)
    # -------------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_header_footer(s7, "06 · Ghép không gian & Kho đặc trưng",
                      "Ghép khí hậu theo không gian & 4 nhóm đặc trưng", "7 / 17", BLUE)

    add_card(s7, 0.55, 1.24, 5.65, 5.50, fill_color=WHITE, border_color=BORDER, accent_color=BLUE)
    add_textbox(s7, 0.80, 1.38, 5.15, 0.28, "GHÉP KHÍ HẬU TRẠM → TỈNH (KNN–IDW)",
                font_size=13, bold=True, color=BLUE, margin_lr=0, margin_tb=0)

    add_rect(s7, 0.80, 1.82, 5.15, 1.36, fill_color=BLUE_BG, border_color=BLUE_BORDER, rounded=True)
    gx0, gy0 = 1.02, 1.98
    cell_sz = 0.32
    for r in range(3):
        for c in range(3):
            add_rect(s7, gx0 + c * (cell_sz + 0.02), gy0 + r * (cell_sz + 0.02), cell_sz, cell_sz,
                     fill_color=ORANGE if (r == 1 and c == 1) else WHITE,
                     border_color=BLUE, border_pt=0.9)
    add_textbox(s7, 2.24, 2.00, 3.55, 0.30, "1. Lưới 2° → nổ 9 ô lân cận", font_size=15, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
    add_textbox(s7, 2.24, 2.38, 3.55, 0.60, "Khoanh vùng trước khi tính khoảng cách, bỏ cross-join toàn cục.", font_size=13.5, color=SLATE, margin_lr=0, margin_tb=0)

    add_arrow_down(s7, 3.26, 3.24, 0.24, 0.22, BLUE)

    add_rect(s7, 0.80, 3.52, 5.15, 1.32, fill_color=LIGHT_SLATE, border_color=BORDER, rounded=True)
    add_textbox(s7, 1.00, 3.66, 4.75, 0.32, "2. KNN–IDW: k = 3 trạm ≤ 150 km", font_size=15, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
    add_textbox(s7, 1.00, 4.04, 4.75, 0.32, "Trọng số w = 1 / max(d, 1 km)²", font_size=14.5, bold=True, color=BLUE, margin_lr=0, margin_tb=0)
    add_textbox(s7, 1.00, 4.40, 4.75, 0.32, "Broadcast bảng trạm–tỉnh khi join trong Spark", font_size=13, color=SLATE, margin_lr=0, margin_tb=0)

    add_arrow_down(s7, 3.26, 4.90, 0.24, 0.22, TEAL)

    add_rect(s7, 0.80, 5.18, 5.15, 1.34, fill_color=TEAL_BG, border_color=TEAL_BORDER, rounded=True)
    add_textbox(s7, 1.00, 5.34, 4.75, 0.32, "3. Bù NASA POWER (nước đích)", font_size=15, bold=True, color=TEAL, margin_lr=0, margin_tb=0)
    add_textbox(s7, 1.00, 5.72, 4.75, 0.64, "Tự bù khi độ phủ < 0,6 và bổ sung biến độ ẩm.", font_size=14, color=NAVY, margin_lr=0, margin_tb=0)

    add_textbox(s7, 6.45, 1.24, 6.3, 0.28, "4 NHÓM ĐẶC TRƯNG (FEATURE STORE 1,03M DÒNG)",
                font_size=13, bold=True, color=TEAL, margin_lr=0, margin_tb=0)

    feat_cards = [
        ("1. Ca bệnh trễ (chuẩn hóa tương đối)", "Tỉnh 50 ca & bang 50.000 ca dùng chung 1 mô hình", TEAL),
        ("2. Khí hậu tháng & Dị thường (lag 0..3)", "Nhiệt độ, mưa, ngày khô hạn, độ ẩm − TB lịch sử", BLUE),
        ("3. Lịch mùa & Địa lý", "Chu kỳ tháng (sin/cos), vĩ độ & bán cầu", ORANGE),
        ("4. Chất lượng dữ liệu khí hậu", "Số trạm, độ phủ ngày & nguồn trạm/lưới", NAVY),
    ]
    for idx, (ft, fsub, fc) in enumerate(feat_cards):
        fy = 1.62 + idx * 1.30
        add_card(s7, 6.45, fy, 6.33, 1.16, fill_color=WHITE, border_color=BORDER, accent_color=fc)
        add_textbox(s7, 6.76, fy + 0.18, 5.80, 0.34, ft, font_size=15.5, bold=True, color=fc, margin_lr=0, margin_tb=0)
        add_textbox(s7, 6.76, fy + 0.60, 5.80, 0.38, fsub, font_size=14, color=NAVY, margin_lr=0, margin_tb=0)

    set_notes(s7,
        "[Nguyễn Quang Lâm · ~50s]\n"
        "Ghép trạm bằng lưới 2 độ nổ 9 ô giúp tránh nhân chéo toàn cục; sau đó nội suy 3 trạm gần nhất trong 150 km và bù NASA POWER khi thiếu.\n"
        "4 nhóm đặc trưng giúp biểu diễn ca bệnh tương đối theo ngưỡng từng tỉnh, là nền tảng để học chuyển giao giữa các nước."
    )

    # -------------------------------------------------------------------------
    # SLIDE 8: Models & Transfer Setup (No noisy bottom banner)
    # -------------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_header_footer(s8, "07 · Thiết lập mô hình",
                      "Thiết lập mô hình nội địa & Học chuyển giao", "8 / 17", TEAL)

    add_card(s8, 0.55, 1.28, 5.75, 5.00, fill_color=WHITE, border_color=BORDER, accent_color=NAVY)
    add_textbox(s8, 0.80, 1.44, 5.25, 0.28, "4 MÔ HÌNH NỘI ĐỊA (3 SEED)",
                font_size=13, bold=True, color=NAVY, margin_lr=0, margin_tb=0)

    ladder = [
        ("B0 · Climatology", "Tần suất vượt ngưỡng cùng tháng", LIGHT_SLATE, SLATE, BORDER),
        ("B1 · Persistence", "Lấy trạng thái tháng trước", LIGHT_SLATE, SLATE, BORDER),
        ("B2 · Logistic L2", "Hồi quy tuyến tính (Spark MLlib)", BLUE_BG, BLUE, BLUE_BORDER),
        ("★ M1 · LightGBM", "GBDT trên dữ liệu đích (chính)", TEAL_BG, TEAL, TEAL),
    ]
    for i, (lt, ld, lbg, lcol, lbd) in enumerate(ladder):
        ly = 1.92 + i * 1.06
        add_rect(s8, 0.80, ly, 5.25, 0.88, fill_color=lbg, border_color=lbd, border_pt=1.0, rounded=True)
        add_textbox(s8, 1.02, ly + 0.12, 4.80, 0.30, lt, font_size=15.5, bold=True, color=lcol, margin_lr=0, margin_tb=0)
        add_textbox(s8, 1.02, ly + 0.48, 4.80, 0.28, ld, font_size=13.5, color=NAVY, margin_lr=0, margin_tb=0)

    add_card(s8, 6.52, 1.28, 6.26, 5.00, fill_color=WHITE, border_color=BORDER, accent_color=TEAL)
    add_textbox(s8, 6.78, 1.44, 5.75, 0.28, "3 NGUỒN  →  3 CHIẾN LƯỢC CHUYỂN GIAO",
                font_size=13, bold=True, color=TEAL, margin_lr=0, margin_tb=0)

    srcs = [
        ("(a) Mỹ Latinh\nBRA, COL, MEX, PER", BLUE_BG, BLUE_BORDER, BLUE),
        ("(b) Hỗn hợp\n(a) + (c)", PURPLE_BG, PURPLE_BORDER, PURPLE),
        ("(c) Châu Á\nThái Lan", TEAL_BG, TEAL_BORDER, TEAL),
    ]
    for i, (stxt, sbg, sbd, scol) in enumerate(srcs):
        sx = 6.78 + i * 1.94
        add_rect(s8, sx, 1.90, 1.84, 0.82, fill_color=sbg, border_color=sbd, border_pt=1.0, rounded=True)
        add_textbox(s8, sx + 0.04, 1.94, 1.76, 0.74, stxt, font_size=12.5, bold=True, color=scol,
                    align=PP_ALIGN.CENTER, valign=MSO_ANCHOR.MIDDLE, margin_lr=0, margin_tb=0)

    add_arrow_down(s8, 9.52, 2.78, 0.24, 0.22, TEAL)

    strats = [
        ("T0 · Zero-shot", "Train nguồn, áp thẳng sang đích", LIGHT_SLATE, SLATE, BORDER),
        ("★ T1 · Fine-tune", "Khởi tạo từ nguồn + tinh chỉnh trên đích", TEAL_BG, TEAL, TEAL),
        ("T2 · Gộp trọng số", "Trộn mẫu nguồn + đích (w = 1)", BLUE_BG, BLUE, BLUE_BORDER),
    ]
    for i, (stt, std, stbg, stcol, stbd) in enumerate(strats):
        sy = 3.08 + i * 1.04
        add_rect(s8, 6.78, sy, 5.74, 0.88, fill_color=stbg, border_color=stbd, border_pt=1.0, rounded=True)
        add_textbox(s8, 7.00, sy + 0.12, 5.30, 0.30, stt, font_size=15.5, bold=True, color=stcol, margin_lr=0, margin_tb=0)
        add_textbox(s8, 7.00, sy + 0.48, 5.30, 0.28, std, font_size=13.5, color=NAVY, margin_lr=0, margin_tb=0)

    add_textbox(s8, 0.55, 6.46, 12.23, 0.32,
                "* Ghi chú (budget.md): Bỏ tùy chọn M2 (GRU) để tập trung kiểm chứng trọn chuỗi Spark – LightGBM – Kafka.",
                font_size=12.5, italic=True, color=MUTED, margin_lr=0, margin_tb=0)

    set_notes(s8,
        "[Vỏ Cẩm Thu · ~50s]\n"
        "Nhóm so sánh LightGBM (M1) với 3 baseline B0, B1, B2; và thử 3 cách chuyển giao T0, T1, T2 từ Mỹ Latinh, hỗn hợp và châu Á.\n"
        "Theo phương án dự phòng, nhóm bỏ mô hình GRU tùy chọn để tập trung kiểm chứng chuỗi Spark–LightGBM–Kafka."
    )

    # -------------------------------------------------------------------------
    # SLIDE 9: RQ1 Results (Clean table without crowded CI column!)
    # -------------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_header_footer(s9, "08 · Kết quả RQ1 (VN Test 2007–2010 · 117 onset)",
                      "RQ1: Mô hình khí hậu vượt xa baseline mùa vụ", "9 / 17", TEAL)

    add_styled_table(
        s9, 0.55, 1.24, 7.80, 3.85,
        headers=["Mô hình", "PR-AUC h=1", "h=2", "h=3", "ROC-AUC", "Brier"],
        rows=[
            ["B0 Climatology", "0,102", "0,102", "0,102", "0,551", "0,088"],
            ["B1 Persistence", "0,234", "0,166", "0,138", "0,633", "0,116"],
            ["B2 Logistic (L2)", "0,436", "0,309", "0,244", "0,776", "0,072"],
            ["M1 LightGBM (đích)", "0,529", "0,390", "0,330", "0,840", "0,067"],
            ["T1 fine-tune (c)", "0,559", "0,440", "0,346", "0,841", "0,066"],
            ["T2 gộp w=1 (a)", "0,597", "0,450", "0,363", "0,864", "0,062"],
        ],
        col_widths=[2.45, 1.35, 0.95, 0.95, 1.15, 0.95],
        alignments=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        font_size=13,
        header_bg=NAVY,
        highlight_rows={3: (BLUE_BG, NAVY, True), 4: (TEAL_BG, TEAL, True), 5: (TEAL_SOFT, TEAL, True)},
        row_height=0.53,
    )

    add_kpi_card(s9, 0.55, 5.36, 3.78, 1.40, "5,2× vs B0",
                 "M1 đạt PR-AUC 0,529 (h=1)", "Thắng mọi baseline ở cả 3 tầm", accent=BLUE)
    add_kpi_card(s9, 4.57, 5.36, 3.78, 1.40, "0,597 / 0,062",
                 "T2 dẫn đầu PR-AUC & Brier", "T1 (nguồn c) đạt 0,559", accent=TEAL, bg=TEAL_BG)

    add_card(s9, 8.58, 1.24, 4.20, 5.52, fill_color=WHITE, border_color=BORDER)
    add_textbox(s9, 8.78, 1.35, 3.80, 0.28, "BẢN ĐỒ NGUY CƠ T1 (09/2010)",
                font_size=12.5, bold=True, color=TEAL, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
    map_pic = add_image_fit(s9, ASSETS / "fig_vn_map.png", 8.74, 1.68, 3.88, 4.44)
    map_pic.crop_top = 0.052
    add_textbox(s9, 8.78, 6.22, 3.80, 0.38, "17/63 tỉnh vượt ngưỡng (viền đen)",
                font_size=12.5, bold=True, color=NAVY, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)

    set_notes(s9,
        "[Vỏ Cẩm Thu · ~55s]\n"
        "Trên tập Test 2007–2010, M1 đạt PR-AUC 0,529 gấp 5,2 lần B0 (0,102), ROC-AUC đạt 0,840.\n"
        "Chuyển giao T1 nâng lên 0,559 và T2 đạt đỉnh 0,597 với Brier thấp nhất 0,062.\n"
        "Bản đồ bên phải tháng 9/2010 khớp chính xác 17 tỉnh vượt ngưỡng ở Nam Bộ và miền Trung."
    )

    # -------------------------------------------------------------------------
    # SLIDE 10: Decision & Cost Evaluation (Compact 5-row table + 3 crisp KPI strips)
    # -------------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    add_header_footer(s10, "09 · Đánh giá theo sự kiện & Chi phí",
                      "Đánh giá theo quyết định & Chi phí phòng dịch", "10 / 17", TEAL)

    add_styled_table(
        s10, 0.55, 1.24, 6.65, 2.72,
        headers=["Mô hình", "Detection", "Lead time", "FA / u-năm", "F1@τ"],
        rows=[
            ["B0 Climatology", "1,000", "3,00", "10,91", "0,166"],
            ["B1 Persistence", "0,299", "0,64", "0,61", "0,426"],
            ["M1 LightGBM", "0,419", "0,88", "0,59", "0,499"],
            ["T1 fine-tune (c)", "0,487", "1,13", "0,56", "0,519"],
            ["T2 gộp w=1 (a)", "0,538", "0,88", "1,06", "0,524"],
        ],
        col_widths=[2.15, 1.15, 1.15, 1.20, 1.00],
        alignments=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        font_size=12.5,
        header_bg=NAVY,
        highlight_rows={0: (RED_BG, RED, False), 3: (TEAL_BG, TEAL, True), 4: (BLUE_BG, NAVY, True)},
        row_height=0.44,
    )

    strips = [
        ("✕  B0 tệ nhất thực tế", "10,91 cảnh báo sai/năm (chi phí 10,87)", RED, RED_BG, RED_BORDER),
        ("✓  T1 cân bằng nhất", "Bắt 48,7% · sớm TB 4,9 tuần · chỉ 0,56 FA", TEAL, TEAL_BG, TEAL_BORDER),
        ("★  T2 tiết kiệm nhất", "Giảm 65% chi phí phòng dịch (tỷ lệ 10:1)", BLUE, BLUE_BG, BLUE_BORDER),
    ]
    for i, (st, sd, sc, sbg, sbd) in enumerate(strips):
        sy = 1.24 + i * 0.94
        add_card(s10, 7.38, sy, 5.40, 0.84, fill_color=sbg, border_color=sbd, accent_color=sc)
        add_textbox(s10, 7.62, sy + 0.11, 4.95, 0.28, st, font_size=14.5, bold=True, color=sc, margin_lr=0, margin_tb=0)
        add_textbox(s10, 7.62, sy + 0.44, 4.95, 0.30, sd, font_size=13.5, color=NAVY, margin_lr=0, margin_tb=0)

    add_card(s10, 0.55, 4.10, 6.02, 2.74, fill_color=WHITE, border_color=BORDER)
    add_textbox(s10, 0.72, 4.16, 5.68, 0.24, "Phân bố Lead time", font_size=12.5, bold=True, color=NAVY, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
    add_image_fit(s10, ASSETS / "fig_leadtime.png", 0.68, 4.42, 5.76, 2.34)

    add_card(s10, 6.76, 4.10, 6.02, 2.74, fill_color=WHITE, border_color=BORDER)
    add_textbox(s10, 6.93, 4.16, 5.68, 0.24, "Đường cong chi phí", font_size=12.5, bold=True, color=NAVY, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
    add_image_fit(s10, ASSETS / "fig_cost_curve.png", 6.89, 4.42, 5.76, 2.34)

    set_notes(s10,
        "[Nguyễn Quang Lâm · ~55s]\n"
        "B0 bắt 100% nhưng gây gần 11 cảnh báo giả/năm nên chi phí tệ nhất (10,87).\n"
        "T1 bắt 48,7% đợt dịch sớm gần 5 tuần (chỉ 0,56 FA), còn T2 giảm 65% chi phí ở tỷ lệ phạt 10:1."
    )

    # -------------------------------------------------------------------------
    # SLIDE 11: RQ2 Transfer Learning & 4 SE Asia Countries
    # -------------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_header_footer(s11, "10 · Kết quả RQ2 (Học chuyển giao & Đông Nam Á)",
                      "RQ2: Học chuyển giao hiệu quả tại VN & Đông Nam Á", "11 / 17", BLUE)

    add_styled_table(
        s11, 0.55, 1.24, 6.35, 3.68,
        headers=["Thiết lập", "Nguồn", "h=1", "h=2", "Δ vs M1"],
        rows=[
            ["T0 zero-shot", "(a) Mỹ Latinh", "0,438", "0,292", "−0,092"],
            ["T0 zero-shot", "(c) Châu Á", "0,528", "0,378", "−0,001"],
            ["T1 fine-tune", "(a) Mỹ Latinh", "0,593", "0,433", "+0,064"],
            ["T1 fine-tune", "(c) Châu Á", "0,559", "0,440", "+0,030"],
            ["T2 gộp w=1", "(a) Mỹ Latinh", "0,597", "0,450", "+0,068"],
            ["T2 gộp w=1", "(b) Hỗn hợp", "0,596", "0,463", "+0,067"],
        ],
        col_widths=[1.65, 1.65, 0.95, 0.95, 1.15],
        alignments=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        font_size=12.5,
        header_bg=NAVY,
        highlight_rows={0: (RED_BG, RED, True), 3: (TEAL_BG, TEAL, True), 4: (BLUE_BG, BLUE, True)},
        row_height=0.49,
    )

    add_card(s11, 7.10, 1.24, 5.68, 3.68, fill_color=WHITE, border_color=BORDER)
    add_textbox(s11, 7.28, 1.32, 5.32, 0.26, "Đường cong hiệu quả dữ liệu (k = 1..8 năm)",
                font_size=12.5, bold=True, color=NAVY, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
    add_image_fit(s11, ASSETS / "fig_e3_curve.png", 7.24, 1.60, 5.40, 2.86)
    add_textbox(s11, 7.28, 4.50, 5.32, 0.30, "★ T1 vượt M1 tại mọi mốc k ≤ 8 năm",
                font_size=12.5, bold=True, color=TEAL, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)

    add_textbox(s11, 0.55, 5.06, 12.2, 0.26, "MỞ RỘNG 4 NƯỚC ĐÔNG NAM Á (PR-AUC h=1: M1 → T1)",
                font_size=12, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
    seasia = [
        ("Campuchia", "0,242 → 0,499", "+0,257", TEAL),
        ("Malaysia", "0,278 → 0,555", "+0,277", TEAL),
        ("Lào", "0,468 → 0,530", "+0,062", BLUE),
        ("Philippines", "0,611 → 0,633", "+0,022", BLUE),
    ]
    for i, (cn, cv, cgain, ccol) in enumerate(seasia):
        kx = 0.55 + i * 3.10
        add_card(s11, kx, 5.36, 2.93, 1.40, fill_color=WHITE, border_color=BORDER, accent_color=ccol, accent_side="top")
        add_textbox(s11, kx + 0.16, 5.48, 2.60, 0.30, cn, font_size=14, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
        add_textbox(s11, kx + 0.16, 5.82, 2.60, 0.40, cv, font_size=19, bold=True, color=ccol, margin_lr=0, margin_tb=0)
        add_textbox(s11, kx + 0.16, 6.28, 2.60, 0.30, f"Tăng {cgain} vs M1", font_size=13, bold=True, color=SLATE, margin_lr=0, margin_tb=0)

    set_notes(s11,
        "[Vỏ Cẩm Thu · ~60s]\n"
        "T0 từ Mỹ Latinh bị negative transfer (−0,092), nhưng tinh chỉnh T1 hoặc gộp T2 lập tức đảo chiều dương (+0,068).\n"
        "Đường cong bên phải: T1 vượt M1 ở mọi mốc 1 đến 8 năm. Thử sang 4 nước Đông Nam Á đều tăng rõ rệt, đặc biệt Campuchia và Malaysia hơn gấp đôi."
    )

    # -------------------------------------------------------------------------
    # SLIDE 12: SHAP & Reporting Delay Sensitivity
    # -------------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_header_footer(s12, "11 · Giải thích mô hình (SHAP) & Độ nhạy",
                      "Giải thích mô hình (SHAP) & Độ nhạy báo cáo", "12 / 17", TEAL)

    add_card(s12, 0.55, 1.24, 6.25, 5.50, fill_color=WHITE, border_color=BORDER)
    add_textbox(s12, 0.78, 1.36, 5.80, 0.28, "TOP 15 ĐẶC TRƯNG SHAP (T1 NGUỒN b, h = 1)",
                font_size=12.5, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
    add_image_fit(s12, ASSETS / "fig_shap.png", 0.70, 1.70, 5.95, 4.90)

    add_card(s12, 7.00, 1.24, 5.78, 2.86, fill_color=WHITE, border_color=BORDER, accent_color=TEAL)
    add_textbox(s12, 7.26, 1.38, 5.30, 0.28, "KHỚP CƠ CHẾ SINH HỌC MUỖI AEDES",
                font_size=13, bold=True, color=TEAL, margin_lr=0, margin_tb=0)
    bio_rows = [
        ("Ngưỡng & ca trễ", "Mùa dịch nền & xu hướng tháng trước dẫn đầu", TEAL, TEAL_BG),
        ("Nhiệt độ ấm (lag 0)", "Đẩy nhanh vòng đời muỗi & thời gian ủ bệnh", ORANGE, ORANGE_BG),
        ("Khô hạn (lag 2)", "Thúc đẩy tích trữ nước sinh hoạt → ổ bọ gậy", BLUE, BLUE_BG),
    ]
    for i, (bt, bd, bc, bbg) in enumerate(bio_rows):
        by = 1.78 + i * 0.74
        add_rect(s12, 7.24, by, 5.32, 0.64, fill_color=bbg, border_color=BORDER, rounded=True)
        add_textbox(s12, 7.42, by + 0.06, 4.96, 0.26, bt, font_size=13.5, bold=True, color=bc, margin_lr=0, margin_tb=0)
        add_textbox(s12, 7.42, by + 0.34, 4.96, 0.24, bd, font_size=12.5, color=NAVY, margin_lr=0, margin_tb=0)

    add_card(s12, 7.00, 4.26, 5.78, 2.48, fill_color=WHITE, border_color=BORDER, accent_color=ORANGE)
    add_textbox(s12, 7.26, 4.38, 5.30, 0.28, "ĐỘ NHẠY ĐỘ TRỄ BÁO CÁO d (VAL h=1)",
                font_size=13, bold=True, color=ORANGE, margin_lr=0, margin_tb=0)

    bars = [
        ("d = 0 tháng", 0.396, "0,396 (+0,085)", TEAL),
        ("d = 1 tháng", 0.312, "0,312 (chuẩn)", BLUE),
        ("d = 2 tháng", 0.179, "0,179 (−0,133)", RED),
    ]
    max_bar_w = 2.55
    for i, (blbl, bval, btxt, bcol) in enumerate(bars):
        by = 4.82 + i * 0.58
        add_textbox(s12, 7.24, by + 0.04, 1.25, 0.32, blbl, font_size=13.5, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
        bw = max_bar_w * (bval / 0.42)
        add_rect(s12, 8.54, by + 0.05, bw, 0.34, fill_color=bcol, border_color=None, rounded=True)
        add_textbox(s12, 8.54 + bw + 0.10, by + 0.04, 1.60, 0.32, btxt, font_size=13, bold=True, color=bcol, margin_lr=0, margin_tb=0)

    set_notes(s12,
        "[Nguyễn Quang Lâm · ~50s]\n"
        "Biểu đồ SHAP khớp chặt sinh học muỗi Aedes: ngoài ngưỡng mùa và ca trễ, nhiệt ấm ở lag 0 và khô hạn trước 2 tháng là tín hiệu khí hậu mạnh nhất.\n"
        "Thanh ngang ở dưới cho thấy báo cáo càng nhanh càng lợi: d=0 tăng +0,085, còn trễ 2 tháng tụt −0,133."
    )

    # -------------------------------------------------------------------------
    # SLIDE 13: RQ3 Big Data Spark & Streaming Kafka
    # -------------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank)
    add_header_footer(s13, "12 · Kết quả RQ3 (Spark Batch & Streaming)",
                      "RQ3: Hiệu năng Spark Batch & Kafka Streaming", "13 / 17", BLUE)

    kpis_s13 = [
        ("20,0×", "Nén Parquet (S1)", "13,67 → 0,683 GB", TEAL),
        ("18,4×", "Truy vấn Pruning (S2)", "79,0 s → 4,3 s (4w)", BLUE),
        ("3,11× / 2,61×", "Speedup 1→4 worker", "S1 & S4 (1,03M dòng)", TEAL),
        ("1.188,6 msg/s", "Trần Streaming (S5)", "64.512 cảnh báo, 0 mất tin", ORANGE),
    ]
    for i, (kv, kl, ks, kc) in enumerate(kpis_s13):
        add_kpi_card(s13, 0.55 + i * 3.10, 1.24, 2.93, 1.24, kv, kl, ks, accent=kc)

    add_card(s13, 0.55, 2.62, 6.00, 4.14, fill_color=WHITE, border_color=BORDER)
    add_textbox(s13, 0.78, 2.74, 5.55, 0.26, "SPEEDUP SPARK BATCH 1 → 4 WORKER",
                font_size=12.5, bold=True, color=NAVY, margin_lr=0, margin_tb=0)
    add_image_fit(s13, ASSETS / "fig_scaling.png", 0.72, 3.04, 5.66, 3.56)

    add_card(s13, 6.75, 2.62, 6.03, 4.14, fill_color=WHITE, border_color=BORDER, accent_color=ORANGE)
    add_textbox(s13, 7.00, 2.74, 5.55, 0.28, "HIỆU NĂNG STREAMING S5",
                font_size=12.5, bold=True, color=ORANGE, margin_lr=0, margin_tb=0)

    add_styled_table(
        s13, 7.00, 3.16, 5.53, 1.98,
        headers=["Mục tiêu", "Đạt được", "p50 (ms)", "p95 (ms)", "Lag (s)"],
        rows=[
            ["200 msg/s", "208,1", "3.637", "5.962", "7,8"],
            ["1.000 msg/s", "495,5", "6.919", "11.389", "13,2"],
            ["5.000 msg/s", "1.188,6", "23.041", "39.636", "48,1"],
        ],
        col_widths=[1.45, 1.02, 1.02, 1.02, 1.02],
        alignments=[PP_ALIGN.CENTER] * 5,
        font_size=12,
        header_bg=NAVY,
        highlight_rows={0: (TEAL_BG, TEAL, True), 2: (ORANGE_BG, NAVY, True)},
        row_height=0.48,
    )

    add_pill(s13, 7.00, 5.44, 5.53, 0.96,
             "✓  200 msg/s xử lý mượt (p50 = 3,6 s)\nĐủ 64.512 cảnh báo, dư tải giám sát thực tế",
             bg_color=TEAL_BG, border_color=TEAL_BORDER, text_color=TEAL, font_size=14)

    set_notes(s13,
        "[Lê Quang Thi · ~60s]\n"
        "Parquet nén 20 lần, pruning nhanh 18,4 lần xuống 4,3 giây; speedup 4 worker đạt 3,11× (S1) và 2,61× (S4).\n"
        "Streaming chạy mượt ở 200 msg/s (p50 = 3,6s) và đạt trần 1.188,6 msg/s không rớt gói."
    )

    # -------------------------------------------------------------------------
    # SLIDE 14: External Benchmark Positioning (Gói A + C)
    # -------------------------------------------------------------------------
    s14_ext = prs.slides.add_slide(blank)
    add_header_footer(s14_ext, "13 · Đối chiếu hệ thống thực tế",
                      "Định vị DengueAlert so với các tổ chức quốc tế", "14 / 17", TEAL)

    add_styled_table(
        s14_ext, 0.55, 1.22, 12.23, 3.45,
        headers=["Hệ thống / Tổ chức", "Phạm vi & Ngưỡng", "ROC-AUC", "Hit rate / Sens", "Lead time / Brier"],
        rows=[
            ["D-MOSS (Hồi cứu, 2021)", "63 tỉnh VN · μ+2σ / p95", "—", "68% / 70% (Acc 73%)", "1–6 tháng · RV+ 76% tỉnh"],
            ["D-MOSS (Vận hành, 2026)", "63 tỉnh VN · 2019+", "0,586–0,851", "Acc đỉnh 83–94%", "Brier 0,161–0,383"],
            ["E-DENGUE (OUCRU/Oxford)", "Huyện ĐBSCL · p95 (h=3)", "—", "66,3% (Spec 89,1%)", "h=3 tháng · Acc 87%"],
            ["WHO-TDR EWARS (2018–22)", "BRA/MYS/MEX/COL · 1–1,5σ", "—", "50–100% (PPV 40–88%)", "3–5 tuần (R/Excel cục bộ)"],
            ["Lowe et al. (LSHTM, 2018)", "Barbados · p75 (DLNM)", "0,90", "90% (FAR 31%, Acc 86%)", "1–5 tháng (theo mùa)"],
            ["DengueAlert (T1 / T2)", "64 tỉnh VN · μ+2σ (07–10)", "0,891 / 0,908*", "86,9% / 88,4% (τ_YJ)", "4,9 tuần · BSS +0,25/+0,29"],
        ],
        col_widths=[2.75, 2.55, 1.50, 2.75, 2.68],
        alignments=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        font_size=11.5,
        header_bg=NAVY,
        highlight_rows={5: (TEAL_BG, TEAL, True)},
        row_height=0.47,
    )

    add_textbox(
        s14_ext, 0.55, 4.68, 12.23, 0.44,
        "*ROC-AUC tại h=1 (TB 3 tầm: 0,841 / 0,864); tại τ_F1: Acc 91,1% / 88,4%, FAR 5,1% / 9,7%. "
        "Lưu ý: đối chiếu bối cảnh (khác giai đoạn, ngưỡng & nguồn khí hậu).",
        font_size=10.5, italic=True, color=MUTED, margin_lr=0, margin_tb=0,
    )

    add_card(s14_ext, 0.55, 5.22, 5.98, 1.54, fill_color=TEAL_BG, border_color=TEAL_BORDER, accent_color=TEAL)
    add_textbox(s14_ext, 0.80, 5.34, 5.50, 0.28, "ĐỊNH VỊ CHỈ SỐ (GÓI A)",
                font_size=13, bold=True, color=TEAL, margin_lr=0, margin_tb=0)
    add_textbox(
        s14_ext, 0.80, 5.68, 5.50, 0.94,
        "ROC-AUC & BSS tương đương vùng vận hành D-MOSS / Lowe; "
        "lead time 4,9 tuần khớp cửa sổ can thiệp 3–5 tuần của WHO EWARS.",
        font_size=13.5, color=NAVY, margin_lr=0, margin_tb=0, line_spacing=1.22,
    )

    add_card(s14_ext, 6.80, 5.22, 5.98, 1.54, fill_color=BLUE_BG, border_color=BLUE_BORDER, accent_color=BLUE)
    add_textbox(s14_ext, 7.05, 5.34, 5.50, 0.28, "LỢI THẾ HẠ TẦNG BIG DATA (GÓI C)",
                font_size=13, bold=True, color=BLUE, margin_lr=0, margin_tb=0)
    add_textbox(
        s14_ext, 7.05, 5.68, 5.50, 0.94,
        "100% dữ liệu mở + Spark/Kafka cho 1.987 đơn vị (nén 20×, 1.188,6 msg/s), "
        "khắc phục nút thắt thu thập khí tượng thủ công của EWARS-R.",
        font_size=13.5, color=NAVY, margin_lr=0, margin_tb=0, line_spacing=1.22,
    )

    set_notes(s14_ext,
        "[Trần Trọng Tấn / Vỏ Cẩm Thu · ~55s]\n"
        "Để trả lời câu hỏi hiệu quả thực tế so với các tổ chức ngoài, nhóm đối chiếu 2 mô hình chính T1/T2 với D-MOSS, E-DENGUE, WHO EWARS và Lowe.\n"
        "ROC-AUC h=1 đạt 0,891–0,908, hit rate tháng 86,9–88,4% ở τ_Youden và lead time ~4,9 tuần khớp vùng vận hành quốc tế, đồng thời lưu ý khác biệt giai đoạn/ngưỡng.\n"
        "Về hạ tầng, Spark + Kafka tự động hóa hoàn toàn dữ liệu mở, giải quyết nút thắt nhập liệu khí tượng thủ công của EWARS-R."
    )

    # -------------------------------------------------------------------------
    # SLIDE 15: Demo Placeholder
    # -------------------------------------------------------------------------
    s14 = prs.slides.add_slide(blank)
    add_header_footer(s14, "14 · Demo hệ thống",
                      "Demo hệ thống cảnh báo thời gian thực", "15 / 17", ORANGE)

    add_rect(s14, 0.55, 1.48, 6.85, 4.05, fill_color=NAVY, border_color=TEAL, border_pt=2.5, rounded=True)
    add_oval(s14, 3.52, 2.66, 0.92, 0.92, fill_color=TEAL, border_color=WHITE, border_pt=2)
    play_tri = s14.shapes.add_shape(MSO_SHAPE.ISOSCELES_TRIANGLE, Inches(3.84), Inches(2.90), Inches(0.36), Inches(0.44))
    play_tri.rotation = 90
    play_tri.fill.solid()
    play_tri.fill.fore_color.rgb = WHITE
    play_tri.line.fill.background()

    add_textbox(s14, 0.85, 3.82, 6.25, 0.38, "PLACEHOLDER VIDEO DEMO (60–90 GIÂY)",
                font_size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
    add_textbox(s14, 0.85, 4.24, 6.25, 0.34, "Streamlit Dashboard (5 tab) · Kafka + Spark",
                font_size=13, color=TEAL_SOFT, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)

    add_pill(s14, 0.55, 5.76, 6.85, 0.72,
             "Kafka KRaft + Spark 3.5 + LightGBM T1 · 64.512 dòng stream",
             bg_color=TEAL_BG, border_color=TEAL_BORDER, text_color=TEAL, font_size=14)

    add_textbox(s14, 7.65, 1.24, 5.10, 0.28, "KỊCH BẢN 5 BƯỚC", font_size=13, bold=True, color=ORANGE, margin_lr=0, margin_tb=0)

    demo_steps = [
        ("1", "docker compose up", "Khởi động Kafka, Spark & UI", True),
        ("2", "Producer phát lại VN", "Đẩy chuỗi 2007–2010 lên Kafka", False),
        ("3", "Bản đồ cảnh báo", "Tỉnh nguy cơ cao đổi màu đỏ", False),
        ("4", "Panel Lead Time", "Xem số tháng báo trước", False),
        ("5", "Panel Thông lượng", "Theo dõi msg/s & độ trễ", False),
    ]
    for i, (num, stitle, sdesc, is_cmd) in enumerate(demo_steps):
        sy = 1.62 + i * 1.04
        add_card(s14, 7.65, sy, 5.13, 0.90, fill_color=WHITE, border_color=BORDER)
        badge_shp = add_oval(s14, 7.84, sy + 0.22, 0.46, 0.46, fill_color=TEAL if i < 3 else ORANGE)
        tf = badge_shp.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = tf.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        r = p.add_run()
        r.text = num
        r.font.name = FONT_MAIN
        r.font.size = Pt(14)
        r.font.bold = True
        r.font.color.rgb = WHITE

        add_textbox(s14, 8.46, sy + 0.14, 4.18, 0.28, stitle,
                    font_size=14.5, bold=True, color=NAVY, font_name=FONT_MONO if is_cmd else FONT_MAIN,
                    margin_lr=0, margin_tb=0)
        add_textbox(s14, 8.46, sy + 0.48, 4.18, 0.30, sdesc,
                    font_size=13, color=SLATE, margin_lr=0, margin_tb=0)

    set_notes(s14,
        "[Lê Quang Thi · ~75s]\n"
        "Trình chiếu video demo 5 bước: docker compose up → producer VN → bản đồ cảnh báo → Lead Time → Thông lượng."
    )

    # -------------------------------------------------------------------------
    # SLIDE 15: Conclusion, Limitations & Future Work
    # -------------------------------------------------------------------------
    s15 = prs.slides.add_slide(blank)
    add_header_footer(s15, "15 · Kết luận, Hạn chế & Hướng phát triển",
                      "Kết luận, Hạn chế & Hướng phát triển", "16 / 17", TEAL)

    add_textbox(s15, 0.55, 1.22, 5.9, 0.28, "TRẢ LỜI 3 CÂU HỎI NGHIÊN CỨU",
                font_size=12.5, bold=True, color=TEAL, margin_lr=0, margin_tb=0)
    ans = [
        ("RQ1 · Dự báo", "Vượt B0 5,2× · giảm 65% chi phí · sớm 4,9 tuần", TEAL, TEAL_BG, TEAL_BORDER),
        ("RQ2 · Transfer", "Xóa âm −0,092 → +0,068 · 4 nước ĐNÁ đều tăng", BLUE, BLUE_BG, BLUE_BORDER),
        ("RQ3 · Big Data", "Parquet nén 20× · nhanh 18,4× · 1.188,6 msg/s", ORANGE, ORANGE_BG, ORANGE_BORDER),
    ]
    for i, (at, a1, ac, abg, abd) in enumerate(ans):
        ay = 1.58 + i * 1.74
        add_card(s15, 0.55, ay, 5.95, 1.54, fill_color=WHITE, border_color=BORDER, accent_color=ac)
        add_pill(s15, 0.80, ay + 0.20, 2.25, 0.34, at, bg_color=abg, border_color=abd, text_color=ac, font_size=13)
        add_textbox(s15, 0.80, ay + 0.72, 5.45, 0.62, a1, font_size=15.5, bold=True, color=NAVY, margin_lr=0, margin_tb=0)

    add_card(s15, 6.75, 1.24, 6.03, 2.66, fill_color=RED_BG, border_color=RED_BORDER, accent_color=RED)
    add_textbox(s15, 7.02, 1.38, 5.50, 0.28, "3 HẠN CHẾ", font_size=13, bold=True, color=RED, margin_lr=0, margin_tb=0)
    add_rich_lines(s15, 7.02, 1.80, 5.50, 1.90, [
        [("1. VN cấp tỉnh dừng 2010 ", True, RED, 15), ("(hồi cứu)", False, NAVY, 15)],
        [("2. 64 tỉnh dự báo độc lập", True, RED, 15)],
        [("3. Brazil phủ 10% GHCN, thiếu rh_mean", True, RED, 15)],
    ], space_after=14, margin_lr=0, margin_tb=0)

    add_card(s15, 6.75, 4.08, 6.03, 2.68, fill_color=TEAL_BG, border_color=TEAL_BORDER, accent_color=TEAL)
    add_textbox(s15, 7.02, 4.22, 5.50, 0.28, "3 HƯỚNG PHÁT TRIỂN", font_size=13, bold=True, color=TEAL, margin_lr=0, margin_tb=0)
    add_rich_lines(s15, 7.02, 4.64, 5.50, 1.90, [
        [("1. ST-GNN / TREA-Net ", True, TEAL, 15), ("nối lan truyền tỉnh", False, NAVY, 15)],
        [("2. Bù ERA5 cho nguồn + chỉ số ENSO", True, TEAL, 15)],
        [("3. Kết nối dữ liệu CDC hậu 2010", True, TEAL, 15)],
    ], space_after=14, margin_lr=0, margin_tb=0)

    set_notes(s15,
        "[Trần Trọng Tấn · ~50s]\n"
        "Tổng kết 3 kết quả chính cho RQ1–RQ3, nêu thẳng 3 hạn chế (dữ liệu 2010, tỉnh độc lập, Brazil thiếu trạm) và 3 hướng mở rộng."
    )

    # -------------------------------------------------------------------------
    # SLIDE 16: Thank You & Q&A
    # -------------------------------------------------------------------------
    s16 = prs.slides.add_slide(blank)
    set_slide_bg(s16, BG)
    add_rect(s16, 0, 0, 0.32, 7.5, fill_color=NAVY)
    add_rect(s16, 0.32, 0, 0.10, 7.5, fill_color=TEAL)

    add_image_fit(s16, LOGO, 6.12, 0.72, 1.10, 1.10)
    add_pill(s16, 5.20, 2.08, 2.95, 0.40, "HỎI & ĐÁP (Q&A)", bg_color=TEAL_BG, border_color=TEAL_BORDER, text_color=TEAL, font_size=14)

    add_textbox(s16, 0.5, 2.66, 12.33, 0.68, "Cảm ơn Thầy và Quý Hội đồng đã lắng nghe!",
                font_size=29, bold=True, color=NAVY, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)
    add_textbox(s16, 1.0, 3.44, 11.33, 0.44,
                "DengueAlert · DS200.G11.CN2.TTNT · Nhóm 5",
                font_size=16, color=SLATE, align=PP_ALIGN.CENTER, margin_lr=0, margin_tb=0)

    add_card(s16, 2.25, 4.30, 8.85, 1.56, fill_color=WHITE, border_color=BORDER, accent_color=TEAL)
    add_rich_lines(s16, 2.60, 4.54, 8.15, 1.10, [
        [("Nhóm 5:  ", True, TEAL, 15),
         ("Trần Trọng Tấn · Lê Quang Thi · Vỏ Cẩm Thu · Nguyễn Quang Lâm", False, NAVY, 14.5)],
        [("GVHD:  ", True, BLUE, 15), ("Thầy Hà Minh Tân", True, NAVY, 15),
         ("   |   TP. Hồ Chí Minh, 12/2026", False, SLATE, 14.5)],
    ], space_after=14, margin_lr=0, margin_tb=0)

    add_textbox(s16, 10.6, 7.02, 2.2, 0.28, "17 / 17", font_size=10, bold=True, color=SLATE,
                align=PP_ALIGN.RIGHT, margin_lr=0, margin_tb=0)

    set_notes(s16,
        "[Lê Quang Thi · ~15s]\n"
        "Cảm ơn Thầy và Quý Hội đồng đã lắng nghe. (Phụ lục Q&A ở Slide 18 và 19)."
    )

    # -------------------------------------------------------------------------
    # SLIDE 17: Backup 1 - Ablation E4 & rh_mean
    # -------------------------------------------------------------------------
    s17 = prs.slides.add_slide(blank)
    add_header_footer(s17, "Phụ lục Q&A 1 · Chi tiết Ablation E4",
                      "Phụ lục 1: Chi tiết Ablation E4 & biến độ ẩm", "Phụ lục 1 / 2", PURPLE)

    add_styled_table(
        s17, 0.55, 1.24, 6.80, 5.00,
        headers=["Biến thể (Val VN)", "h=1", "h=2", "h=3", "Δ (h=1)"],
        rows=[
            ["Đầy đủ (GHCN + POWER, d=1)", "0,312", "0,172", "0,139", "—"],
            ["Bỏ toàn bộ đặc trưng khí hậu", "0,319", "0,158", "0,201", "+0,008"],
            ["Khí hậu: chỉ GHCN", "0,321", "0,203", "0,184", "+0,009"],
            ["Khí hậu: chỉ POWER", "0,323", "0,170", "0,225", "+0,011"],
            ["Độ trễ báo cáo d = 0 tháng", "0,396", "0,249", "0,155", "+0,085"],
            ["Độ trễ báo cáo d = 2 tháng", "0,179", "0,150", "0,129", "−0,133"],
            ["Ngưỡng dịch k_σ = 1,5", "0,339", "0,277", "0,229", "−0,004*"],
            ["Ngưỡng dịch k_σ = 2,0", "0,315", "0,170", "0,150", "+0,003*"],
            ["Ngưỡng dịch k_σ = 2,5", "0,286", "0,219", "0,131", "−0,012*"],
            ["Ngưỡng phân vị 75", "0,740", "0,668", "0,615", "+0,250*"],
        ],
        col_widths=[2.95, 0.90, 0.90, 0.90, 1.15],
        alignments=[PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER, PP_ALIGN.CENTER],
        font_size=11.5,
        header_bg=NAVY,
        highlight_rows={0: (LIGHT_SLATE, NAVY, True), 4: (TEAL_BG, TEAL, True), 5: (RED_BG, RED, True)},
        row_height=0.42,
    )
    add_textbox(s17, 0.55, 6.34, 6.80, 0.44,
                "* Biến thể nhãn đổi tỷ lệ dương nên Δ* = chênh lệch lift (PR-AUC − tỷ lệ dương).",
                font_size=11.5, italic=True, color=MUTED, margin_lr=0, margin_tb=0)

    add_card(s17, 7.55, 1.24, 5.23, 2.64, fill_color=WHITE, border_color=BORDER, accent_color=ORANGE)
    add_textbox(s17, 7.80, 1.36, 4.78, 0.28, "HỎI 1: BỎ KHÍ HẬU NHỈNH +0,008 Ở h=1?",
                font_size=13, bold=True, color=ORANGE, margin_lr=0, margin_tb=0)
    add_rich_lines(s17, 7.80, 1.76, 4.75, 1.98, [
        [("• Val ngắn (35 onset): ", True, NAVY, 14.5), ("tự hồi quy ca chi phối mạnh ở h=1.", False, SLATE, 14.5)],
        [("• Sang h=2 lập tức giảm ", False, SLATE, 14.5), ("(0,172 → 0,158).", True, RED, 14.5)],
    ], space_after=12, margin_lr=0, margin_tb=0)

    add_card(s17, 7.55, 4.06, 5.23, 2.70, fill_color=PURPLE_BG, border_color=PURPLE_BORDER, accent_color=PURPLE)
    add_textbox(s17, 7.80, 4.18, 4.78, 0.28, "HỎI 2: VÌ SAO rh_mean VẮNG Ở SHAP T1?",
                font_size=13, bold=True, color=PURPLE, margin_lr=0, margin_tb=0)
    add_rich_lines(s17, 7.80, 4.58, 4.75, 2.02, [
        [("• Nước nguồn chỉ có GHCN (không tải POWER) → ", False, SLATE, 14),
         ("rh_mean toàn NaN, bị common_columns() lọc khỏi T0–T2.", True, NAVY, 14)],
        [("• Nội địa vẫn giữ độ ẩm: ", False, SLATE, 14), ("Chỉ POWER = 0,323 (h=1).", True, TEAL, 14)],
    ], space_after=12, margin_lr=0, margin_tb=0)

    set_notes(s17, "[Phụ lục Q&A 1]\nDùng khi được hỏi chi tiết Ablation E4 hoặc biến độ ẩm rh_mean.")

    # -------------------------------------------------------------------------
    # SLIDE 18: Backup 2 - E0 10 Countries & Val Gate
    # -------------------------------------------------------------------------
    s18 = prs.slides.add_slide(blank)
    add_header_footer(s18, "Phụ lục Q&A 2 · Bảng kiểm toán E0 & Cổng Val",
                      "Phụ lục 2: Kiểm toán 10 nước & Cổng chọn Val", "Phụ lục 2 / 2", PURPLE)

    add_styled_table(
        s18, 0.55, 1.24, 7.60, 5.45,
        headers=["Nước", "Vai trò", "Năm", "Đơn vị", "Unit-tháng", "Onset", "Phủ KH"],
        rows=[
            ["Việt Nam", "Đích chính", "1994–2010", "64", "9.969", "316", "96%"],
            ["Philippines", "Đích phụ", "1994–2010", "80", "7.438", "402", "83%"],
            ["Campuchia", "Đích phụ", "1998–2010", "24", "2.816", "80", "78%"],
            ["Lào", "Đích phụ", "1998–2010", "18", "2.083", "80", "72%"],
            ["Malaysia", "Đích phụ", "1993–2010", "10", "1.584", "113", "100%"],
            ["Brazil", "Nguồn", "1993–2024", "1.500", "283.727", "9.239", "10%"],
            ["Thái Lan", "Nguồn", "1993–2022", "78", "24.216", "745", "100%"],
            ["Colombia", "Nguồn", "2007–2022", "143", "8.479", "275", "91%"],
            ["Peru", "Nguồn", "2000–2023", "45", "1.953", "94", "74%"],
            ["Mexico", "Nguồn", "2003–2022", "26", "1.261", "66", "51%"],
        ],
        col_widths=[1.45, 1.15, 1.25, 0.85, 1.15, 0.85, 0.90],
        alignments=[PP_ALIGN.LEFT, PP_ALIGN.LEFT, PP_ALIGN.CENTER, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT, PP_ALIGN.RIGHT],
        font_size=11.5,
        header_bg=NAVY,
        highlight_rows={0: (TEAL_BG, TEAL, True), 5: (RED_BG, RED, True), 6: (BLUE_BG, BLUE, False)},
        row_height=0.45,
    )

    add_card(s18, 8.35, 1.24, 4.43, 5.45, fill_color=WHITE, border_color=BORDER, accent_color=ORANGE)
    add_textbox(s18, 8.60, 1.38, 3.95, 0.30, "VÌ SAO CHỐT T1 NGUỒN (c)?",
                font_size=13.5, bold=True, color=ORANGE, margin_lr=0, margin_tb=0)

    add_pill(s18, 8.60, 1.84, 3.95, 0.72,
             "Không nhìn Test để chọn mô hình\nChốt cấu hình trước trên Val 2005–06",
             bg_color=ORANGE_BG, border_color=ORANGE_BORDER, text_color=NAVY, font_size=13)

    add_textbox(s18, 8.60, 2.76, 3.95, 0.30, "TB PR-AUC (h=1..3) trên VAL:",
                font_size=13.5, bold=True, color=NAVY, margin_lr=0, margin_tb=0)

    val_bars = [
        ("✓ (c) Châu Á", "0,2689  (CHỐT)", TEAL, TEAL_BG, TEAL_BORDER),
        ("• (b) Hỗn hợp", "0,2520", SLATE, LIGHT_SLATE, BORDER),
        ("• (a) Mỹ Latinh", "0,2337", SLATE, LIGHT_SLATE, BORDER),
    ]
    for i, (vn, vs, vc, vbg, vbd) in enumerate(val_bars):
        vy = 3.16 + i * 0.66
        add_rect(s18, 8.60, vy, 3.95, 0.56, fill_color=vbg, border_color=vbd, border_pt=1.0, rounded=True)
        add_textbox(s18, 8.76, vy + 0.12, 2.15, 0.32, vn, font_size=13.5, bold=(i == 0), color=vc, margin_lr=0, margin_tb=0)
        add_textbox(s18, 10.75, vy + 0.12, 1.65, 0.32, vs, font_size=13.5, bold=(i == 0), color=vc, align=PP_ALIGN.RIGHT, margin_lr=0, margin_tb=0)

    add_textbox(s18, 8.60, 5.26, 3.95, 1.15,
                "Trên Test, CI 95% của các T1 ([0,46–0,65]) chồng lấn đáng kể.",
                font_size=13, color=SLATE, margin_lr=0, margin_tb=0)

    set_notes(s18, "[Phụ lục Q&A 2]\nDùng khi được hỏi bảng kiểm toán 10 nước E0 hoặc lý do chốt T1 nguồn (c) trên Val.")

    prs.save(str(OUT_PPTX))
    print(f"Saved {OUT_PPTX} with {len(prs.slides)} slides.")


if __name__ == "__main__":
    build()
