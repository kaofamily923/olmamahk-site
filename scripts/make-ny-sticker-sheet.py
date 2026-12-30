#!/usr/bin/env python3
"""
Combines all 10 2027 New Year Tofu stickers (NY10 flagship + NY1-NY9)
into a high-res 2000x2500px (4:5 portrait) Threads sticker sheet on pure white (#FFFFFF)
with generous pure-white padding (120px H / 85px V) so iPhone long-press subject-lift
separates every single sticker cleanly without merging neighbors.

Output: public/stickers/tofu_2027_sticker_sheet.png
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

PNG_DIR = Path("public/stickers/newyear/PNG")
OUT_PATH = Path("public/stickers/tofu_2027_sticker_sheet.png")

CANVAS_W = 2000
CANVAS_H = 2500

HEADER_TEXT = "2027 豆腐廣東話貼圖｜長撳即可 Save 落 WhatsApp 🐾"
FOOTER_TEXT = "🔊 想拎識講廣東話有聲版 → tofu.olmamahk.com/stickers"

# 1 + 3 + 3 + 3 symmetrical layout:
# Row 1: Flagship NY10 centered centerpiece
# Rows 2-4: NY1-NY9 in a crisp 3x3 grid
ROWS = [
    ["Tofu-NY10.png"],
    ["Tofu-NY1.png", "Tofu-NY2.png", "Tofu-NY3.png"],
    ["Tofu-NY4.png", "Tofu-NY5.png", "Tofu-NY6.png"],
    ["Tofu-NY7.png", "Tofu-NY8.png", "Tofu-NY9.png"],
]


def find_hk_bold_font() -> str:
    candidates = [
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
        "C:/Windows/Fonts/msjhbd.ttc",
        "/System/Library/Fonts/PingFang.ttc",
    ]
    for fp in candidates:
        if Path(fp).exists():
            return fp
    for root in (Path("/usr/share/fonts"), Path("C:/Windows/Fonts")):
        if root.exists():
            for p in root.rglob("*NotoSans*CJK*"):
                if p.suffix.lower() in (".ttc", ".otf", ".ttf"):
                    return str(p)
    raise FileNotFoundError("No Traditional Chinese Bold font found")


def load_hk_font(size: int) -> ImageFont.FreeTypeFont:
    fp = find_hk_bold_font()
    # Index 3 in NotoSansCJK-*.ttc is Traditional Chinese (Hong Kong)
    if fp.endswith(".ttc") and "NotoSansCJK" in fp:
        try:
            return ImageFont.truetype(fp, size, index=3)
        except Exception:
            pass
    return ImageFont.truetype(fp, size)


def draw_centered_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    y_center: int,
    font: ImageFont.FreeTypeFont,
    color: tuple[int, int, int],
) -> None:
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = (CANVAS_W - tw) // 2 - bbox[0]
    y = y_center - th // 2 - bbox[1]
    draw.text((x, y), text, font=font, fill=color)


def draw_paw_icon(draw: ImageDraw.ImageDraw, cx: int, cy: int, scale: float = 1.0, color=(184, 59, 53)):
    """Draws a crisp mini cat paw icon (replaces 🐾 without missing-emoji tofu boxes)."""
    r = int(12 * scale)
    # Main pad
    draw.ellipse([cx - r, cy - r // 2, cx + r, cy + int(r * 1.15)], fill=color)
    # 4 tiny toe beans
    toes = [(-1.05, -0.85), (-0.38, -1.30), (0.38, -1.30), (1.05, -0.85)]
    tr = max(3, int(5.2 * scale))
    for tx, ty in toes:
        px = cx + int(tx * r)
        py = cy + int(ty * r)
        draw.ellipse([px - tr, py - tr, px + tr, py + tr], fill=color)


def draw_speaker_icon(draw: ImageDraw.ImageDraw, x: int, cy: int, size: int = 34, color=(47, 93, 70)):
    """Draws a crisp mini speaker + sound wave icon (replaces 🔊 cleanly)."""
    # Speaker body + cone
    h2 = size // 2
    draw.polygon(
        [
            (x, cy - h2 // 2),
            (x + size // 4, cy - h2 // 2),
            (x + int(size * 0.52), cy - h2),
            (x + int(size * 0.52), cy + h2),
            (x + size // 4, cy + h2 // 2),
            (x, cy + h2 // 2),
        ],
        fill=color,
    )
    # Two sound wave arcs
    w1 = int(size * 0.30)
    w2 = int(size * 0.50)
    cx = x + int(size * 0.50)
    draw.arc([cx - w1, cy - w1, cx + w1, cy + w1], start=-45, end=45, fill=color, width=4)
    draw.arc([cx - w2, cy - w2, cx + w2, cy + w2], start=-45, end=45, fill=color, width=4)


def main():
    sheet = Image.new("RGB", (CANVAS_W, CANVAS_H), (255, 255, 255))
    draw = ImageDraw.Draw(sheet)

    # Clean Title Header with crisp vector paw icon (y = 108)
    header_font = load_hk_font(56)
    header_clean = "2027 豆腐廣東話貼圖｜長撳即可 Save 落 WhatsApp"
    hb = draw.textbbox((0, 0), header_clean, font=header_font)
    htw, hth = hb[2] - hb[0], hb[3] - hb[1]
    paw_gap = 48
    hx = (CANVAS_W - (htw + paw_gap)) // 2 - hb[0]
    hy = 108 - hth // 2 - hb[1]
    draw.text((hx, hy), header_clean, font=header_font, fill=(70, 53, 41))
    draw_paw_icon(draw, hx + hb[0] + htw + 30, 110, scale=1.45, color=(184, 59, 53))

    # Subtle warm divider line under header (well clear of Row 1 sticker!)
    draw.rounded_rectangle([240, 162, CANVAS_W - 240, 166], radius=2, fill=(238, 224, 214))

    # Sticker grid geometry:
    # 4 rows x 450px + 3 vertical gaps x 85px = 2055px -> y from 212 to 2267
    # 3 cols x 450px + 2 horizontal gaps x 120px = 1590px -> centered with 205px side margins
    sticker_size = 450
    gap_x = 120
    gap_y = 85
    start_y = 212

    for row_idx, filenames in enumerate(ROWS):
        n = len(filenames)
        row_w = n * sticker_size + (n - 1) * gap_x
        start_x = (CANVAS_W - row_w) // 2
        y = start_y + row_idx * (sticker_size + gap_y)

        for col_idx, fname in enumerate(filenames):
            src_path = PNG_DIR / fname
            if not src_path.exists():
                raise FileNotFoundError(f"Missing sticker PNG: {src_path}")

            st = Image.open(src_path).convert("RGBA")
            # Crop tightly to non-transparent pixels so every sticker has uniform visual scale
            bbox = st.getbbox()
            if bbox:
                st = st.crop(bbox)
            st.thumbnail((sticker_size, sticker_size), Image.Resampling.LANCZOS)

            x = start_x + col_idx * (sticker_size + gap_x)
            ox = x + (sticker_size - st.width) // 2
            oy = y + (sticker_size - st.height) // 2
            sheet.paste(st, (ox, oy), st)

    # Subtle Footer Pill with crisp vector speaker icon (y = 2385 — 118px clear below Row 4!)
    footer_font = load_hk_font(42)
    footer_clean = "想拎識講廣東話有聲版 → tofu.olmamahk.com/stickers"
    fb = draw.textbbox((0, 0), footer_clean, font=footer_font)
    ftw = fb[2] - fb[0]
    fth = fb[3] - fb[1]
    icon_w = 50
    pad_x, pad_y = 44, 22
    pw, ph = icon_w + ftw + pad_x * 2, fth + pad_y * 2
    px0 = (CANVAS_W - pw) // 2
    py0 = 2385 - ph // 2
    draw.rounded_rectangle(
        [px0, py0, px0 + pw, py0 + ph],
        radius=ph // 2,
        fill=(246, 250, 246),
        outline=(200, 222, 206),
        width=3,
    )
    draw_speaker_icon(draw, px0 + pad_x, 2385, size=34, color=(47, 93, 70))
    draw.text(
        (px0 + pad_x + icon_w - fb[0], py0 + pad_y - fb[1]),
        footer_clean,
        font=footer_font,
        fill=(47, 93, 70),
    )

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUT_PATH, "PNG", optimize=True)
    print(f"[sheet] Saved {OUT_PATH} ({CANVAS_W}x{CANVAS_H}, {OUT_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
