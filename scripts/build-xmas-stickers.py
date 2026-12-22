#!/usr/bin/env python3
"""
Builds Christmas Wave 2 Tofu talking WhatsApp stickers (X1-X6):
- Transparent 512x512 PNGs from Raw artworks
- Humorous pitched-up Hong Kong Cantonese (macOS zh_HK Sinji) voiceovers
  with custom cartoon intro/outro SFX (jingle bells, shock slide, boing pop, etc.)
- 512x512 bouncy square MP4 clips WITH warm-cream 'tofu.olmamahk.com' watermark pill
- Complete 9-sticker Christmas ZIP pack (X1-X6 + Winter #03, #07, #11)
"""
import math
import struct
import subprocess
import tempfile
import wave
import zipfile
from collections import deque
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

XMAS_BASE = Path("public/stickers/christmas")
RAW_DIR = XMAS_BASE / "Raw"
PNG_DIR = XMAS_BASE / "PNG"
AUDIO_DIR = XMAS_BASE / "Audio"
CLIPS_DIR = XMAS_BASE / "Clips"

WINTER_BASE = Path("public/stickers/winter")
ZIP_PATH = Path("public/stickers/Tofu-Christmas-Stickers.zip")

# (id, spoken Cantonese line, pitch_ratio, intro_sfx, outro_sfx)
XMAS_STICKERS = [
    ("X1", "聖誕快樂呀！祝你有食、有瞓、有錢剩！", 1.26, "xmas_jingle", "cute_meow_sparkle"),
    ("X2", "叮叮噹！叮叮噹！收工鐘響啦！平安夜早走先！", 1.25, "jingle_bell_shake", "boing_pop"),
    ("X3", "今年有冇乖呀？其實個聖誕老人，係媽媽我呀！", 1.24, "cheeky_tiptoe", "double_pop"),
    ("X4", "多謝份禮物呀！份禮物你要啦，個紙箱留俾我！", 1.25, "gift_pop", "boing_pop"),
    ("X5", "吓？聖誕交換禮物，今年又抽中隻杯？！", 1.23, "shock_slide", "wobble_boop"),
    ("X6", "我淨係食一啖咋嘛，大啖啲囉！聽日先減肥！", 1.24, "foodie_bloop", "boing_pop"),
    ("X7", "我有約㗎！約咗我張床囉！唔好嘈我！", 1.25, "cozy_pop", "boing_pop"),
    ("X8", "我帶咗嘢嚟呀！帶咗把口嚟食嘢囉！", 1.26, "foodie_bloop", "double_pop"),
]

# Only regenerate changed/new IDs when existing files are already present (X1 refined meow + X7-X8 new)
FORCE_REBUILD_IDS = {"X1", "X7", "X8"}

# Existing comedy classics bundled into the 12-sticker Christmas Comedy ZIP (#07 & #11 dropped!)
EXISTING_XMAS_IDS = ["02", "03", "04", "10"]

SAMPLE_RATE = 44100

FONT_CANDIDATES = [
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
]


def load_font(size: int):
    for fp in FONT_CANDIDATES:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                continue
    return ImageFont.load_default()


def write_wav(path: Path, samples: list[float]):
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            clamped = max(-0.98, min(0.98, s))
            frames += struct.pack("<h", int(clamped * 32767))
        wf.writeframes(bytes(frames))


def synth_note(freq_start: float, freq_end: float, dur: float, amp: float = 0.45, harmonic: float = 0.25) -> list[float]:
    n = int(SAMPLE_RATE * dur)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        prog = i / max(1, n - 1)
        freq = freq_start + (freq_end - freq_start) * prog
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        attack = min(1.0, t / 0.008)
        decay = math.exp(-4.2 * prog)
        val = (math.sin(phase) + harmonic * math.sin(2.0 * phase)) * amp * attack * decay
        out.append(val)
    return out


def synth_bell_chime(freq: float, dur: float, amp: float = 0.42) -> list[float]:
    """Metallic sleigh/hand-bell shimmer using inharmonic overtones."""
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        prog = i / max(1, n - 1)
        attack = min(1.0, t / 0.004)
        decay = math.exp(-5.0 * prog)
        val = (
            math.sin(2.0 * math.pi * freq * t)
            + 0.45 * math.sin(2.0 * math.pi * freq * 2.01 * t)
            + 0.25 * math.sin(2.0 * math.pi * freq * 2.76 * t)
        ) * amp * attack * decay
        out.append(val)
    return out


def synth_kitten_meow(dur: float = 0.44, amp: float = 0.56) -> list[float]:
    """Expressive, cute kitten 'meee-oww~' contour using vocal-style pitch glide & soft harmonics."""
    n = int(SAMPLE_RATE * dur)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        p = i / max(1, n - 1)
        # Pitch curve: quick sweet rise 620->1120Hz ('mee-'), peak hold, gentle fall 1120->590Hz ('-oww~')
        if p < 0.28:
            u = p / 0.28
            f0 = 620.0 + (1120.0 - 620.0) * math.sin(u * math.pi * 0.5)
        elif p < 0.52:
            u = (p - 0.28) / 0.24
            f0 = 1120.0 - 60.0 * u
        else:
            u = (p - 0.52) / 0.48
            f0 = 1060.0 - (1060.0 - 590.0) * (u ** 1.35)
        # Tiny natural kitten vibrato
        f0 += 14.0 * math.sin(2.0 * math.pi * 16.0 * t)
        phase += 2.0 * math.pi * f0 / SAMPLE_RATE

        # Nasal-to-open vowel timbre shift ('m' -> 'ee' -> 'ow')
        h2 = 0.52 * (0.4 + 0.6 * math.sin(p * math.pi))
        h3 = 0.28 * (1.0 - 0.55 * p)
        h4 = 0.14 * max(0.0, math.sin(p * math.pi))
        raw = (
            math.sin(phase)
            + h2 * math.sin(2.0 * phase)
            + h3 * math.sin(3.0 * phase)
            + h4 * math.sin(4.0 * phase)
        ) / (1.0 + h2 + h3 + h4)

        attack = min(1.0, p / 0.12)
        release = 1.0 if p < 0.72 else max(0.0, (1.0 - p) / 0.28)
        env = attack * (release ** 1.4)
        out.append(raw * amp * env)
    return out


def synth_silence(dur: float) -> list[float]:
    return [0.0] * int(SAMPLE_RATE * dur)


def make_sfx(kind: str, out_wav: Path):
    if kind == "xmas_jingle":
        # Cheerful E-E-E sleigh bell jingle!
        s = (
            synth_bell_chime(1318, 0.09, 0.36)
            + synth_bell_chime(1318, 0.09, 0.38)
            + synth_bell_chime(1568, 0.16, 0.42)
        )
    elif kind == "jingle_bell_shake":
        # Rapid excited hand-bell shake for "叮叮噹，收工鐘！"
        s = (
            synth_bell_chime(1568, 0.065, 0.38)
            + synth_bell_chime(1976, 0.065, 0.38)
            + synth_bell_chime(1568, 0.065, 0.40)
            + synth_bell_chime(2093, 0.14, 0.44)
        )
    elif kind == "cheeky_tiptoe":
        # Playful tiptoe plucks for secret Mom Santa
        s = (
            synth_note(523, 540, 0.07, 0.42, 0.15)
            + synth_silence(0.03)
            + synth_note(659, 680, 0.07, 0.44, 0.15)
            + synth_silence(0.03)
            + synth_note(784, 988, 0.11, 0.46, 0.15)
        )
    elif kind == "gift_pop":
        s = synth_note(260, 760, 0.09, 0.52, 0.12) + synth_note(1046, 1568, 0.15, 0.44)
    elif kind == "shock_slide":
        # Dramatic cartoon "WHAT?!" rising-to-falling jaw-drop whistle
        s = synth_note(420, 1380, 0.11, 0.48, 0.15) + synth_note(1200, 320, 0.14, 0.46, 0.12)
    elif kind == "foodie_bloop":
        s = synth_note(420, 860, 0.10, 0.48) + synth_note(880, 1220, 0.13, 0.45)
    elif kind == "cozy_pop":
        s = synth_note(380, 620, 0.10, 0.44) + synth_note(620, 960, 0.13, 0.45)
    elif kind == "whoosh_toss":
        s = synth_note(280, 1140, 0.14, 0.48, 0.14) + synth_note(980, 1480, 0.10, 0.42, 0.18)
    elif kind == "cute_meow_sparkle":
        s = synth_silence(0.06) + synth_kitten_meow(0.46, 0.58) + synth_silence(0.03) + synth_bell_chime(2093, 0.18, 0.34)
    elif kind == "boing_pop":
        s = (
            synth_silence(0.04)
            + synth_note(320, 940, 0.11, 0.55, 0.12)
            + synth_note(620, 480, 0.08, 0.32)
            + synth_note(480, 780, 0.12, 0.36)
        )
    elif kind == "wobble_boop":
        # Sad-funny wah-wah for getting ANOTHER mug!
        s = (
            synth_silence(0.04)
            + synth_note(660, 460, 0.13, 0.46, 0.18)
            + synth_note(440, 290, 0.19, 0.48, 0.18)
        )
    elif kind == "sparkle_end":
        s = synth_silence(0.04) + synth_bell_chime(1318, 0.10, 0.36) + synth_bell_chime(2093, 0.22, 0.42)
    elif kind == "double_pop":
        s = (
            synth_silence(0.03)
            + synth_note(380, 960, 0.09, 0.52)
            + synth_silence(0.04)
            + synth_note(520, 1260, 0.11, 0.52)
        )
    else:
        s = synth_note(520, 1040, 0.14, 0.45)
    write_wav(out_wav, s)


def detect_cantonese_voice() -> str:
    res = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, check=True)
    for line in res.stdout.splitlines():
        if "zh_HK" in line or "Sinji" in line:
            voice_name = line.split()[0].strip()
            print(f"[tts] Selected macOS Hong Kong Cantonese voice: {voice_name}")
            return voice_name
    raise RuntimeError("No zh_HK Cantonese voice found in `say -v ?`")


def make_transparent_png(src_img: Path, dst_png: Path):
    img = Image.open(src_img).convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
    px = img.load()
    w, h = img.size
    visited = [[False] * h for _ in range(w)]
    q = deque()

    def is_bg_white(r, g, b):
        return r >= 240 and g >= 240 and b >= 240

    for x in range(w):
        for y in (0, h - 1):
            r, g, b, _ = px[x, y]
            if is_bg_white(r, g, b):
                visited[x][y] = True
                q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            if not visited[x][y]:
                r, g, b, _ = px[x, y]
                if is_bg_white(r, g, b):
                    visited[x][y] = True
                    q.append((x, y))

    while q:
        cx, cy = q.popleft()
        px[cx, cy] = (255, 255, 255, 0)
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < w and 0 <= ny < h and not visited[nx][ny]:
                r, g, b, _ = px[nx, ny]
                if is_bg_white(r, g, b):
                    visited[nx][ny] = True
                    q.append((nx, ny))

    img.save(dst_png, "PNG", optimize=True)


def create_watermark_overlay(width: int, height: int, label: str, out_png: Path):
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


def generate_base_cantonese_tts(spoken_text: str, out_file: Path):
    """Generate lively Hong Kong Cantonese speech via edge-tts (Ubuntu/Linux) or macOS say."""
    import shutil
    if shutil.which("edge-tts"):
        for voice_id in ("zh-HK-HiuGaaiNeural", "zh-HK-HiuMaanNeural"):
            try:
                subprocess.run(
                    [
                        "edge-tts",
                        "--voice", voice_id,
                        "--rate=+10%",
                        "--pitch=+12Hz",
                        "--text", spoken_text,
                        "--write-media", str(out_file),
                    ],
                    check=True,
                )
                print(f"[tts] Generated HK Cantonese via edge-tts ({voice_id})")
                return
            except subprocess.CalledProcessError:
                continue
        raise RuntimeError("edge-tts failed for all zh-HK voices")

    voice = detect_cantonese_voice()
    subprocess.run(
        ["say", "-v", voice, "-r", "210", "-o", str(out_file), spoken_text],
        check=True,
    )


def generate_fun_tofu_audio(sid: str, spoken_text: str, pitch_ratio: float, intro_kind: str, outro_kind: str) -> Path:
    import shutil
    ext = ".mp3" if shutil.which("edge-tts") else ".aiff"
    tmp_raw = AUDIO_DIR / f"Tofu-{sid}.raw{ext}"
    tmp_voice = AUDIO_DIR / f"Tofu-{sid}.voice.wav"
    tmp_intro = AUDIO_DIR / f"Tofu-{sid}.intro.wav"
    tmp_outro = AUDIO_DIR / f"Tofu-{sid}.outro.wav"
    out_m4a = AUDIO_DIR / f"Tofu-{sid}.m4a"

    generate_base_cantonese_tts(spoken_text, tmp_raw)

    # Slightly gentler pitch shift when using bright neural voice so it stays crisp & funny
    eff_pitch = round(pitch_ratio * 0.93, 3) if ext == ".mp3" else pitch_ratio
    tempo_comp = round(1.0 / eff_pitch * 1.07, 3)
    voice_filter = (
        f"aresample=44100,"
        f"asetrate={int(44100 * eff_pitch)},"
        f"aresample=44100,"
        f"atempo={tempo_comp},"
        f"equalizer=f=3200:t=q:w=1.4:g=3.0,"
        f"silenceremove=start_periods=1:start_threshold=-40dB:stop_periods=-1:stop_duration=0.10:stop_threshold=-40dB,"
        f"loudnorm=I=-15:TP=-1.5:LRA=9"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(tmp_raw), "-af", voice_filter, "-ar", "44100", "-ac", "1", str(tmp_voice)],
        check=True,
    )

    make_sfx(intro_kind, tmp_intro)
    make_sfx(outro_kind, tmp_outro)

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(tmp_intro),
            "-i", str(tmp_voice),
            "-i", str(tmp_outro),
            "-filter_complex", "[0:a][1:a][2:a]concat=n=3:v=0:a=1,loudnorm=I=-15:TP=-1.5:LRA=9[a]",
            "-map", "[a]",
            "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "1",
            str(out_m4a),
        ],
        check=True,
    )

    for f in (tmp_raw, tmp_voice, tmp_intro, tmp_outro):
        f.unlink(missing_ok=True)
    return out_m4a


def create_watermarked_talking_mp4(png_path: Path, m4a_path: Path, out_mp4: Path):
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
    dur = max(2.6, min(5.2, float(probe.stdout.strip()) + 0.30))

    with tempfile.TemporaryDirectory() as tmpdir:
        wm_png = Path(tmpdir) / "watermark.png"
        create_watermark_overlay(512, 512, "tofu.olmamahk.com", wm_png)

        # Slightly higher vertical anchor so sticker never overlaps bottom watermark pill
        filter_complex = (
            f"color=c=0xFAF8F4:s=512x512:r=24:d={dur:.2f}[bg];"
            "[1:v]scale=446:446:force_original_aspect_ratio=decrease[fg];"
            "[bg][fg]overlay=(W-w)/2:(H-h)/2-10+sin(t*9)*9:shortest=1[anim];"
            "[anim][3:v]overlay=0:0,format=yuv420p[v]"
        )

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-f", "lavfi", "-i", f"color=c=0xFAF8F4:s=512x512:r=24:d={dur:.2f}",
                "-loop", "1", "-i", str(png_path),
                "-i", str(m4a_path),
                "-i", str(wm_png),
                "-filter_complex", filter_complex,
                "-map", "[v]", "-map", "2:a",
                "-c:v", "libx264", "-profile:v", "baseline", "-level", "3.0",
                "-crf", "22", "-preset", "medium",
                "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "1",
                "-movflags", "+faststart",
                "-t", f"{dur:.2f}",
                str(out_mp4),
            ],
            check=True,
        )


def rebuild_christmas_zip():
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for folder in ("Audio", "Clips", "PNG"):
            d = XMAS_BASE / folder
            for p in sorted(d.glob("Tofu-X*")):
                if p.suffix.lower() in (".m4a", ".mp4", ".png"):
                    zf.write(p, f"{folder}/{p.name}")
            # Bundle existing 3 Christmas stickers (#03, #07, #11)
            for eid in EXISTING_XMAS_IDS:
                ext = ".m4a" if folder == "Audio" else ".mp4" if folder == "Clips" else ".png"
                ep = WINTER_BASE / folder / f"Tofu-{eid}{ext}"
                if ep.exists():
                    zf.write(ep, f"{folder}/{ep.name}")
        readme_text = (
            "《豆腐陪你過聖誕》12 款搞笑廣東話有聲 WhatsApp Sticker 完整素材包\n"
            "來源：https://tofu.olmamahk.com/stickers/\n\n"
            "點樣變做 WhatsApp 有聲 Sticker：\n"
            "1. 將 Clips 資料夾內嘅 MP4 儲存到手機相簿。\n"
            "2. 打開任何 WhatsApp 對話 → 貼圖 → 建立貼圖 → 揀返條 MP4。\n"
            "3. 撳左上角喇叭圖示開聲 → 傳送！（提屋企人同同事撳 🔊 聽搞笑對白！）\n"
        )
        zf.writestr("README.txt", readme_text)
    print(f"[build] Built 12-sticker Christmas ZIP: {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")


def main():
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)

    for sid, line, pitch_ratio, intro_kind, outro_kind in XMAS_STICKERS:
        # Support either .jpg or .png raw artwork
        raw_jpg = RAW_DIR / f"Tofu-{sid}.jpg"
        raw_png = RAW_DIR / f"Tofu-{sid}.png"
        src = raw_jpg if raw_jpg.exists() else raw_png
        if not src.exists():
            raise FileNotFoundError(f"Missing raw artwork for {sid}: {raw_jpg} or {raw_png}")

        dst_png = PNG_DIR / f"Tofu-{sid}.png"
        dst_m4a = AUDIO_DIR / f"Tofu-{sid}.m4a"
        dst_mp4 = CLIPS_DIR / f"Tofu-{sid}.mp4"

        if sid not in FORCE_REBUILD_IDS and dst_png.exists() and dst_m4a.exists() and dst_mp4.exists():
            print(f"[build] Skipping unchanged Tofu-{sid}")
            continue

        print(f"[build] Building Christmas Tofu-{sid}: {line} (pitch={pitch_ratio}, {intro_kind}/{outro_kind})")
        if not dst_png.exists() or sid in {"X7", "X8"}:
            make_transparent_png(src, dst_png)
        m4a_path = generate_fun_tofu_audio(sid, line, pitch_ratio, intro_kind, outro_kind)
        create_watermarked_talking_mp4(dst_png, m4a_path, dst_mp4)
        print(f"[build] Done Tofu-{sid} -> {m4a_path.stat().st_size}B M4A, {dst_mp4.stat().st_size}B MP4")

    rebuild_christmas_zip()


if __name__ == "__main__":
    main()
