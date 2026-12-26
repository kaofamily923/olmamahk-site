#!/usr/bin/env python3
"""
Adds subtle, tasteful 2027 Hong Kong Statutory Holiday (勞工假 / 工人姐姐放假)
remarks to the bottom blank line of each month's 備注事宜 box (Pages 2-13)
in Tofu-2027-HK-Holiday-Calendar.pdf using Noto Sans CJK TC, preserving
Eunice's cover (Page 1) and all artwork/notes untouched.
"""
import shutil
import tempfile
from pathlib import Path
import fitz  # PyMuPDF

PDF_PATH = Path("public/downloads/Tofu-2027-HK-Holiday-Calendar.pdf")

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
]

# Page index (1-based: 2=Jan .. 13=Dec) -> concise HK working-mom statutory holiday note
# Verified against Hong Kong Labour Department 2027 Statutory Holidays (15 days)
LABOUR_NOTES = {
    2:  "勞工假(姐姐放假)：1/1 元旦",
    3:  "勞工假：2/6、2/8、2/9（連週日放4日）",
    4:  "勞工假：3/29 復活節週一（3/26-27非勞工假）",
    5:  "勞工假(姐姐放假)：4/5 清明（連週日放2日）",
    6:  "勞工假(姐姐放假)：5/1 勞動節、5/13 佛誕",
    7:  "勞工假(姐姐放假)：6/9 端午節（週三）",
    8:  "勞工假：7/1 香港特別行政區成立紀念日",
    9:  "勞工假(姐姐放假)：本月無額外法定假日",
    10: "勞工假(姐姐放假)：9/16 中秋翌日（週四）",
    11: "勞工假(姐姐放假)：10/1 國慶、10/8 重陽",
    12: "勞工假(姐姐放假)：本月無額外法定假日",
    13: "勞工假：12/22冬節或12/25聖誕(二選一)、12/27",
}


def find_cjk_font() -> str:
    for fp in FONT_CANDIDATES:
        if Path(fp).exists():
            return fp
    # Fallback search in /usr/share/fonts
    for p in Path("/usr/share/fonts").rglob("*NotoSans*CJK*"):
        if p.suffix.lower() in (".ttc", ".otf", ".ttf"):
            return str(p)
    raise FileNotFoundError("No Noto Sans CJK font found")


def fix_july1_holiday_name(doc: fitz.Document, font_path: str) -> None:
    """Replace abbreviated '特區紀念日' on Page 8 (July) with full official
    '香港特別行政區成立紀念日' in both the July 1 red badge and left summary box."""
    page = doc[7]  # 0-based index 7 = Page 8 (July)
    w, h = page.rect.width, page.rect.height
    full_name = "香港特別行政區成立紀念日"

    # Find exact rects & colors of '特區紀念日' from existing text spans
    matches = page.search_for("特區紀念日")
    print(f"[pdf] Found {len(matches)} '特區紀念日' match(es) on Page 8: {matches}")

    # Sample exact background pixel RGB cleanly from a rendered pixmap
    pix = page.get_pixmap(dpi=144)
    scale_x = pix.width / w
    scale_y = pix.height / h

    def sample_rgb(pt_x: float, pt_y: float):
        px = max(0, min(pix.width - 1, int(pt_x * scale_x)))
        py = max(0, min(pix.height - 1, int(pt_y * scale_y)))
        r, g, b = pix.pixel(px, py)[:3]
        return (r / 255.0, g / 255.0, b / 255.0)

    for r in matches:
        if r.x0 > w * 0.5:
            # 1) Inside July 1 date cell: expand red badge neatly across cell width
            pill_bg = sample_rgb(r.x0 + 2, r.y0 + 1)
            # If sampled pixel hit white glyph, fall back to Eunice's warm crimson badge
            if pill_bg[0] > 0.85 and pill_bg[1] > 0.85:
                pill_bg = (0.76, 0.27, 0.25)
            cell_pill = fitz.Rect(r.x0 - 2.2, r.y0 - 1.8, r.x0 + 68.5, r.y1 + 1.8)
            shape = page.new_shape()
            shape.draw_rect(cell_pill)
            shape.finish(color=pill_bg, fill=pill_bg, width=0.2)
            shape.commit()

            # Fit full 12-char official name cleanly inside the red badge
            text_box = fitz.Rect(cell_pill.x0 + 1.5, cell_pill.y0 + 1.6, cell_pill.x1 - 1.5, cell_pill.y1 + 1.0)
            page.insert_textbox(
                text_box,
                full_name,
                fontname="noto_hk",
                fontfile=font_path,
                fontsize=5.2,
                color=(1.0, 1.0, 1.0),
                align=fitz.TEXT_ALIGN_CENTER,
            )
            print(f"[pdf] Patched July 1 cell pill: {cell_pill} bg={pill_bg}")
        else:
            # 2) Left holiday summary box: cover old text + empty space to right edge of card
            bg_col = sample_rgb(r.x1 + 12, (r.y0 + r.y1) / 2)
            cover = fitz.Rect(r.x0 - 1.0, r.y0 - 2.0, w * 0.285, r.y1 + 2.0)
            shape = page.new_shape()
            shape.draw_rect(cover)
            shape.finish(color=bg_col, fill=bg_col, width=0)
            shape.commit()

            text_box = fitz.Rect(r.x0, r.y0 - 0.6, w * 0.285, r.y1 + 3.0)
            page.insert_textbox(
                text_box,
                full_name,
                fontname="noto_hk",
                fontfile=font_path,
                fontsize=7.3,
                color=(0.30, 0.23, 0.19),
                align=fitz.TEXT_ALIGN_LEFT,
            )
            print(f"[pdf] Patched July 1 left summary: {cover} bg={bg_col}")


def main():
    font_path = find_cjk_font()
    print(f"[pdf] Using CJK font: {font_path}")

    doc = fitz.open(str(PDF_PATH))
    print(f"[pdf] Opened {PDF_PATH} ({len(doc)} pages)")

    fix_july1_holiday_name(doc, font_path)

    for page_num, note in LABOUR_NOTES.items():
        page = doc[page_num - 1]
        rect = page.rect  # A4 landscape ~842 x 595 pt
        w, h = rect.width, rect.height

        # Clean pill box sitting neatly on the bottom blank line of 備注事宜 (left column)
        # Left card inner bounds: x from ~3.8% to ~28.8%, bottom ruled area around y ~87.8% to 91.8%
        box = fitz.Rect(w * 0.036, h * 0.876, w * 0.289, h * 0.918)

        # Draw soft sage pill background matching the calendar's botanical palette
        shape = page.new_shape()
        shape.draw_rect(box)
        shape.finish(color=(0.76, 0.85, 0.78), fill=(0.93, 0.96, 0.93), width=0.7)
        shape.commit()

        # Fit text crisply & vertically centered inside the sage pill
        text_rect = fitz.Rect(box.x0 + 6, box.y0 + 7.5, box.x1 - 5, box.y1 - 2)
        fontsize = 7.6 if len(note) <= 22 else 6.8
        page.insert_textbox(
            text_rect,
            note,
            fontname="noto_hk",
            fontfile=font_path,
            fontsize=fontsize,
            color=(0.18, 0.36, 0.27),
            align=fitz.TEXT_ALIGN_LEFT,
        )
        print(f"[pdf] Page {page_num:02d}: stamped '{note}' ({w:.0f}x{h:.0f})")

    # Subset embedded CJK font to only stamped glyphs so PDF stays ~7.6 MB for fast mobile downloads
    doc.subset_fonts()

    with tempfile.TemporaryDirectory() as tmpdir:
        out_tmp = Path(tmpdir) / PDF_PATH.name
        doc.save(str(out_tmp), garbage=4, deflate=True)
        doc.close()
        shutil.move(str(out_tmp), str(PDF_PATH))

    print(f"[pdf] Saved updated PDF: {PDF_PATH} ({PDF_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
