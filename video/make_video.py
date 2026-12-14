import math, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1280, 720, 30
OUT = sys.argv[1]
SR = 44100
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
_fc = {}
def font(size, bold=True):
    k = (size, bold)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(BOLD if bold else REG, size)
    return _fc[k]

BLUE = (80, 190, 255)
GREEN = (70, 220, 130)
RED = (255, 70, 80)
GOLD = (255, 200, 60)
WHITE = (240, 244, 250)
GREY = (150, 160, 175)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

random.seed(7)
STARS = [(random.random() * W, random.random() * H, random.random() * 2 + 0.5, random.random()) for _ in range(140)]

def background(t, tint_l=BLUE, tint_r=GREEN):
    img = Image.new("RGB", (W, H), (8, 10, 18))
    d = ImageDraw.Draw(img)
    # split diagonal halves
    off = math.sin(t * 0.8) * 20
    d.polygon([(0, 0), (W / 2 + 80 + off, 0), (W / 2 - 80 + off, H), (0, H)], fill=tuple(int(c * 0.10) for c in tint_l))
    d.polygon([(W / 2 + 80 + off, 0), (W, 0), (W, H), (W / 2 - 80 + off, H)], fill=tuple(int(c * 0.08) for c in tint_r))
    for x, y, s, p in STARS:
        yy = (y - t * 30 * s) % H
        a = 0.4 + 0.6 * abs(math.sin(t * 2 + p * 6))
        c = tuple(int(v * a * 0.6) for v in (tint_l if x < W / 2 else tint_r))
        d.ellipse([x - s, yy - s, x + s, yy + s], fill=c)
    return img

def glow_text(img, text, cx, cy, size, color, glow=10, alpha=1.0, anchor="mm", bold=True):
    if alpha <= 0: return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.text((cx, cy), text, font=font(size, bold), fill=color + (int(255 * alpha),), anchor=anchor)
    if glow:
        g = layer.filter(ImageFilter.GaussianBlur(glow))
        img.paste(g, (0, 0), g)
    img.paste(layer, (0, 0), layer)

def text(img, s, x, y, size, color, alpha=1.0, anchor="la", bold=True):
    if alpha <= 0: return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((x, y), s, font=font(size, bold), fill=color + (int(255 * alpha),), anchor=anchor)
    img.paste(layer, (0, 0), layer)

def rect(img, box, color, alpha=1.0, radius=10, outline=None):
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle(box, radius=radius, fill=color + (int(255 * alpha),),
                                            outline=(outline + (int(255 * alpha),)) if outline else None, width=3)
    img.paste(layer, (0, 0), layer)

def orb(img, cx, cy, r, t, color):
    """Abstract energy orb (original design)."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if r < 40: return
    for i in range(6):
        rr = r * (1 + 0.15 * math.sin(t * 3 + i))
        a = 40 + i * 25
        d.ellipse([cx - rr + i * 6, cy - rr + i * 6, cx + rr - i * 6, cy + rr - i * 6], outline=color + (a,), width=4)
    for k in range(3):
        ang = t * (2 + k) + k * 2.1
        px, py = cx + math.cos(ang) * r * 1.25, cy + math.sin(ang) * r * 0.5
        d.ellipse([px - 6, py - 6, px + 6, py + 6], fill=color + (255,))
    g = layer.filter(ImageFilter.GaussianBlur(8))
    img.paste(g, (0, 0), g); img.paste(layer, (0, 0), layer)

def blade(img, cx, cy, size, t, color):
    """Abstract crossed blades emblem (original design)."""
    if size < 5: return
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    wob = math.sin(t * 3) * 0.08
    for sgn in (-1, 1):
        a = sgn * (0.6 + wob)
        dx, dy = math.sin(a) * size, -math.cos(a) * size
        d.line([cx - dx, cy - dy, cx + dx, cy + dy], fill=color + (255,), width=12)
        d.line([cx - dx * 0.75 - dy * 0.15, cy - dy * 0.75 + dx * 0.15,
                cx - dx * 0.75 + dy * 0.15, cy - dy * 0.75 - dx * 0.15], fill=(30, 30, 30, 255), width=14)
    g = layer.filter(ImageFilter.GaussianBlur(10))
    img.paste(g, (0, 0), g); img.paste(layer, (0, 0), layer)

def shake(img, amt):
    if amt <= 0.5: return img
    dx, dy = random.uniform(-amt, amt), random.uniform(-amt, amt)
    return img.transform(img.size, Image.AFFINE, (1, 0, dx, 0, 1, dy), fillcolor=(8, 10, 18))

def flash(img, a, color=(255, 255, 255)):
    if a <= 0: return img
    return Image.blend(img, Image.new("RGB", (W, H), color), clamp(a))

# ---------------- scenes ----------------
def s_title(t, dur):
    img = background(t)
    orb(img, 230, 360, 110 * ease(t / 0.8), t, BLUE)
    blade(img, 1050, 360, 120 * ease((t - 0.3) / 0.8), t, GREEN)
    k = back((t - 0.6) / 0.5)
    glow_text(img, "DEATH MATCH", W / 2, 220, int(40 + 50 * k), RED, glow=14, alpha=clamp((t - 0.6) * 4))
    glow_text(img, "GOJO", W / 2 - 200 * ease((t - 1.2) / 0.4) , 380, 84, BLUE, glow=12, alpha=clamp((t - 1.2) * 3))
    glow_text(img, "vs", W / 2, 380, 50, WHITE, glow=6, alpha=clamp((t - 1.5) * 3))
    glow_text(img, "BLACK CLOVER", W / 2 + 10 + 260 * ease((t - 1.6) / 0.4) - 60, 470, 64, GREEN, glow=12, alpha=clamp((t - 1.6) * 3))
    glow_text(img, "Who survives?", W / 2, 600, 30, GREY, glow=0, alpha=clamp((t - 2.6) * 2))
    img = shake(img, 14 * clamp(1 - (t - 0.6) / 0.4) if t > 0.6 else 0)
    img = flash(img, clamp(1 - (t - 0.6) / 0.25) * 0.8 if t > 0.6 else 0)
    return fade(img, t, dur)

GOJO_STATS = [("Infinity (defense)", 0.99), ("Six Eyes (perception)", 0.97),
              ("Hollow Purple (destruction)", 0.95), ("Unlimited Void (domain)", 0.98),
              ("Reverse Cursed Technique (healing)", 0.90)]
BC_STATS = [("Asta  -  anti-magic swords", 0.96), ("Yami  -  Dimension Slash", 0.90),
            ("Julius  -  time magic", 0.88), ("Yuno  -  Spirit Dive / Star magic", 0.85),
            ("Lucius  -  soul magic, final villain", 0.99)]

def stat_card(t, dur, title, sub, stats, color, emblem, weakness):
    img = background(t, color, color)
    if emblem == "orb": orb(img, 1060, 330, 120, t, color)
    else: blade(img, 1060, 330, 130, t, color)
    x0 = 80 - 300 * (1 - ease(t / 0.5))
    glow_text(img, title, x0, 80, 60, color, glow=10, anchor="la", alpha=clamp(t * 3))
    text(img, sub, x0, 155, 24, GREY, alpha=clamp(t * 3), bold=False)
    for i, (name, v) in enumerate(stats):
        ti = t - 0.6 - i * 0.45
        if ti < 0: continue
        y = 220 + i * 78
        a = clamp(ti * 4)
        text(img, name, 80, y, 26, WHITE, alpha=a)
        rect(img, (80, y + 36, 780, y + 54), (40, 45, 60), alpha=a, radius=9)
        fill = 80 + 700 * v * ease(ti / 0.7)
        rect(img, (80, y + 36, fill, y + 54), color, alpha=a, radius=9)
    if t > 3.6:
        rect(img, (80, 625, 1200, 690), (60, 15, 20), alpha=clamp((t - 3.6) * 3) * 0.9, radius=12, outline=RED)
        text(img, weakness, 100, 657, 24, (255, 180, 185), alpha=clamp((t - 3.6) * 3), anchor="lm")
    return fade(img, t, dur)

ROWS = [
    ("Most Magic Knights & captains", "GOJO WINS EASILY", BLUE, "Can't get through Infinity. Unlimited Void ends it in a second."),
    ("Yuno", "GOJO WINS", BLUE, "Fast and powerful, but every attack still hits Infinity."),
    ("Julius", "CLOSE  -  GOJO SLIGHTLY FAVORED", (140, 200, 255), "Stopping time could slip past Infinity. Six Eyes still reads it."),
    ("Yami", "REAL DANGER FOR GOJO", GOLD, "Cutting through dimensions is the kind of attack that kills Gojo."),
    ("Asta", "THE BIG QUESTION", GOLD, "If anti-magic cancels cursed energy, his swords cut through Infinity."),
    ("Lucius Zogratis", "BLACK CLOVER WINS", GREEN, "Soul magic and resurrection put him on another scale."),
]

def s_round(t, dur, idx):
    opp, verdict, col, why = ROWS[idx]
    img = background(t)
    glow_text(img, f"ROUND {idx + 1}", W / 2, 90, 34, GREY, glow=0, alpha=clamp(t * 4))
    lx = W / 2 - 300 - 400 * (1 - ease(t / 0.4))
    rx = W / 2 + 300 + 400 * (1 - ease(t / 0.4))
    glow_text(img, "GOJO", lx, 250, 64, BLUE, glow=12)
    glow_text(img, opp, rx, 250, 52 if len(opp) < 16 else 34, GREEN, glow=12)
    glow_text(img, "VS", W / 2, 250, 56, RED, glow=10, alpha=clamp((t - 0.3) * 4))
    hit = 0.9
    if t > hit:
        k = back((t - hit) / 0.35)
        glow_text(img, verdict, W / 2, 420, max(10, int(56 * k)), col, glow=16)
        text(img, why, W / 2, 530, 26, WHITE, alpha=clamp((t - hit - 0.4) * 3), anchor="mm", bold=False)
    img = shake(img, 10 * clamp(1 - (t - hit) / 0.3) if t > hit else 0)
    img = flash(img, clamp(1 - (t - hit) / 0.15) * 0.5 if t > hit else 0, col)
    return fade(img, t, dur)

VERDICT = [("Gojo vs one Black Clover fighter (pre-final arc)", 0.80, "Gojo ~80%"),
           ("Gojo vs Asta or Yami", 0.50, "about 50 / 50"),
           ("Gojo vs the whole series at full power", 0.15, "Black Clover wins")]

def s_verdict(t, dur):
    img = background(t)
    glow_text(img, "FINAL VERDICT", W / 2, 90, 58, GOLD, glow=14, alpha=clamp(t * 3))
    for i, (lbl, gw, res) in enumerate(VERDICT):
        ti = t - 0.6 - i * 0.9
        if ti < 0: continue
        y = 190 + i * 140
        a = clamp(ti * 3)
        text(img, lbl, 120, y, 28, WHITE, alpha=a)
        x0, x1 = 120, 1160
        p = ease(ti / 0.9)
        split = x0 + (x1 - x0) * (0.5 + (gw - 0.5) * p)
        rect(img, (x0, y + 45, split, y + 85), BLUE, alpha=a, radius=8)
        rect(img, (split, y + 45, x1, y + 85), GREEN, alpha=a, radius=8)
        text(img, "GOJO", x0 + 14, y + 65, 20, (5, 20, 40), alpha=a, anchor="lm")
        text(img, "BLACK CLOVER", x1 - 14, y + 65, 20, (5, 30, 15), alpha=a, anchor="rm")
        text(img, res, W / 2, y + 112, 22, GOLD, alpha=clamp((ti - 0.8) * 3), anchor="mm")
    return fade(img, t, dur)

def s_outro(t, dur):
    img = background(t)
    orb(img, W / 2 - 160, 300, 90, t, BLUE)
    blade(img, W / 2 + 160, 300, 100, t, GREEN)
    glow_text(img, "Gojo is the strongest one on one...", W / 2, 470, 34, BLUE, glow=8, alpha=clamp(t * 2))
    glow_text(img, "...but Asta's anti-magic decides the death match.", W / 2, 530, 34, GREEN, glow=8, alpha=clamp((t - 1.2) * 2))
    glow_text(img, "Fan matchup  -  just for fun", W / 2, 650, 20, GREY, glow=0, alpha=clamp((t - 2.2) * 2), bold=False)
    return fade(img, t, dur, fin=False)

def fade(img, t, dur, fin=True):
    a = clamp(t / 0.25) * (clamp((dur - t) / 0.3) if fin else clamp((dur - t) / 0.8))
    if a >= 1: return img
    return Image.blend(Image.new("RGB", (W, H), (0, 0, 0)), img, a)

SCENES = [(4.0, s_title, "boom"),
          (6.0, lambda t, d: stat_card(t, d, "GOJO SATORU", "The strongest sorcerer", GOJO_STATS, BLUE, "orb",
                                       "Weakness: attacks that cut space itself, or cancel his technique"), "whoosh"),
          (6.0, lambda t, d: stat_card(t, d, "BLACK CLOVER", "The Clover Kingdom's heavy hitters", BC_STATS, GREEN, "blade",
                                       "Weakness: almost all of it is magic, and magic hits Infinity"), "whoosh")]
for i in range(len(ROWS)):
    SCENES.append((4.2, (lambda i: lambda t, d: s_round(t, d, i))(i), "hit"))
SCENES += [(5.5, s_verdict, "whoosh"), (4.5, s_outro, "boom")]

# ---------------- audio ----------------
total = sum(s[0] for s in SCENES)
n = int(total * SR)
tt = np.arange(n) / SR
audio = 0.12 * np.sin(2 * np.pi * 55 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * tt))
audio += 0.05 * np.sin(2 * np.pi * 82.5 * tt)
beat = (tt % 0.5)
audio += 0.25 * np.sin(2 * np.pi * (60 + 80 * np.exp(-beat * 30)) * beat) * np.exp(-beat * 12)
rng = np.random.default_rng(1)
def add(at, kind):
    i0 = int(at * SR)
    if kind == "boom":
        L = int(1.5 * SR); x = np.arange(L) / SR
        s = 0.9 * np.sin(2 * np.pi * (40 + 120 * np.exp(-x * 8)) * x) * np.exp(-x * 2.5) + 0.3 * rng.normal(size=L) * np.exp(-x * 10)
    elif kind == "hit":
        L = int(0.6 * SR); x = np.arange(L) / SR
        s = 0.7 * np.sin(2 * np.pi * (70 + 200 * np.exp(-x * 20)) * x) * np.exp(-x * 7) + 0.4 * rng.normal(size=L) * np.exp(-x * 25)
    else:
        L = int(0.7 * SR); x = np.arange(L) / SR
        nz = np.convolve(rng.normal(size=L), np.ones(30) / 30, mode="same")
        s = 1.2 * nz * np.sin(np.pi * x / x[-1]) ** 2
    end = min(n, i0 + L); audio[i0:end] += s[:end - i0]
acc = 0
for dur, _, snd in SCENES:
    off = {"boom": 0.6, "hit": 0.9, "whoosh": 0.0}[snd]
    add(acc + off, snd); acc += dur
audio[-int(0.8 * SR):] *= np.linspace(1, 0, int(0.8 * SR))
audio = np.clip(audio / max(1e-6, np.abs(audio).max()) * 0.85, -1, 1)
wav_path = OUT + ".wav"
with wave.open(wav_path, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((audio * 32767).astype(np.int16).tobytes())

# ---------------- render ----------------
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                       "-r", str(FPS), "-i", "-", "-i", wav_path, "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                       "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", OUT],
                      stdin=subprocess.PIPE)
for dur, fn, _ in SCENES:
    for f in range(int(round(dur * FPS))):
        ff.stdin.write(fn(f / FPS, dur).convert("RGB").tobytes())
ff.stdin.close(); ff.wait()
print("done", total, "s")
