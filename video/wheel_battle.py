"""Spin-the-wheel character battles (vertical 1080x1920).

Usage:  python3 wheel_battle.py out.mp4              # full render
        python3 wheel_battle.py preview_dir 3 9 15    # PNG frames at given times
"""
import math, os, random, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

W, H, FPS, SR = 1080, 1920, 30, 44100
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
_fc = {}
def font(sz):
    sz = max(8, int(sz))
    if sz not in _fc: _fc[sz] = ImageFont.truetype(BOLD, sz)
    return _fc[sz]
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def equart(x): x = clamp(x); return 1 - (1 - x) ** 4
def back(x):
    x = clamp(x); c = 2.0
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, k): return a + (b - a) * k
def dark(c, k): return tuple(int(v * k) for v in c)
WHITE = (245, 248, 255); GOLD = (255, 205, 60); RED = (240, 50, 60)

# name: (series, aura color, hair color or None, weapon, headband color)
CH = {
    "Gojo": ("Jujutsu Kaisen", (90, 200, 255), (245, 245, 255), None, None),
    "Sukuna": ("Jujutsu Kaisen", (235, 45, 70), (255, 150, 170), None, None),
    "Asta": ("Black Clover", (200, 30, 50), (190, 190, 180), "big", None),
    "Yuno": ("Black Clover", (60, 220, 140), (35, 35, 45), None, None),
    "Goku": ("Dragon Ball", (255, 150, 40), (30, 30, 30), None, None),
    "Vegeta": ("Dragon Ball", (70, 120, 255), (30, 30, 30), None, None),
    "Naruto": ("Naruto", (255, 175, 40), (255, 220, 60), None, (70, 70, 100)),
    "Sasuke": ("Naruto", (150, 80, 255), (30, 30, 50), "sword", None),
    "Luffy": ("One Piece", (240, 50, 50), (30, 30, 30), None, None),
    "Zoro": ("One Piece", (50, 205, 95), (110, 220, 120), "three", None),
    "Ichigo": ("Bleach", (255, 120, 40), (255, 140, 50), "big", None),
    "Aizen": ("Bleach", (170, 90, 235), (90, 60, 40), "sword", None),
    "Tanjiro": ("Demon Slayer", (40, 195, 175), (130, 35, 35), "sword", None),
    "Rengoku": ("Demon Slayer", (255, 110, 30), (255, 200, 60), "sword", None),
    "Saitama": ("One Punch Man", (255, 225, 60), None, None, None),
    "Genos": ("One Punch Man", (255, 170, 70), (240, 220, 120), None, None),
    "Ryu": ("Street Fighter", (235, 235, 250), (45, 32, 25), None, (220, 30, 40)),
    "Ken": ("Street Fighter", (255, 90, 50), (250, 210, 90), None, None),
    "Jin": ("Tekken", (220, 40, 40), (30, 30, 30), None, None),
    "Kazuya": ("Tekken", (165, 60, 255), (30, 30, 30), None, None),
    "Liu Kang": ("Mortal Kombat", (255, 85, 30), (25, 25, 25), None, (220, 30, 30)),
    "Scorpion": ("Mortal Kombat", (255, 210, 40), None, None, None),
    "Sol Badguy": ("Guilty Gear", (235, 45, 30), (150, 95, 60), "sword", (230, 30, 30)),
    "Ky Kiske": ("Guilty Gear", (110, 190, 255), (250, 230, 160), "sword", None),
}
ROSTER = list(CH)
N = len(ROSTER); SLICE = 360 / N

# Matchups drawn at random (SystemRandom) before writing; fights/explanations written for them.
ROUNDS = [
    dict(L="Sukuna", R="Zoro", winner="L", hits=[
        ("R", "melee", "ONI GIRI", 18, "Zoro's Haki-coated swords can actually cut Sukuna."),
        ("L", "proj", "DISMANTLE", 30, "Dismantle fires invisible slashes from range."),
        ("R", "big", "ASURA", 22, "Asura is Zoro's strongest form, and it lands."),
        ("L", "big", "MALEVOLENT SHRINE", 70, None)],
        reason="Malevolent Shrine slices everything in range nonstop, and Sukuna heals with Reverse Cursed Technique."),
    dict(L="Liu Kang", R="Sol Badguy", winner="L", hits=[
        ("L", "proj", "DRAGON FIRE", 20, "Liu Kang throws fire at range."),
        ("R", "melee", "VOLCANIC VIPER", 25, "Sol hits like a truck with fire of his own."),
        ("R", "big", "DRAGON INSTALL", 35, "Dragon Install unleashes Sol's full Gear power."),
        ("L", "big", "FIRE GOD", 80, None)],
        reason="As the Fire God and Keeper of Time, Liu Kang has rebuilt whole timelines. Sol can't reach that level."),
    dict(L="Tanjiro", R="Ryu", winner="R", hits=[
        ("L", "melee", "WATER WHEEL", 20, "Tanjiro's sword gives him reach and cutting power."),
        ("R", "proj", "HADOKEN", 22, "Ryu's ki blasts hit from range."),
        ("L", "big", "HINOKAMI KAGURA", 28, "Sun Breathing is Tanjiro's strongest technique."),
        ("R", "big", "SHIN SHORYUKEN", 78, None)],
        reason="Ryu shrugs off huge hits and his ki keeps growing. Tanjiro is still only human-level tough."),
]

# ------------------------------------------------------------------ timeline
INTRO, SPIN, VS, HIT, KO, OUTRO = 2.2, 5.0, 1.6, 2.1, 3.4, 3.0
SEGS = [("intro", INTRO, None)]
for i, r in enumerate(ROUNDS):
    SEGS += [("spin", SPIN, i), ("vs", VS, i), ("fight", HIT * len(r["hits"]), i), ("ko", KO, i)]
SEGS.append(("outro", OUTRO, None))
TOTAL = sum(s[1] for s in SEGS)
def locate(t):
    acc = 0
    for name, dur, i in SEGS:
        if t < acc + dur: return name, t - acc, dur, i, acc
        acc += dur
    name, dur, i = SEGS[-1]; return name, dur - 1e-3, dur, i, acc - dur

# ------------------------------------------------------------------ helpers
def layer(): return Image.new("RGBA", (W, H), (0, 0, 0, 0))
def glow(img, L, radius, strength=1.0):
    small = L.resize((W // 3, H // 3), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius / 3))
    g = small.resize((W, H), Image.BILINEAR)
    if strength != 1.0:
        g.putalpha(g.getchannel("A").point(lambda v: int(min(255, v * strength))))
    img.alpha_composite(g)

def stroke_text(d, xy, s, sz, fill, anchor="mm", sw=None, align="center"):
    d.multiline_text(xy, s, font=font(sz), fill=fill, anchor=anchor, stroke_width=sw or max(3, int(sz / 12)),
                     stroke_fill=(0, 0, 0, fill[3] if len(fill) == 4 else 255), align=align, spacing=10)

def wrap(s, sz, maxw):
    words, lines, cur = s.split(), [], ""
    for w_ in words:
        test = (cur + " " + w_).strip()
        if font(sz).getlength(test) > maxw and cur: lines.append(cur); cur = w_
        else: cur = test
    if cur: lines.append(cur)
    return lines

def make_bg(c1, c2, seed=1):
    img = Image.new("RGBA", (W, H))
    a = np.linspace(0, 1, H)[:, None]; b = np.linspace(0, 1, W)[None, :]
    k = np.clip(b * 0.8 + a * 0.2, 0, 1)[..., None]
    base = (np.array(dark(c1, 0.22))[None, None] * (1 - k) + np.array(dark(c2, 0.22))[None, None] * k)
    vign = 1 - 0.65 * (((b - 0.5) ** 2 * 1.6 + (a - 0.45) ** 2) * 2.2)
    arr = np.clip(base * np.clip(vign, 0.15, 1)[..., None] + 6, 0, 255).astype(np.uint8)
    img = Image.fromarray(np.dstack([arr, np.full((H, W), 255, np.uint8)]), "RGBA")
    return img

BG_CACHE = {}
def bg(c1, c2):
    k = (c1, c2)
    if k not in BG_CACHE: BG_CACHE[k] = make_bg(c1, c2)
    return BG_CACHE[k].copy()

def stars(img, t, col=(255, 255, 255), n=90, speed=40):
    d = ImageDraw.Draw(img); rnd = random.Random(4)
    for _ in range(n):
        x, y, s, p = rnd.random() * W, rnd.random() * H, rnd.random() * 2.5 + 0.6, rnd.random()
        y = (y - t * speed * s) % H
        a = int(120 + 120 * math.sin(t * 2 + p * 9))
        d.ellipse([x - s, y - s, x + s, y + s], fill=col + (max(0, a),))

# ------------------------------------------------------------------ wheel
WR = 380
def make_wheel():
    ss = 2; R = WR * ss
    img = Image.new("RGBA", (2 * R + 8, 2 * R + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img); c = R + 4
    for i, name in enumerate(ROSTER):
        col = CH[name][1]
        fill = dark(col, 0.55 if i % 2 else 0.75)
        d.pieslice([c - R, c - R, c + R, c + R], i * SLICE, (i + 1) * SLICE, fill=fill + (255,), outline=(10, 10, 16, 255), width=6)
    for i, name in enumerate(ROSTER):
        a = i * SLICE + SLICE / 2
        sz = 34 * ss if len(name) < 9 else 28 * ss
        tw = int(font(sz).getlength(name)) + 20
        timg = Image.new("RGBA", (tw, sz + 24), (0, 0, 0, 0))
        ImageDraw.Draw(timg).text((tw - 10, (sz + 24) / 2), name, font=font(sz), fill=(255, 255, 255, 255), anchor="rm",
                                  stroke_width=5, stroke_fill=(0, 0, 0, 255))
        rot = timg.rotate(-a, expand=True, resample=Image.BICUBIC)
        rr = R - 30 * ss - tw / 2
        px, py = c + math.cos(math.radians(a)) * rr, c + math.sin(math.radians(a)) * rr
        img.alpha_composite(rot, (int(px - rot.width / 2), int(py - rot.height / 2)))
    d.ellipse([c - R, c - R, c + R, c + R], outline=(240, 200, 90, 255), width=16)
    return img.resize((2 * WR + 4, 2 * WR + 4), Image.LANCZOS)
WHEEL = make_wheel()

def wheel_angle(target, t, T, turns, start=0.0):
    a_i = ROSTER.index(target) * SLICE + SLICE / 2
    final = a_i % 360 + 360 * turns
    return lerp(start, final, equart(t / T))

def draw_wheel(img, cx, cy, rot, t, highlight=None, hk=0.0):
    w = WHEEL.rotate(rot, resample=Image.BICUBIC)
    sh = layer(); ImageDraw.Draw(sh).ellipse([cx - WR - 10, cy - WR - 10, cx + WR + 10, cy + WR + 10], fill=(0, 0, 0, 200))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    img.alpha_composite(w, (int(cx - w.width / 2), int(cy - w.height / 2)))
    d = ImageDraw.Draw(img)
    for k in range(24):  # rim lights
        a = math.radians(k * 15)
        on = (k + int(t * 8)) % 2 == 0
        x, y = cx + math.cos(a) * (WR + 2), cy + math.sin(a) * (WR + 2)
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 240, 180, 255) if on else (120, 90, 40, 255))
    if highlight and hk > 0:  # winning slice glow (under the pointer, angle 0)
        L = layer(); dl = ImageDraw.Draw(L)
        dl.pieslice([cx - WR, cy - WR, cx + WR, cy + WR], -SLICE / 2, SLICE / 2, outline=(255, 255, 255, int(255 * hk)), width=10)
        glow(img, L, 18, 2.0 * (0.6 + 0.4 * math.sin(t * 14))); img.alpha_composite(L)
    # hub
    d.ellipse([cx - 70, cy - 70, cx + 70, cy + 70], fill=(20, 18, 28, 255), outline=GOLD + (255,), width=8)
    d.text((cx, cy), "SPIN", font=font(34), fill=GOLD + (255,), anchor="mm")
    # pointer (right side)
    px = cx + WR + 6
    L = layer(); ImageDraw.Draw(L).polygon([(px - 46, cy), (px + 30, cy - 36), (px + 30, cy + 36)], fill=(255, 255, 255, 255))
    glow(img, L, 14, 1.6); img.alpha_composite(L)
    ImageDraw.Draw(img).polygon([(px - 40, cy), (px + 26, cy - 30), (px + 26, cy + 30)], fill=RED + (255,))

W1 = (540, 610); W2 = (540, 1390)
def spin_rot(r, which, t):
    target = ROUNDS[r]["L" if which == 0 else "R"]
    T = 3.4 if which == 0 else 4.2
    turns = 4 + which + r
    return wheel_angle(target, t, T, turns), T

def scene_spin(t, dur, r):
    rd = ROUNDS[r]; cL, cR = CH[rd["L"]][1], CH[rd["R"]][1]
    img = bg((60, 30, 110), (20, 60, 110)); stars(img, t + r * 10)
    d = ImageDraw.Draw(img)
    stroke_text(d, (W / 2, 120), f"MATCHUP {r + 1} / {len(ROUNDS)}", 46, GOLD + (255,))
    for which, (cx, cy), name, col in ((0, W1, rd["L"], cL), (1, W2, rd["R"], cR)):
        rot, T = spin_rot(r, which, t)
        hk = clamp((t - T) / 0.2)
        draw_wheel(img, cx, cy, rot, t, highlight=name, hk=hk)
        d = ImageDraw.Draw(img)
        stroke_text(d, (cx - WR + 10, cy - WR - 10), f"FIGHTER {which + 1}", 32, (200, 200, 220, 255), anchor="lm")
        if hk > 0:
            k = back((t - T) / 0.35)
            L = layer(); dl = ImageDraw.Draw(L)
            tw = font(80).getlength(name) * k + 80
            dl.rounded_rectangle([cx - tw / 2, cy - 70 * k, cx + tw / 2, cy + 70 * k], radius=30, fill=dark(col, 0.35) + (235,), outline=col + (255,), width=6)
            glow(img, L, 24, 1.2); img.alpha_composite(L)
            d = ImageDraw.Draw(img)
            stroke_text(d, (cx, cy - 12 * k), name.upper(), 72 * k, WHITE + (255,))
            stroke_text(d, (cx, cy + 42 * k), CH[name][0], 28 * k, col + (255,))
    return img

# ------------------------------------------------------------------ fighters
S = 3.0; GROUND = 1440
POSES = {
    "idle":  dict(t=6, fu=20, ff=70, bu=-15, bf=40, ft=18, fs=-5, bt=-18, bs=-18),
    "dash":  dict(t=40, fu=-60, ff=-40, bu=70, bf=90, ft=75, fs=10, bt=-45, bs=-85),
    "punch": dict(t=20, fu=90, ff=90, bu=-30, bf=60, ft=45, fs=0, bt=-30, bs=-30),
    "slash": dict(t=35, fu=85, ff=100, bu=70, bf=95, ft=65, fs=5, bt=-35, bs=-55),
    "up":    dict(t=5, fu=160, ff=178, bu=150, bf=170, ft=40, fs=0, bt=-25, bs=-30),
    "cast":  dict(t=10, fu=90, ff=85, bu=85, bf=80, ft=30, fs=0, bt=-25, bs=-20),
    "hurt":  dict(t=-30, fu=-110, ff=-140, bu=130, bf=110, ft=30, fs=-30, bt=-25, bs=-60),
    "down":  dict(t=-80, fu=-160, ff=-170, bu=170, bf=175, ft=-70, fs=-90, bt=-80, bs=-95),
    "win":   dict(t=0, fu=165, ff=175, bu=-25, bf=10, ft=22, fs=0, bt=-22, bs=0),
}
def mixp(p, q, k): return {n: lerp(p[n], q[n], k) for n in p}

def joints(x, yoff, p, f):
    def v(a, L): r = math.radians(a); return (math.sin(r) * f * L * S, math.cos(r) * L * S)
    def add(a, b): return (a[0] + b[0], a[1] + b[1])
    kf = v(p["ft"], 46); ff_ = add(kf, v(p["fs"], 46)); kb = v(p["bt"], 46); fb = add(kb, v(p["bs"], 46))
    hipy = GROUND - max(ff_[1], fb[1], 0) + yoff; hip = (x, hipy)
    tr = math.radians(p["t"])
    neck = (x + math.sin(tr) * f * 72 * S, hipy - math.cos(tr) * 72 * S)
    head = (x + math.sin(tr) * f * 93 * S, hipy - math.cos(tr) * 93 * S)
    ef = add(neck, v(p["fu"], 36)); hf = add(ef, v(p["ff"], 36))
    eb = add(neck, v(p["bu"], 36)); hb = add(eb, v(p["bf"], 36))
    return dict(hip=hip, neck=neck, head=head, ef=ef, hf=hf, eb=eb, hb=hb, kf=add(hip, kf), ff=add(hip, ff_),
                kb=add(hip, kb), fb=add(hip, fb), fa=p["ff"], ba=p["bf"], f=f, tilt=p["t"])

def blade(J, hand="hf", ang="fa", L=150):
    r = math.radians(J[ang]); dx, dy = math.sin(r) * J["f"], math.cos(r); h = J[hand]
    return [(h[0] - dx * 20, h[1] - dy * 20), (h[0] + dx * L, h[1] + dy * L)]

def draw_body(d, J, col, extra, info):
    _, _, hair, weapon, band = info
    lw = 24 + extra
    segs = [("kb", "fb"), ("hip", "kb"), ("eb", "hb"), ("neck", "eb"), ("hip", "neck"), ("hip", "kf"),
            ("kf", "ff"), ("neck", "ef"), ("ef", "hf")]
    for a, b in segs:
        w = lw + (18 if (a, b) == ("hip", "neck") else 0)
        d.line([J[a], J[b]], fill=col, width=w)
        for p in (J[a], J[b]): d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=col)
    hx, hy = J["head"]; r = 19 * S + extra / 2
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=col)
    if weapon:
        L = 230 if weapon == "big" else 170
        d.line(blade(J, L=L), fill=col, width=(30 if weapon == "big" else 14) + extra)
        if weapon == "three":
            d.line(blade(J, "hb", "ba", 160), fill=col, width=14 + extra)
            d.line([(hx - 60 * J["f"], hy + 8), (hx + 90 * J["f"], hy + 2)], fill=col, width=10 + extra)
    if extra: return
    if hair:
        rnd = random.Random(sum(hair))
        for i in range(7):
            a = math.radians(-155 + i * 21 + J["tilt"] * J["f"])
            bx, by = hx + math.cos(a) * r * 0.85, hy + math.sin(a) * r * 0.85
            L = 1.8 + rnd.random() * 0.6
            tx, ty = hx + math.cos(a) * r * L, hy + math.sin(a) * r * L
            pa = a + 1.57
            d.polygon([(bx + math.cos(pa) * 12, by + math.sin(pa) * 12), (tx, ty), (bx - math.cos(pa) * 12, by - math.sin(pa) * 12)], fill=hair + (255,))
        d.chord([hx - r, hy - r * 1.05, hx + r, hy + r * 0.2], 180, 360, fill=hair + (255,))
    if band:
        d.line([(hx - r, hy - 6), (hx + r, hy - 6)], fill=band + (255,), width=10)
        d.line([(hx - r * J["f"], hy - 6), (hx - (r + 50) * J["f"], hy + 20)], fill=band + (255,), width=8)

def draw_fighter(img, J, info, aura_s=1.0, flashw=0.0):
    col = info[1]
    sh = layer(); ImageDraw.Draw(sh).ellipse([J['hip'][0] - 110, GROUND - 6, J['hip'][0] + 110, GROUND + 26], fill=(0, 0, 0, 170))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(8)))
    gl = layer(); draw_body(ImageDraw.Draw(gl), J, col + (255,), 18, info)
    glow(img, gl, 26, aura_s)
    body = (int(lerp(16, 255, flashw)),) * 3 + (255,)
    draw_body(ImageDraw.Draw(img), J, body, 0, info)

def orb(img, cx, cy, r, col, t):
    if r < 2: return
    L = layer(); d = ImageDraw.Draw(L)
    d.ellipse([cx - r * 1.9, cy - r * 1.9, cx + r * 1.9, cy + r * 1.9], fill=col + (90,))
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col + (255,))
    d.ellipse([cx - r * 0.5, cy - r * 0.5, cx + r * 0.5, cy + r * 0.5], fill=(255, 255, 255, 255))
    for i in range(4):
        a = t * 10 + i * 1.57
        d.arc([cx - r * 2.3, cy - r * 2.3, cx + r * 2.3, cy + r * 2.3], math.degrees(a), math.degrees(a) + 55, fill=col + (220,), width=6)
    glow(img, L, 36, 1.8); img.alpha_composite(L)

def sparks(img, cx, cy, seed, col, n=36, R=260):
    d = ImageDraw.Draw(img); rnd = random.Random(seed)
    for _ in range(n):
        a = rnd.random() * 6.28; r = rnd.uniform(40, R)
        d.line([(cx + math.cos(a) * r * 0.3, cy + math.sin(a) * r * 0.3), (cx + math.cos(a) * r, cy + math.sin(a) * r)],
               fill=col + (255,), width=rnd.randint(3, 7))

def slashes(img, seed, col, k, n=9):
    L = layer(); d = ImageDraw.Draw(L); rnd = random.Random(seed)
    for i in range(n):
        if k < i / n * 0.7: continue
        x, y = rnd.uniform(100, W - 100), rnd.uniform(700, 1500); a = rnd.uniform(-0.8, 0.8); l = rnd.uniform(250, 520)
        d.line([(x - math.cos(a) * l / 2, y - math.sin(a) * l / 2), (x + math.cos(a) * l / 2, y + math.sin(a) * l / 2)],
               fill=col + (255,), width=10)
        d.line([(x - math.cos(a) * l / 2, y - math.sin(a) * l / 2), (x + math.cos(a) * l / 2, y + math.sin(a) * l / 2)],
               fill=(255, 255, 255, 255), width=3)
    glow(img, L, 16, 1.8); img.alpha_composite(L)

def speedlines(img, seed, col=(255, 255, 255)):
    d = ImageDraw.Draw(img); rnd = random.Random(seed)
    for _ in range(30):
        y = rnd.randint(500, 1600); x = rnd.randint(-300, W); l = rnd.randint(160, 520)
        d.line([(x, y), (x + l, y)], fill=col + (rnd.randint(60, 170),), width=rnd.randint(2, 4))

# ------------------------------------------------------------------ fight HUD
HOME = {"L": 290, "R": 790}
def hp_at(r, i_hit_done):
    hp = {"L": 100.0, "R": 100.0}
    for side, _, _, dmg, _ in ROUNDS[r]["hits"][:i_hit_done]:
        hp["R" if side == "L" else "L"] -= dmg
    return hp

def hp_now(r, lt):
    """current hp and delayed (lag) hp, with damage applied at impact (0.55s into each hit)."""
    hits = ROUNDS[r]["hits"]
    cur = {"L": 100.0, "R": 100.0}; lag = {"L": 100.0, "R": 100.0}
    for j, (side, _, _, dmg, _) in enumerate(hits):
        tgt = "R" if side == "L" else "L"; ti = j * HIT + 0.55
        cur[tgt] -= dmg * eout((lt - ti) / 0.12) if lt > ti else 0
        lag[tgt] -= dmg * ease((lt - ti - 0.45) / 0.5) if lt > ti + 0.45 else 0
    return cur, lag

def hud(img, r, cur, lag, timer, t):
    rd = ROUNDS[r]; d = ImageDraw.Draw(img)
    bw, by, bh = 400, 150, 54
    for side, name in (("L", rd["L"]), ("R", rd["R"])):
        col = CH[name][1]
        x0 = 60 if side == "L" else W - 60 - bw
        d.rounded_rectangle([x0 - 6, by - 6, x0 + bw + 6, by + bh + 6], radius=14, fill=(0, 0, 0, 220), outline=(255, 255, 255, 200), width=4)
        d.rectangle([x0, by, x0 + bw, by + bh], fill=(60, 10, 15, 255))
        def bar(v, c):
            w_ = bw * clamp(v / 100)
            if side == "L": d.rectangle([x0 + bw - w_, by, x0 + bw, by + bh], fill=c)
            else: d.rectangle([x0, by, x0 + w_, by + bh], fill=c)
        bar(lag[side], (255, 255, 255, 255))
        hpc = (60, 230, 90) if cur[side] > 50 else ((255, 200, 50) if cur[side] > 25 else (240, 50, 50))
        bar(cur[side], hpc + (255,))
        d.rectangle([x0, by, x0 + bw, by + bh * 0.35], fill=(255, 255, 255, 50))
        stroke_text(d, (x0 if side == "L" else x0 + bw, by + bh + 40), name.upper(), 42, col + (255,), anchor="lm" if side == "L" else "rm")
        stroke_text(d, (x0 if side == "L" else x0 + bw, by + bh + 82), CH[name][0], 24, (210, 210, 225, 255), anchor="lm" if side == "L" else "rm")
        hpv = max(0, int(round(cur[side])))
        stroke_text(d, (x0 + 14 if side == "L" else x0 + bw - 14, by + bh / 2), f"{hpv}%", 30, WHITE + (255,),
                    anchor="lm" if side == "L" else "rm")
    d.rounded_rectangle([W / 2 - 62, by - 14, W / 2 + 62, by + bh + 22], radius=16, fill=(15, 15, 25, 240), outline=GOLD + (255,), width=5)
    stroke_text(d, (W / 2, by + bh / 2 + 4), str(timer), 64, GOLD + (255,))
    stroke_text(d, (W / 2, 80), f"ROUND {r + 1}", 40, WHITE + (255,))

def panel(img, title, lines, alpha=1.0, col=GOLD):
    if alpha <= 0: return
    L = layer(); d = ImageDraw.Draw(L)
    y0 = 1510
    d.rounded_rectangle([50, y0, W - 50, 1895], radius=28, fill=(8, 8, 16, int(225 * alpha)), outline=col + (int(255 * alpha),), width=5)
    stroke_text(d, (90, y0 + 48), title, 40, col + (int(255 * alpha),), anchor="lm")
    y = y0 + 100
    for text, a in lines:
        for k, ln in enumerate(wrap(text, 31, W - 200)):
            d.text((110 if k else 90, y), ("• " if k == 0 else "") + ln, font=font(31),
                   fill=(235, 238, 245, int(255 * alpha * a)), anchor="la")
            y += 41
        y += 6
    img.alpha_composite(L)

def arena(r, t):
    rd = ROUNDS[r]; cL, cR = CH[rd["L"]][1], CH[rd["R"]][1]
    img = bg(cL, cR); stars(img, t, n=60, speed=15)
    d = ImageDraw.Draw(img)
    # floor grid
    hy = GROUND - 90
    d.rectangle([0, hy, W, H], fill=(10, 10, 18, 255))
    for i in range(-12, 13):
        d.line([(W / 2 + i * 40, hy), (W / 2 + i * 260, H)], fill=(120, 120, 200, 70), width=2)
    for j in range(10):
        y = hy + (j / 10) ** 2 * (H - hy) + ((t * 60) % 40) * (j / 10)
        d.line([(0, y), (W, y)], fill=(120, 120, 200, 60), width=2)
    d.line([(0, hy), (W, hy)], fill=(200, 200, 255, 160), width=3)
    return img

def fighter_state(r, lt, side):
    """returns x, yoff, pose dict for side at local fight time lt"""
    hits = ROUNDS[r]["hits"]; j = min(int(lt // HIT), len(hits) - 1); u = lt - j * HIT
    atk, kind = hits[j][0], hits[j][1]
    home = HOME[side]; other = HOME["R" if side == "L" else "L"]
    me_atk = (side == atk)
    if me_atk:
        if kind == "melee":
            if u < 0.35: return lerp(home, other - (other - home) * 0.38, ease(u / 0.35)), 0, mixp(POSES["idle"], POSES["dash"], ease(u / 0.2))
            if u < 0.9: return other - (other - home) * 0.38, 0, mixp(POSES["up"], POSES["slash"], ease((u - 0.35) / 0.2))
            return lerp(other - (other - home) * 0.38, home, ease((u - 0.9) / 0.5)), 0, mixp(POSES["slash"], POSES["idle"], ease((u - 0.9) / 0.4))
        if kind == "proj":
            p = POSES["cast"] if 0.2 < u < 1.1 else POSES["idle"]
            return home, 0, mixp(POSES["idle"], p, ease(u / 0.2) if u < 1.1 else 1 - ease((u - 1.1) / 0.3))
        # big
        if u < 0.4: return home, -60 * ease(u / 0.4), mixp(POSES["idle"], POSES["up"], ease(u / 0.3))
        if u < 0.9: return lerp(home, other - (other - home) * 0.3, ease((u - 0.4) / 0.15)), 0, POSES["punch"] if not CH[ROUNDS[r][side]][3] else POSES["slash"]
        return lerp(other - (other - home) * 0.3, home, ease((u - 0.9) / 0.5)), 0, mixp(POSES["slash"], POSES["idle"], ease((u - 0.9) / 0.4))
    # defender
    if u < 0.55: return home, 0, POSES["idle"]
    push = (1 if side == "R" else -1) * 70
    k = eout((u - 0.55) / 0.25)
    if u < 1.1: return home + push * k, -30 * math.sin(clamp((u - 0.55) / 0.5) * math.pi), POSES["hurt"]
    return lerp(home + push, home, ease((u - 1.1) / 0.5)), 0, mixp(POSES["hurt"], POSES["idle"], ease((u - 1.1) / 0.4))

def scene_fight(t, dur, r, shake_out):
    rd = ROUNDS[r]; hits = rd["hits"]
    j = min(int(t // HIT), len(hits) - 1); u = t - j * HIT
    side, kind, move, dmg, expl = hits[j]
    img = arena(r, t)
    if kind == "big" and 0.2 < u < 1.3:
        tint = CH[rd[side]][1]
        img.alpha_composite(Image.new("RGBA", (W, H), dark(tint, 0.4) + (int(120 * math.sin(clamp((u - 0.2) / 1.1) * math.pi)),)))
    bob = math.sin(t * 5) * 6
    for s_ in ("L", "R"):
        x, yo, p = fighter_state(r, t, s_)
        J = joints(x, yo + (bob if p is POSES["idle"] else 0), p, 1 if s_ == "L" else -1)
        fl = 0.8 if (s_ != side and 0.55 <= u < 0.62) else 0.0
        draw_fighter(img, J, CH[rd[s_]], aura_s=1.0 + (0.9 if (s_ == side and kind == "big" and u < 1.2) else 0), flashw=fl)
        if s_ == side: AJ = J
    tgt = "R" if side == "L" else "L"; tx = HOME[tgt]; ty = GROUND - 290
    col = CH[rd[side]][1]
    if kind == "proj" and 0.2 < u < 0.6:
        k = (u - 0.2) / 0.35; hx, hy = AJ["hf"]
        orb(img, lerp(hx, tx, eout(k)), lerp(hy, ty, eout(k)), 34, col, t)
    if 0.35 < u < 0.55 and kind != "proj": speedlines(img, int(t * FPS), col)
    if 0.55 <= u < 0.85:
        sparks(img, tx, ty, int(t * FPS), col, R=260 if kind != "big" else 420)
        L = layer(); dl = ImageDraw.Draw(L); k = (u - 0.55) / 0.3; rr = 60 + k * (300 if kind != "big" else 600)
        dl.ellipse([tx - rr, ty - rr * 0.7, tx + rr, ty + rr * 0.7], outline=col + (int(255 * (1 - k)),), width=18)
        glow(img, L, 20, 2.0); img.alpha_composite(L)
    if kind == "big" and 0.5 < u < 1.0 and move in ("MALEVOLENT SHRINE",): slashes(img, int(t * FPS), col, (u - 0.5) / 0.4, 14)
    if kind == "big" and 0.45 < u < 0.7: orb(img, tx, ty, 70 * eout((u - 0.45) / 0.1) * (1 - (u - 0.45) / 0.25), col, t)
    if 0.55 <= u < 0.75:  # damage number
        d = ImageDraw.Draw(img); k = back((u - 0.55) / 0.15)
        stroke_text(d, (tx, ty - 200 - (u - 0.55) * 200), f"-{dmg}%", 64 * k, (255, 80, 80, 255))
    # move name caption
    d = ImageDraw.Draw(img)
    if 0.1 < u < 1.5:
        k = back((u - 0.1) / 0.2); a = int(255 * clamp((1.5 - u) / 0.2))
        stroke_text(d, (W / 2, 470), move, (90 if len(move) < 12 else 70) * k, col + (a,), sw=8)
        stroke_text(d, (W / 2, 390), rd[side].upper(), 38, (230, 230, 240, a))
    cur, lag = hp_now(r, t)
    hud(img, r, cur, lag, max(0, 99 - int(t * 3)), t)
    lines = [(h[4], clamp((t - (k_ * HIT + 0.6)) / 0.3)) for k_, h in enumerate(hits) if h[4] and t > k_ * HIT + 0.6]
    panel(img, "WHY?", lines[-3:])
    shake_out[0] = (34 if kind == "big" else 18) * clamp(1 - (u - 0.55) / 0.35) if u > 0.55 else 0
    shake_out[1] = 0.55 <= u < 0.6 and kind == "big"
    return img

def scene_ko(t, dur, r, shake_out):
    rd = ROUNDS[r]; ws = rd["winner"]; ls = "R" if ws == "L" else "L"
    lt = len(rd["hits"]) * HIT
    img = arena(r, lt + t)
    J = joints(HOME[ws], 0, mixp(POSES["idle"], POSES["win"], ease((t - 0.6) / 0.4)), 1 if ws == "L" else -1)
    draw_fighter(img, J, CH[rd[ws]], aura_s=1.6)
    J2 = joints(HOME[ls] + (10 if ls == "R" else -10), 0, mixp(POSES["hurt"], POSES["down"], ease(t / 0.5)), 1 if ls == "L" else -1)
    draw_fighter(img, J2, CH[rd[ls]], aura_s=0.25)
    cur, lag = hp_now(r, lt + 5)
    hud(img, r, cur, lag, max(0, 99 - int(lt * 3)), t)
    d = ImageDraw.Draw(img)
    if t < 1.4:
        k = back(t / 0.25); a = int(255 * clamp((1.4 - t) / 0.25))
        stroke_text(d, (W / 2, 620), "K.O.", 230 * k, (255, 60, 60, a), sw=14)
    else:
        k = back((t - 1.4) / 0.3); wcol = CH[rd[ws]][1]
        L = layer(); stroke_text(ImageDraw.Draw(L), (W / 2, 560), "WINNER", 64 * k, GOLD + (255,))
        stroke_text(ImageDraw.Draw(L), (W / 2, 670), rd[ws].upper(), 120 * k if len(rd[ws]) < 9 else 96 * k, wcol + (255,), sw=10)
        glow(img, L, 20, 1.0); img.alpha_composite(L)
    panel(img, f"WHY {rd[ws].upper()} WINS", [(rd["reason"], clamp((t - 1.0) / 0.4))], col=CH[rd[ws]][1])
    shake_out[0] = 30 * clamp(1 - t / 0.5)
    shake_out[1] = t < 0.06
    return img

def scene_vs(t, dur, r):
    rd = ROUNDS[r]; cL, cR = CH[rd["L"]][1], CH[rd["R"]][1]
    img = bg(cL, cR)
    L = layer(); d = ImageDraw.Draw(L)
    kL = eout(t / 0.35); kR = eout((t - 0.1) / 0.35)
    off = 200
    d.polygon([(-W * (1 - kL), 0), (W / 2 + off - W * (1 - kL), 0), (W / 2 - off - W * (1 - kL), H), (-W * (1 - kL), H)], fill=dark(cL, 0.75) + (255,))
    d.polygon([(W / 2 + off + W * (1 - kR), 0), (W * 2, 0), (W * 2, H), (W / 2 - off + W * (1 - kR), H)], fill=dark(cR, 0.75) + (255,))
    img.alpha_composite(L)
    stars(img, t * 4, n=120, speed=200)
    d = ImageDraw.Draw(img)
    stroke_text(d, (W * 0.3 - W * (1 - kL), 650), rd["L"].upper().replace(" ", "\n"), 104, WHITE + (255,), sw=9)
    stroke_text(d, (W * 0.3 - W * (1 - kL), 830 if " " in rd["L"] else 750), CH[rd["L"]][0], 34, (255, 255, 255, 220))
    stroke_text(d, (W * 0.7 + W * (1 - kR), 1250), rd["R"].upper().replace(" ", "\n"), 104, WHITE + (255,), sw=9)
    stroke_text(d, (W * 0.7 + W * (1 - kR), 1430 if " " in rd["R"] else 1350), CH[rd["R"]][0], 34, (255, 255, 255, 220))
    if t > 0.45:
        k = back((t - 0.45) / 0.25)
        L = layer(); stroke_text(ImageDraw.Draw(L), (W / 2, H / 2), "VS", 260 * k, GOLD + (255,), sw=14)
        glow(img, L, 30, 1.4); img.alpha_composite(L)
    return img

def scene_intro(t, dur):
    img = bg((70, 30, 120), (20, 70, 120)); stars(img, t, n=140, speed=120)
    draw_wheel(img, W / 2, 1150, t * 220, t)
    d = ImageDraw.Draw(img)
    k1, k2 = back(t / 0.3), back((t - 0.4) / 0.3)
    stroke_text(d, (W / 2, 330), "SPIN THE\nWHEEL", 130 * k1, GOLD + (255,), sw=12)
    if t > 0.4: stroke_text(d, (W / 2, 560), "anime vs fighting games", 46 * k2, WHITE + (255,))
    if t > 0.9: stroke_text(d, (W / 2, 1700), "Who beats who?", 60 * back((t - 0.9) / 0.3), (255, 120, 120, 255))
    return img

def scene_outro(t, dur):
    img = bg((70, 30, 120), (20, 70, 120)); stars(img, t, n=140, speed=60)
    d = ImageDraw.Draw(img)
    stroke_text(d, (W / 2, 420), "RESULTS", 110, GOLD + (255,), sw=10)
    for i, rd in enumerate(ROUNDS):
        k = back((t - 0.2 - i * 0.25) / 0.3)
        if k <= 0: continue
        w = rd[rd["winner"]]; l = rd["R" if rd["winner"] == "L" else "L"]
        y = 640 + i * 200
        d.rounded_rectangle([90, y - 75, W - 90, y + 75], radius=26, fill=(10, 10, 20, 220), outline=CH[w][1] + (255,), width=5)
        stroke_text(d, (W / 2, y - 18), f"{w}  beats  {l}", 52 * k, WHITE + (255,))
        stroke_text(d, (W / 2, y + 40), f"{CH[w][0]}  vs  {CH[l][0]}", 28 * k, CH[w][1] + (255,))
    if t > 1.2:
        stroke_text(d, (W / 2, 1440), "Agree? Comment\nwho YOU would spin!", 58, (255, 120, 120, 255))
    stroke_text(d, (W / 2, 1830), "fan-made matchup", 26, (170, 170, 190, 255))
    return img

def frame(t):
    name, lt, dur, r, _ = locate(t)
    shake = [0, False]
    if name == "intro": img = scene_intro(lt, dur)
    elif name == "spin": img = scene_spin(lt, dur, r)
    elif name == "vs": img = scene_vs(lt, dur, r)
    elif name == "fight": img = scene_fight(lt, dur, r, shake)
    elif name == "ko": img = scene_ko(lt, dur, r, shake)
    else: img = scene_outro(lt, dur)
    out = img.convert("RGB")
    if shake[0] > 0.5:
        rnd = random.Random(int(t * FPS))
        dx, dy = rnd.uniform(-shake[0], shake[0]), rnd.uniform(-shake[0], shake[0])
        z = 1.03
        out = out.transform((W, H), Image.EXTENT, (W * (z - 1) / 2 + dx, H * (z - 1) / 2 + dy,
                                                    W - W * (z - 1) / 2 + dx, H - H * (z - 1) / 2 + dy), Image.BILINEAR)
    if shake[1]: out = ImageOps.invert(out)
    # transitions: quick white flash at segment starts (except fight)
    if name in ("vs", "ko") and lt < 0.12: out = Image.blend(out, Image.new("RGB", (W, H), (255, 255, 255)), 1 - lt / 0.12)
    if name in ("spin", "outro") and lt < 0.25: out = Image.blend(Image.new("RGB", (W, H)), out, lt / 0.25)
    if name == "ko" and lt > dur - 0.25 or name == "intro" and lt > dur - 0.2:
        out = Image.blend(out, Image.new("RGB", (W, H)), clamp((lt - (dur - 0.25)) / 0.25))
    if t > TOTAL - 0.5: out = Image.blend(out, Image.new("RGB", (W, H)), clamp((t - (TOTAL - 0.5)) / 0.5))
    return out

def render_bytes(i): return frame(i / FPS).tobytes()

# ------------------------------------------------------------------ audio
def make_audio(path):
    n = int(TOTAL * SR); tt = np.arange(n) / SR; rng = np.random.default_rng(3)
    out = np.zeros(n)
    bpm = 150; beat = 60 / bpm
    step = (tt // (beat / 2)).astype(int); ph = tt % (beat / 2)
    roots = np.array([55, 55, 65.4, 49])[(tt // (beat * 8)).astype(int) % 4]
    bass = 0.07 * np.sign(np.sin(2 * np.pi * roots * tt)) * np.exp(-ph * 5)
    kph = tt % beat
    kick = 0.38 * np.sin(2 * np.pi * (48 + 130 * np.exp(-kph * 35)) * kph) * np.exp(-kph * 9)
    sph = (tt + beat) % (beat * 2)
    snare = 0.13 * rng.normal(size=n) * np.exp(-sph * 18)
    hat = 0.035 * rng.normal(size=n) * np.exp(-((tt + beat / 2) % (beat / 2)) * 70)
    arp_notes = np.array([220, 261.6, 329.6, 392, 329.6, 261.6, 220, 196])
    af = arp_notes[((tt // (beat / 4)).astype(int)) % 8] * (roots / 55)
    aph = tt % (beat / 4)
    arp = 0.035 * np.sign(np.sin(2 * np.pi * af * tt)) * np.exp(-aph * 14)
    music = bass + kick + snare + hat + arp
    gate = np.ones(n)
    acc = 0
    for name, dur, r in SEGS:
        if name == "ko": gate[int(acc * SR):int((acc + 0.9) * SR)] = 0.2
        acc += dur
    out += music * gate * 0.8

    def put(at, sig):
        i = int(at * SR); e = min(n, i + len(sig))
        if i < n: out[i:e] += sig[:e - i]
    def env(L, a): x = np.arange(int(L * SR)) / SR; return x, np.exp(-x * a)
    def boom(at, g=1.0):
        x, e = env(1.8, 2.4); put(at, g * (0.9 * np.sin(2 * np.pi * (34 + 140 * np.exp(-x * 7)) * x) * e + 0.35 * rng.normal(size=len(x)) * np.exp(-x * 7)))
    def hit(at, g=1.0):
        x, e = env(0.45, 10); put(at, g * (0.7 * np.sin(2 * np.pi * (80 + 300 * np.exp(-x * 25)) * x) * e + 0.5 * rng.normal(size=len(x)) * np.exp(-x * 30)))
    def whoosh(at, L=0.45, g=1.0):
        x = np.arange(int(L * SR)) / SR; nz = np.convolve(rng.normal(size=len(x)), np.ones(25) / 25, "same")
        put(at, g * 1.6 * nz * np.sin(np.pi * x / L) ** 2)
    def click(at, g=0.25):
        x, e = env(0.03, 160); put(at, g * np.sin(2 * np.pi * 2200 * x) * e)
    def ding(at):
        x, e = env(1.0, 3); put(at, 0.18 * (np.sin(2 * np.pi * 880 * x) + 0.6 * np.sin(2 * np.pi * 1320 * x)) * e)
    def charge(at, L, f0, f1, g=0.15):
        x = np.arange(int(L * SR)) / SR; f = f0 + (f1 - f0) * x / L
        put(at, g * np.sin(2 * np.pi * np.cumsum(f) / SR) * (x / L))

    acc = 0
    for name, dur, r in SEGS:
        if name == "intro": boom(acc + 0.0, 0.7); hit(acc + 0.4)
        if name == "spin":
            for which in (0, 1):
                prev = None
                for ms in range(int(dur * 1000)):
                    rot, T = spin_rot(r, which, ms / 1000)
                    sl = int(rot // SLICE)
                    if prev is not None and sl != prev: click(acc + ms / 1000, 0.2 if which == 0 else 0.16)
                    prev = sl
                ding(acc + T); hit(acc + T, 0.6)
        if name == "vs": whoosh(acc, 0.4); whoosh(acc + 0.1, 0.4); boom(acc + 0.45)
        if name == "fight":
            for j, (side, kind, *_rest) in enumerate(ROUNDS[r]["hits"]):
                h0 = acc + j * HIT
                if kind == "big": charge(h0, 0.55, 120, 700)
                whoosh(h0 + 0.2, 0.35)
                (boom if kind == "big" else hit)(h0 + 0.55, 1.0)
        if name == "ko": boom(acc, 1.3); hit(acc + 1.4, 0.8); ding(acc + 1.4)
        if name == "outro": boom(acc + 0.1, 0.6)
        acc += dur
    out[-int(0.6 * SR):] *= np.linspace(1, 0, int(0.6 * SR))
    out = np.tanh(out * 1.1); out = out / np.abs(out).max() * 0.9
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((out * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    target = sys.argv[1]
    if len(sys.argv) > 2:
        os.makedirs(target, exist_ok=True)
        for ts in sys.argv[2:]: frame(float(ts)).save(os.path.join(target, f"t{float(ts):06.2f}.png"))
        sys.exit()
    wav = target + ".wav"; make_audio(wav)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "18",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", target],
                          stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for b in pool.imap(render_bytes, range(int(TOTAL * FPS)), chunksize=6):
            ff.stdin.write(b)
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("done", TOTAL)
