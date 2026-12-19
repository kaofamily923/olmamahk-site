#!/usr/bin/env python3
"""
Stamps a subtle, tasteful warm-cream pill watermark ("tofu.olmamahk.com")
onto all 12 talking WhatsApp sticker MP4s (Tofu-01..12.mp4), preserving
audio losslessly (-c:a copy), and rebuilds the 12-sticker ZIP pack.
"""
import shutil
import subprocess
import tempfile
import zipfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE = Path("public/stickers/winter")
CLIPS_DIR = BASE / "Clips"
ZIP_PATH = Path("public/stickers/Tofu-Winter-Stickers.zip")

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]


def load_font(size: int):
    for fp in FONT_CANDIDATES:
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def probe_video_size(mp4_path: Path) -> tuple[int, int]:
    res = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-select_streams", "v:0",
            "-show_entries", "stream=width,height",
            "-of", "csv=s=x:p=0",
            str(mp4_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    w_str, h_str = res.stdout.strip().split("x")
    return int(w_str), int(h_str)


def create_watermark_overlay(width: int, height: int, label: str, out_png: Path):
    """Draw a sleek, subtle bottom-center cream pill badge scaled to the video's exact dimensions."""
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    font_size = max(13, int(round(width * 0.031)))
    font = load_font(font_size)

    bbox = draw.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]

    pad_x = max(12, int(round(width * 0.028)))
    pad_y = max(5, int(round(height * 0.011)))
    pill_w = tw + pad_x * 2
    pill_h = th + pad_y * 2

    margin_bottom = max(8, int(round(height * 0.016)))
    x0 = (width - pill_w) // 2
    y0 = height - pill_h - margin_bottom
    x1 = x0 + pill_w
    y1 = y0 + pill_h
    radius = pill_h // 2

    # Soft cream pill with subtle warm sage border (matches tofu.olmamahk.com palette)
    draw.rounded_rectangle(
        [x0, y0, x1, y1],
        radius=radius,
        fill=(250, 248, 244, 224),
        outline=(212, 224, 209, 235),
        width=max(1, width // 360),
    )

    tx = x0 + pad_x - bbox[0]
    ty = y0 + pad_y - bbox[1]
    draw.text((tx, ty), label, font=font, fill=(70, 53, 41, 235))

    img.save(out_png, "PNG")


def watermark_mp4(mp4_path: Path, label: str):
    w, h = probe_video_size(mp4_path)
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp_dir = Path(tmpdir)
        overlay_png = tmp_dir / "watermark.png"
        out_tmp = tmp_dir / mp4_path.name

        create_watermark_overlay(w, h, label, overlay_png)

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(mp4_path),
                "-i", str(overlay_png),
                "-filter_complex", "[0:v][1:v]overlay=0:0,format=yuv420p[v]",
                "-map", "[v]", "-map", "0:a?",
                "-c:v", "libx264", "-profile:v", "baseline", "-level", "3.0",
                "-crf", "22", "-preset", "medium",
                "-c:a", "copy",
                "-movflags", "+faststart",
                str(out_tmp),
            ],
            check=True,
        )
        shutil.move(str(out_tmp), str(mp4_path))
    print(f"[watermark] Stamped {mp4_path.name} ({w}x{h}) with '{label}' -> {mp4_path.stat().st_size} bytes")


def rebuild_zip():
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for folder in ("Audio", "Clips", "PNG"):
            d = BASE / folder
            for p in sorted(d.glob("Tofu-*")):
                if p.suffix.lower() in (".m4a", ".mp4", ".png"):
                    zf.write(p, f"{folder}/{p.name}")
        readme = BASE / "README.txt"
        if readme.exists():
            zf.write(readme, "README.txt")
    print(f"[watermark] Rebuilt 12-sticker ZIP: {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")


def main():
    for i in range(1, 13):
        sid = f"{i:02d}"
        mp4_path = CLIPS_DIR / f"Tofu-{sid}.mp4"
        if not mp4_path.exists():
            print(f"[watermark] Skipping missing {mp4_path}")
            continue
        label = "tofu.olmamahk.com/stickers" if sid == "10" else "tofu.olmamahk.com"
        watermark_mp4(mp4_path, label)
    rebuild_zip()


if __name__ == "__main__":
    main()
