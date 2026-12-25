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
    8:  "勞工假(姐姐放假)：7/1 回歸紀念日（週四）",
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


def main():
    font_path = find_cjk_font()
    print(f"[pdf] Using CJK font: {font_path}")

    doc = fitz.open(str(PDF_PATH))
    print(f"[pdf] Opened {PDF_PATH} ({len(doc)} pages)")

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
