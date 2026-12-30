#!/usr/bin/env python3
"""
Builds Flagship Bonus Sticker NY10:
「3、2、1！2027 新年快樂！」 5-Second (4.92s) Layered Countdown Fireworks Talking Sticker!

5 Visual Layers (512x512 @ 24fps):
  1. Cozy Victoria Harbour midnight starry sky + subtle HK skyline silhouette & harbour glow
  2. 7 staggered multi-colored animated firework bursts with gravity-drooping sparkle trails
  3. Party Tofu (2027 glasses + champagne) swaying during countdown -> celebratory bounce + fizz spray at 1.80s
  4. Genuine HK Traditional Chinese countdown (3 -> 2 -> 1) -> elastic pop-in 「2027 新年快樂！」 + confetti
  5. Crisp warm-cream 'tofu.olmamahk.com' watermark pill (clear even shrunk in WhatsApp)

5 Synchronized Audio Layers (4.92s @ 44.1kHz):
  1. Countdown beeps at 0.00s, 0.60s, 1.20s + rising sweep
  2. Champagne cork POP ('砰!') + fizzy foam at 1.78s
  3. Synthesized firework booms + crackles synced to visual bursts
  4. Lively HK Cantonese Tofu voice ('新年快樂！2027 有食、有瞓、有錢淨！') + kitten meow
  5. Festive chime melody underneath, automatically ducked (-11dB) while Tofu speaks
"""
import math
import random
import shutil
import struct
import subprocess
import tempfile
import wave
import zipfile
from collections import deque
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

NY_BASE = Path("public/stickers/newyear")
RAW_IMG = NY_BASE / "Raw" / "Tofu-NY10.jpg"
PNG_OUT = NY_BASE / "PNG" / "Tofu-NY10.png"
AUDIO_OUT = NY_BASE / "Audio" / "Tofu-NY10.m4a"
MP4_OUT = NY_BASE / "Clips" / "Tofu-NY10.mp4"
ZIP_PATH = Path("public/stickers/Tofu-NewYear-2027-Stickers.zip")

W, H = 512, 512
FPS = 24
DURATION = 4.92
TOTAL_FRAMES = int(round(DURATION * FPS))  # 118 frames
BURST_T = 1.80
SAMPLE_RATE = 44100


def find_cjk_bold_font() -> str:
    for fp in (
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Black.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
    ):
        if Path(fp).exists():
            return fp
    for p in Path("/usr/share/fonts").rglob("*NotoSans*CJK*"):
        if p.suffix.lower() in (".ttc", ".otf", ".ttf"):
            return str(p)
    raise FileNotFoundError("Noto Sans CJK Bold font not found")


def find_latin_bold_font() -> str:
    for fp in (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
    ):
        if Path(fp).exists():
            return fp
    return find_cjk_bold_font()


def load_hk_font(size: int):
    fp = find_cjk_bold_font()
    try:
        return ImageFont.truetype(fp, size, index=3)  # Traditional HK
    except Exception:
        return ImageFont.truetype(fp, size)


def load_latin_font(size: int):
    return ImageFont.truetype(find_latin_bold_font(), size)


# =============================================================================
# 1. Character Cutout (Flood-Fill Pure White Background, Keep Die-Cut Rim)
# =============================================================================
def extract_tofu_sprite(src_path: Path, target_size: int = 334) -> Image.Image:
    img = Image.open(src_path).convert("RGBA")
    # Crop tight around non-white bounding box first, keeping white die-cut outline
    raw_px = img.load()
    iw, ih = img.size
    visited = [[False] * ih for _ in range(iw)]
    q = deque()

    def is_bg(r, g, b):
        return r >= 242 and g >= 242 and b >= 242

    for x in range(iw):
        for y in (0, ih - 1):
            if is_bg(*raw_px[x, y][:3]):
                visited[x][y] = True
                q.append((x, y))
    for y in range(ih):
        for x in (0, iw - 1):
            if not visited[x][y] and is_bg(*raw_px[x, y][:3]):
                visited[x][y] = True
                q.append((x, y))

    while q:
        cx, cy = q.popleft()
        raw_px[cx, cy] = (255, 255, 255, 0)
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if 0 <= nx < iw and 0 <= ny < ih and not visited[nx][ny]:
                if is_bg(*raw_px[nx, ny][:3]):
                    visited[nx][ny] = True
                    q.append((nx, ny))

    bbox = img.getbbox()
    if bbox:
        img = img.crop(bbox)
    img.thumbnail((target_size, target_size), Image.Resampling.LANCZOS)
    return img


# =============================================================================
# 2. Layer 1: Victoria Harbour Starry Midnight Backdrop + HK Skyline Silhouette
# =============================================================================
def build_harbour_sky_base() -> Image.Image:
    sky = Image.new("RGBA", (W, H), (16, 22, 54, 255))
    draw = ImageDraw.Draw(sky)

    # Smooth vertical midnight-to-warm-harbour gradient
    for y in range(H):
        u = y / (H - 1)
        if u < 0.72:
            v = u / 0.72
            r = int(14 + (38 - 14) * v)
            g = int(20 + (36 - 20) * v)
            b = int(52 + (88 - 52) * v)
        else:
            v = (u - 0.72) / 0.28
            r = int(38 + (76 - 38) * v)
            g = int(36 + (54 - 36) * v)
            b = int(88 + (98 - 88) * v)
        draw.line([(0, y), (W, y)], fill=(r, g, b, 255))

    # Subtle HK Victoria Harbour skyline silhouette at bottom horizon (y=360..465)
    sil_col = (24, 27, 60, 210)
    win_col = (255, 225, 148, 120)
    buildings = [
        (10, 398, 44, 470),
        (46, 376, 84, 470),
        (88, 355, 122, 470),   # IFC-inspired tower
        (126, 390, 168, 470),
        (344, 385, 386, 470),
        (390, 352, 424, 470),  # Bank of China inspired tower
        (428, 378, 466, 470),
        (468, 396, 504, 470),
    ]
    for x0, y0, x1, y1 in buildings:
        draw.rectangle([x0, y0, x1, y1], fill=sil_col)
        # Tiny warm lit office windows
        for wy in range(y0 + 8, min(y1 - 14, 448), 11):
            for wx in range(x0 + 6, x1 - 6, 9):
                if (wx * 7 + wy * 13) % 5 != 0:
                    draw.rectangle([wx, wy, wx + 4, wy + 5], fill=win_col)

    # Diagonal X accents on the Bank of China silhouette
    draw.line([(392, 360), (422, 400)], fill=(190, 210, 255, 70), width=1)
    draw.line([(422, 360), (392, 400)], fill=(190, 210, 255, 70), width=1)

    return sky


def build_rounded_mask(radius: int = 44) -> Image.Image:
    mask = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=radius, fill=255)
    return mask


# =============================================================================
# 3. Deterministic Particles: Stars, 7 Firework Bursts, Champagne Fizz, Confetti
# =============================================================================
def create_scene_particles():
    rng = random.Random(2027)

    stars = [
        (rng.randint(18, W - 18), rng.randint(16, 330), rng.uniform(1.2, 2.8), rng.uniform(0, 6.28))
        for _ in range(44)
    ]

    # 7 festive firework bursts timed cleanly from BURST_T (1.80s) onward
    burst_specs = [
        (96, 118, 1.78, (255, 214, 92), 22, 92),    # Warm Gold
        (416, 108, 1.92, (255, 118, 132), 22, 96),  # Coral Pink
        (256, 84, 2.25, (140, 236, 206), 24, 104),  # Mint Sparkle
        (146, 168, 2.68, (255, 188, 128), 20, 84),  # Warm Peach
        (372, 162, 3.05, (255, 232, 138), 22, 90),  # Champagne Gold
        (88, 182, 3.50, (255, 138, 168), 18, 78),   # Festive Rose
        (428, 174, 3.92, (165, 224, 255), 20, 86),  # Sky Diamond
    ]
    fireworks = []
    for cx, cy, t0, color, count, max_r in burst_specs:
        rays = []
        for i in range(count):
            ang = (2.0 * math.pi * i / count) + rng.uniform(-0.08, 0.08)
            spd = max_r * rng.uniform(0.68, 1.08)
            rays.append((ang, spd, rng.uniform(2.4, 4.4)))
        fireworks.append((cx, cy, t0, color, rays))

    # Champagne fizz bubbles spraying out of bottle neck (left-hand bottle tip!)
    fizz = [
        (
            rng.uniform(-2.35, -1.35),  # Up & slightly left spray angle
            rng.uniform(85, 210),       # Speed px/s
            rng.uniform(0.0, 0.55),     # Spawn delay after BURST_T
            rng.uniform(2.5, 6.2),      # Radius
            rng.choice([(255, 245, 204), (255, 224, 122), (255, 255, 245)]),
        )
        for _ in range(30)
    ]

    # Confetti fluttering from top after BURST_T
    confetti_cols = [
        (255, 210, 86), (242, 102, 96), (138, 220, 186),
        (255, 246, 224), (255, 166, 193),
    ]
    confetti = [
        (
            rng.uniform(24, W - 24),
            rng.uniform(-90, 90),
            rng.uniform(62, 125),
            rng.uniform(-24, 24),
            rng.uniform(0, 6.28),
            rng.choice(confetti_cols),
            rng.randint(6, 10),
        )
        for _ in range(34)
    ]

    return stars, fireworks, fizz, confetti


def draw_star_sparkle(draw: ImageDraw.ImageDraw, x: float, y: float, r: float, color):
    draw.ellipse([x - r, y - r, x + r, y + r], fill=color)
    if r >= 2.1:
        arm = r * 2.1
        draw.line([(x - arm, y), (x + arm, y)], fill=color, width=1)
        draw.line([(x, y - arm), (x, y + arm)], fill=color, width=1)


def render_frame(
    t: float,
    sky_base: Image.Image,
    tofu_sprite: Image.Image,
    rounded_mask: Image.Image,
    particles,
    fonts,
) -> Image.Image:
    stars, fireworks, fizz, confetti = particles
    font_num, font_tag, font_title, font_wm = fonts

    frame = sky_base.copy()
    fx = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(fx)

    # Layer 1b: Twinkling stars
    for sx, sy, sr, ph in stars:
        tw = 0.45 + 0.55 * math.sin(t * 4.2 + ph)
        alpha = int(235 * tw)
        draw_star_sparkle(d, sx, sy, sr * (0.75 + 0.35 * tw), (255, 244, 200, alpha))

    # Layer 2: Multi-burst animated fireworks (blooming at & after BURST_T)
    if t >= BURST_T - 0.05:
        for cx, cy, t0, (cr, cg, cb), rays in fireworks:
            dt = t - t0
            if dt < 0 or dt > 1.35:
                continue
            life = dt / 1.35
            fade = max(0.0, 1.0 - (life ** 1.35))
            # Soft flash halo at burst start
            if dt < 0.18:
                hr = 14 + dt * 160
                ha = int(150 * (1.0 - dt / 0.18))
                d.ellipse([cx - hr, cy - hr, cx + hr, cy + hr], fill=(255, 248, 215, ha))

            ease = 1.0 - (1.0 - min(1.0, dt / 0.65)) ** 2.4
            for ang, spd, prad in rays:
                dist = spd * ease
                px = cx + math.cos(ang) * dist
                py = cy + math.sin(ang) * dist + 42.0 * (dt ** 2)
                # Tail streak
                tdist = max(0.0, dist - 14.0 * (1.0 - life * 0.5))
                tx = cx + math.cos(ang) * tdist
                ty = cy + math.sin(ang) * tdist + 34.0 * (max(0.0, dt - 0.06) ** 2)
                d.line([(tx, ty), (px, py)], fill=(cr, cg, cb, int(190 * fade)), width=2)
                r_now = max(1.2, prad * (0.4 + 0.6 * fade))
                d.ellipse([px - r_now, py - r_now, px + r_now, py + r_now], fill=(255, 252, 232, int(250 * fade)))

    frame = Image.alpha_composite(frame, fx)

    # Layer 3: Party Tofu (sway during countdown -> happy bounce + champagne spray at 1.80s!)
    if t < BURST_T:
        sway_x = math.sin(t * 7.2) * 6.0
        bob_y = abs(math.sin(t * 3.6)) * 3.5
        angle = math.sin(t * 7.2) * 2.4
        scale_mul = 1.0
    else:
        bt = t - BURST_T
        sway_x = math.sin(bt * 5.2) * 4.0
        bob_y = -abs(math.sin(bt * 8.2)) * 14.0 * math.exp(-bt * 0.55)
        angle = math.sin(bt * 6.4) * 3.2 * math.exp(-bt * 0.35)
        scale_mul = 1.0 + 0.045 * math.exp(-bt * 4.2) * math.sin(bt * 16.0)

    tw, th = tofu_sprite.size
    if abs(scale_mul - 1.0) > 0.003:
        nw = max(10, int(round(tw * scale_mul)))
        nh = max(10, int(round(th * scale_mul)))
        sp = tofu_sprite.resize((nw, nh), Image.Resampling.BILINEAR)
    else:
        sp = tofu_sprite
    if abs(angle) > 0.15:
        sp = sp.rotate(angle, resample=Image.Resampling.BICUBIC, expand=True)

    center_x = int(round(W * 0.50 + sway_x))
    center_y = int(round(H * 0.525 + bob_y))
    px0 = center_x - sp.width // 2
    py0 = center_y - sp.height // 2
    frame.alpha_composite(sp, (px0, py0))

    # Champagne cork & fizz spray from bottle mouth (left side of Tofu) at t >= BURST_T
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    if t >= BURST_T - 0.02:
        bt = t - BURST_T
        mouth_x = center_x - 108
        mouth_y = center_y - 34

        # Flying golden champagne cork (0.0 -> 0.65s after pop)
        if 0 <= bt <= 0.68:
            cork_x = mouth_x - bt * 125
            cork_y = mouth_y - bt * 240 + 185 * (bt ** 2)
            ca = int(255 * max(0.0, 1.0 - bt / 0.68))
            od.rounded_rectangle([cork_x - 7, cork_y - 5, cork_x + 7, cork_y + 5], radius=3, fill=(230, 186, 112, ca), outline=(120, 78, 34, ca))

        # Sparkling fizzy spray
        for ang, spd, delay, rad, (fr, fg, fb) in fizz:
            fdt = bt - delay
            if fdt < 0 or fdt > 1.15:
                continue
            flife = fdt / 1.15
            fa = int(245 * max(0.0, 1.0 - flife ** 1.3))
            fx_p = mouth_x + math.cos(ang) * spd * fdt
            fy_p = mouth_y + math.sin(ang) * spd * fdt + 95.0 * (fdt ** 2)
            rr = rad * (1.0 - 0.35 * flife)
            od.ellipse([fx_p - rr, fy_p - rr, fx_p + rr, fy_p + rr], fill=(fr, fg, fb, fa))

        # Falling festive confetti
        for cx0, cy0, vy, vx, ph, (cr, cg, cb), csz in confetti:
            cy_now = cy0 + vy * bt
            if cy_now > H - 20:
                continue
            cx_now = cx0 + vx * bt + math.sin(bt * 5.0 + ph) * 14.0
            ca = int(235 * min(1.0, bt * 4.0))
            if cy_now > -12:
                od.rounded_rectangle([cx_now - csz // 2, cy_now - 3, cx_now + csz // 2, cy_now + 3], radius=2, fill=(cr, cg, cb, ca))

    # Layer 4: Countdown (3 -> 2 -> 1) -> Elastic Pop-In 「2027 新年快樂！」
    if t < BURST_T:
        step = min(2, int(t / 0.60))  # 0->'3', 1->'2', 2->'1'
        digit = str(3 - step)
        local_t = t - step * 0.60
        pulse = 1.0 + 0.16 * math.exp(-local_t * 7.5)

        # Top pill hint: 「倒數跨年 ✨」
        tag_txt = "倒數迎接 2027"
        tb = od.textbbox((0, 0), tag_txt, font=font_tag)
        tw_t, th_t = tb[2] - tb[0], tb[3] - tb[1]
        od.rounded_rectangle(
            [W // 2 - tw_t // 2 - 16, 16, W // 2 + tw_t // 2 + 16, 16 + th_t + 12],
            radius=16,
            fill=(255, 248, 232, 225),
            outline=(245, 198, 92, 240),
            width=2,
        )
        od.text((W // 2 - tw_t // 2 - tb[0], 21 - tb[1]), tag_txt, font=font_tag, fill=(138, 42, 34, 255))

        # Glowing big countdown digit right above Tofu
        num_layer = Image.new("RGBA", (180, 140), (0, 0, 0, 0))
        nd = ImageDraw.Draw(num_layer)
        nb = nd.textbbox((0, 0), digit, font=font_num)
        nw_n, nh_n = nb[2] - nb[0], nb[3] - nb[1]
        nx = 90 - nw_n // 2 - nb[0]
        ny = 70 - nh_n // 2 - nb[1]
        nd.text((nx, ny), digit, font=font_num, fill=(255, 224, 96, 255), stroke_width=8, stroke_fill=(136, 46, 26, 255))
        nd.text((nx, ny), digit, font=font_num, fill=(255, 236, 132, 255), stroke_width=3, stroke_fill=(255, 252, 235, 255))
        if abs(pulse - 1.0) > 0.01:
            num_layer = num_layer.resize((int(180 * pulse), int(140 * pulse)), Image.Resampling.BICUBIC)
        ov.alpha_composite(num_layer, (W // 2 - num_layer.width // 2, 102 - num_layer.height // 2))
    else:
        bt = t - BURST_T
        pop_scale = min(1.0, bt / 0.16)
        if bt > 0.16:
            pop_scale = 1.0 + 0.08 * math.exp(-(bt - 0.16) * 8.0) * math.sin((bt - 0.16) * 20.0)
        pop_scale = max(0.25, pop_scale)

        banner_txt = "2027 新年快樂！"
        txt_layer = Image.new("RGBA", (W, 106), (0, 0, 0, 0))
        td = ImageDraw.Draw(txt_layer)
        bb = td.textbbox((0, 0), banner_txt, font=font_title)
        bw, bh = bb[2] - bb[0], bb[3] - bb[1]
        tx = W // 2 - bw // 2 - bb[0]
        ty = 53 - bh // 2 - bb[1]
        # Triple-layer crisp die-cut sticker typography (white glow -> dark brown rim -> warm festive gold/coral)
        td.text((tx, ty), banner_txt, font=font_title, fill=(255, 255, 255, 255), stroke_width=11, stroke_fill=(255, 252, 240, 245))
        td.text((tx, ty), banner_txt, font=font_title, fill=(255, 224, 92, 255), stroke_width=6, stroke_fill=(128, 36, 28, 255))
        td.text((tx, ty), banner_txt, font=font_title, fill=(255, 232, 118, 255))

        if abs(pop_scale - 1.0) > 0.008:
            rw = max(20, int(round(W * pop_scale)))
            rh = max(20, int(round(106 * pop_scale)))
            txt_layer = txt_layer.resize((rw, rh), Image.Resampling.BICUBIC)
        ov.alpha_composite(txt_layer, (W // 2 - txt_layer.width // 2, 412 - txt_layer.height // 2))

    # Layer 5: Crisp brand watermark pill at bottom (legible even when shrunk in WhatsApp)
    wm_label = "tofu.olmamahk.com"
    wb = od.textbbox((0, 0), wm_label, font=font_wm)
    wtw, wth = wb[2] - wb[0], wb[3] - wb[1]
    pad_x, pad_y = 14, 5
    pw, ph = wtw + pad_x * 2, wth + pad_y * 2
    wx0 = (W - pw) // 2
    wy0 = H - ph - 10
    od.rounded_rectangle(
        [wx0, wy0, wx0 + pw, wy0 + ph],
        radius=ph // 2,
        fill=(250, 248, 244, 232),
        outline=(235, 198, 118, 240),
        width=2,
    )
    od.text((wx0 + pad_x - wb[0], wy0 + pad_y - wb[1]), wm_label, font=font_wm, fill=(70, 53, 41, 245))

    frame = Image.alpha_composite(frame, ov)

    # Apply cozy rounded square corners + subtle golden rim
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out.paste(frame, (0, 0), rounded_mask)
    rim_draw = ImageDraw.Draw(out)
    rim_draw.rounded_rectangle([2, 2, W - 3, H - 3], radius=43, outline=(245, 206, 122, 200), width=4)
    return out


# =============================================================================
# 4. 5-Layer Synchronized Audio Mixer (4.92s @ 44.1kHz)
# =============================================================================
def add_at(buf: list[float], start_sec: float, clip: list[float], gain: float = 1.0):
    idx0 = int(round(start_sec * SAMPLE_RATE))
    n = len(buf)
    for i, v in enumerate(clip):
        j = idx0 + i
        if 0 <= j < n:
            buf[j] += v * gain


def synth_bell(freq: float, dur: float, amp: float = 0.45) -> list[float]:
    n = int(SAMPLE_RATE * dur)
    out = []
    for i in range(n):
        t = i / SAMPLE_RATE
        p = i / max(1, n - 1)
        env = min(1.0, t / 0.005) * math.exp(-4.6 * p)
        val = (
            math.sin(2.0 * math.pi * freq * t)
            + 0.42 * math.sin(2.0 * math.pi * freq * 2.01 * t)
            + 0.22 * math.sin(2.0 * math.pi * freq * 2.75 * t)
        ) * amp * env
        out.append(val)
    return out


def synth_cork_pop_and_fizz() -> list[float]:
    rng = random.Random(202701)
    dur = 0.65
    n = int(SAMPLE_RATE * dur)
    out = [0.0] * n
    # Punchy cork pop impulse (rapid rising pitch 180 -> 920Hz in 45ms)
    pop_n = int(SAMPLE_RATE * 0.055)
    phase = 0.0
    for i in range(pop_n):
        p = i / max(1, pop_n - 1)
        f = 180.0 + 780.0 * (p ** 0.7)
        phase += 2.0 * math.pi * f / SAMPLE_RATE
        env = math.sin(p * math.pi)
        out[i] += math.sin(phase) * 0.78 * env
    # Fizzy effervescence sparkle tail (0.04s -> 0.65s)
    prev = 0.0
    for i in range(int(SAMPLE_RATE * 0.03), n):
        p = (i - int(SAMPLE_RATE * 0.03)) / max(1, n - int(SAMPLE_RATE * 0.03))
        noise = rng.uniform(-1.0, 1.0)
        hp = noise - 0.78 * prev  # High-pass fizz shimmer
        prev = noise
        env = min(1.0, p / 0.08) * math.exp(-3.4 * p)
        out[i] += hp * 0.24 * env
    return out


def synth_firework_boom(seed: int = 1) -> list[float]:
    rng = random.Random(seed)
    dur = 0.75
    n = int(SAMPLE_RATE * dur)
    out = [0.0] * n
    # Low warm boom thump (115Hz -> 42Hz)
    phase = 0.0
    for i in range(int(SAMPLE_RATE * 0.26)):
        p = i / max(1, int(SAMPLE_RATE * 0.26) - 1)
        f = 115.0 - 73.0 * p
        phase += 2.0 * math.pi * f / SAMPLE_RATE
        env = min(1.0, p / 0.04) * math.exp(-5.0 * p)
        out[i] += math.sin(phase) * 0.42 * env
    # Sparkling crackle shimmer (0.06s -> 0.75s)
    for i in range(int(SAMPLE_RATE * 0.06), n):
        p = (i - int(SAMPLE_RATE * 0.06)) / max(1, n - int(SAMPLE_RATE * 0.06))
        if rng.random() < 0.09 * (1.0 - p * 0.6):
            crackle = rng.uniform(-0.45, 0.45) * math.exp(-2.8 * p)
            out[i] += crackle
            if i + 1 < n:
                out[i + 1] -= crackle * 0.6
    return out


def synth_kitten_meow(dur: float = 0.46, amp: float = 0.56) -> list[float]:
    n = int(SAMPLE_RATE * dur)
    out = []
    phase = 0.0
    for i in range(n):
        t = i / SAMPLE_RATE
        p = i / max(1, n - 1)
        if p < 0.28:
            u = p / 0.28
            f0 = 620.0 + 500.0 * math.sin(u * math.pi * 0.5)
        elif p < 0.52:
            f0 = 1120.0 - 60.0 * ((p - 0.28) / 0.24)
        else:
            f0 = 1060.0 - 470.0 * (((p - 0.52) / 0.48) ** 1.35)
        f0 += 14.0 * math.sin(2.0 * math.pi * 16.0 * t)
        phase += 2.0 * math.pi * f0 / SAMPLE_RATE
        h2 = 0.52 * (0.4 + 0.6 * math.sin(p * math.pi))
        h3 = 0.28 * (1.0 - 0.55 * p)
        raw = (math.sin(phase) + h2 * math.sin(2.0 * phase) + h3 * math.sin(3.0 * phase)) / (1.0 + h2 + h3)
        env = min(1.0, p / 0.12) * (1.0 if p < 0.72 else max(0.0, (1.0 - p) / 0.28) ** 1.4)
        out.append(raw * amp * env)
    return out


def write_wav(path: Path, samples: list[float]):
    with wave.open(str(path), "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        frames = bytearray()
        for s in samples:
            c = max(-0.98, min(0.98, s))
            frames += struct.pack("<h", int(c * 32767))
        wf.writeframes(bytes(frames))


def read_wav_mono(path: Path) -> list[float]:
    with wave.open(str(path), "r") as wf:
        raw = wf.readframes(wf.getnframes())
    count = len(raw) // 2
    vals = struct.unpack(f"<{count}h", raw)
    return [v / 32767.0 for v in vals]


def build_synced_audio(out_m4a: Path):
    total_samples = int(round(DURATION * SAMPLE_RATE))
    bed = [0.0] * total_samples

    # Layer 1: Countdown beeps at 0.00s ('3'), 0.60s ('2'), 1.20s ('1') + anticipation sparkle
    add_at(bed, 0.02, synth_bell(880.0, 0.24, 0.42))
    add_at(bed, 0.62, synth_bell(987.8, 0.24, 0.44))
    add_at(bed, 1.22, synth_bell(1174.7, 0.28, 0.48))

    # Layer 2: Champagne cork POP + fizz synced to BURST_T (1.78s)
    add_at(bed, 1.76, synth_cork_pop_and_fizz(), gain=0.95)

    # Layer 3: Firework booms & sparkles synced to bursts
    add_at(bed, 1.82, synth_firework_boom(11), gain=0.72)
    add_at(bed, 2.30, synth_firework_boom(22), gain=0.52)
    add_at(bed, 3.05, synth_firework_boom(33), gain=0.46)
    add_at(bed, 3.92, synth_firework_boom(44), gain=0.42)

    # Layer 5: Festive Auld-Lang-Syne / New Year sparkle chime bed (auto-ducked under voice!)
    chime_notes = [
        (0.05, 523.3), (0.35, 659.3), (0.65, 784.0), (0.95, 659.3), (1.25, 880.0), (1.52, 987.8),
        (1.80, 1046.5), (2.10, 1318.5), (2.40, 1568.0), (2.75, 1318.5), (3.10, 1046.5),
        (3.45, 1318.5), (3.80, 1568.0), (4.20, 2093.0), (4.55, 1568.0),
    ]
    for nt, nf in chime_notes:
        # Automatically duck melody to 30% during Tofu Cantonese voice (1.85s..4.35s)
        duck = 0.28 if 1.85 <= nt <= 4.35 else 0.72
        add_at(bed, nt, synth_bell(nf, 0.34, 0.22 * duck))

    # Layer 4: Cantonese countdown + festive Tofu voice via edge-tts
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)
        raw_voice = tmp / "voice.mp3"
        voice_wav = tmp / "voice.wav"

        if not shutil.which("edge-tts"):
            raise RuntimeError("edge-tts required")

        spoken = "新年快樂呀！2027 有食、有瞓、有錢淨！"
        for voice_id in ("zh-HK-HiuGaaiNeural", "zh-HK-HiuMaanNeural"):
            try:
                subprocess.run(
                    [
                        "edge-tts",
                        "--voice", voice_id,
                        "--rate=+14%",
                        "--pitch=+12Hz",
                        "--text", spoken,
                        "--write-media", str(raw_voice),
                    ],
                    check=True,
                )
                print(f"[ny10] Generated Cantonese voice via {voice_id}")
                break
            except subprocess.CalledProcessError:
                continue

        # Cute lively Tofu pitch filter + silence trim
        eff_pitch = 1.155
        tempo_comp = round(1.0 / eff_pitch * 1.10, 3)
        vfilter = (
            f"aresample=44100,"
            f"asetrate={int(44100 * eff_pitch)},"
            f"aresample=44100,"
            f"atempo={tempo_comp},"
            f"equalizer=f=3200:t=q:w=1.4:g=3.0,"
            f"silenceremove=start_periods=1:start_threshold=-40dB:stop_periods=-1:stop_duration=0.08:stop_threshold=-40dB,"
            f"loudnorm=I=-14:TP=-1.5:LRA=8"
        )
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(raw_voice), "-af", vfilter, "-ar", "44100", "-ac", "1", str(voice_wav)],
            check=True,
        )
        voice_samples = read_wav_mono(voice_wav)
        voice_dur = len(voice_samples) / SAMPLE_RATE
        print(f"[ny10] Voice duration: {voice_dur:.2f}s (placed at t=1.92s)")

        # Mix voice loudly at t=1.92s right after champagne POP!
        add_at(bed, 1.92, voice_samples, gain=1.08)

        # Cute signature kitten meow right after voice finishes (before 4.90s!)
        meow_start = min(4.36, 1.92 + voice_dur + 0.06)
        add_at(bed, meow_start, synth_kitten_meow(0.45, 0.54), gain=0.92)

        mix_wav = tmp / "mix.wav"
        write_wav(mix_wav, bed)

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-i", str(mix_wav),
                "-af", "loudnorm=I=-15:TP=-1.5:LRA=9",
                "-c:a", "aac", "-b:a", "96k", "-ar", "44100", "-ac", "1",
                "-t", f"{DURATION:.2f}",
                str(out_m4a),
            ],
            check=True,
        )


def rebuild_ny_zip():
    with zipfile.ZipFile(ZIP_PATH, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for folder in ("Audio", "Clips", "PNG"):
            d = NY_BASE / folder
            for p in sorted(d.glob("Tofu-NY*")):
                if p.suffix.lower() in (".m4a", ".mp4", ".png"):
                    zf.write(p, f"{folder}/{p.name}")
        readme_text = (
            "《豆腐陪你迎 2027》10 款香港打工仔／返工媽媽新年有聲 WhatsApp Sticker 完整素材包\n"
            "（包含 5 秒倒數煙花特別版 NY10！）\n"
            "來源：https://tofu.olmamahk.com/stickers/\n\n"
            "點樣變做 WhatsApp 有聲 Sticker：\n"
            "1. 將 Clips 資料夾內嘅 MP4 儲存到手機相簿。\n"
            "2. 打開任何 WhatsApp 對話 → 貼圖 → 建立貼圖 → 揀返條 MP4（支援 1 至 5 秒）。\n"
            "3. 撳左上角喇叭／聲波圖示開聲 → 傳送！（記得提屋企人同同事撳 🔊 聽搞笑對白！）\n"
        )
        zf.writestr("README.txt", readme_text)
    print(f"[ny10] Rebuilt 10-sticker 2027 New Year ZIP: {ZIP_PATH} ({ZIP_PATH.stat().st_size} bytes)")


def main():
    PNG_OUT.parent.mkdir(parents=True, exist_ok=True)
    AUDIO_OUT.parent.mkdir(parents=True, exist_ok=True)
    MP4_OUT.parent.mkdir(parents=True, exist_ok=True)

    print("[ny10] Preparing sprites & fonts...")
    tofu_sprite = extract_tofu_sprite(RAW_IMG, target_size=336)
    sky_base = build_harbour_sky_base()
    rounded_mask = build_rounded_mask(44)
    particles = create_scene_particles()
    fonts = (
        load_latin_font(104),  # Countdown 3, 2, 1
        load_hk_font(22),      # Top pill tag
        load_hk_font(50),      # 2027 新年快樂！
        load_latin_font(19),   # tofu.olmamahk.com watermark
    )

    print("[ny10] Building 5-layer synchronized audio (4.92s)...")
    build_synced_audio(AUDIO_OUT)

    print(f"[ny10] Rendering {TOTAL_FRAMES} frames @ {FPS}fps...")
    with tempfile.TemporaryDirectory() as tmpdir:
        fdir = Path(tmpdir)
        peak_frame_idx = int(round(2.55 * FPS))  # Full fireworks + foam + 2027 新年快樂！

        for idx in range(TOTAL_FRAMES):
            t = idx / FPS
            rgba_frame = render_frame(t, sky_base, tofu_sprite, rounded_mask, particles, fonts)
            if idx == peak_frame_idx:
                rgba_frame.save(PNG_OUT, "PNG", optimize=True)
                print(f"[ny10] Saved celebratory preview PNG -> {PNG_OUT}")
            # Flatten onto cozy cream canvas for MP4 H.264 output
            rgb_bg = Image.new("RGB", (W, H), (250, 248, 244))
            rgb_bg.paste(rgba_frame, (0, 0), rgba_frame)
            rgb_bg.save(fdir / f"frame_{idx:04d}.png", "PNG")

        subprocess.run(
            [
                "ffmpeg", "-y",
                "-framerate", str(FPS),
                "-i", str(fdir / "frame_%04d.png"),
                "-i", str(AUDIO_OUT),
                "-map", "0:v", "-map", "1:a",
                "-c:v", "libx264", "-profile:v", "baseline", "-level", "3.0",
                "-pix_fmt", "yuv420p", "-crf", "21", "-preset", "medium",
                "-c:a", "copy",
                "-movflags", "+faststart",
                "-t", f"{DURATION:.2f}",
                str(MP4_OUT),
            ],
            check=True,
        )

    print(f"[ny10] Built NY10 MP4 ({MP4_OUT.stat().st_size}B) & M4A ({AUDIO_OUT.stat().st_size}B)")
    rebuild_ny_zip()


if __name__ == "__main__":
    main()
