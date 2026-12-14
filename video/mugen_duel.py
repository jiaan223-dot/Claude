"""Spin-the-wheel battles, MUGEN style (landscape 1920x1080).

Usage:  python3 mugen_battle.py out.mp4              # full render
        python3 mugen_battle.py preview_dir 3 9 15    # PNG frames at given times
"""
import math, os, random, subprocess, sys, wave
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps

W, H, FPS, SR = 1920, 1080, 30, 44100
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
def dark(c, k): return tuple(int(min(255, v * k)) for v in c)
WHITE = (245, 248, 255); GOLD = (255, 205, 60); RED = (240, 50, 60); BLACK = (0, 0, 0)

# ------------------------------------------------------------------ roster
# series, aura, outfit: top, bottom, skin, hair, band, weapon, coat, belt, extra
def C(series, aura, top, bottom, hair, skin=(235, 190, 150), band=None, weapon=None, coat=False, belt=None, extra=None):
    return dict(series=series, aura=aura, top=top, bottom=bottom, hair=hair, skin=skin, band=band, weapon=weapon,
                coat=coat, belt=belt, extra=extra)
CH = {
    "Gojo": C("Jujutsu Kaisen", (90, 200, 255), (28, 30, 48), (28, 30, 48), (245, 245, 255), band=(15, 15, 20), coat=True),
    "Sukuna": C("Jujutsu Kaisen", (235, 45, 70), (235, 230, 222), (45, 40, 45), (255, 150, 170), coat=True, belt=(40, 40, 50), extra="marks"),
    "Asta": C("Black Clover", (200, 30, 50), (30, 30, 36), (70, 60, 50), (190, 190, 180), band=(20, 20, 20), weapon="big"),
    "Yuno": C("Black Clover", (60, 220, 140), (40, 42, 64), (230, 230, 230), (35, 35, 45), coat=True),
    "Goku": C("Dragon Ball", (255, 150, 40), (255, 130, 30), (255, 130, 30), (25, 25, 25), belt=(40, 80, 200)),
    "Vegeta": C("Dragon Ball", (70, 120, 255), (40, 70, 200), (40, 70, 200), (25, 25, 25)),
    "Naruto": C("Naruto", (255, 175, 40), (255, 140, 30), (255, 140, 30), (255, 220, 60), band=(70, 80, 110)),
    "Sasuke": C("Naruto", (150, 80, 255), (230, 230, 235), (40, 40, 60), (25, 25, 45), weapon="sword", belt=(120, 80, 200)),
    "Luffy": C("One Piece", (240, 50, 50), (220, 40, 40), (60, 100, 200), (25, 25, 25), extra="hat"),
    "Zoro": C("One Piece", (50, 205, 95), (40, 120, 60), (40, 40, 40), (110, 220, 120), weapon="three", coat=True, belt=(120, 30, 30)),
    "Ichigo": C("Bleach", (255, 120, 40), (20, 20, 22), (20, 20, 22), (255, 140, 50), weapon="big", coat=True),
    "Aizen": C("Bleach", (170, 90, 235), (232, 232, 235), (232, 232, 235), (100, 65, 40), weapon="sword", coat=True),
    "Tanjiro": C("Demon Slayer", (40, 195, 175), (30, 120, 90), (30, 30, 40), (130, 35, 35), weapon="sword", coat=True, extra="checker"),
    "Rengoku": C("Demon Slayer", (255, 110, 30), (240, 238, 230), (30, 30, 35), (255, 200, 60), weapon="sword", coat=True),
    "Saitama": C("One Punch Man", (255, 225, 60), (250, 220, 60), (250, 220, 60), None, coat=True, belt=(20, 20, 20)),
    "Genos": C("One Punch Man", (255, 170, 70), (30, 30, 30), (45, 45, 45), (240, 220, 120), skin=(185, 185, 195)),
    "Ryu": C("Street Fighter", (235, 235, 250), (240, 240, 235), (240, 240, 235), (60, 40, 30), band=(220, 30, 40), belt=(20, 20, 20)),
    "Ken": C("Street Fighter", (255, 90, 50), (220, 40, 40), (220, 40, 40), (250, 210, 90), belt=(20, 20, 20)),
    "Jin": C("Tekken", (220, 40, 40), (25, 25, 28), (25, 25, 28), (25, 25, 25)),
    "Kazuya": C("Tekken", (165, 60, 255), (235, 190, 150), (230, 230, 235), (25, 25, 25), belt=(30, 30, 30)),
    "Liu Kang": C("Mortal Kombat", (255, 85, 30), (235, 190, 150), (25, 25, 25), (25, 25, 25), band=(220, 30, 30), belt=(200, 30, 30)),
    "Scorpion": C("Mortal Kombat", (255, 210, 40), (240, 200, 40), (25, 25, 25), None, extra="hood", belt=(25, 25, 25)),
    "Sol Badguy": C("Guilty Gear", (235, 45, 30), (190, 30, 30), (50, 45, 45), (150, 95, 60), band=(230, 30, 30), weapon="sword", belt=(30, 30, 30)),
    "Ky Kiske": C("Guilty Gear", (110, 190, 255), (50, 80, 180), (235, 235, 240), (250, 230, 160), weapon="sword", coat=True),
}
ROSTER = list(CH); N = len(ROSTER); SLICE = 360 / N

# Matchups were drawn at random (one video per match); each fight is best of 3 rounds.
MATCHES = [
    dict(L="Sukuna", R="Zoro", winner="L",
         reason="Malevolent Shrine slices everything in range nonstop, and Sukuna heals with Reverse Cursed Technique.",
         rounds=[
            ("L", [("R", "combo", "ONI GIRI", 14, "Zoro's Haki-coated swords can actually cut Sukuna."),
                   ("L", "proj", "DISMANTLE", 22, "Dismantle fires invisible slashes from range."),
                   ("R", "proj", "FLYING SLASH", 12, "Zoro can cut from a distance too."),
                   ("L", "combo", "CLEAVE", 28, "Cleave adjusts to its target's toughness, so it cuts deep."),
                   ("R", "combo", "TATSUMAKI", 16, None),
                   ("R", "combo", "SANTORYU", 10, "Three-Sword Style keeps Sukuna on the defensive."),
                   ("L", "bigko", "FUGA", 50, "Fuga, Sukuna's fire arrow, takes round 1.")]),
            ("R", [("L", "proj", "DISMANTLE", 20, "Sukuna keeps his distance again."),
                   ("R", "combo", "ONI GIRI", 18, "Zoro's Observation Haki reads the invisible slashes."),
                   ("R", "big", "ASURA", 30, "Asura: nine swords, three heads, and it hits."),
                   ("L", "combo", "CLEAVE", 25, None),
                   ("R", "combo", "KING OF HELL", 22, "Conqueror's Haki boosts every cut Zoro makes."),
                   ("L", "proj", "DISMANTLE", 15, None),
                   ("R", "bigko", "PURGATORY ONI GIRI", 30, "Zoro takes round 2! Sukuna underestimated him.")]),
            ("L", [("R", "combo", "ONI GIRI", 15, "Zoro goes all in to finish it."),
                   ("L", "proj", "DISMANTLE", 25, "Sukuna stops holding back."),
                   ("R", "big", "ASURA", 25, "Asura lands again..."),
                   ("L", "combo", "CLEAVE", 30, "...but Sukuna heals with Reverse Cursed Technique and keeps going."),
                   ("R", "combo", "KING OF HELL", 15, None),
                   ("L", "final", "MALEVOLENT SHRINE", 45, "Domain Expansion: a guaranteed hit on everything in range.")])]),
    dict(L="Liu Kang", R="Sol Badguy", winner="L",
         reason="As the Fire God and Keeper of Time, Liu Kang has rebuilt whole timelines. Sol can't reach that level.",
         rounds=[
            ("R", [("L", "proj", "DRAGON FIRE", 15, "Liu Kang opens with fireballs from range."),
                   ("R", "combo", "GUN FLAME", 18, "Sol answers with a wave of fire."),
                   ("R", "combo", "VOLCANIC VIPER", 22, "Volcanic Viper is a rising fire uppercut."),
                   ("L", "combo", "BICYCLE KICK", 20, "Liu Kang's Bicycle Kick: a rapid flurry of kicks."),
                   ("L", "proj", "FLYING DRAGON", 12, None),
                   ("R", "big", "DRAGON INSTALL", 35, "Dragon Install unlocks Sol's Gear power."),
                   ("R", "bigko", "TYRANT RAVE", 25, "Sol takes round 1 with raw power.")]),
            ("L", [("R", "combo", "BANDIT REVOLVER", 20, "Sol keeps the pressure on."),
                   ("L", "combo", "DRAGON'S BITE", 22, "Liu Kang draws on his Shaolin training."),
                   ("L", "proj", "DRAGON FIRE", 15, None),
                   ("R", "proj", "GUN FLAME", 15, None),
                   ("L", "big", "DRAGON FORM", 35, "Liu Kang turns into a fire dragon."),
                   ("L", "bigko", "FLAME FIST", 28, "Liu Kang evens it up, 1-1.")]),
            ("L", [("R", "big", "DRAGON INSTALL", 30, "Sol goes full Gear from the start."),
                   ("L", "combo", "BICYCLE KICK", 20, "Liu Kang stays calm under pressure."),
                   ("R", "combo", "VOLCANIC VIPER", 25, None),
                   ("L", "proj", "DRAGON FIRE", 20, "His flames are older than Sol's."),
                   ("L", "final", "FIRE GOD", 60, "Liu Kang ascends to his god form.")])]),
    dict(L="Tanjiro", R="Ryu", winner="R",
         reason="Ryu shrugs off huge hits and his ki keeps growing. Tanjiro is still only human-level tough.",
         rounds=[
            ("R", [("L", "combo", "WATER WHEEL", 15, "Tanjiro's sword gives him reach and cutting power."),
                   ("R", "proj", "HADOKEN", 18, "Ryu's ki blasts hit from range."),
                   ("R", "combo", "TATSUMAKI", 20, "Tatsumaki: a spinning hurricane kick."),
                   ("L", "combo", "WATER SURFACE SLASH", 15, None),
                   ("R", "combo", "JOUDAN KICK", 22, "Ryu is a tank after decades of training."),
                   ("R", "bigko", "SHORYUKEN", 40, "Ryu takes round 1.")]),
            ("L", [("R", "proj", "HADOKEN", 15, None),
                   ("L", "combo", "WATER WHEEL", 18, "Tanjiro reads Ryu's movement with his sense of smell."),
                   ("L", "big", "HINOKAMI KAGURA", 30, "Sun Breathing is Tanjiro's strongest technique."),
                   ("R", "combo", "TATSUMAKI", 25, None),
                   ("L", "combo", "CLEAR BLUE SKY", 22, "The Demon Slayer Mark boosts his speed and strength."),
                   ("L", "bigko", "SUNFLOWER THRUST", 30, "Tanjiro steals round 2!")]),
            ("R", [("L", "big", "HINOKAMI KAGURA", 28, "Tanjiro goes all out with Sun Breathing."),
                   ("R", "proj", "DENJIN HADOKEN", 25, "Ryu charges his ki to the max."),
                   ("L", "combo", "WATER WHEEL", 17, None),
                   ("R", "combo", "TATSUMAKI", 20, "Ryu shrugs off the cuts and keeps coming."),
                   ("R", "final", "SHIN SHORYUKEN", 55, "Ryu's ultimate rising uppercut.")])]),
]
MATCH = int(os.environ.get("MATCH", "0")); M = MATCHES[MATCH]
ROUNDS = [dict(L=M["L"], R=M["R"], winner=w, hits=h, reason=M["reason"]) for w, h in M["rounds"]]
for _rd in ROUNDS:  # sanity: the round loser takes exactly 100 damage
    _lo = "R" if _rd["winner"] == "L" else "L"
    assert sum(h[3] for h in _rd["hits"] if h[0] == _rd["winner"]) == 100, _rd
    assert sum(h[3] for h in _rd["hits"] if h[0] == _lo) < 100, _rd

# ------------------------------------------------------------------ fight timing (scene time)
SCHED = {
    "combo": dict(dur=2.3, dash=(0.1, 0.32), strikes=[(0.45, "punch", 0.25, 0), (0.62, "kick", 0.3, 0), (0.84, "heavy", 0.45, 1)], ret=1.4),
    "proj":  dict(dur=2.0, dash=None, strikes=[(0.62, None, 1.0, 1)], ret=1.2),
    "big":   dict(dur=2.6, power=(0.0, 0.5), dash=(0.5, 0.62), strikes=[(0.68, "punch", .12, 0), (0.75, "kick", .12, 0), (0.82, "punch", .12, 0),
                                                                      (0.89, "kick", .14, 0), (1.05, "heavy", .5, 1)], ret=1.7),
    "bigko": dict(dur=2.8, power=(0.0, 0.5), dash=(0.5, 0.62), strikes=[(0.68, "punch", .1, 0), (0.75, "kick", .1, 0), (0.82, "punch", .1, 0),
                                                                        (0.89, "kick", .1, 0), (1.05, "heavy", .6, 3)], ret=None),
    "final": dict(dur=2.8, power=(0.0, 0.75), dash=(0.75, 0.93), strikes=[(0.98, "heavy", 1.0, 2)], ret=None),
}
PRE = 1.4  # "ROUND / FIGHT!" intro, scene time

def build_fight(r):
    hits = ROUNDS[r]["hits"]; starts = []; s = PRE; events = []
    for side, kind, *_ in hits:
        starts.append(s); sc = SCHED[kind]
        for (u, _, _, heavy) in sc["strikes"]:
            if heavy == 2:
                events.append(("slow", s + 0.72, s + u, 0.16))
                events.append(("freeze", s + u, 1.0))
                events.append(("slow", s + u, s + u + 0.35, 0.3))
            elif heavy == 3:
                events.append(("freeze", s + u, 0.45))
                events.append(("slow", s + u, s + u + 0.3, 0.35))
            else:
                events.append(("freeze", s + u, 0.16 if heavy else 0.07))
        s += sc["dur"]
    total_s = s + 0.2
    knots = [(0.0, 0.0)]; cr, cs = 0.0, 0.0; freezes = []
    for ev in sorted(events, key=lambda e: (e[1], 0 if e[0] == "slow" and e[2] == e[1] else 1)):
        if ev[0] == "freeze":
            _, fs, d = ev; cr += fs - cs; cs = fs; knots.append((cr, cs)); freezes.append((cr, cr + d, fs)); cr += d; knots.append((cr, cs))
        else:
            _, a, b, f = ev; cr += a - cs; cs = a; knots.append((cr, cs)); cr += (b - a) / f; cs = b; knots.append((cr, cs))
    cr += total_s - cs; knots.append((cr, total_s))
    R_ = np.array([k[0] for k in knots]); S_ = np.array([k[1] for k in knots])
    return dict(starts=starts, R=R_, S=S_, real=cr, freezes=freezes, scene_len=total_s)
FIGHTS = [build_fight(r) for r in range(len(ROUNDS))]

def scene_of(f, rt): return float(np.interp(rt, f["R"], f["S"]))
def real_of(f, s):
    for (r0, s0), (r1, s1) in zip(zip(f["R"], f["S"]), zip(f["R"][1:], f["S"][1:])):
        if s1 > s0 and s0 <= s <= s1: return r0 + (r1 - r0) * (s - s0) / (s1 - s0)
    return f["real"]

INTRO, SPIN, VS, KO, RKO, OUTRO = 2.4, 5.2, 2.2, 4.0, 2.8, 4.0
SEGS = [("intro", INTRO, None), ("spin", SPIN, 0), ("vs", VS, 0)]
for i in range(len(ROUNDS)):
    SEGS += [("fight", FIGHTS[i]["real"], i), ("ko" if i == len(ROUNDS) - 1 else "rko", KO if i == len(ROUNDS) - 1 else RKO, i)]
SEGS.append(("outro", OUTRO, None))
TOTAL = sum(s[1] for s in SEGS)
def locate(t):
    acc = 0
    for name, dur, i in SEGS:
        if t < acc + dur: return name, t - acc, dur, i
        acc += dur
    name, dur, i = SEGS[-1]; return name, dur - 1e-3, dur, i

# ------------------------------------------------------------------ drawing helpers
def layer(w=W, h=H): return Image.new("RGBA", (w, h), (0, 0, 0, 0))
def glow(img, L, radius, strength=1.0):
    small = L.resize((W // 3, H // 3), Image.BILINEAR).filter(ImageFilter.GaussianBlur(radius / 3))
    g = small.resize((W, H), Image.BILINEAR)
    if strength != 1.0: g.putalpha(g.getchannel("A").point(lambda v: int(min(255, v * strength))))
    img.alpha_composite(g)

def stext(d, xy, s, sz, fill, anchor="mm", sw=None, align="center"):
    a = fill[3] if len(fill) == 4 else 255
    d.multiline_text(xy, s, font=font(sz), fill=fill, anchor=anchor, stroke_width=sw or max(3, int(sz / 12)),
                     stroke_fill=(0, 0, 0, a), align=align, spacing=8)

def wrap(s, sz, maxw):
    lines, cur = [], ""
    for w_ in s.split():
        test = (cur + " " + w_).strip()
        if font(sz).getlength(test) > maxw and cur: lines.append(cur); cur = w_
        else: cur = test
    if cur: lines.append(cur)
    return lines

_BG = {}
def grad_bg(c1, c2):
    k = (c1, c2)
    if k not in _BG:
        a = np.linspace(0, 1, H)[:, None]; b = np.linspace(0, 1, W)[None, :]
        kk = np.clip(b, 0, 1)[..., None]
        base = np.array(dark(c1, 0.25))[None, None] * (1 - kk) + np.array(dark(c2, 0.25))[None, None] * kk
        vign = np.clip(1 - 1.3 * ((b - 0.5) ** 2 + (a - 0.45) ** 2 * 1.2), 0.15, 1)[..., None]
        arr = np.clip(base * vign + 5, 0, 255).astype(np.uint8)
        _BG[k] = Image.fromarray(np.dstack([arr, np.full((H, W), 255, np.uint8)]), "RGBA")
    return _BG[k].copy()

def stars(img, t, n=100, speed=40, col=(255, 255, 255)):
    d = ImageDraw.Draw(img); rnd = random.Random(4)
    for _ in range(n):
        x, y, s, p = rnd.random() * W, rnd.random() * H, rnd.random() * 2.4 + 0.6, rnd.random()
        x = (x - t * speed * s) % W
        a = int(110 + 110 * math.sin(t * 2 + p * 9))
        d.ellipse([x - s, y - s, x + s, y + s], fill=col + (max(0, a),))

# ------------------------------------------------------------------ wheel
WR = 360
def make_wheel():
    ss = 2; R = WR * ss
    img = Image.new("RGBA", (2 * R + 8, 2 * R + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(img); c = R + 4
    for i, name in enumerate(ROSTER):
        d.pieslice([c - R, c - R, c + R, c + R], i * SLICE, (i + 1) * SLICE, fill=dark(CH[name]["aura"], 0.55 if i % 2 else 0.78) + (255,),
                   outline=(10, 10, 16, 255), width=6)
    for i, name in enumerate(ROSTER):
        a = i * SLICE + SLICE / 2; sz = (32 if len(name) < 9 else 26) * ss
        tw = int(font(sz).getlength(name)) + 20
        timg = Image.new("RGBA", (tw, sz + 24), (0, 0, 0, 0))
        ImageDraw.Draw(timg).text((tw - 10, (sz + 24) / 2), name, font=font(sz), fill=(255, 255, 255, 255), anchor="rm",
                                  stroke_width=5, stroke_fill=(0, 0, 0, 255))
        rot = timg.rotate(-a, expand=True, resample=Image.BICUBIC); rr = R - 28 * ss - tw / 2
        img.alpha_composite(rot, (int(c + math.cos(math.radians(a)) * rr - rot.width / 2), int(c + math.sin(math.radians(a)) * rr - rot.height / 2)))
    d.ellipse([c - R, c - R, c + R, c + R], outline=(240, 200, 90, 255), width=16)
    return img.resize((2 * WR + 4, 2 * WR + 4), Image.LANCZOS)
WHEEL = make_wheel()

def spin_rot(r, which, t):
    target = ROUNDS[r]["L" if which == 0 else "R"]
    T = 3.5 if which == 0 else 4.3
    a_i = ROSTER.index(target) * SLICE + SLICE / 2
    final = (a_i - 270) % 360 + 360 * (4 + which + r)
    return final * equart(t / T), T

def draw_wheel(img, cx, cy, rot, t, hk=0.0):
    w = WHEEL.rotate(rot, resample=Image.BICUBIC)
    sh = layer(); ImageDraw.Draw(sh).ellipse([cx - WR - 12, cy - WR - 2, cx + WR + 12, cy + WR + 22], fill=(0, 0, 0, 210))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(16)))
    img.alpha_composite(w, (int(cx - w.width / 2), int(cy - w.height / 2)))
    d = ImageDraw.Draw(img)
    for k in range(24):
        a = math.radians(k * 15); on = (k + int(t * 8)) % 2 == 0
        x, y = cx + math.cos(a) * (WR + 2), cy + math.sin(a) * (WR + 2)
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 240, 180, 255) if on else (120, 90, 40, 255))
    if hk > 0:
        L = layer(); ImageDraw.Draw(L).pieslice([cx - WR, cy - WR, cx + WR, cy + WR], 270 - SLICE / 2, 270 + SLICE / 2,
                                                outline=(255, 255, 255, int(255 * hk)), width=10)
        glow(img, L, 18, 2.0 * (0.6 + 0.4 * math.sin(t * 14))); img.alpha_composite(L)
    d = ImageDraw.Draw(img)
    d.ellipse([cx - 66, cy - 66, cx + 66, cy + 66], fill=(20, 18, 28, 255), outline=GOLD + (255,), width=8)
    d.text((cx, cy), "SPIN", font=font(32), fill=GOLD + (255,), anchor="mm")
    py = cy - WR - 6
    L = layer(); ImageDraw.Draw(L).polygon([(cx, py + 46), (cx - 36, py - 30), (cx + 36, py - 30)], fill=(255, 255, 255, 255))
    glow(img, L, 14, 1.6); img.alpha_composite(L)
    ImageDraw.Draw(img).polygon([(cx, py + 40), (cx - 30, py - 26), (cx + 30, py - 26)], fill=RED + (255,))

WPOS = [(520, 590), (1400, 590)]
def scene_spin(t, r):
    rd = ROUNDS[r]
    img = grad_bg((60, 30, 110), (20, 60, 110)); stars(img, t + r * 10)
    d = ImageDraw.Draw(img)
    stext(d, (W / 2, 70), "WHO WILL FIGHT?", 52, GOLD + (255,))
    stext(d, (W / 2, 590), "VS", 110, WHITE + (255,), sw=8)
    for which, (cx, cy) in enumerate(WPOS):
        name = rd["L" if which == 0 else "R"]; col = CH[name]["aura"]
        rot, T = spin_rot(r, which, t); hk = clamp((t - T) / 0.2)
        draw_wheel(img, cx, cy, rot, t, hk)
        d = ImageDraw.Draw(img)
        stext(d, (cx, cy + WR + 50), f"FIGHTER {which + 1}", 36, (210, 210, 230, 255))
        if hk > 0:
            k = back((t - T) / 0.35)
            L = layer(); dl = ImageDraw.Draw(L); tw = font(78).getlength(name.upper()) * k + 80
            dl.rounded_rectangle([cx - tw / 2, cy - 72 * k, cx + tw / 2, cy + 72 * k], radius=30, fill=dark(col, 0.35) + (240,), outline=col + (255,), width=6)
            glow(img, L, 24, 1.2); img.alpha_composite(L)
            d = ImageDraw.Draw(img)
            stext(d, (cx, cy - 14 * k), name.upper(), 72 * k, WHITE + (255,))
            stext(d, (cx, cy + 42 * k), CH[name]["series"], 28 * k, col + (255,))
    return img

# ------------------------------------------------------------------ skeleton
S0 = 2.5; GROUND = 880
POSES = {
    "idle":  dict(t=8, fu=25, ff=110, bu=-10, bf=95, ft=22, fs=-8, bt=-20, bs=-22),
    "dash":  dict(t=45, fu=-60, ff=-40, bu=70, bf=90, ft=80, fs=10, bt=-50, bs=-90),
    "punch": dict(t=18, fu=92, ff=92, bu=-35, bf=70, ft=48, fs=0, bt=-32, bs=-32),
    "kick":  dict(t=-22, fu=40, ff=120, bu=-40, bf=60, ft=100, fs=100, bt=-8, bs=-8),
    "slash": dict(t=35, fu=88, ff=104, bu=72, bf=98, ft=68, fs=5, bt=-38, bs=-58),
    "up":    dict(t=4, fu=165, ff=178, bu=150, bf=170, ft=40, fs=0, bt=-25, bs=-30),
    "uppercut": dict(t=-6, fu=168, ff=176, bu=-30, bf=40, ft=60, fs=-10, bt=-30, bs=-60),
    "guard": dict(t=12, fu=60, ff=160, bu=40, bf=150, ft=28, fs=-5, bt=-25, bs=-25),
    "cast":  dict(t=12, fu=92, ff=88, bu=86, bf=82, ft=40, fs=0, bt=-30, bs=-25),
    "power": dict(t=5, fu=40, ff=-20, bu=-40, bf=20, ft=55, fs=-25, bt=-55, bs=-5),
    "hurt":  dict(t=-30, fu=-110, ff=-140, bu=130, bf=110, ft=30, fs=-30, bt=-25, bs=-60),
    "launch": dict(t=-60, fu=-150, ff=-165, bu=160, bf=175, ft=-20, fs=-60, bt=-50, bs=-80),
    "down":  dict(t=-85, fu=-165, ff=-175, bu=175, bf=178, ft=-75, fs=-92, bt=-82, bs=-96),
    "win":   dict(t=0, fu=168, ff=176, bu=-25, bf=15, ft=22, fs=0, bt=-22, bs=0),
}
def mixp(p, q, k):
    p = POSES[p] if isinstance(p, str) else p; q = POSES[q] if isinstance(q, str) else q
    return {n: lerp(p[n], q[n], k) for n in p}
def P(p): return POSES[p] if isinstance(p, str) else p

def joints(x, yoff, p, f, sc=S0, ground=GROUND):
    p = P(p)
    def v(a, L): r = math.radians(a); return (math.sin(r) * f * L * sc, math.cos(r) * L * sc)
    def add(a, b): return (a[0] + b[0], a[1] + b[1])
    kf = v(p["ft"], 46); ff_ = add(kf, v(p["fs"], 46)); kb = v(p["bt"], 46); fb = add(kb, v(p["bs"], 46))
    lying = p["t"] < -70
    hipy = ground - (14 * sc if lying else max(ff_[1], fb[1], 0)) + yoff; hip = (x, hipy)
    tr = math.radians(p["t"])
    neck = (x + math.sin(tr) * f * 70 * sc, hipy - math.cos(tr) * 70 * sc)
    head = (x + math.sin(tr) * f * 92 * sc, hipy - math.cos(tr) * 92 * sc)
    ef = add(neck, v(p["fu"], 34)); hf = add(ef, v(p["ff"], 34))
    eb = add(neck, v(p["bu"], 34)); hb = add(eb, v(p["bf"], 34))
    return dict(hip=hip, neck=neck, head=head, ef=ef, hf=hf, eb=eb, hb=hb, kf=add(hip, kf), ff=add(hip, ff_),
                kb=add(hip, kb), fb=add(hip, fb), fa=p["ff"], ba=p["bf"], f=f, tilt=p["t"], sc=sc)

def blade(J, hand="hf", ang="fa", L=150):
    r = math.radians(J[ang]); dx, dy = math.sin(r) * J["f"], math.cos(r); h = J[hand]; L *= J["sc"] / S0
    return [(h[0] - dx * 20, h[1] - dy * 20), (h[0] + dx * L, h[1] + dy * L)]

def draw_char(d, J, name, mode="normal", col=None, t=0.0, flow=0.0):
    """mode: normal (full colour), outline (black, fat), flat (single colour), aura (single colour, fat)."""
    o = CH[name]; sc = J["sc"]; f = J["f"]
    ex = {"normal": 0, "outline": 7, "flat": 0, "aura": 18}[mode] * sc / S0
    def c(part):
        if mode != "normal": return col
        return o[part] + (255,) if len(o[part]) == 3 else o[part]
    def limb(a, b, w, cc):
        w = w + ex
        d.line([a, b], fill=cc, width=int(w))
        for p in (a, b): d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=cc)
    def circ(p, r, cc): r += ex / 2; d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=cc)
    skin = c("skin"); top = c("top"); bot = c("bottom")
    shoe = (25, 22, 25, 255) if mode == "normal" else col
    # back limbs
    limb(J["hip"], J["kb"], 13 * sc, bot); limb(J["kb"], J["fb"], 11 * sc, bot); circ(J["fb"], 7 * sc, shoe)
    limb(J["neck"], J["eb"], 9.5 * sc, top); limb(J["eb"], J["hb"], 8.5 * sc, skin); circ(J["hb"], 6.5 * sc, skin)
    if o["weapon"] == "three": d.line(blade(J, "hb", "ba", 160), fill=(205, 210, 220, 255) if mode == "normal" else col, width=int(5 * sc + ex))
    # coat tail
    nx, ny = J["neck"]; hx_, hy_ = J["hip"]
    dx, dy = hx_ - nx, hy_ - ny; L = math.hypot(dx, dy) or 1; px, py = -dy / L, dx / L
    if o["coat"]:
        sway = math.sin(t * 7) * 6 * sc + flow * 30 * sc
        tail = [(hx_ + px * 11 * sc, hy_ + py * 11 * sc), (hx_ - px * 11 * sc, hy_ - py * 11 * sc),
                (hx_ - f * (26 * sc + sway) - px * 6, hy_ + 44 * sc), (hx_ + f * 6 * sc, hy_ + 46 * sc)]
        if ex: tail = [(x + (x - hx_) * 0.08, y + (y - hy_) * 0.08) for x, y in tail]
        d.polygon(tail, fill=top if mode == "normal" else col)
    # torso
    sw, hw = 15 * sc + ex / 2, 11 * sc + ex / 2
    d.polygon([(nx + px * sw, ny + py * sw), (nx - px * sw, ny - py * sw), (hx_ - px * hw, hy_ - py * hw), (hx_ + px * hw, hy_ + py * hw)], fill=top)
    circ(J["neck"], 9 * sc, top); circ(J["hip"], 11 * sc, bot)
    if mode == "normal":
        if o["extra"] == "checker":
            for i in range(4):
                for j in range(-1, 1):
                    k = 0.15 + i * 0.2; cx, cy = lerp(nx, hx_, k) + px * (j * 9 + 4) * sc * 0.9, lerp(ny, hy_, k) + py * (j * 9 + 4) * sc * 0.9
                    if (i + j) % 2 == 0: d.rectangle([cx - 4 * sc, cy - 4 * sc, cx + 4 * sc, cy + 4 * sc], fill=(15, 15, 18, 255))
        if o["belt"]:
            bx, by = lerp(nx, hx_, 0.86), lerp(ny, hy_, 0.86)
            d.line([(bx + px * hw, by + py * hw), (bx - px * hw, by - py * hw)], fill=o["belt"] + (255,), width=int(5 * sc))
    # front leg
    limb(J["hip"], J["kf"], 13 * sc, bot); limb(J["kf"], J["ff"], 11 * sc, bot); circ(J["ff"], 7 * sc, shoe)
    # head
    hx, hy = J["head"]; r = 18 * sc
    headc = skin
    if mode == "normal" and o["extra"] == "hood": headc = o["top"] + (255,)
    circ(J["head"], r, headc)
    if mode == "normal":
        hair = o["hair"]
        if o["extra"] == "hood":
            d.rectangle([hx - r * 0.95, hy - r * 0.35, hx + r * 0.95, hy + r * 0.2], fill=(20, 20, 20, 255))
            d.line([(hx + f * r * 0.15, hy - r * 0.08), (hx + f * r * 0.8, hy - r * 0.05)], fill=(255, 255, 255, 255), width=int(2 * sc))
        if hair:
            rnd = random.Random(sum(hair))
            for i in range(8):
                a = math.radians(-160 + i * 19 + J["tilt"] * f - f * 12)
                bx_, by_ = hx + math.cos(a) * r * 0.8, hy + math.sin(a) * r * 0.8
                Lh = 1.75 + rnd.random() * 0.55 + (0.25 if math.cos(a) * f < -0.2 else 0)
                tx, ty = hx + math.cos(a) * r * Lh - f * 6 * sc * flow, hy + math.sin(a) * r * Lh
                pa = a + 1.57
                d.polygon([(bx_ + math.cos(pa) * 5 * sc, by_ + math.sin(pa) * 5 * sc), (tx, ty), (bx_ - math.cos(pa) * 5 * sc, by_ - math.sin(pa) * 5 * sc)], fill=hair + (255,))
            d.chord([hx - r * 1.02, hy - r * 1.08, hx + r * 1.02, hy + r * 0.25], 180, 360, fill=hair + (255,))
        # eye
        if o["extra"] != "hood":
            if o["band"] and name == "Gojo":
                d.line([(hx - r, hy - r * 0.05), (hx + r, hy - r * 0.05)], fill=(15, 15, 20, 255), width=int(7 * sc))
            else:
                d.line([(hx + f * r * 0.25, hy - r * 0.15), (hx + f * r * 0.75, hy - r * 0.02)], fill=(255, 255, 255, 255), width=int(2.6 * sc))
                d.line([(hx + f * r * 0.2, hy - r * 0.38), (hx + f * r * 0.8, hy - r * 0.2)], fill=(20, 15, 15, 255), width=int(2.2 * sc))
        if o["band"] and name != "Gojo":
            d.line([(hx - r, hy - r * 0.5), (hx + r, hy - r * 0.5)], fill=o["band"] + (255,), width=int(4.5 * sc))
            tail = math.sin(t * 9) * 6 * sc
            d.line([(hx - f * r, hy - r * 0.5), (hx - f * (r + 26 * sc + flow * 14 * sc), hy - r * 0.1 + tail)], fill=o["band"] + (255,), width=int(3.5 * sc))
        if o["extra"] == "marks":
            for k in (0.1, 0.32):
                d.line([(hx + f * r * 0.15, hy + r * k), (hx + f * r * 0.75, hy + r * k)], fill=(30, 20, 25, 255), width=int(2 * sc))
        if o["extra"] == "hat":
            d.ellipse([hx - r * 1.6, hy - r * 0.75, hx + r * 1.6, hy - r * 0.35], fill=(230, 200, 90, 255))
            d.chord([hx - r * 0.95, hy - r * 1.5, hx + r * 0.95, hy - r * 0.1], 180, 360, fill=(230, 200, 90, 255))
            d.line([(hx - r * 0.95, hy - r * 0.62), (hx + r * 0.95, hy - r * 0.62)], fill=(200, 30, 30, 255), width=int(4 * sc))
    elif o["hair"] or o["extra"] == "hat":
        for i in range(6):
            a = math.radians(-155 + i * 24 - f * 12)
            tx, ty = hx + math.cos(a) * (r * 1.9 + ex), hy + math.sin(a) * (r * 1.9 + ex)
            d.polygon([(hx + math.cos(a - 0.4) * r, hy + math.sin(a - 0.4) * r), (tx, ty), (hx + math.cos(a + 0.4) * r, hy + math.sin(a + 0.4) * r)], fill=col)
    # front arm
    limb(J["neck"], J["ef"], 9.5 * sc, top); limb(J["ef"], J["hf"], 8.5 * sc, skin); circ(J["hf"], 6.5 * sc, skin)
    wpn = o["weapon"]
    if wpn:
        steel = (205, 210, 222, 255) if mode == "normal" else col
        Lb = 240 if wpn == "big" else 175
        wdt = (13 if wpn == "big" else 5) * sc + ex
        a, b = blade(J, L=Lb)
        if mode == "normal" and wpn == "big": steel = (40, 36, 40, 255)
        d.line([a, b], fill=steel, width=int(wdt))
        r2 = math.radians(J["fa"]); gx, gy = math.cos(r2) * f, -math.sin(r2)
        h = J["hf"]; d.line([(h[0] - gx * 12 * sc, h[1] - gy * 12 * sc), (h[0] + gx * 12 * sc, h[1] + gy * 12 * sc)],
                            fill=(200, 170, 60, 255) if mode == "normal" else col, width=int(4 * sc + ex))
        if wpn == "three":
            d.line([(hx - f * 26 * sc, hy + r * 0.3), (hx + f * 40 * sc, hy + r * 0.25)], fill=steel, width=int(4 * sc + ex))

def draw_fighter(img, J, name, t, aura_s=1.0, flow=0.0, flash=0.0, glow_on=True):
    if glow_on and aura_s > 0:
        gl = layer(); draw_char(ImageDraw.Draw(gl), J, name, "aura", CH[name]["aura"] + (255,), t, flow)
        glow(img, gl, 30, aura_s)
    d = ImageDraw.Draw(img)
    draw_char(d, J, name, "outline", (8, 6, 10, 255), t, flow)
    if flash > 0:
        draw_char(d, J, name, "flat", (255, 255, 255, 255), t, flow)
    else:
        draw_char(d, J, name, "normal", None, t, flow)

# ------------------------------------------------------------------ fight choreography
HOME = {"L": 700, "R": 1220}
def opp(s): return "R" if s == "L" else "L"
def dirn(s): return 1 if s == "L" else -1

def hit_at(r, s):
    f = FIGHTS[r]; hits = ROUNDS[r]["hits"]
    if s < PRE: return -1, s
    j = 0
    for k, st in enumerate(f["starts"]):
        if s >= st: j = k
    return j, s - f["starts"][j]

def heavy_pose(name, sname):
    if sname == "heavy": return "slash" if CH[name]["weapon"] else "uppercut"
    if sname == "punch" and CH[name]["weapon"]: return "slash"
    return sname

def defender_x(r, j, u, side):
    """position/pose of the defender in hit j."""
    hits = ROUNDS[r]["hits"]; atk, kind = hits[j][0], hits[j][1]; sc = SCHED[kind]
    home = HOME[side]; push = 0.0; yoff = 0.0; pose = "guard" if kind in ("big", "bigko", "final") and u < sc["strikes"][0][0] else "idle"
    pd = dirn(side) * -1 * -1  # away from attacker
    pd = 1 if side == "R" else -1
    last = None
    for (ui, sname, frac, heavy) in sc["strikes"]:
        if u >= ui:
            amt = {0: 28, 1: 150, 2: 470, 3: 400}[heavy]
            push += amt * eout((u - ui) / (0.25 if heavy < 2 else 0.9)); last = (ui, heavy)
    if last:
        ui, heavy = last; dt = u - ui
        if heavy >= 2:
            yoff = -300 * math.sin(clamp(dt / 0.9) * math.pi) if dt < 0.9 else 0
            pose = "launch" if dt < 0.75 else mixp("launch", "down", ease((dt - 0.75) / 0.2))
        elif heavy == 1:
            yoff = -110 * math.sin(clamp(dt / 0.45) * math.pi)
            pose = "launch" if dt < 0.4 else ("hurt" if dt < 0.6 else mixp("hurt", "idle", ease((dt - 0.6) / 0.3)))
        else:
            pose = "hurt" if dt < 0.16 else mixp("hurt", "idle", ease((dt - 0.16) / 0.15))
    x = home + pd * push
    if sc["ret"] and u > sc["ret"]:
        x = lerp(x, home, ease((u - sc["ret"]) / 0.5))
    return x, yoff, pose

def attacker_x(r, j, u, side, defx):
    name = ROUNDS[r][side]; hits = ROUNDS[r]["hits"]; kind = hits[j][1]; sc = SCHED[kind]
    home = HOME[side]; dd = dirn(side); reach = 175 if CH[name]["weapon"] in (None,) else 215
    flow = 0.0
    if kind == "proj":
        if u < 0.15: return home, 0, mixp("idle", "cast", ease(u / 0.15)), 0
        if u < 1.0: return home, 0, "cast", 0
        return home, 0, mixp("cast", "idle", ease((u - 1.0) / 0.3)), 0
    strikes = sc["strikes"]; first = strikes[0][0]
    target = defx - dd * reach
    if "power" in sc and u < sc["power"][1]:
        jit = math.sin(u * 90) * 3
        return home + jit, 0, mixp("idle", "power", ease(u / 0.25)), 0.3
    d0, d1 = sc["dash"]
    if u < d0: return home, 0, mixp("idle", "guard", ease(u / d0)), 0
    if u < d1:
        k = ease((u - d0) / (d1 - d0))
        return lerp(home, target, k), 0, "dash", 1.0
    # strikes
    for i, (ui, sname, frac, heavy) in enumerate(strikes):
        nxt = strikes[i + 1][0] if i + 1 < len(strikes) else None
        if u < ui + 0.07 or (nxt is None):
            pose_t = heavy_pose(name, sname)
            wind = "up" if pose_t in ("slash", "uppercut") else "guard"
            if u < ui + 0.07:
                k = ease((u - (ui - 0.08)) / 0.08)
                pose = mixp(wind, pose_t, k)
                prev_x = target
                return target, (-40 * k if pose_t == "uppercut" else 0), pose, 0.6
            # after last strike
            if sc["ret"] and u > sc["ret"]:
                k = ease((u - sc["ret"]) / 0.5)
                return lerp(target, home, k), 0, mixp(pose_t, "idle", k), 0.3
            yo = -60 if pose_t == "uppercut" and u < ui + 0.5 else 0
            return target, yo, pose_t, 0.2
    return home, 0, "idle", 0

def fight_state(r, s):
    """positions/poses for both fighters at scene time s"""
    rd = ROUNDS[r]; j, u = hit_at(r, s)
    if j < 0:
        st = {}
        for side in ("L", "R"):
            st[side] = (HOME[side], 0, "idle", 0)
        return st, j, u
    atk = rd["hits"][j][0]; df = opp(atk)
    dx, dy, dp = defender_x(r, j, u, df)
    ax, ay, ap, fl = attacker_x(r, j, u, atk, dx)
    return {atk: (ax, ay, ap, fl), df: (dx, dy, dp, 0)}, j, u

def hp_at(r, s):
    rd = ROUNDS[r]; hp = {"L": 100.0, "R": 100.0}; lag = {"L": 100.0, "R": 100.0}; combo = None
    for j, (side, kind, move, dmg, _) in enumerate(rd["hits"]):
        st = FIGHTS[r]["starts"][j]; tgt = opp(side); n = 0
        for (ui, _, frac, heavy) in SCHED[kind]["strikes"]:
            ti = st + ui
            if s >= ti:
                hp[tgt] -= dmg * frac * eout((s - ti) / 0.08); n += 1
                lag[tgt] -= dmg * frac * ease((s - ti - 0.35) / 0.4) if s > ti + 0.35 else 0
        if n and s - st < SCHED[kind]["dur"]: combo = (side, n, dmg)
    return hp, lag, combo

# ------------------------------------------------------------------ effects
def star_burst(L, cx, cy, R, col, seed, rays=12, core=True):
    d = ImageDraw.Draw(L); rnd = random.Random(seed); pts = []
    rot = rnd.random() * 6.28
    for i in range(rays * 2):
        a = rot + i * math.pi / rays; rr = R * (1.0 if i % 2 == 0 else 0.35) * (0.7 + 0.5 * rnd.random() if i % 2 == 0 else 1)
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, fill=col + (255,))
    if core:
        pts2 = [(cx + (x - cx) * 0.55, cy + (y - cy) * 0.55) for x, y in pts]
        d.polygon(pts2, fill=(255, 255, 255, 255))

def hitspark(img, cx, cy, age, col, heavy, seed):
    if age < 0 or age > 0.22: return
    k = age / 0.22; R = (120 if heavy else 70) * (0.6 + 0.8 * eout(k))
    L = layer(); star_burst(L, cx, cy, R * (1 - k * 0.3), col, seed)
    d = ImageDraw.Draw(L); rnd = random.Random(seed + 1)
    for _ in range(14 if heavy else 8):
        a = rnd.random() * 6.28; r0 = R * (0.4 + k); r1 = r0 + rnd.uniform(30, 90)
        d.line([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a) * r1, cy + math.sin(a) * r1)], fill=col + (255,), width=5)
    rr = R * (0.8 + k * 1.6)
    d.ellipse([cx - rr, cy - rr * 0.8, cx + rr, cy + rr * 0.8], outline=(255, 255, 255, int(255 * (1 - k))), width=8)
    if k > 0.6: L.putalpha(L.getchannel("A").point(lambda v: int(v * (1 - (k - 0.6) / 0.4))))
    glow(img, L, 18, 1.8); img.alpha_composite(L)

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

def slashes(img, seed, col, k, cx, cy, n=12, spread=420):
    L = layer(); d = ImageDraw.Draw(L); rnd = random.Random(seed)
    for i in range(n):
        if k < i / n * 0.8: continue
        x, y = cx + rnd.uniform(-spread, spread), cy + rnd.uniform(-spread * 0.6, spread * 0.6)
        a = rnd.uniform(-1, 1); l = rnd.uniform(220, 520)
        p0 = (x - math.cos(a) * l / 2, y - math.sin(a) * l / 2); p1 = (x + math.cos(a) * l / 2, y + math.sin(a) * l / 2)
        d.line([p0, p1], fill=col + (255,), width=12); d.line([p0, p1], fill=(255, 255, 255, 255), width=4)
    glow(img, L, 16, 1.8); img.alpha_composite(L)

def speedlines_h(img, seed, col=(255, 255, 255), n=34, y0=200, y1=1000):
    d = ImageDraw.Draw(img); rnd = random.Random(seed)
    for _ in range(n):
        y = rnd.randint(y0, y1); x = rnd.randint(-400, W); l = rnd.randint(200, 700)
        d.line([(x, y), (x + l, y)], fill=col + (rnd.randint(70, 180),), width=rnd.randint(2, 5))

def radial_lines(img, cx, cy, seed, col, n=60, inner=160, width=(4, 22)):
    d = ImageDraw.Draw(img); rnd = random.Random(seed)
    for _ in range(n):
        a = rnd.random() * 6.28; w_ = rnd.uniform(*width) / 200
        r0 = inner + rnd.uniform(0, 160); r1 = 2400
        d.polygon([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a - w_) * r1, cy + math.sin(a - w_) * r1),
                   (cx + math.cos(a + w_) * r1, cy + math.sin(a + w_) * r1)], fill=col)

def dust(img, x, y, age, seed):
    if age < 0 or age > 0.5: return
    d = ImageDraw.Draw(img); rnd = random.Random(seed); k = age / 0.5
    for i in range(8):
        dx = (rnd.random() - 0.5) * 220 * (0.4 + k); r = 18 + 40 * k * rnd.random()
        d.ellipse([x + dx - r, y - r * 0.7 - 10 * k * i, x + dx + r, y + r * 0.7], fill=(200, 190, 200, int(140 * (1 - k))))

# ------------------------------------------------------------------ stage
def make_stage(c1, c2):
    img = grad_bg(c1, c2); d = ImageDraw.Draw(img); rnd = random.Random(7)
    for layer_i, (col, base, hmin, hmax) in enumerate([((45, 30, 60), GROUND - 140, 120, 380), ((28, 20, 38), GROUND - 60, 80, 260)]):
        x = -40
        while x < W + 40:
            w = rnd.randint(120, 260); h = rnd.randint(hmin, hmax)
            d.polygon([(x, base + 60), (x + w * 0.5, base - h), (x + w, base + 60)], fill=col + (255,))
            x += w * 0.6
    hy = GROUND - 20
    d.rectangle([0, hy, W, H], fill=(12, 10, 20, 255))
    for i in range(-20, 21):
        d.line([(W / 2 + i * 60, hy), (W / 2 + i * 260, H)], fill=(130, 120, 220, 70), width=2)
    for jj in range(8):
        y = hy + (jj / 8) ** 1.8 * (H - hy)
        d.line([(0, y), (W, y)], fill=(130, 120, 220, 60), width=2)
    d.line([(0, hy), (W, hy)], fill=(210, 200, 255, 170), width=3)
    return img
_ST = {}
def stage(r):
    if r not in _ST: _ST[r] = make_stage(CH[ROUNDS[r]["L"]]["aura"], CH[ROUNDS[r]["R"]]["aura"])
    return _ST[r].copy()

# ------------------------------------------------------------------ HUD
def portrait(d, x, y, name, flip=False):
    col = CH[name]["aura"]
    d.rounded_rectangle([x, y, x + 120, y + 120], radius=16, fill=dark(col, 0.45) + (255,), outline=(255, 255, 255, 230), width=4)
    J = joints(x + 60 + (8 if not flip else -8), 0, "idle", -1 if flip else 1, sc=1.7, ground=y + 365)
    draw_char(d, J, name, "outline", (8, 6, 10, 255)); draw_char(d, J, name, "normal")

def hud(img, r, hp, lag, timer, combo, power, upto=None):
    rd = ROUNDS[r]
    # portraits are drawn on a clipped layer
    PL = layer(); dp = ImageDraw.Draw(PL)
    portrait(dp, 28, 26, rd["L"]); portrait(dp, W - 148, 26, rd["R"], flip=True)
    mask = Image.new("L", (W, H), 0); dm = ImageDraw.Draw(mask)
    dm.rounded_rectangle([32, 30, 144, 142], radius=14, fill=255); dm.rounded_rectangle([W - 144, 30, W - 32, 142], radius=14, fill=255)
    frame_ = layer(); fd = ImageDraw.Draw(frame_)
    for side, x in (("L", 28), ("R", W - 148)):
        fd.rounded_rectangle([x, 26, x + 120, 146], radius=16, fill=dark(CH[rd[side]]["aura"], 0.45) + (255,))
    img.alpha_composite(frame_)
    clipped = Image.composite(PL, layer(), mask); img.alpha_composite(clipped)
    d = ImageDraw.Draw(img)
    for x in (28, W - 148): d.rounded_rectangle([x, 26, x + 120, 146], radius=16, outline=(255, 255, 255, 230), width=4)
    bw, by, bh = 680, 46, 44
    for side in ("L", "R"):
        name = rd[side]; col = CH[name]["aura"]
        x0 = 165 if side == "L" else W - 165 - bw
        d.polygon([(x0 - 8, by - 8), (x0 + bw + 8, by - 8), (x0 + bw + 8 - (20 if side == "R" else 0), by + bh + 8), (x0 - 8 + (20 if side == "L" else 0), by + bh + 8)],
                  fill=(0, 0, 0, 230))
        d.rectangle([x0, by, x0 + bw, by + bh], fill=(70, 10, 15, 255))
        def bar(v, c):
            w_ = bw * clamp(v / 100)
            if side == "L": d.rectangle([x0 + bw - w_, by, x0 + bw, by + bh], fill=c)
            else: d.rectangle([x0, by, x0 + w_, by + bh], fill=c)
        bar(lag[side], (255, 255, 255, 255))
        hpc = (255, 215, 40) if hp[side] > 50 else ((255, 140, 30) if hp[side] > 25 else (240, 50, 50))
        bar(hp[side], hpc + (255,))
        d.rectangle([x0, by, x0 + bw, by + 12], fill=(255, 255, 255, 60))
        anchor = "lm" if side == "L" else "rm"; tx = x0 if side == "L" else x0 + bw
        stext(d, (tx, by + bh + 32), name.upper(), 36, WHITE + (255,), anchor=anchor)
        stext(d, (tx + (260 if side == "L" else -260), by + bh + 32), CH[name]["series"], 22, col + (255,), anchor=anchor)
        # power bar bottom
        px0 = 40 if side == "L" else W - 40 - 330
        lvl = power[side]
        d.rectangle([px0 - 4, 1018, px0 + 334, 1052], fill=(0, 0, 0, 230))
        w_ = 330 * (lvl % 1.0)
        d.rectangle([px0, 1022, px0 + 330, 1048], fill=(20, 30, 60, 255))
        if side == "L": d.rectangle([px0, 1022, px0 + w_, 1048], fill=(60, 160, 255, 255))
        else: d.rectangle([px0 + 330 - w_, 1022, px0 + 330, 1048], fill=(60, 160, 255, 255))
        stext(d, (px0 + (360 if side == "L" else -30), 1035), f"LV{int(lvl)}", 30, (120, 200, 255, 255), anchor="lm" if side == "L" else "rm")
    for side in ("L", "R"):
        won = sum(1 for k in range(r if upto is None else upto) if ROUNDS[k]["winner"] == side)
        for m_ in range(2):
            cx_ = (W / 2 - 110 - m_ * 46) if side == "L" else (W / 2 + 110 + m_ * 46)
            fill = GOLD + (255,) if m_ < won else (30, 30, 40, 255)
            d.ellipse([cx_ - 15, 133, cx_ + 15, 163], fill=fill, outline=(255, 255, 255, 230), width=3)
    d.rounded_rectangle([W / 2 - 70, 22, W / 2 + 70, 124], radius=14, fill=(10, 10, 18, 240), outline=GOLD + (255,), width=5)
    stext(d, (W / 2, 74), str(timer), 66, GOLD + (255,))
    if combo and combo[1] >= 2:
        side, n, _ = combo
        x = 60 if side == "L" else W - 60; anchor = "lm" if side == "L" else "rm"
        stext(d, (x, 250), f"{n} HITS", 70, (255, 230, 80, 255), anchor=anchor, sw=7)
        stext(d, (x, 310), "COMBO!", 38, (255, 120, 60, 255), anchor=anchor)

def explain(img, text, a, title="WHY?", col=GOLD):
    if a <= 0 or not text: return
    L = layer(); d = ImageDraw.Draw(L)
    lines = wrap(text, 32, 1100)
    h = 70 + 40 * len(lines)
    y0 = 1000 - h
    d.rounded_rectangle([400, y0, W - 400, y0 + h], radius=22, fill=(6, 6, 14, int(225 * a)), outline=col + (int(255 * a),), width=4)
    stext(d, (430, y0 + 34), title, 32, col + (int(255 * a),), anchor="lm")
    for i, ln in enumerate(lines):
        d.text((430, y0 + 64 + i * 40), ln, font=font(32), fill=(238, 240, 248, int(255 * a)), anchor="la")
    img.alpha_composite(L)

# ------------------------------------------------------------------ camera
def cam_apply(img, cx, cy, z, shake, seed):
    rnd = random.Random(seed); dx, dy = rnd.uniform(-shake, shake), rnd.uniform(-shake, shake)
    cw, ch = W / z, H / z
    x0 = clamp(cx - cw / 2, 0, W - cw) + dx / z; y0 = clamp(cy - ch / 2, 0, H - ch) + dy / z
    return img.transform((W, H), Image.EXTENT, (x0, y0, x0 + cw, y0 + ch), Image.BILINEAR)

# ------------------------------------------------------------------ fight scene
def cutin(img, name, move, k, t, side):
    """super-move banner across the screen."""
    if k <= 0: return
    col = CH[name]["aura"]; y0, y1 = 330, 640
    slide = eout(k / 0.25) if k < 0.25 else (1 if k < 0.8 else 1 - ease((k - 0.8) / 0.2))
    L = layer(); d = ImageDraw.Draw(L)
    off = (1 - slide) * W * (-1 if side == "L" else 1)
    d.polygon([(off, y0 + 30), (W + off, y0), (W + off, y1 - 30), (off, y1)], fill=dark(col, 0.55) + (235,))
    rnd = random.Random(int(t * 30))
    for _ in range(30):
        y = rnd.randint(y0, y1); x = rnd.randint(-300, W); l = rnd.randint(200, 600)
        d.line([(x + off, y), (x + l + off, y)], fill=(255, 255, 255, rnd.randint(40, 140)), width=rnd.randint(2, 5))
    d.line([(off, y0 + 30), (W + off, y0)], fill=WHITE + (255,), width=6); d.line([(off, y1), (W + off, y1 - 30)], fill=WHITE + (255,), width=6)
    # big bust of the character
    bx = (420 if side == "L" else W - 420) + off
    J = joints(bx, 0, "power", 1 if side == "L" else -1, sc=4.4, ground=y1 + 570)
    B = layer(); draw_char(ImageDraw.Draw(B), J, name, "outline", (8, 6, 10, 255), t); draw_char(ImageDraw.Draw(B), J, name, "normal", None, t)
    mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).polygon([(off, y0 + 30), (W + off, y0), (W + off, y1 - 30), (off, y1)], fill=255)
    L.alpha_composite(Image.composite(B, layer(), mask))
    tx = (W * 0.68 if side == "L" else W * 0.32) + off
    stext(d, (tx, (y0 + y1) / 2 - 10), move, 96 if len(move) < 12 else 74, WHITE + (255,), sw=9)
    stext(d, (tx, (y0 + y1) / 2 + 70), "SUPER MOVE", 30, GOLD + (255,))
    img.alpha_composite(L)

def compose_fight(r, s, rt, impact_style=None, impact_pt=None):
    rd = ROUNDS[r]; st, j, u = fight_state(r, s)
    world = stage(r); stars(world, s, n=50, speed=10)
    kind = rd["hits"][j][1] if j >= 0 else None; atk = rd["hits"][j][0] if j >= 0 else None
    sc = SCHED[kind] if kind else None
    super_dark = 0.0
    if kind in ("big", "bigko", "final") and u < sc["power"][1] + 0.3:
        super_dark = clamp(u / 0.1) * clamp((sc["power"][1] + 0.3 - u) / 0.3)
        world.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(170 * super_dark))))
    if kind == "final" and u > 0.9 and rd["hits"][j][2] == "MALEVOLENT SHRINE":
        world.alpha_composite(Image.new("RGBA", (W, H), (120, 0, 10, int(120 * clamp((u - 0.9) / 0.2)))))
    # afterimages
    if kind in ("combo", "big", "bigko", "final"):
        d0, d1 = sc["dash"]
        if d0 - 0.02 < u < sc["strikes"][-1][0] + 0.1:
            G = layer(); dg = ImageDraw.Draw(G); col = CH[rd[atk]]["aura"]
            for k in (4, 3, 2, 1):
                ss = s - k * 0.035; st2, j2, u2 = fight_state(r, ss)
                if j2 != j: continue
                x, y, p, fl = st2[atk]
                Jg = joints(x, y, p, dirn(atk))
                draw_char(dg, Jg, rd[atk], "flat", col + (int(170 - k * 35),), s, fl)
            img_ag = G
        else: img_ag = None
    else: img_ag = None
    # dust on dash start
    if kind in ("combo", "big", "bigko", "final"): dust(world, HOME[atk], GROUND - 10, u - sc["dash"][0], j * 7)
    if img_ag: world.alpha_composite(img_ag)
    Js = {}
    for side in ("L", "R"):
        x, y, p, fl = st[side]
        bob = math.sin(s * 5 + (0 if side == "L" else 1)) * 5 if p == "idle" else 0
        Js[side] = joints(x, y + bob, p, dirn(side))
    # hit flash on defender
    flash = {"L": 0.0, "R": 0.0}
    if j >= 0:
        for (ui, _, _, heavy) in sc["strikes"]:
            if 0 <= u - ui < 0.05: flash[opp(atk)] = 1.0
    order = ("R", "L") if atk == "L" else ("L", "R")
    for side in order:
        aura = 1.0
        if side == atk and kind in ("big", "bigko", "final") and u < sc["strikes"][-1][0] + 0.2: aura = 2.2 + 0.4 * math.sin(s * 30)
        if side == atk and kind == "final" and u < sc["power"][1]:
            # power-up pillar
            L = layer(); dl = ImageDraw.Draw(L); x = Js[side]["hip"][0]; col = CH[rd[side]]["aura"]
            k = clamp(u / 0.3)
            dl.rectangle([x - 120 * k, 0, x + 120 * k, GROUND], fill=col + (90,))
            dl.rectangle([x - 40 * k, 0, x + 40 * k, GROUND], fill=(255, 255, 255, 120))
            glow(world, L, 40, 1.4); world.alpha_composite(L)
        draw_fighter(world, Js[side], rd[side], s, aura_s=aura, flow=st[side][3], flash=flash[side])
    tgtp = None
    if j >= 0:
        dfs = opp(atk); tj = Js[dfs]; col = CH[rd[atk]]["aura"]
        tgtp = ((tj["neck"][0] + tj["hip"][0]) / 2, (tj["neck"][1] + tj["hip"][1]) / 2)
        if kind == "proj":
            hx, hy = Js[atk]["hf"]; k = (u - 0.38) / 0.24
            if 0 <= k < 1:
                if rd["hits"][j][2] == "DISMANTLE":
                    slashes(world, int(s * 30), col, k, lerp(hx, tgtp[0], k), lerp(hy, tgtp[1], k), n=5, spread=90)
                else:
                    orb(world, lerp(hx, tgtp[0], eout(k)), lerp(hy, tgtp[1], eout(k)), 44, col, s)
                    speedlines_h(world, int(s * 30), col, n=14, y0=int(hy - 80), y1=int(hy + 80))
        for i_, (ui, _, _, heavy) in enumerate(sc["strikes"]):
            hitspark(world, tgtp[0] + dirn(atk) * -20, tgtp[1] - 20, u - ui, col, heavy > 0, j * 31 + i_)
        if kind == "final":
            ui = sc["strikes"][0][0]
            if rd["hits"][j][2] == "MALEVOLENT SHRINE" and u > 0.85:
                slashes(world, int(s * 30), col, clamp((u - 0.85) / 0.6), W / 2, 560, n=22, spread=800)
            elif u > ui - 0.05 and u < ui + 0.9:
                k = (u - ui + 0.05) / 0.95
                L = layer(); dl = ImageDraw.Draw(L); x, y = tgtp
                if rd["hits"][j][2] == "SHIN SHORYUKEN":
                    dl.polygon([(x - 90, GROUND), (x + 90, GROUND), (x + 40, 0), (x - 40, 0)], fill=col + (int(200 * (1 - k)),))
                rr = 80 + 900 * eout(k)
                dl.ellipse([x - rr, y - rr * 0.7, x + rr, y + rr * 0.7], outline=col + (int(255 * (1 - k)),), width=40)
                dl.ellipse([x - rr * 0.5, y - rr * 0.35, x + rr * 0.5, y + rr * 0.35], fill=(255, 255, 255, int(200 * (1 - k))))
                glow(world, L, 30, 2.0); world.alpha_composite(L)
        if kind in ("combo", "big", "bigko", "final") and sc["dash"][0] < u < sc["dash"][1] + 0.05:
            speedlines_h(world, int(s * 30), (255, 255, 255))
    # ----- camera
    xs = [Js["L"]["hip"][0], Js["R"]["hip"][0]]
    cx = (xs[0] + xs[1]) / 2; cy = 600; z = 1.12
    if kind == "final":
        ui = sc["strikes"][0][0]
        if u > 0.7:
            kk = ease((u - 0.7) / 0.25) * (1 - ease((u - ui - 0.3) / 0.5))
            z = lerp(1.12, 1.55, kk); cx = lerp(cx, tgtp[0], kk); cy = lerp(cy, tgtp[1], kk)
    shake = 0.0
    if j >= 0:
        for (ui, _, _, heavy) in sc["strikes"]:
            if 0 <= u - ui < 0.3: shake = max(shake, [10, 26, 40, 36][heavy] * (1 - (u - ui) / 0.3))
        if kind in ("big", "bigko", "final") and u < sc["power"][1]: shake = max(shake, 5)
    # ----- impact frame styles
    if impact_style is not None:
        ip = impact_pt or (tgtp if tgtp else (W / 2, H / 2))
        bgc, fg = [((0, 0, 0), (255, 255, 255)), ((255, 255, 255), (0, 0, 0)), ((200, 10, 30), (0, 0, 0)), ((0, 0, 0), CH[rd[atk]]["aura"])][impact_style]
        imp = Image.new("RGBA", (W, H), bgc + (255,))
        radial_lines(imp, ip[0], ip[1], int(rt * 100), fg + (255,), n=70)
        L = layer(); dl = ImageDraw.Draw(L)
        for side in ("L", "R"):
            draw_char(dl, Js[side], rd[side], "aura", bgc + (255,), s); draw_char(dl, Js[side], rd[side], "flat", fg + (255,), s)
        imp.alpha_composite(L)
        L = layer(); star_burst(L, ip[0], ip[1], 260, fg, int(rt * 50), rays=14, core=False); imp.alpha_composite(L)
        world = imp
        shake = 30
    out = cam_apply(world, cx, cy, z, shake, int(rt * FPS * 7 + 3))
    return out, j, u, kind, atk

def scene_fight(rt, r):
    f = FIGHTS[r]; s = scene_of(f, rt); rd = ROUNDS[r]
    style = None
    for (r0, r1, fs) in f["freezes"]:
        if r0 <= rt < r1:
            dur = r1 - r0; e = rt - r0
            if dur > 0.3:
                if e < min(0.75, dur - 0.05): style = int(e / 0.1) % 4
            elif dur > 0.1 and e < 0.1: style = int(e * 30) % 2
    img, j, u, kind, atk = compose_fight(r, s, rt, impact_style=style)
    d = ImageDraw.Draw(img)
    hp, lag, combo = hp_at(r, s)
    dealt = {"L": 100 - hp["R"], "R": 100 - hp["L"]}
    power = {sd: 1 + dealt[sd] / 40 + (100 - hp[sd]) / 60 for sd in ("L", "R")}
    hud(img, r, hp, lag, max(0, 99 - int(s * 3)), combo, power)
    if j < 0:
        if s < 0.8:
            k = back(s / 0.25); stext(d, (W / 2, 470), f"ROUND {r + 1}", 140 * k, WHITE + (255,), sw=10)
        else:
            k = back((s - 0.8) / 0.2); a = int(255 * clamp((PRE - s) / 0.15))
            stext(d, (W / 2, 470), "FIGHT!", 190 * k, (255, 70, 60, a), sw=12)
    else:
        side, kind, move, dmg, expl = rd["hits"][j]
        col = CH[rd[side]]["aura"]
        if kind in ("combo", "proj") and 0.05 < u < 1.2:
            k = back((u - 0.05) / 0.2); a = int(255 * clamp((1.2 - u) / 0.2))
            stext(d, (W / 2, 250), move, 92 * k, col + (a,), sw=8)
            stext(d, (W / 2, 180), rd[side].upper(), 36, (230, 230, 240, a))
        if kind in ("big", "bigko", "final"):
            cutin(img, rd[side], move, u / SCHED[kind]["power"][1] if u < SCHED[kind]["power"][1] else 0, s, side)
        if kind == "final" and style is None and 0.75 < u < 0.98:
            stext(d, (W / 2, 250), move, 92, col + (255,), sw=8)
        # damage pop
        for (ui, _, frac, heavy) in SCHED[kind]["strikes"]:
            if heavy and 0 <= u - ui < 0.6 and style is None:
                k = back((u - ui) / 0.15)
                stext(d, (W / 2 + dirn(side) * 300, 430 - (u - ui) * 120), f"-{int(round(dmg * frac))}%", 80 * k, (255, 80, 80, 255), sw=7)
        explain(img, expl, clamp((u - 0.3) / 0.3) if kind != "final" else clamp((u - 1.3) / 0.3))
    return img

def scene_ko(t, r, final=True):
    rd = ROUNDS[r]; f = FIGHTS[r]; ws = rd["winner"]; ls = opp(ws)
    dur = KO if final else RKO
    s_end = f["scene_len"]
    world = stage(r); stars(world, s_end + t, n=50, speed=10)
    st, j, u = fight_state(r, s_end - 0.01)
    lx = st[ls][0]
    Jl = joints(lx, 0, "down", dirn(ls)); draw_fighter(world, Jl, rd[ls], t, aura_s=0.2)
    wx = st[ws][0]; wx = lerp(wx, HOME[ws], ease(t / 0.8))
    Jw = joints(wx, 0, mixp("idle", "win", ease((t - 0.9) / 0.4)), dirn(ws)); draw_fighter(world, Jw, rd[ws], t, aura_s=1.8, flow=0.2)
    z = lerp(1.2, 1.4, ease(t / dur)); cx = lerp((wx + lx) / 2, wx, ease((t - 1.0) / 1.5))
    img = cam_apply(world, cx, 620, z, 24 * clamp(1 - t / 0.5), int(t * 100))
    d = ImageDraw.Draw(img)
    hp, lag, _ = hp_at(r, s_end)
    if not final:
        hud(img, r, hp, lag, max(0, 99 - int(s_end * 3)), None, {"L": 1, "R": 1}, upto=r + 1)
        d = ImageDraw.Draw(img)
        if t < 1.3:
            L = layer(); k = back(t / 0.25); a = int(255 * clamp((1.3 - t) / 0.2))
            stext(ImageDraw.Draw(L), (W / 2, 400), "K.O.", 280 * k, (255, 60, 60, a), sw=16)
            glow(img, L, 20, 1.2); img.alpha_composite(L)
        else:
            k = back((t - 1.3) / 0.3); col = CH[rd[ws]]["aura"]
            stext(d, (W / 2 + 500, 330), f"ROUND {r + 1}", 60 * k, WHITE + (255,))
            stext(d, (W / 2 + 500, 440), rd[ws].upper(), (120 if len(rd[ws]) < 7 else 96) * k, col + (255,), sw=10)
            stext(d, (W / 2 + 500, 540), "WINS THE ROUND", 46 * k, GOLD + (255,))
        explain(img, rd["hits"][-1][4], clamp((t - 1.0) / 0.3), title=f"ROUND {r + 1}", col=CH[rd[ws]]["aura"])
        return img
    hud(img, r, hp, lag, max(0, 99 - int(s_end * 3)), None, {"L": 1, "R": 1}, upto=r + 1)
    if t < 1.5:
        L = layer(); k = back(t / 0.25); a = int(255 * clamp((1.5 - t) / 0.25))
        stext(ImageDraw.Draw(L), (W / 2, 330), "K.O.", 300 * k, (255, 60, 60, a), sw=16)
        glow(img, L, 20, 1.2); img.alpha_composite(L)
    else:
        k = back((t - 1.5) / 0.3); col = CH[rd[ws]]["aura"]
        L = layer(); dl = ImageDraw.Draw(L)
        sc_w = sum(1 for x in ROUNDS if x["winner"] == ws); sc_l = len(ROUNDS) - sc_w
        stext(dl, (W / 2 + 500, 330), f"WINNER  ({sc_w}-{sc_l})", 70 * k, GOLD + (255,))
        stext(dl, (W / 2 + 500, 450), rd[ws].upper(), (150 if len(rd[ws]) < 7 else 110) * k, col + (255,), sw=12)
        glow(img, L, 20, 1.0); img.alpha_composite(L)
    explain(img, rd["reason"], clamp((t - 1.2) / 0.4), title=f"WHY {rd[ws].upper()} WINS", col=CH[rd[ws]]["aura"])
    return img

def scene_vs(t, r):
    rd = ROUNDS[r]; cL, cR = CH[rd["L"]]["aura"], CH[rd["R"]]["aura"]
    img = grad_bg(cL, cR)
    kL = eout(t / 0.35); kR = eout((t - 0.1) / 0.35)
    L = layer(); d = ImageDraw.Draw(L)
    d.polygon([(-W * (1 - kL), 0), (W / 2 + 160 - W * (1 - kL), 0), (W / 2 - 160 - W * (1 - kL), H), (-W * (1 - kL), H)], fill=dark(cL, 0.7) + (255,))
    d.polygon([(W / 2 + 160 + W * (1 - kR), 0), (W * 2, 0), (W * 2, H), (W / 2 - 160 + W * (1 - kR), H)], fill=dark(cR, 0.7) + (255,))
    img.alpha_composite(L)
    speedlines_h(img, int(t * 30), (255, 255, 255), n=40, y0=0, y1=H)
    for side, k, x in (("L", kL, 420 - W * (1 - kL)), ("R", kR, W - 420 + W * (1 - kR))):
        J = joints(x, 0, mixp("idle", "win", ease((t - 0.3) / 0.4)), dirn(side), sc=4.0, ground=H + 60)
        draw_fighter(img, J, rd[side], t, aura_s=1.6, flow=0.3)
    d = ImageDraw.Draw(img)
    stext(d, (420 - W * (1 - kL), 150), rd["L"].upper(), 90, WHITE + (255,), sw=8)
    stext(d, (420 - W * (1 - kL), 230), CH[rd["L"]]["series"], 34, (255, 255, 255, 220))
    stext(d, (W - 420 + W * (1 - kR), 150), rd["R"].upper(), 90, WHITE + (255,), sw=8)
    stext(d, (W - 420 + W * (1 - kR), 230), CH[rd["R"]]["series"], 34, (255, 255, 255, 220))
    if t > 0.45:
        k = back((t - 0.45) / 0.25)
        L = layer(); stext(ImageDraw.Draw(L), (W / 2, H / 2), "VS", 300 * k, GOLD + (255,), sw=16)
        glow(img, L, 30, 1.4); img.alpha_composite(L)
    return img

def scene_intro(t):
    img = grad_bg((70, 30, 120), (20, 70, 120)); stars(img, t, n=160, speed=160)
    draw_wheel(img, 1380, 560, t * 240, t)
    d = ImageDraw.Draw(img)
    k1, k2 = back(t / 0.3), back((t - 0.4) / 0.3)
    stext(d, (560, 400), "SPIN THE\nWHEEL", 150 * k1, GOLD + (255,), sw=12)
    if t > 0.4: stext(d, (560, 610), "anime vs fighting games", 50 * k2, WHITE + (255,))
    if t > 0.9: stext(d, (560, 720), "Who beats who?", 64 * back((t - 0.9) / 0.3), (255, 120, 120, 255))
    return img

def scene_outro(t):
    img = grad_bg((70, 30, 120), (20, 70, 120)); stars(img, t, n=160, speed=60)
    d = ImageDraw.Draw(img)
    mw = M[M["winner"]]; ml = M[opp(M["winner"])]
    stext(d, (W / 2, 130), f"{M['L'].upper()}  vs  {M['R'].upper()}", 84, GOLD + (255,), sw=9)
    for i, rd in enumerate(ROUNDS):
        k = back((t - 0.2 - i * 0.25) / 0.3)
        if k <= 0: continue
        w = rd[rd["winner"]]; y = 290 + i * 130
        d.rounded_rectangle([560, y - 52, W - 560, y + 52], radius=22, fill=(10, 10, 20, 225), outline=CH[w]["aura"] + (255,), width=5)
        stext(d, (W / 2, y), f"ROUND {i + 1}:  {w}", 48 * k, WHITE + (255,))
    if t > 1.0:
        k = back((t - 1.0) / 0.3); sc_w = sum(1 for x in ROUNDS if x["winner"] == M["winner"])
        stext(d, (W / 2, 750), f"{mw.upper()} WINS {sc_w}-{len(ROUNDS) - sc_w}", 90 * k, CH[mw]["aura"] + (255,), sw=9)
        stext(d, (W / 2, 840), f"{CH[mw]['series']} beats {CH[ml]['series']}", 34 * k, WHITE + (255,))
    if t > 1.6: stext(d, (W / 2, 960), "Agree? Comment who YOU would spin next!", 54, (255, 120, 120, 255))
    stext(d, (W / 2, 1045), "fan-made matchup", 24, (170, 170, 190, 255))
    return img

def frame(t):
    name, lt, dur, r = locate(t)
    if name == "intro": img = scene_intro(lt)
    elif name == "spin": img = scene_spin(lt, r)
    elif name == "vs": img = scene_vs(lt, r)
    elif name == "fight": img = scene_fight(lt, r)
    elif name == "ko": img = scene_ko(lt, r)
    elif name == "rko": img = scene_ko(lt, r, final=False)
    else: img = scene_outro(lt)
    out = img.convert("RGB")
    if name in ("vs", "ko", "rko") and lt < 0.1: out = Image.blend(out, Image.new("RGB", (W, H), (255, 255, 255)), 1 - lt / 0.1)
    if name in ("spin", "outro") and lt < 0.25: out = Image.blend(Image.new("RGB", (W, H)), out, lt / 0.25)
    if name == "fight" and lt < 0.15: out = Image.blend(Image.new("RGB", (W, H)), out, lt / 0.15)
    if (name in ("ko", "rko") and lt > dur - 0.25) or (name == "intro" and lt > dur - 0.2):
        out = Image.blend(out, Image.new("RGB", (W, H)), clamp((lt - (dur - 0.25)) / 0.25))
    if t > TOTAL - 0.5: out = Image.blend(out, Image.new("RGB", (W, H)), clamp((t - (TOTAL - 0.5)) / 0.5))
    return out

def render_bytes(i): return frame(i / FPS).tobytes()

# ------------------------------------------------------------------ audio
def make_audio(path):
    n = int(TOTAL * SR); tt = np.arange(n) / SR; rng = np.random.default_rng(3); out = np.zeros(n)
    bpm = 160; beat = 60 / bpm
    ph = tt % (beat / 2)
    roots = np.array([55, 55, 65.4, 49])[(tt // (beat * 8)).astype(int) % 4]
    bass = 0.07 * np.sign(np.sin(2 * np.pi * roots * tt)) * np.exp(-ph * 5)
    kph = tt % beat
    kick = 0.38 * np.sin(2 * np.pi * (48 + 130 * np.exp(-kph * 35)) * kph) * np.exp(-kph * 9)
    snare = 0.13 * rng.normal(size=n) * np.exp(-((tt + beat) % (beat * 2)) * 18)
    hat = 0.035 * rng.normal(size=n) * np.exp(-((tt + beat / 2) % (beat / 2)) * 70)
    arp = np.array([220, 261.6, 329.6, 392, 329.6, 261.6, 220, 196])[((tt // (beat / 4)).astype(int)) % 8] * (roots / 55)
    lead = 0.03 * np.sign(np.sin(2 * np.pi * arp * tt)) * np.exp(-(tt % (beat / 4)) * 14)
    music = bass + kick + snare + hat + lead
    gate = np.ones(n)
    def put(at, sig):
        i = int(at * SR); e = min(n, i + len(sig))
        if 0 <= i < n: out[i:e] += sig[:e - i]
    def env(L, a): x = np.arange(int(L * SR)) / SR; return x, np.exp(-x * a)
    def boom(at, g=1.0, L=1.8):
        x, e = env(L, 2.2); put(at, g * (0.9 * np.sin(2 * np.pi * (32 + 150 * np.exp(-x * 7)) * x) * e + 0.4 * rng.normal(size=len(x)) * np.exp(-x * 6)))
    def hit(at, g=1.0):
        x, e = env(0.4, 11); put(at, g * (0.7 * np.sin(2 * np.pi * (90 + 320 * np.exp(-x * 25)) * x) * e + 0.55 * rng.normal(size=len(x)) * np.exp(-x * 32)))
    def whoosh(at, L=0.4, g=1.0):
        x = np.arange(int(L * SR)) / SR; nz = np.convolve(rng.normal(size=len(x)), np.ones(25) / 25, "same")
        put(at, g * 1.6 * nz * np.sin(np.pi * x / L) ** 2)
    def click(at, g=0.2): x, e = env(0.03, 160); put(at, g * np.sin(2 * np.pi * 2200 * x) * e)
    def ding(at): x, e = env(1.0, 3); put(at, 0.18 * (np.sin(2 * np.pi * 880 * x) + 0.6 * np.sin(2 * np.pi * 1320 * x)) * e)
    def charge(at, L, f0, f1, g=0.15):
        x = np.arange(int(L * SR)) / SR; fr = f0 + (f1 - f0) * x / L
        put(at, g * np.sin(2 * np.pi * np.cumsum(fr) / SR) * (x / L))
    def shing(at): x, e = env(0.8, 4); put(at, 0.15 * (np.sin(2 * np.pi * 2600 * x) + np.sin(2 * np.pi * 3900 * x)) * e)
    def heartbeat(at, L):
        k = 0.0
        while k < L:
            x, e = env(0.25, 18); put(at + k, 0.5 * np.sin(2 * np.pi * 50 * x) * e); put(at + k + 0.22, 0.35 * np.sin(2 * np.pi * 50 * x) * e)
            k += 0.75
    acc = 0
    for name, dur, r in SEGS:
        if name == "intro": boom(acc, 0.7); hit(acc + 0.4)
        if name == "spin":
            for which in (0, 1):
                prev = None
                for ms in range(int(dur * 1000)):
                    rot, T = spin_rot(r, which, ms / 1000); sl = int(rot // SLICE)
                    if prev is not None and sl != prev: click(acc + ms / 1000, 0.2 if which == 0 else 0.15)
                    prev = sl
                ding(acc + T); hit(acc + T, 0.6)
        if name == "vs": whoosh(acc, 0.4); whoosh(acc + 0.1, 0.4); boom(acc + 0.45)
        if name == "fight":
            f = FIGHTS[r]
            boom(acc + 0.1, 0.4); hit(acc + 0.8 + 0.1, 0.8)
            for j, (side, kind, *_x) in enumerate(ROUNDS[r]["hits"]):
                st = f["starts"][j]; sc = SCHED[kind]
                if "power" in sc: charge(acc + real_of(f, st), real_of(f, st + sc["power"][1]) - real_of(f, st), 100, 900, 0.18); shing(acc + real_of(f, st))
                if sc["dash"]: whoosh(acc + real_of(f, st + sc["dash"][0]), 0.35)
                if kind == "proj": whoosh(acc + real_of(f, st + 0.38), 0.3, 0.8)
                for (ui, _, _, heavy) in sc["strikes"]:
                    at = acc + real_of(f, st + ui)
                    if heavy == 2:
                        a0 = acc + real_of(f, st + 0.72)
                        gate[int(a0 * SR):int((acc + f["real"] + 1.5) * SR)] = 0.0
                        heartbeat(a0, at - a0); charge(a0, at - a0, 60, 300, 0.2)
                        boom(at, 1.8, 2.5); hit(at, 1.3); boom(at + 0.25, 1.0)
                    elif heavy == 1: hit(at, 1.1); boom(at, 0.5, 1.0)
                    else: hit(at, 0.8)
        if name == "ko": boom(acc, 0.6); ding(acc + 1.5); hit(acc + 1.5, 0.8)
        if name == "rko": boom(acc, 0.5); ding(acc + 1.3)
        if name == "outro": boom(acc + 0.1, 0.6)
        acc += dur
    gsm = np.convolve(gate, np.ones(2000) / 2000, "same")
    out += music * gsm * 0.8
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
                           "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-preset", "slow", "-crf", "19",
                           "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", target],
                          stdin=subprocess.PIPE)
    with Pool(4) as pool:
        for b in pool.imap(render_bytes, range(int(TOTAL * FPS)), chunksize=4):
            ff.stdin.write(b)
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("done", TOTAL)
