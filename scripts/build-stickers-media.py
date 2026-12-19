#!/usr/bin/env python3
"""
Builds transparent 512x512 PNGs, FUN & HUMOROUS pitched-up Cantonese Tofu voiceovers
with custom cartoon intro/outro sound effects (matching Tofu-01..06's playful vibe!),
3-second square WhatsApp talking MP4 clips, and a refreshed 12-sticker ZIP pack.
"""
import math
import struct
import subprocess
import wave
import zipfile
from collections import deque
from pathlib import Path
from PIL import Image

BASE = Path("public/stickers/winter")
RAW_DIR = BASE / "Raw"
PNG_DIR = BASE / "PNG"
AUDIO_DIR = BASE / "Audio"
CLIPS_DIR = BASE / "Clips"
ZIP_PATH = Path("public/stickers/Tofu-Winter-Stickers.zip")

# (id, spoken Cantonese line, pitch_ratio, intro_sfx, outro_sfx)
STICKERS = [
    ("07", "聖誕放假啦！唔好搵我呀！", 1.25, "sparkle", "boing_pop"),
    ("08", "好凍呀！凍到變豆腐喇！", 1.24, "frost", "wobble_boop"),
    ("09", "Merry Christ Meow！祝你聖誕快樂！", 1.26, "xmas_jingle", "sparkle_end"),
    ("10", "喂！偷我圖？自己上網免費拎啦！", 1.22, "cheeky_whoop", "double_pop"),
    ("11", "聖誕快樂！送你一隻暖笠笠嘅豆腐！", 1.27, "gift_pop", "happy_ding"),
    ("12", "冬至大過年！唔理咁多，食咗先算！", 1.23, "foodie_bloop", "boing_pop"),
]

SAMPLE_RATE = 44100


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
        # Smooth bell/pop envelope
        attack = min(1.0, t / 0.008)
        decay = math.exp(-4.5 * prog)
        val = (math.sin(phase) + harmonic * math.sin(2.0 * phase)) * amp * attack * decay
        out.append(val)
    return out


def synth_silence(dur: float) -> list[float]:
    return [0.0] * int(SAMPLE_RATE * dur)


def make_sfx(kind: str, out_wav: Path):
    if kind == "sparkle":
        s = synth_note(784, 880, 0.10, 0.42) + synth_note(1046, 1318, 0.16, 0.48)
    elif kind == "frost":
        s = synth_note(1318, 1318, 0.08, 0.35) + synth_note(1568, 1568, 0.08, 0.35) + synth_note(1760, 1760, 0.14, 0.38)
    elif kind == "xmas_jingle":
        s = synth_note(659, 659, 0.09, 0.42) + synth_note(784, 784, 0.09, 0.44) + synth_note(1046, 1046, 0.16, 0.48)
    elif kind == "cheeky_whoop":
        s = synth_note(360, 1180, 0.17, 0.48, 0.15)
    elif kind == "gift_pop":
        s = synth_note(260, 720, 0.08, 0.52, 0.1) + synth_note(1046, 1568, 0.16, 0.45)
    elif kind == "foodie_bloop":
        s = synth_note(420, 840, 0.10, 0.48) + synth_note(880, 1174, 0.13, 0.45)
    elif kind == "boing_pop":
        # Classic cheeky cartoon pop + boing punchline!
        s = synth_silence(0.04) + synth_note(320, 920, 0.11, 0.55, 0.12) + synth_note(620, 480, 0.08, 0.32) + synth_note(480, 760, 0.12, 0.36)
    elif kind == "wobble_boop":
        s = synth_silence(0.04) + synth_note(740, 390, 0.12, 0.48) + synth_note(420, 660, 0.14, 0.42)
    elif kind == "sparkle_end":
        s = synth_silence(0.04) + synth_note(1046, 1046, 0.09, 0.40) + synth_note(1568, 1568, 0.20, 0.46)
    elif kind == "double_pop":
        s = synth_silence(0.03) + synth_note(380, 960, 0.09, 0.52) + synth_silence(0.04) + synth_note(520, 1240, 0.11, 0.52)
    elif kind == "happy_ding":
        s = synth_silence(0.04) + synth_note(880, 880, 0.09, 0.42) + synth_note(1318, 1318, 0.18, 0.46)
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


def make_transparent_png(src_jpg: Path, dst_png: Path):
    if dst_png.exists() and dst_png.stat().st_size > 20000:
        return  # Keep already-built clean transparent PNG
    img = Image.open(src_jpg).convert("RGBA").resize((512, 512), Image.Resampling.LANCZOS)
    px = img.load()
    w, h = img.size
    visited = [[False] * h for _ in range(w)]
    q = deque()

    def is_bg_white(r, g, b):
        return r >= 242 and g >= 242 and b >= 242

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


def generate_fun_tofu_audio(voice: str, sid: str, spoken_text: str, pitch_ratio: float, intro_kind: str, outro_kind: str) -> Path:
    tmp_aiff = AUDIO_DIR / f"Tofu-{sid}.raw.aiff"
    tmp_voice = AUDIO_DIR / f"Tofu-{sid}.voice.wav"
    tmp_intro = AUDIO_DIR / f"Tofu-{sid}.intro.wav"
    tmp_outro = AUDIO_DIR / f"Tofu-{sid}.outro.wav"
    out_m4a = AUDIO_DIR / f"Tofu-{sid}.m4a"

    # 1. Generate energetic Hong Kong Cantonese base voice
    subprocess.run(
        ["say", "-v", voice, "-r", "208", "-o", str(tmp_aiff), spoken_text],
        check=True,
    )

    # 2. Pitch-lift into cute lively cartoon Tofu kitten voice + brighten + trim dead air
    tempo_comp = round(1.0 / pitch_ratio * 1.08, 3)  # slightly brisk & bouncy
    voice_filter = (
        f"aresample=44100,"
        f"asetrate={int(44100 * pitch_ratio)},"
        f"aresample=44100,"
        f"atempo={tempo_comp},"
        f"equalizer=f=3200:t=q:w=1.4:g=3.5,"
        f"silenceremove=start_periods=1:start_threshold=-40dB:stop_periods=-1:stop_duration=0.10:stop_threshold=-40dB,"
        f"loudnorm=I=-15:TP=-1.5:LRA=9"
    )
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(tmp_aiff), "-af", voice_filter, "-ar", "44100", "-ac", "1", str(tmp_voice)],
        check=True,
    )

    # 3. Synthesize custom cheeky cartoon intro + outro SFX
    make_sfx(intro_kind, tmp_intro)
    make_sfx(outro_kind, tmp_outro)

    # 4. Concatenate Intro SFX + Cute Tofu Voice + Outro Punchline SFX into final M4A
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

    for f in (tmp_aiff, tmp_voice, tmp_intro, tmp_outro):
        f.unlink(missing_ok=True)
    return out_m4a


def create_talking_mp4(png_path: Path, m4a_path: Path, out_mp4: Path):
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
    dur = max(2.4, min(5.0, float(probe.stdout.strip()) + 0.30))

    # Playful bouncy cartoon sticker motion on warm cream (#FAF8F4)
    filter_complex = (
        f"color=c=0xFAF8F4:s=512x512:r=24:d={dur:.2f}[bg];"
        "[1:v]scale=460:460:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2+sin(t*9)*10:shortest=1,format=yuv420p[v]"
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


def main():
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    CLIPS_DIR.mkdir(parents=True, exist_ok=True)

    voice = detect_cantonese_voice()

    for sid, line, pitch_ratio, intro_kind, outro_kind in STICKERS:
        raw_jpg = RAW_DIR / f"Tofu-{sid}.jpg"
        dst_png = PNG_DIR / f"Tofu-{sid}.png"
        dst_mp4 = CLIPS_DIR / f"Tofu-{sid}.mp4"
        print(f"[build] Building fun Tofu-{sid}: {line} (pitch={pitch_ratio}, {intro_kind}/{outro_kind})")
        make_transparent_png(raw_jpg, dst_png)
        m4a_path = generate_fun_tofu_audio(voice, sid, line, pitch_ratio, intro_kind, outro_kind)
        create_talking_mp4(dst_png, m4a_path, dst_mp4)
        print(f"[build] Done Tofu-{sid} -> {m4a_path.stat().st_size}B M4A, {dst_mp4.stat().st_size}B MP4")

    rebuild_zip()
    print(f"[build] Rebuilt 12-sticker ZIP: {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
