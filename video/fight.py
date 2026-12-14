"""Gojo vs Asta: vertical (9:16) silhouette fight animation, rendered with Pillow + ffmpeg.

Usage:  python3 fight.py out.mp4            # full render
        python3 fight.py preview_dir 5 12.8  # save PNG frames at the given times
"""
import math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps, ImageChops

W, H, FPS, SR = 720, 1280, 30, 44100
GROUND = 960
S = 1.7  # figure scale
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_fc = {}
def font(sz):
    sz = max(8, int(sz))
    if sz not in _fc: _fc[sz] = ImageFont.truetype(BOLD, sz)
    return _fc[sz]

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c = 2.2
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def win(t, a, b): return a <= t < b
def lerp(a, b, k): return a + (b - a) * k

BLUE = (90, 200, 255); RED = (255, 60, 70); PURPLE = (190, 90, 255)
CRIMSON = (220, 30, 50); WHITE = (245, 248, 255)

def glow_paste(img, layer, radius, strength=1.0):
    small = layer.resize((W // 2, H // 2), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius / 2))
    g = small.resize((W, H), Image.BILINEAR)
    if strength != 1.0:
        a = g.getchannel("A").point(lambda v: int(min(255, v * strength)))
        g.putalpha(a)
    img.alpha_composite(g)

# ---------------------------------------------------------------- backgrounds
def make_ruins():
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    for y in range(H):
        k = y / GROUND
        if y < GROUND:
            c = (int(lerp(20, 120, k ** 2)), int(lerp(12, 40, k ** 2)), int(lerp(40, 70, k)))
        else:
            kk = (y - GROUND) / (H - GROUND)
            c = (int(lerp(30, 8, kk)), int(lerp(22, 6, kk)), int(lerp(30, 10, kk)))
        d.line([(0, y), (W, y)], fill=c + (255,))
    rnd = random.Random(3)
    for layer, (col, base, hmax) in enumerate([((45, 25, 50), GROUND - 40, 420), ((28, 16, 34), GROUND, 300)]):
        x = -20
        while x < W:
            w = rnd.randint(50, 110); h = rnd.randint(120, hmax)
            top = base - h
            pts = [(x, base), (x, top + rnd.randint(0, 40)), (x + w * 0.4, top), (x + w * 0.6, top + rnd.randint(20, 70)),
                   (x + w, top + rnd.randint(0, 50)), (x + w, base)]
            d.polygon(pts, fill=col + (255,))
            if layer == 0:
                for _ in range(rnd.randint(2, 6)):
                    wx, wy = x + rnd.randint(8, w - 14), rnd.randint(int(top) + 50, base - 30)
                    d.rectangle([wx, wy, wx + 6, wy + 9], fill=(255, 170, 90, rnd.randint(60, 160)))
            x += w + rnd.randint(-10, 20)
    d.ellipse([40, 470, 170, 600], fill=(255, 140, 110, 90))
    return img

def make_void():
    img = Image.new("RGBA", (W, H), (2, 4, 14, 255))
    d = ImageDraw.Draw(img)
    rnd = random.Random(9)
    cx, cy = W / 2, H * 0.42
    for i in range(2600):
        arm = i % 3; r = rnd.random() ** 0.7 * 700
        a = arm * 2.094 + r * 0.012 + rnd.gauss(0, 0.25)
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.6
        b = rnd.randint(120, 255); s = rnd.random() * 1.6 + 0.3
        d.ellipse([x - s, y - s, x + s, y + s], fill=(int(b * 0.7), int(b * 0.9), b, 255))
    g = img.filter(ImageFilter.GaussianBlur(3))
    img = Image.alpha_composite(g, img)
    d = ImageDraw.Draw(img)
    for _ in range(500):
        x, y, s = rnd.random() * W, rnd.random() * H, rnd.random() * 1.3
        d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 255, 255, 255))
    return img

RUINS = make_ruins(); VOID = make_void()

# ---------------------------------------------------------------- figures
POSES = {
    "idle":   dict(t=5,  fu=15,  ff=35,  bu=-10, bf=5,   ft=15, fs=-5, bt=-15, bs=-20),
    "gidle":  dict(t=0,  fu=8,   ff=-15, bu=-8,  bf=15,  ft=8,  fs=0,  bt=-8,  bs=-8),
    "dash":   dict(t=45, fu=-70, ff=-50, bu=60,  bf=80,  ft=75, fs=10, bt=-45, bs=-85),
    "up":     dict(t=8,  fu=160, ff=178, bu=150, bf=170, ft=40, fs=0,  bt=-25, bs=-30),
    "down":   dict(t=38, fu=85,  ff=100, bu=70,  bf=95,  ft=65, fs=5,  bt=-35, bs=-55),
    "point":  dict(t=0,  fu=90,  ff=90,  bu=-10, bf=10,  ft=18, fs=0,  bt=-12, bs=-12),
    "hurt":   dict(t=-35, fu=-120, ff=-150, bu=140, bf=120, ft=40, fs=-40, bt=-30, bs=-70),
    "kneel":  dict(t=12, fu=35,  ff=70,  bu=-10, bf=25,  ft=90, fs=0,  bt=15,  bs=-85),
    "power":  dict(t=0,  fu=35,  ff=-5,  bu=-35, bf=5,   ft=28, fs=0,  bt=-28, bs=0),
    "sign":   dict(t=0,  fu=60,  ff=165, bu=-8,  bf=12,  ft=15, fs=0,  bt=-15, bs=-15),
    "hover":  dict(t=-5, fu=100, ff=95,  bu=80,  bf=88,  ft=12, fs=-15, bt=-12, bs=-35),
    "plant":  dict(t=0,  fu=40,  ff=12,  bu=-18, bf=5,   ft=18, fs=0,  bt=-18, bs=0),
    "frozen": dict(t=-8, fu=20,  ff=50,  bu=-30, bf=-10, ft=15, fs=0,  bt=-20, bs=-10),
}
def mix(p, q, k): return {n: lerp(p[n], q[n], k) for n in p}

def track_eval(keys, t):
    """keys: list of (time, x, yoff, pose). Returns x, yoff, pose dict."""
    if t <= keys[0][0]: k = keys[0]; return k[1], k[2], POSES[k[3]]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t < b[0]:
            k = ease((t - a[0]) / (b[0] - a[0]))
            return lerp(a[1], b[1], k), lerp(a[2], b[2], k), mix(POSES[a[3]], POSES[b[3]], k)
    k = keys[-1]; return k[1], k[2], POSES[k[3]]

def joints(x, yoff, p, f):
    def v(a, L):
        r = math.radians(a); return (math.sin(r) * f * L * S, math.cos(r) * L * S)
    def add(a, b): return (a[0] + b[0], a[1] + b[1])
    o = (0.0, 0.0)
    kf = add(o, v(p["ft"], 46)); ff_ = add(kf, v(p["fs"], 46))
    kb = add(o, v(p["bt"], 46)); fb = add(kb, v(p["bs"], 46))
    hipy = GROUND - max(ff_[1], fb[1]) + yoff
    hip = (x, hipy)
    tr = math.radians(p["t"])
    neck = (x + math.sin(tr) * f * 72 * S, hipy - math.cos(tr) * 72 * S)
    head = (x + math.sin(tr) * f * 92 * S, hipy - math.cos(tr) * 92 * S)
    ef = add(neck, v(p["fu"], 36)); hf = add(ef, v(p["ff"], 36))
    eb = add(neck, v(p["bu"], 36)); hb = add(eb, v(p["bf"], 36))
    return dict(hip=hip, neck=neck, head=head, ef=ef, hf=hf, eb=eb, hb=hb,
                kf=add(hip, kf), ff=add(hip, ff_), kb=add(hip, kb), fb=add(hip, fb), fa=p["ff"], f=f, tilt=p["t"])

def sword_line(J):
    r = math.radians(J["fa"]); dx, dy = math.sin(r) * J["f"], math.cos(r)
    h = J["hf"]
    return (h[0] - dx * 25, h[1] - dy * 25), (h[0] + dx * 175, h[1] + dy * 175)

def draw_body(d, J, col, extra=0, sword=False, hair=None, horn=False):
    lw = 19 + extra
    segs = [("kb", "fb"), ("hip", "kb"), ("eb", "hb"), ("neck", "eb"),
            ("hip", "neck"), ("hip", "kf"), ("kf", "ff"), ("neck", "ef"), ("ef", "hf")]
    for a, b in segs:
        w = lw + (14 if (a, b) == ("hip", "neck") else 0)
        d.line([J[a], J[b]], fill=col, width=w)
        for pnt in (J[a], J[b]):
            d.ellipse([pnt[0] - w / 2, pnt[1] - w / 2, pnt[0] + w / 2, pnt[1] + w / 2], fill=col)
    hx, hy = J["head"]; r = 18 * S + extra / 2
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)
    if sword:
        a, b = sword_line(J)
        d.line([a, b], fill=col, width=24 + extra)
        r2 = math.radians(J["fa"]); px, py = math.cos(r2) * J["f"], -math.sin(r2)
        g = (J["hf"][0], J["hf"][1])
        d.line([(g[0] - px * 18, g[1] - py * 18), (g[0] + px * 18, g[1] + py * 18)], fill=col, width=9 + extra)
    if hair:
        hcol = hair if extra == 0 else col
        rnd = random.Random(5 if hair == WHITE else 6)
        for i in range(7):
            a = math.radians(-150 + i * 20 + J["tilt"] * J["f"])
            bx, by = hx + math.cos(a) * r * 0.85, hy + math.sin(a) * r * 0.85
            tx, ty = hx + math.cos(a) * r * (1.9 + rnd.random() * 0.5), hy + math.sin(a) * r * (1.9 + rnd.random() * 0.5)
            pa = a + 1.57
            d.polygon([(bx + math.cos(pa) * 9, by + math.sin(pa) * 9), (tx, ty), (bx - math.cos(pa) * 9, by - math.sin(pa) * 9)], fill=hcol)
        if extra == 0:
            d.chord([hx - r, hy - r * 1.05, hx + r, hy + r * 0.2], 180, 360, fill=hcol)
    if horn:
        a = math.radians(-60 if J["f"] > 0 else -120)
        bx, by = hx + math.cos(a) * r * 0.8, hy + math.sin(a) * r * 0.8
        d.polygon([(bx - 8, by), (bx + 8 * J["f"] * 0.2 + math.cos(a) * 55, by + math.sin(a) * 55 - 15), (bx + 8, by + 4)],
                  fill=col if extra else (15, 5, 8))

def draw_fighter(img, J, aura, aura_s, body, hair, sword=False, horn=False, blade_glow=None):
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_body(ImageDraw.Draw(gl), J, aura + (255,), extra=14, sword=sword, horn=horn)
    glow_paste(img, gl, 22, aura_s)
    if blade_glow:
        bl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        a, b = sword_line(J); ImageDraw.Draw(bl).line([a, b], fill=blade_glow + (255,), width=40)
        glow_paste(img, bl, 18, 1.6)
    d = ImageDraw.Draw(img)
    draw_body(d, J, body + (255,), sword=sword, hair=hair, horn=horn)

# ---------------------------------------------------------------- choreography
GOJO = [(0, 520, 0, "gidle"), (6.8, 520, 0, "gidle"), (7.1, 520, 0, "point"), (8.2, 520, 0, "point"),
        (8.4, 520, 0, "point"), (9.6, 520, 0, "gidle"), (12.7, 520, 0, "gidle"), (12.9, 520, 0, "hurt"),
        (13.3, 600, -110, "hurt"), (13.7, 610, 0, "gidle"), (15.9, 610, 0, "gidle"), (16.2, 610, 0, "sign"),
        (21.6, 610, 0, "sign"), (21.9, 610, 0, "gidle"), (22.3, 600, -170, "hover"), (25.8, 600, -170, "hover"),
        (26.4, 640, -60, "hurt"), (26.9, 610, 0, "kneel"), (40, 610, 0, "kneel")]
ASTA = [(0, 190, 0, "idle"), (4.5, 190, 0, "idle"), (4.8, 280, 0, "dash"), (5.3, 395, 0, "dash"),
        (5.45, 395, 0, "up"), (5.7, 400, 0, "down"), (7.4, 400, 0, "down"), (7.7, 330, -70, "hurt"),
        (8.6, 320, -60, "hurt"), (9.0, 150, -260, "hurt"), (9.6, 70, 0, "kneel"), (10.4, 70, 0, "kneel"),
        (10.9, 80, 0, "power"), (12.0, 80, 0, "power"), (12.1, 150, 0, "dash"), (12.55, 420, 0, "dash"),
        (12.7, 425, 0, "up"), (12.9, 440, 0, "down"), (13.6, 440, 0, "down"), (14.0, 400, 0, "idle"),
        (17.0, 400, 0, "idle"), (17.3, 400, 0, "frozen"), (19.6, 400, 0, "frozen"), (20.0, 400, 0, "up"),
        (20.4, 400, 0, "down"), (21.2, 400, 0, "down"), (21.8, 330, 0, "idle"), (23.7, 330, 0, "idle"),
        (24.0, 330, 0, "up"), (24.4, 345, 0, "down"), (26.6, 345, 0, "down"), (27.3, 330, 0, "plant"),
        (40, 330, 0, "plant")]

CAPTIONS = [  # (start, end, text, color, size, y)
    (2.3, 4.3, "Show me what you've got.", WHITE, 40, 300),
    (3.4, 4.5, "I NEVER GIVE UP!", CRIMSON, 52, 380),
    (5.75, 7.0, "INFINITY", BLUE, 96, 330),
    (7.05, 8.1, "BLUE", BLUE, 120, 330),
    (8.4, 9.6, "RED", RED, 120, 330),
    (10.5, 12.0, "DEVIL UNION", CRIMSON, 84, 330),
    (12.75, 13.7, "ANTI-MAGIC", WHITE, 92, 330),
    (13.75, 15.0, "IT CUT THROUGH\nINFINITY?!", WHITE, 56, 330),
    (15.0, 16.2, "Then let's get serious.", BLUE, 42, 330),
    (16.4, 17.4, "DOMAIN EXPANSION", BLUE, 64, 300),
    (17.3, 19.4, "UNLIMITED VOID", WHITE, 68, 300),
    (19.6, 20.4, "...anti-magic doesn't care.", CRIMSON, 40, 330),
    (20.6, 21.8, "DOMAIN DESTROYED", WHITE, 70, 330),
    (23.0, 24.4, "HOLLOW PURPLE", PURPLE, 84, 250),
    (24.4, 25.8, "DEMON-SLAYER\nSLASH!!", CRIMSON, 76, 250),
    (27.6, 31.0, "WINNER: ASTA", (255, 210, 70), 74, 300),
    (28.3, 31.0, "Anti-magic beats Infinity", WHITE, 40, 400),
]

def caption(img, t):
    d = ImageDraw.Draw(img)
    for a, b, s, col, sz, y in CAPTIONS:
        if not win(t, a, b): continue
        k = back((t - a) / 0.22)
        alpha = int(255 * clamp((b - t) / 0.2))
        d.multiline_text((W / 2, y), s, font=font(sz * (0.4 + 0.6 * k)), fill=col + (alpha,), anchor="mm", align="center",
                         stroke_width=7, stroke_fill=(0, 0, 0, alpha), spacing=8)

# ---------------------------------------------------------------- effects
def rngt(t, salt=0): return random.Random(int(t * FPS) * 7919 + salt)

def fx_layer(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))

def ripple(img, cx, cy, t0, t, col=BLUE, n=4):
    L = fx_layer(); d = ImageDraw.Draw(L)
    for i in range(n):
        k = ((t - t0) * 1.4 + i / n) % 1.0
        rx, ry = 30 + k * 70, 60 + k * 140
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], outline=col + (int(255 * (1 - k)),), width=5)
    glow_paste(img, L, 14, 1.5); img.alpha_composite(L)

def orb(img, cx, cy, r, col, t, swirl=True):
    if r < 2: return
    L = fx_layer(); d = ImageDraw.Draw(L)
    d.ellipse([cx - r * 1.8, cy - r * 1.8, cx + r * 1.8, cy + r * 1.8], fill=col + (90,))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,))
    d.ellipse([cx - r * 0.5, cy - r * 0.5, cx + r * 0.5, cy + r * 0.5], fill=(255, 255, 255, 255))
    if swirl:
        for i in range(5):
            a = t * 9 + i * 1.256
            d.arc([cx - r * 2.2, cy - r * 2.2, cx + r * 2.2, cy + r * 2.2], math.degrees(a), math.degrees(a) + 50, fill=col + (220,), width=4)
    glow_paste(img, L, 30, 1.8); img.alpha_composite(L)

def particles_in(img, cx, cy, t, col, n=40, R=260):
    d = ImageDraw.Draw(img); rnd = random.Random(11)
    for i in range(n):
        a = rnd.random() * 6.28; ph = rnd.random()
        k = (t * 1.6 + ph) % 1.0
        r = R * (1 - k)
        x, y = cx + math.cos(a + k) * r, cy + math.sin(a + k) * r
        d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col + (int(255 * k),))

def speedlines(img, t, horizontal=True, col=(255, 255, 255)):
    d = ImageDraw.Draw(img); rnd = rngt(t, 3)
    for _ in range(26):
        if horizontal:
            y = rnd.randint(0, H); x = rnd.randint(-200, W); L = rnd.randint(120, 400)
            d.line([(x, y), (x + L, y)], fill=col + (rnd.randint(60, 160),), width=rnd.randint(1, 3))
        else:
            a = rnd.random() * 6.28; r0 = rnd.randint(260, 380)
            d.line([(W / 2 + math.cos(a) * r0, H / 2 + math.sin(a) * r0),
                    (W / 2 + math.cos(a) * 1200, H / 2 + math.sin(a) * 1200)], fill=col + (rnd.randint(70, 170),), width=rnd.randint(2, 6))

def flames(img, J, t, strength):
    L = fx_layer(); d = ImageDraw.Draw(L); rnd = random.Random(21)
    pts = [J[k] for k in ("head", "neck", "hip", "hf", "hb", "ff", "fb")]
    for i in range(int(70 * strength)):
        px, py = pts[i % len(pts)]; ph = rnd.random()
        k = (t * 1.8 + ph) % 1.0
        x = px + rnd.uniform(-40, 40) + math.sin(t * 6 + i) * 8; y = py - k * 160
        s = (1 - k) * rnd.uniform(10, 22)
        c = CRIMSON if i % 3 == 0 else (25, 8, 12)
        d.polygon([(x - s, y), (x, y - s * 2.4), (x + s, y)], fill=c + (int(230 * (1 - k)),))
    glow_paste(img, L, 10, 1.0); img.alpha_composite(L)

CRACKS = []
_r = random.Random(13)
for i in range(11):
    a = i * 0.57 + _r.uniform(-0.2, 0.2); pts = [(0.0, 0.0)]; r = 0
    while r < 1100:
        r += _r.uniform(40, 110); a += _r.uniform(-0.35, 0.35)
        pts.append((math.cos(a) * r, math.sin(a) * r))
    CRACKS.append(pts)

def cracks(img, cx, cy, k, col=(255, 255, 255)):
    L = fx_layer(); d = ImageDraw.Draw(L)
    for pts in CRACKS:
        n = max(2, int(len(pts) * k))
        d.line([(cx + x, cy + y) for x, y in pts[:n]], fill=col + (255,), width=5)
    glow_paste(img, L, 14, 1.8); img.alpha_composite(L)

def slash_arc(img, cx, cy, k, col=(15, 5, 8), rim=CRIMSON, w=330):
    if k <= 0 or k >= 1: return
    L = fx_layer(); d = ImageDraw.Draw(L)
    a0 = -80; a1 = lerp(-80, 100, eout(k))
    d.arc([cx - w, cy - w * 0.6, cx + w, cy + w * 0.6], a0, a1, fill=rim + (255,), width=34)
    d.arc([cx - w, cy - w * 0.6, cx + w, cy + w * 0.6], a0, a1, fill=col + (255,), width=18)
    glow_paste(img, L, 20, 1.6 * (1 - k * 0.6)); img.alpha_composite(L)

def sparks(img, cx, cy, t, col, n=30):
    d = ImageDraw.Draw(img); rnd = rngt(t, 5)
    for _ in range(n):
        a = rnd.random() * 6.28; r = rnd.uniform(20, 200)
        d.line([(cx + math.cos(a) * r * 0.3, cy + math.sin(a) * r * 0.3), (cx + math.cos(a) * r, cy + math.sin(a) * r)],
               fill=col + (255,), width=rnd.randint(2, 5))

def smoke(img, t, k):
    L = fx_layer(); d = ImageDraw.Draw(L); rnd = random.Random(31)
    for i in range(40):
        x = rnd.uniform(-100, W + 100) + (t - 26) * rnd.uniform(-20, 20)
        y = rnd.uniform(GROUND - 300, GROUND + 60) - (t - 26) * 15
        r = rnd.uniform(60, 150)
        g = rnd.randint(60, 110)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(g, g - 10, g + 5, int(110 * k)))
    img.alpha_composite(L.filter(ImageFilter.GaussianBlur(20)))

# ---------------------------------------------------------------- camera
def camera(t):
    """zoom, focus x, focus y, shake amplitude"""
    z, fx, fy, sh = 1.0, W / 2, H / 2, 0.0
    def bump(t0, dur, amp): return amp * clamp(1 - (t - t0) / dur) if t >= t0 else 0
    if win(t, 4.5, 7.0): z = lerp(1.0, 1.25, ease((t - 4.6) / 0.8)); fx = 450; fy = 760
    if win(t, 7.0, 9.6): z = 1.12; fx = 420; fy = 760
    if win(t, 9.6, 12.1): z = lerp(1.1, 1.35, ease((t - 10.2) / 1.5)); fx = lerp(300, 200, ease((t - 9.6) / 0.6)); fy = 780
    if win(t, 12.1, 15.9): z = 1.18; fx = 480; fy = 760
    if win(t, 22.2, 26.0): z = lerp(1.0, 1.15, ease((t - 23) / 1.5)); fx = 470; fy = 700
    sh = (bump(5.7, 0.4, 14) + bump(8.6, 0.6, 30) + bump(10.5, 1.5, 10) + bump(12.85, 0.6, 34) +
          bump(17.1, 0.6, 16) + bump(20.5, 0.8, 36) + (8 if win(t, 24.4, 25.8) else 0) + bump(25.8, 1.0, 40))
    return z, fx, fy, sh

def apply_camera(img, t):
    z, fx, fy, sh = camera(t)
    rnd = rngt(t, 1)
    dx, dy = rnd.uniform(-sh, sh), rnd.uniform(-sh, sh)
    cw, ch = W / z, H / z
    x0 = clamp(fx - cw / 2, 0, W - cw) + dx / z; y0 = clamp(fy - ch / 2, 0, H - ch) + dy / z
    if z == 1.0 and sh < 0.5: return img
    return img.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BILINEAR)

# ---------------------------------------------------------------- frame
def title(t):
    img = RUINS.copy()
    img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 150)))
    speedlines(img, t, horizontal=False, col=(255, 230, 230))
    d = ImageDraw.Draw(img)
    k1, k2, k3 = back(t / 0.3), back((t - 0.5) / 0.3), back((t - 0.9) / 0.3)
    d.text((W / 2, 420), "GOJO", font=font(130 * k1), fill=BLUE, anchor="mm", stroke_width=8, stroke_fill="black")
    if t > 0.5: d.text((W / 2, 560), "VS", font=font(90 * k2), fill=WHITE, anchor="mm", stroke_width=8, stroke_fill="black")
    if t > 0.9: d.text((W / 2, 700), "ASTA", font=font(130 * k3), fill=CRIMSON, anchor="mm", stroke_width=8, stroke_fill="black")
    if t > 1.3: d.text((W / 2, 860), "DEATH MATCH", font=font(54), fill=(255, 210, 70), anchor="mm", stroke_width=6, stroke_fill="black")
    out = img.convert("RGB")
    for t0 in (0.0, 0.5, 0.9):
        if win(t, t0, t0 + 0.08): out = ImageOps.invert(out)
    return out

def frame(t):
    if t < 2.0: return title(t)
    # background (with domain)
    img = RUINS.copy()
    dom = 0.0
    if win(t, 16.6, 20.6): dom = eout((t - 16.6) / 0.6)
    if dom > 0:
        mask = Image.new("L", (W, H), 0)
        r = dom * 1500; gx, gy = 610, GROUND - 200
        ImageDraw.Draw(mask).ellipse([gx - r, gy - r, gx + r, gy + r], fill=255)
        img.paste(VOID, (0, 0), mask)
        if win(t, 17.3, 19.6):  # information overload streaks
            d = ImageDraw.Draw(img); rnd = rngt(t, 8)
            for _ in range(40):
                x, y = rnd.randint(0, W), rnd.randint(0, H)
                d.line([(x, y), (x + rnd.randint(-300, 300), y + rnd.randint(-40, 40))], fill=(200, 230, 255, rnd.randint(60, 200)), width=1)

    gx, gy, gp = track_eval(GOJO, t); ax, ay, ap = track_eval(ASTA, t)
    if win(t, 5.7, 7.4): ax += rngt(t, 2).uniform(-3, 3)  # sword trembling against Infinity
    if win(t, 17.3, 19.6): ax += rngt(t, 4).uniform(-2, 2)
    JG = joints(gx, gy, gp, -1); JA = joints(ax, ay, ap, 1)

    devil = clamp((t - 10.3) / 0.8) if t < 26.6 or True else 0
    if t < 10.3: devil = 0

    # charging effects behind fighters
    if win(t, 10.3, 12.2): flames(img, JA, t, clamp((t - 10.3) / 1.0))
    # fighters
    draw_fighter(img, JG, BLUE, 1.2 if t < 26.4 else 0.4, (18, 20, 34), WHITE)
    a_aura = CRIMSON if devil > 0 else (230, 200, 120)
    blade = CRIMSON if win(t, 19.6, 20.6) or win(t, 23.8, 25.8) else None
    draw_fighter(img, JA, a_aura, 0.6 + devil * 1.2, (14, 10, 12), (170, 170, 165), sword=True, horn=devil > 0.3, blade_glow=blade)
    if devil > 0 and t < 26: flames(img, JA, t, 0.35)

    # Infinity blocking the first slash
    if win(t, 5.6, 7.4): ripple(img, 470, GROUND - 210, 5.6, t)
    # Blue
    if win(t, 7.0, 8.3):
        k = eout((t - 7.0) / 0.3) * clamp((8.3 - t) / 0.2)
        particles_in(img, 330, GROUND - 260, t, BLUE)
        orb(img, 330, GROUND - 260, 32 * k, BLUE, t)
    # Red
    if win(t, 8.3, 9.3):
        h = JG["hf"]
        if t < 8.6: orb(img, h[0] - 20, h[1], 26 * eout((t - 8.3) / 0.25), RED, t, swirl=False)
        else:
            k = (t - 8.6) / 0.7
            L = fx_layer(); d = ImageDraw.Draw(L); r = 40 + k * 500
            d.ellipse([h[0] - r, h[1] - r * 0.6, h[0] + r, h[1] + r * 0.6], outline=RED + (int(255 * (1 - k)),), width=30)
            glow_paste(img, L, 24, 2.0); img.alpha_composite(L)
    if win(t, 8.6, 9.0): speedlines(img, t)
    if win(t, 4.6, 5.3) or win(t, 12.1, 12.6): speedlines(img, t)
    # Anti-magic slash through Infinity
    if win(t, 12.5, 12.85): ripple(img, 470, GROUND - 210, 12.5, t)
    if win(t, 12.7, 13.2): slash_arc(img, 470, GROUND - 230, (t - 12.7) / 0.5)
    if win(t, 12.85, 13.8): cracks(img, 490, GROUND - 230, clamp((t - 12.85) / 0.25) * clamp((13.8 - t) / 0.3 + 0.2))
    if win(t, 12.85, 13.1): sparks(img, 500, GROUND - 260, t, BLUE)
    # Domain sign glow
    if win(t, 16.2, 17.3): orb(img, JG["hf"][0], JG["hf"][1], 10 + 8 * math.sin(t * 20), BLUE, t, swirl=False)
    # Domain shattered
    if win(t, 20.4, 21.2): cracks(img, W / 2, H * 0.45, clamp((t - 20.4) / 0.25))
    if win(t, 20.0, 20.6): slash_arc(img, 430, GROUND - 260, (t - 20.0) / 0.6, w=420)
    # Hollow Purple
    if win(t, 22.4, 25.9):
        hl, hr = JG["hb"], JG["hf"]
        mx, my = (hl[0] + hr[0]) / 2 - 30, (hl[1] + hr[1]) / 2
        if t < 23.0:
            orb(img, hl[0], hl[1] - 30, 22 * eout((t - 22.4) / 0.3), BLUE, t)
            if t > 22.6: orb(img, hr[0], hr[1] + 30, 22 * eout((t - 22.6) / 0.3), RED, t)
        else:
            mv = eout((t - 23.9) / 0.5) if t > 23.9 else 0
            px, py = lerp(mx, 470, mv), lerp(my, GROUND - 240, mv)
            r = 30 + 60 * eout((t - 23.0) / 0.8)
            if t > 24.4: r += 10 * math.sin(t * 40)
            orb(img, px, py, r, PURPLE, t)
            if t > 24.4:
                sparks(img, px - r * 0.8, py, t, (255, 120, 150), 40)
                L = fx_layer(); d = ImageDraw.Draw(L)
                d.line([(px - r - 10, py - 140), (px - r + 20, py + 140)], fill=CRIMSON + (255,), width=26)
                d.line([(px - r - 10, py - 140), (px - r + 20, py + 140)], fill=(10, 3, 5, 255), width=12)
                glow_paste(img, L, 16, 1.8); img.alpha_composite(L)
    if win(t, 23.8, 24.4): slash_arc(img, 380, GROUND - 240, (t - 23.8) / 0.6)
    if win(t, 23.9, 24.4): speedlines(img, t, col=(220, 180, 255))
    # Aftermath
    if t > 25.8:
        smoke(img, t, clamp((t - 25.8) / 0.5) * (0.6 + 0.4 * clamp((28 - t) / 2)))
    if t > 27.3:
        d = ImageDraw.Draw(img)
    # domain dim + darkening during Devil Union
    if win(t, 10.3, 12.1):
        img.alpha_composite(Image.new("RGBA", (W, H), (30, 0, 5, int(90 * clamp((t - 10.3) / 0.5)))))

    out = apply_camera(img, t).convert("RGBA")
    caption(out, t)
    out = out.convert("RGB")
    # impact frames
    for t0 in (5.7, 8.6, 12.85, 20.45, 24.4):
        if win(t, t0, t0 + 0.07): out = ImageOps.invert(out)
    for t0, dur in ((8.6, 0.25), (12.85, 0.2), (20.5, 0.35), (25.8, 0.9)):
        if win(t, t0, t0 + dur):
            k = 1 - (t - t0) / dur
            out = Image.blend(out, Image.new("RGB", (W, H), (255, 255, 255)), clamp(k * (1.0 if t0 == 25.8 else 0.7)))
    if t > 31.0:  # end card
        k = clamp((t - 31.0) / 0.4)
        out = Image.blend(out, Image.new("RGB", (W, H), (0, 0, 0)), k * 0.75)
        d = ImageDraw.Draw(out)
        d.text((W / 2, 560), "Agree?", font=font(90), fill=(255, 210, 70), anchor="mm", stroke_width=7, stroke_fill="black")
        d.text((W / 2, 680), "Comment who wins", font=font(52), fill=WHITE, anchor="mm", stroke_width=6, stroke_fill="black")
        d.text((W / 2, 1180), "fan animation", font=font(26), fill=(170, 170, 180), anchor="mm")
    if t > TOTAL - 0.5: out = Image.blend(out, Image.new("RGB", (W, H)), clamp((t - (TOTAL - 0.5)) / 0.5))
    return out

TOTAL = 33.5

# ---------------------------------------------------------------- audio
def make_audio(path):
    n = int(TOTAL * SR); tt = np.arange(n) / SR
    rng = np.random.default_rng(2)
    out = np.zeros(n)
    # music: driving bass + kick, from 2s; muted inside domain, swells at end
    bpm = 140; beat = 60 / bpm
    ph = tt % (beat / 2); step = (tt // (beat / 2)).astype(int)
    notes = np.array([55, 55, 65.4, 55, 73.4, 55, 65.4, 49])[step % 8]
    bass = np.sign(np.sin(2 * np.pi * notes * tt)) * 0.06 * np.exp(-ph * 6)
    kph = tt % beat
    kick = 0.35 * np.sin(2 * np.pi * (50 + 120 * np.exp(-kph * 35)) * kph) * np.exp(-kph * 10)
    hat = 0.04 * rng.normal(size=n) * np.exp(-((tt + beat / 2) % beat) * 60)
    music = bass + kick + hat
    gate = np.ones(n)
    gate[tt < 2.0] = 0.0
    gate[(tt > 16.6) & (tt < 20.5)] = 0.15
    gate[(tt > 25.8) & (tt < 27.3)] = 0.0
    out += music * gate
    # domain drone
    m = (tt > 16.6) & (tt < 20.6)
    out[m] += 0.12 * np.sin(2 * np.pi * 110 * tt[m]) * np.sin(2 * np.pi * 0.5 * tt[m]) + 0.06 * np.sin(2 * np.pi * 220.7 * tt[m])

    def put(at, sig):
        i = int(at * SR); e = min(n, i + len(sig)); out[i:e] += sig[:e - i]
    def env(L, a): x = np.arange(int(L * SR)) / SR; return x, np.exp(-x * a)
    def boom(at, g=1.0):
        x, e = env(2.0, 2.2); put(at, g * (0.9 * np.sin(2 * np.pi * (35 + 140 * np.exp(-x * 7)) * x) * e + 0.4 * rng.normal(size=len(x)) * np.exp(-x * 6)))
    def hit(at, g=1.0):
        x, e = env(0.5, 9); put(at, g * (0.7 * np.sin(2 * np.pi * (80 + 300 * np.exp(-x * 25)) * x) * e + 0.5 * rng.normal(size=len(x)) * np.exp(-x * 30)))
    def whoosh(at, L=0.5, g=1.0):
        x = np.arange(int(L * SR)) / SR; nz = np.convolve(rng.normal(size=len(x)), np.ones(25) / 25, "same")
        put(at, g * 1.6 * nz * np.sin(np.pi * x / L) ** 2)
    def shimmer(at, L=1.4):
        x = np.arange(int(L * SR)) / SR
        put(at, 0.12 * (np.sin(2 * np.pi * 1320 * x) + np.sin(2 * np.pi * 1980 * x * (1 + 0.002 * np.sin(30 * x)))) * np.exp(-x * 2))
    def charge(at, L, f0, f1, g=0.18):
        x = np.arange(int(L * SR)) / SR; f = f0 + (f1 - f0) * x / L
        put(at, g * np.sin(2 * np.pi * np.cumsum(f) / SR) * (x / L))
    def shatter(at):
        x, e = env(1.2, 4); put(at, 0.6 * rng.normal(size=len(x)) * e * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 37 * x))))

    boom(0.0, 0.8); hit(0.5); boom(0.9, 0.8)
    whoosh(4.5, 0.8); hit(5.7); shimmer(5.7)
    charge(7.0, 0.6, 200, 600); whoosh(7.4, 0.6)
    charge(8.3, 0.3, 300, 900); boom(8.6)
    whoosh(8.7, 0.8); hit(9.6, 0.6)
    charge(10.3, 1.8, 60, 240, 0.25); boom(10.5, 0.6)
    whoosh(12.1, 0.5); hit(12.85, 1.2); shatter(12.85)
    charge(16.2, 1.0, 400, 1200, 0.1); boom(17.1, 0.9)
    whoosh(20.0, 0.5); shatter(20.45); boom(20.5)
    charge(22.4, 1.5, 150, 800, 0.2); whoosh(23.9, 0.5)
    hit(24.4, 1.2)
    x = np.arange(int(1.4 * SR)) / SR; put(24.4, 0.25 * rng.normal(size=len(x)) * (0.7 + 0.3 * np.sin(2 * np.pi * 12 * x)))
    boom(25.8, 1.4); boom(27.6, 0.5)
    out[-int(0.6 * SR):] *= np.linspace(1, 0, int(0.6 * SR))
    out = np.tanh(out * 1.2); out = out / np.abs(out).max() * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    target = sys.argv[1]
    if len(sys.argv) > 2:
        os.makedirs(target, exist_ok=True)
        for ts in sys.argv[2:]:
            frame(float(ts)).save(os.path.join(target, f"t{ts}.png"))
        sys.exit()
    wav = target + ".wav"; make_audio(wav)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", target],
                          stdin=subprocess.PIPE)
    for i in range(int(TOTAL * FPS)):
        ff.stdin.write(frame(i / FPS).tobytes())
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("done")
