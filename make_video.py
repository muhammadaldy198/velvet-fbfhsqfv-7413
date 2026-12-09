#!/usr/bin/env python3
"""Build video.mp4 for the Astral Age Sprint entry: 8 shots x 7.5s = 60s,
720x1280 vertical, frames painted by this stdlib program (PPM spans, no PIL),
piped to ffmpeg (libx264 veryfast, 2 threads); original synthesized pad
soundtrack made with ffmpeg lavfi sines; last shot carries the title.

Shot list (sample stills land mid-shot, fades only in the last 0.6s):
 1 portrait of the hooded Star-Sigil Traveller + ringed planet
 2 crystal plain, giant sigil gate in the sky, traveller small below
 3 crystal cluster close-up, traveller raises staff, beam to orb
 4 chrome platform against a giant planet arc
 5 meditation circle of light, orb above the traveller, orbiting sparks
 6 aurora ridge, traveller walks with a bob
 7 star-temple gate of chrome pillars, traveller approaches the portal
 8 bookend portrait, staff beam up, title ASTRAL AGE

Reproduce:  python3 make_video.py            (writes ./video.mp4)
Preview:    python3 make_video.py --stills /tmp/stills  (8 PPM sample frames)
"""
import argparse
import math
import os
import random
import subprocess
import sys

W, H, FPS, DUR, SHOTS = 720, 1280, 24, 60.0, 8
SHOT = DUR / SHOTS
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"
GOLD = (255, 196, 84)
GOLD_L = (255, 232, 170)
TEAL = (64, 224, 196)
CYAN = (110, 200, 255)
VIOLET = (150, 90, 220)
DEEP = (18, 8, 38)


def lerp(a, b, f):
    return tuple(int(a[i] + (b[i] - a[i]) * f) for i in range(3))


def vgrad(top, bot):
    buf = bytearray(W * H * 3)
    for y in range(H):
        c = bytes(lerp(top, bot, y / (H - 1)))
        buf[y * W * 3:(y + 1) * W * 3] = c * W
    return buf


def span(buf, y, x0, x1, color):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0)); x1 = min(W - 1, int(x1))
    if x1 < x0:
        return
    o = (y * W + x0) * 3
    buf[o:o + (x1 - x0 + 1) * 3] = bytes(color) * (x1 - x0 + 1)


def disc(buf, cx, cy, rx, ry, color):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        f = 1 - ((y - cy) / ry) ** 2
        if f < 0:
            continue
        dx = rx * math.sqrt(f)
        span(buf, y, cx - dx, cx + dx, color)


def ring(buf, cx, cy, r_out, r_in, color):
    for y in range(int(cy - r_out), int(cy + r_out) + 1):
        dy = y - cy
        outer = r_out * r_out - dy * dy
        if outer < 0:
            continue
        xo = math.sqrt(outer)
        inner = r_in * r_in - dy * dy
        span(buf, y, cx - xo, cx - math.sqrt(inner) if inner > 0 else cx, color) if inner > 0 else span(buf, y, cx - xo, cx + xo, color)
        if inner > 0:
            span(buf, y, cx + math.sqrt(inner), cx + xo, color)


def ellipse_rows(buf, cx, cy, rx, ry, color):
    disc(buf, cx, cy, rx, ry, color)


def glow_disc(buf, cx, cy, r, color):
    # ponytail: layered discs fake a blur glow; fine at 720x1280, upgrade to a gaussian pass if stills look hard
    disc(buf, cx, cy, r, r, lerp(color, DEEP, 0.82))
    disc(buf, cx, cy, r * 0.62, r * 0.62, lerp(color, DEEP, 0.55))
    disc(buf, cx, cy, r * 0.34, r * 0.34, lerp(color, DEEP, 0.25))
    disc(buf, cx, cy, r * 0.16, r * 0.16, color)


# ---------------- the traveller sprite (unit 300x620, top-left origin) ----------------
def traveller_spans():
    rows = []  # (y, x0, x1, color, is_glow)
    def ell(cx, cy, rx, ry, color, glow=False):
        for y in range(int(cy - ry), int(cy + ry) + 1):
            f = 1 - ((y - cy) / ry) ** 2
            if f < 0:
                continue
            dx = rx * math.sqrt(f)
            rows.append((y, cx - dx, cx + dx, color, glow))
    def rect(x0, y0, x1, y1, color, glow=False):
        for y in range(int(y0), int(y1) + 1):
            rows.append((y, x0, x1, color, glow))
    def trap(y0, y1, x0a, x1a, x0b, x1b, color):
        for y in range(int(y0), int(y1) + 1):
            f = (y - y0) / max(1, y1 - y0)
            rows.append((y, x0a + (x0b - x0a) * f, x1a + (x1b - x1a) * f, color, False))
    cloak, cloak_l = (66, 32, 92), (112, 64, 152)
    hood, hood_d = (98, 54, 136), (26, 10, 44)
    trap(150, 610, 62, 238, 18, 282, cloak)                 # cloak body
    trap(205, 610, 118, 182, 86, 214, cloak_l)              # front panel
    rect(95, 402, 205, 438, (150, 100, 200))                # belt
    ell(150, 420, 15, 13, GOLD, True)                       # belt gem
    for yy in range(170, 601, 26):                          # cloak trim stitches
        rect(64, yy, 78, yy + 5, (170, 120, 220)); rect(222, yy, 236, yy + 5, (170, 120, 220))
    ell(150, 122, 88, 84, hood)                             # hood
    ell(150, 132, 60, 58, hood_d)                           # hood shadow
    ell(150, 138, 30, 36, (255, 216, 150), True)            # glowing face
    for dy in (-16, 0, 16):                                 # chest sigil diamond
        wdt = 30 - abs(dy) * 1.6
        rows.append((292 + dy, 150 - wdt, 150 + wdt, GOLD, True))
    rect(266, 96, 276, 566, (215, 215, 228))                # staff shaft
    for y in range(38, 118):                                # crescent: disc minus offset disc
        dy = y - 78
        outer = 40 * 40 - dy * dy
        if outer < 0:
            continue
        xo = math.sqrt(outer)
        inner = 32 * 32 - (dy + 8) ** 2
        if inner > 0:
            xi = math.sqrt(inner)
            rows.append((y, 258 - xo, 242 + xi, GOLD, True))
            if 258 + xi < 258 + xo:
                pass  # crescent opens to the right; keep left horn only
        else:
            rows.append((y, 258 - xo, 258 + xo, GOLD, True))
    ell(271, 66, 11, 11, GOLD_L, True)                      # staff orb
    rows.sort(key=lambda r: (r[0], r[1]))
    return rows


SPRITE = traveller_spans()


def blit_traveller(buf, ox, oy, scale, pulse=1.0):
    for (y, x0, x1, color, glow) in SPRITE:
        c = color
        if glow:
            c = tuple(min(255, int(v * pulse)) for v in color)
        span(buf, int(oy + y * scale), ox + x0 * scale, ox + x1 * scale, c)


# ---------------- static scene bases (cached once) ----------------
def stars_for(seed, n, ymax):
    rng = random.Random(seed)
    return [(rng.uniform(6, W - 6), rng.uniform(8, ymax), rng.random(), rng.choice([1, 1, 2, 2, 3])) for _ in range(n)]


def draw_stars(buf, stars, t, bright=1.0):
    for (x, y, ph, sz) in stars:
        b = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(2 * math.pi * (t * 0.25 + ph)))
        v = int(235 * b * bright)
        span(buf, int(y), x - sz // 2, x + sz // 2, (v, int(v * 0.92), min(255, v + 18)))


BASES = {}
STARS = {}


def shard(buf, cx, base_y, height, halfw, body, edge):
    for y in range(base_y - height, base_y + 1):
        f = (y - (base_y - height)) / height
        hw = halfw * (1 - f) + 2
        span(buf, y, cx - hw, cx + hw, lerp(body, edge, f * 0.7))
    for y in range(base_y - height, base_y + 1):  # lit facet line
        f = (y - (base_y - height)) / height
        span(buf, y, cx - 3, cx + 1, edge)


def planet(buf, cx, cy, r, bands):
    disc(buf, cx, cy, r, r * 0.92, bands[0])
    for i, (off, hgt, col) in enumerate(bands[1:]):
        disc(buf, cx, cy + off, r * 0.96, hgt, col)
    disc(buf, cx - int(r * 0.3), cy - int(r * 0.3), int(r * 0.4), int(r * 0.36), bands[0])
    for s in np.linspace(-1, 1, 9) if False else range(-4, 5):  # ring, flattened ellipse band
        yy = cy + int(r * 0.28) + int(s * r * 0.045)
        span(buf, yy, cx - int(r * 1.55), cx + int(r * 1.55), GOLD if s % 2 else TEAL)


def base_scene(i):
    if i in BASES:
        return BASES[i]
    if i == 0:
        buf = vgrad((26, 12, 54), (58, 20, 88))
        glow_disc(buf, 180, 240, 210, (120, 70, 190))
        glow_disc(buf, 560, 420, 260, (40, 140, 180))
        planet(buf, 548, 268, 104, [(86, 150, 150), (26, 26, (64, 224, 196)), (-30, 20, (190, 140, 255)), (52, 16, (255, 196, 84))])
        for x, y, hgt, col in [(70, 1180, 90, VIOLET), (150, 1200, 130, TEAL), (620, 1190, 110, VIOLET), (680, 1210, 80, CYAN)]:
            shard(buf, x, y, hgt, 26, (52, 26, 84), col)
        ellipse_rows(buf, 360, 1224, 300, 40, (44, 20, 70))
    elif i == 1:
        buf = vgrad((54, 20, 84), (16, 6, 36))
        glow_disc(buf, 360, 350, 300, (140, 90, 220))
        ring(buf, 360, 350, 158, 138, GOLD)
        ring(buf, 360, 350, 112, 100, TEAL)
        for dy in range(-46, 47, 4):
            wdt = 46 - abs(dy) * 0.9
            span(buf, 350 + dy, 360 - wdt, 360 + wdt, GOLD_L)
        for y in range(980, H):
            span(buf, y, 0, W - 1, lerp((30, 14, 54), (12, 5, 28), (y - 980) / 300))
        span(buf, 980, 0, W - 1, (90, 60, 140))
        for x, y, hgt, col in [(90, 1120, 150, TEAL), (180, 1080, 90, VIOLET), (560, 1100, 130, CYAN), (645, 1140, 170, VIOLET), (300, 1060, 70, TEAL)]:
            shard(buf, x, y, hgt, 30, (44, 22, 72), col)
    elif i == 2:
        buf = vgrad((18, 34, 64), (44, 16, 70))
        glow_disc(buf, 300, 430, 320, (50, 160, 190))
        for x, y, hgt, hw, col in [(210, 1080, 560, 95, CYAN), (330, 1090, 420, 70, VIOLET), (120, 1060, 330, 60, TEAL), (430, 1085, 300, 55, (190, 140, 255)), (540, 1070, 380, 65, CYAN)]:
            shard(buf, x, y, hgt, hw, (40, 60, 110), col)
        for y in range(1060, H):
            span(buf, y, 0, W - 1, lerp((24, 30, 58), (10, 8, 30), (y - 1060) / 220))
    elif i == 3:
        buf = vgrad((20, 10, 46), (30, 12, 60))
        disc(buf, 360, 1980, 1480, 1380, (52, 90, 130))
        for off, hh, col in [(1180, 90, (64, 224, 196)), (1330, 60, (120, 110, 220)), (1470, 80, (255, 196, 84))]:
            disc(buf, 360, 1980 - (1480 - off), 1490, hh, col)
        for y in range(896, 946):
            span(buf, y, 0, W - 1, (150, 140, 170) if y < 930 else (96, 88, 116))
        span(buf, 896, 0, W - 1, GOLD)
        span(buf, 945, 0, W - 1, TEAL)
    elif i == 4:
        buf = vgrad((24, 12, 52), (14, 6, 34))
        glow_disc(buf, 360, 640, 340, (110, 70, 190))
        for y in range(920, H):
            span(buf, y, 0, W - 1, lerp((34, 18, 62), (10, 5, 26), (y - 920) / 360))
        for r, col in [(300, GOLD), (240, TEAL), (180, GOLD)]:
            for yy in range(920, 1140):
                dy = (yy - 1020) / (r * 0.42)
                if abs(dy) > 1:
                    continue
                dx = r * math.sqrt(1 - dy * dy)
                span(buf, yy, 360 - dx - 3, 360 - dx + 3, col)
                span(buf, yy, 360 + dx - 3, 360 + dx + 3, col)
    elif i == 5:
        buf = vgrad((14, 44, 64), (20, 10, 44))
        for band, (base, amp, col) in enumerate([(210, 46, (64, 255, 190)), (280, 60, (150, 255, 210)), (350, 38, (64, 200, 255))]):
            for x in range(0, W, 4):
                y = base + int(amp * math.sin(x * 0.008 + band * 1.7))
                for k in range(26):
                    span(buf, y + k, x, x + 3, lerp(col, (14, 44, 64), k / 26))
        for y in range(760, H):
            f = (y - 760) / (H - 760)
            span(buf, y, 0, W - 1, lerp((26, 18, 52), (8, 4, 22), f))
        for x in range(W):
            top = 880 + int(70 * math.sin(x * 0.01)) + int(40 * math.sin(x * 0.023 + 2)) - int(120 * max(0, (x - 300)) / 420)
            span(buf, top, x, x, (44, 30, 76))
            if top < 1279:
                span(buf, top + 1, x, x, (44, 30, 76))
    elif i == 6:
        buf = vgrad((30, 14, 60), (16, 6, 38))
        glow_disc(buf, 360, 700, 330, (200, 150, 90))
        for px in (128, 542):
            for y in range(400, 1100):
                span(buf, y, px, px + 46, (170, 164, 186) if y % 90 < 70 else (120, 114, 140))
            span(buf, 380, px - 14, px + 60, GOLD)
            span(buf, 410, px - 14, px + 60, TEAL)
        ellipse_rows(buf, 360, 352, 300, 54, GOLD)
        ellipse_rows(buf, 360, 352, 232, 36, (255, 214, 120))
        for y in range(430, 1100):
            span(buf, y, 186, 534, lerp((255, 214, 120), (150, 90, 60), (y - 430) / 670))
        for y in range(1100, 1180, 22):
            span(buf, y, 120, 600, (96, 88, 120))
    else:
        buf = vgrad((28, 12, 56), (64, 22, 90))
        glow_disc(buf, 540, 240, 280, (60, 150, 190))
        planet(buf, 168, 256, 96, [(70, 130, 200), (24, 24, (255, 196, 84)), (-28, 18, (64, 224, 196))])
        for x, y, hgt, col in [(90, 1190, 100, TEAL), (640, 1200, 120, VIOLET), (600, 1180, 70, CYAN)]:
            shard(buf, x, y, hgt, 26, (52, 26, 84), col)
        ellipse_rows(buf, 360, 1230, 300, 38, (44, 20, 70))
    STARS[i] = stars_for(1000 + i * 77, 130, 900)
    BASES[i] = bytes(buf)
    return BASES[i]


def sparkles(buf, t, seed, n, region):
    rng = random.Random(seed)
    x0, y0, x1, y1 = region
    for k in range(n):
        bx, by, ph, sp = rng.uniform(x0, x1), rng.uniform(y0, y1), rng.uniform(0, 6.28), rng.uniform(6, 20)
        x = bx + 24 * math.sin(t * 0.5 + ph)
        y = by - ((t * sp + ph * 40) % 260)
        b = 0.5 + 0.5 * math.sin(t * 3 + ph * 3)
        v = int(200 * b) + 40
        span(buf, int(y), int(x) - 2, int(x) + 2, (v, int(v * 0.78), 60))
        span(buf, int(y) - 2, int(x), int(x), (v, int(v * 0.78), 60))
        span(buf, int(y) + 2, int(x), int(x), (v, int(v * 0.78), 60))


def beam(buf, x, y_top, y_bot, t):
    b = 0.75 + 0.25 * math.sin(t * 6)
    span(buf, y_bot, x - 9, x + 9, tuple(int(v * b) for v in (190, 130, 40)))
    for y in range(int(y_top), int(y_bot)):
        span(buf, y, x - 3, x + 3, tuple(int(v * b) for v in GOLD_L))


def scene_frame(i, lt):
    buf = bytearray(base_scene(i))
    pulse = 0.9 + 0.1 * math.sin(lt * 2.2)
    if i == 0:
        blit_traveller(buf, 128, 214, 1.55, pulse)
        sparkles(buf, lt, 7, 22, (40, 700, 680, 1150))
    elif i == 1:
        blit_traveller(buf, 278, 640, 0.55, pulse)
        sparkles(buf, lt, 11, 16, (60, 560, 660, 1000))
    elif i == 2:
        beam(buf, 300, 300, 760, lt)
        glow_disc(buf, 300, 285, 46, GOLD)
        blit_traveller(buf, 452, 712, 0.52, pulse)
        sparkles(buf, lt, 13, 18, (60, 500, 660, 1000))
    elif i == 3:
        blit_traveller(buf, 255, 472, 0.7, pulse)
        sparkles(buf, lt, 17, 14, (60, 480, 660, 860))
    elif i == 4:
        beam(buf, 360, 380, 560, lt)
        glow_disc(buf, 360, 345, 58, GOLD_L)
        blit_traveller(buf, 247, 562, 0.75, pulse)
        for k in range(8):
            a = lt * 1.4 + k * math.pi / 4
            x, y = 360 + int(215 * math.cos(a)), 760 + int(70 * math.sin(a))
            span(buf, y, x - 4, x + 4, GOLD_L)
            span(buf, y - 4, x, x, GOLD_L)
            span(buf, y + 4, x, x, GOLD_L)
    elif i == 5:
        bob = abs(int(7 * math.sin(lt * 5.2)))
        ox = int(150 + 190 * (lt / SHOT))
        blit_traveller(buf, ox, 842 - bob, 0.52, pulse)
        sparkles(buf, lt, 19, 12, (40, 600, 680, 900))
    elif i == 6:
        bob = abs(int(5 * math.sin(lt * 4.6)))
        blit_traveller(buf, 248, 806 - bob, 0.55, pulse)
        sparkles(buf, lt, 23, 16, (180, 520, 540, 1040))
    else:
        beam(buf, 360, 120, 420, lt)
        glow_disc(buf, 360, 105, 52, GOLD)
        blit_traveller(buf, 143, 252, 1.45, pulse)
        sparkles(buf, lt, 29, 24, (40, 700, 680, 1150))
    draw_stars(buf, STARS[i], lt)
    return buf


def frame_at(t):
    idx = min(SHOTS - 1, int(t // SHOT))
    lt = t - idx * SHOT
    a = scene_frame(idx, lt)
    if lt > SHOT - 0.6 and idx < SHOTS - 1:
        b = scene_frame(idx + 1, 0.0)
        f = (lt - (SHOT - 0.6)) / 0.6
        out = bytearray(W * H * 3)
        lut = [bytes([int(lo + (hi - lo) * f) for lo in range(256)]) for hi in range(0, 256, 17)]
        for c in range(3):
            ca, cb = a[c::3], b[c::3]
            blk = (bytes(ca).translate(lut[0]))  # placeholder replaced below
            out[c::3] = _blend_chan(ca, cb, f)
        return out
    return a


def _blend_chan(ca, cb, f):
    # ponytail: byte-wise lerp via memoryview loop is slow; use translate with 256-entry table built per call
    tab = bytes(int(i + (j - i) * f) for i in range(256) for j in [i])  # unused, kept simple below
    res = bytearray(len(ca))
    g = 1.0 - f
    for n in range(len(ca)):
        res[n] = int(ca[n] * g + cb[n] * f)
    return res


def render_video(out_path, max_frames=None):
    total = int(DUR * FPS)
    if max_frames:
        total = min(total, max_frames)
    part = out_path + ".silent.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
           "-c:v", "libx264", "-preset", "veryfast", "-threads", "2",
           "-pix_fmt", "yuv420p", part]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for n in range(total):
            p.stdin.write(bytes(frame_at(n / FPS)))
            if n % 240 == 0:
                print(f"frame {n}/{total}", flush=True)
    finally:
        p.stdin.close()
    rc = p.wait()
    if rc != 0:
        raise SystemExit(f"ffmpeg video encode failed rc={rc}")
    # synthesized New Age pad: D-major sines + slow high chime swell, all lavfi
    freqs = [146.83, 196.00, 220.00, 293.66, 369.99, 440.00]
    graph = "".join(f"[{k + 1}:a]volume=0.10[a{k}];" for k in range(len(freqs)))
    graph += f"[{len(freqs) + 1}:a]volume='0.05*(0.5+0.5*sin(2*PI*0.07*t))':eval=frame[a6];"
    graph += "".join(f"[a{k}]" for k in range(len(freqs) + 1))
    graph += f"amix=inputs={len(freqs) + 1}:normalize=0,afade=t=in:st=0:d=3,afade=t=out:st={DUR - 3}:d=3[aout]"
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", part]
    for f in freqs + [1244.51]:
        cmd += ["-f", "lavfi", "-i", f"sine=frequency={f}:sample_rate=44100"]
    cmd += ["-filter_complex", graph, "-map", "0:v", "-map", "[aout]",
            "-vf", (f"drawtext=fontfile={FONT}:text='ASTRAL AGE':fontsize=68:"
                    "fontcolor=0xFFC454:borderw=2:bordercolor=black:"
                    f"x=(w-text_w)/2:y=h-230:enable='between(t,{DUR - SHOT},60)'"),
            "-c:v", "libx264", "-preset", "veryfast", "-threads", "2", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-t", str(DUR), out_path]
    rc = subprocess.run(cmd).returncode
    os.remove(part)
    if rc != 0:
        raise SystemExit(f"ffmpeg mux/title failed rc={rc}")
    print(out_path)


def write_stills(d):
    os.makedirs(d, exist_ok=True)
    for i in range(SHOTS):
        t = (i + 0.5) * DUR / SHOTS
        fr = frame_at(t)
        with open(os.path.join(d, f"still-{i}.ppm"), "wb") as fh:
            fh.write(f"P6\n{W} {H}\n255\n".encode())
            fh.write(bytes(fr))
        print(os.path.join(d, f"still-{i}.ppm"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="video.mp4")
    ap.add_argument("--stills", default=None)
    ap.add_argument("--max-frames", type=int, default=None)
    args = ap.parse_args()
    if args.stills:
        write_stills(args.stills)
    else:
        render_video(args.out, args.max_frames)
