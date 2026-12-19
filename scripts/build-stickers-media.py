#!/usr/bin/env python3
"""
Builds transparent PNGs, Hong Kong Cantonese neural M4A voiceovers (Microsoft zh-HK-HiuMaanNeural),
3-second square WhatsApp talking MP4 clips, and a refreshed 12-sticker ZIP pack for Tofu-07..12.
"""
import asyncio
import os
import subprocess
import zipfile
from collections import deque
from pathlib import Path
from PIL import Image
import edge_tts

BASE = Path("public/stickers/winter")
RAW_DIR = BASE / "Raw"
PNG_DIR = BASE / "PNG"
AUDIO_DIR = BASE / "Audio"
CLIPS_DIR = BASE / "Clips"
ZIP_PATH = Path("public/stickers/Tofu-Winter-Stickers.zip")

STICKERS = [
    ("07", "聖誕放假啦！唔好搵我呀！"),
    ("08", "好凍呀！凍到變豆腐喇！"),
    ("09", "Merry Christ Meow！祝你聖誕快樂！"),
    ("10", "喂！偷我圖？自己上網免費拎啦！"),
    ("11", "聖誕快樂！送你一隻暖笠笠嘅豆腐！"),
    ("12", "冬至大過年，唔理咁多，食咗先算！"),
]

VOICE = "zh-HK-HiuMaanNeural"


def make_transparent_png(src_jpg: Path, dst_png: Path):
    """Resize to 512x512 and flood-fill remove outer white background outside the die-cut outline."""
    img = Image.open(src_jpg).convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
    px = img.load()
    w, h = img.size
    visited = [[False] * h for _ in range(w)]
    q = deque()

    def is_bg_white(r, g, b):
        return r >= 242 and g >= 242 and b >= 242

    # Seed from all 4 border edges so inner white fur & white die-cut border stay 100% intact
    for x in range(w):
        for y in (0, h - 1):
            r, g, b, a = px[x, y]
            if is_bg_white(r, g, b):
                visited[x][y] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not visited[x][y]:
                r, g, b, a = px[x, y]
                if is_bg_white(r, g, b):
                    visited[x][y] = True
                    q.append((x, y))

    while q:
        cx, cy = q.popleft()
        px[cx, cy] = (255, 255, 255, 0)
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[nx][ny]:
                r, g, b, a = px[nx, ny]
                if is_bg_white(r, g, b):
                    visited[nx][ny] = True
                    q.append((nx, ny))

    img.save(dst_png, "PNG", optimize=True)


async def generate_cantonese_audio(sid: str, spoken_text: str):
    tmp_mp3 = AUDIO_DIR / f"Tofu-{sid}.tmp.mp3"
    out_m4a = AUDIO_DIR / f"Tofu-{sid}.m4a"
    comm = edge_tts.Communicate(spoken_text, voice=VOICE, rate="+6%", pitch="+6Hz")
    await comm.save(str(tmp_mp3))

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(tmp_mp3),
            "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "1",
            str(out_m4a),
        ],
        check=True,
    )
    tmp_mp3.unlink(missing_ok=True)
    return out_m4a


def create_talking_mp4(png_path: Path, m4a_path: Path, out_mp4: Path):
    """Compose a WhatsApp-friendly 512x512 warm-cream talking sticker MP4 with gentle playful bounce."""
    # Probe audio duration and pad slightly (minimum 2.6s, max 5.0s)
    probe = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(m4a_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    dur = max(2.6, min(5.0, float(probe.stdout.strip()) + 0.45))

    # Composite transparent sticker on warm cream (#FAF8F4) with gentle vertical bounce
    filter_complex = (
        f"color=c=0xFAF8F4:s=512x512:r=24:d={dur:.2f}[bg];"
        "[1:v]scale=456:456:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2+sin(t*7)*8:shortest=1,format=yuv420p[v]"
    )

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-f", "lavfi", "-i", f"color=c=0xFAF8F4:s=512x512:r=24:d={dur:.2f}",
            "-loop", "1", "-i", str(png_path),
            "-i", str(m4a_path),
            "-filter_complex", filter_complex,
            "-map", "[v]", "-map", "2:a",
            "-c:v", "libx264", "-profile:v", "baseline", "-level", "3.0",
            "-crf", "23", "-preset", "medium",
            "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "1",
            "-movflags", "+faststart",
            "-t", f"{dur:.2f}",
            str(out_mp4),
        ],
        check=True,
    )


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


async def main():
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)

    for sid, line in STICKERS:
        raw_jpg = RAW_DIR / f"Tofu-{sid}.jpg"
        dst_png = PNG_DIR / f"Tofu-{sid}.png"
        dst_mp4 = CLIPS_DIR / f"Tofu-{sid}.mp4"
        print(f"[build] Processing Tofu-{sid}: {line}")
        make_transparent_png(raw_jpg, dst_png)
        m4a_path = await generate_cantonese_audio(sid, line)
        create_talking_mp4(dst_png, m4a_path, dst_mp4)
        print(f"[build] Done Tofu-{sid} -> {dst_png.stat().st_size}B PNG, {m4a_path.stat().st_size}B M4A, {dst_mp4.stat().st_size}B MP4")

    rebuild_zip()
    print(f"[build] Rebuilt 12-sticker ZIP: {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    asyncio.run(main())
