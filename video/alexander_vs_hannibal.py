"""What-if war: ALEXANDER THE GREAT vs HANNIBAL BARCA.

Vertical 1080x1920 TikTok video: aura-style leader portraits with their famous
titles, a camera flying over the 323 BC map, naval landings, war elephants,
burning cities, historical fact cards, and a synthesized dark phonk track.

Usage:  python3 alexander_vs_hannibal.py out.mp4   (ONLY=12.5 renders one frame to out_12.5.png)
Borders come from the historical-basemaps project (downloaded on first run).
"""
import json, math, os, random, subprocess, sys, urllib.request, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

OUT = sys.argv[1] if len(sys.argv) > 1 else "alexander_vs_hannibal.mp4"
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "data")
W, H, FPS, SR = 1080, 1920, 30, 44100
random.seed(1812); np.random.seed(1227)

# ================================================================ leaders
A = dict(name="ALEXANDER", epi="THE GREAT", sub="King of Macedon · 336–323 BC", col=(235, 170, 30), light=(255, 222, 120), deep=(60, 40, 5))
B = dict(name="HANNIBAL", epi="THE FATHER OF STRATEGY", sub="General of Carthage · 247–183 BC", col=(160, 60, 225), light=(215, 165, 255), deep=(40, 10, 60))
GOLD = (255, 205, 80); WHITE = (246, 246, 250); MUTED = (165, 160, 185); BG = (7, 6, 14)
SEA = np.array((6, 10, 22)); NEUT = np.array((44, 42, 48))

# ================================================================ fonts / helpers
FD = "/usr/share/fonts/opentype/inter/"
_fc = {}
def font(size, w="Black"):
    k = (size, w)
    if k not in _fc:
        f = {"Black": "InterDisplay-Black.otf", "XB": "InterDisplay-ExtraBold.otf", "B": "Inter-Bold.otf", "SB": "Inter-SemiBold.otf"}[w]
        _fc[k] = ImageFont.truetype(FD + f, max(1, int(size)))
    return _fc[k]
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def einout(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2
def lerp(a, b, k): return a + (b - a) * k

def text(img, s, xy, size, fill, w="Black", anchor="mm", stroke=0, sfill=(0, 0, 0), alpha=255, glow=0):
    if alpha <= 0 or size < 2: return
    lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(lay).text(xy, s, font=font(size, w), fill=tuple(fill[:3]) + (255,), anchor=anchor, stroke_width=stroke, stroke_fill=sfill)
    if alpha < 255: lay.putalpha(lay.getchannel("A").point(lambda v: v * alpha // 255))
    if glow:
        g = Image.new("RGBA", img.size, tuple(fill[:3]) + (0,)); g.putalpha(lay.getchannel("A").filter(ImageFilter.GaussianBlur(glow)))
        img.alpha_composite(g); img.alpha_composite(g)
    img.alpha_composite(lay)

# ================================================================ portraits (original stylised drawings)
PW0, PH0 = 600, 720
def alexander():
    im = Image.new("RGBA", (PW0, PH0), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    body = [(40, 720), (80, 565), (150, 512), (250, 488), (350, 488), (450, 512), (520, 565), (560, 720)]
    d.polygon(body, fill=(168, 118, 45))                                      # bronze muscle cuirass
    d.polygon([(300, 488), (450, 512), (520, 565), (560, 720), (300, 720)], fill=(140, 95, 34))
    for s_ in (-1, 1):
        d.arc((300 + s_ * 110 - 85, 560, 300 + s_ * 110 + 85, 680), 200 if s_ < 0 else -20, 340 if s_ < 0 else 160, fill=(110, 72, 22), width=6)
    d.line([(300, 560), (300, 720)], fill=(110, 72, 22), width=5)
    d.ellipse((268, 600, 332, 664), fill=(232, 190, 80), outline=(120, 80, 20), width=4)   # gorgon medallion
    d.polygon([(40, 720), (80, 565), (150, 512), (232, 492), (180, 600), (150, 720)], fill=(150, 22, 30))  # red cloak
    d.ellipse((150, 500, 200, 545), fill=(232, 190, 80))                      # cloak pin
    d.rectangle((270, 420, 330, 470), fill=(186, 146, 116))
    d.ellipse((214, 242, 386, 470), fill=(228, 188, 154))
    d.chord((214, 242, 386, 470), -70, 90, fill=(198, 158, 126))
    rng = random.Random(3)
    for k in range(46):                                                     # curly golden mane
        a = math.radians(rng.uniform(150, 390)); rr = rng.uniform(95, 125)
        x = 300 + math.cos(a) * rr * 1.05; y = 330 + math.sin(a) * rr * .95
        if y > 420: continue
        r = rng.uniform(22, 34); d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 100, 38))
        d.ellipse((x - r * .6, y - r * .7, x + r * .4, y + r * .1), fill=(205, 155, 70))
    for x, y, r in ((300, 214, 34), (262, 230, 26), (338, 230, 26)):          # anastole (raised forelock)
        d.ellipse((x - r, y - r, x + r, y + r), fill=(190, 140, 58)); d.ellipse((x - r * .5, y - r * .7, x + r * .3, y), fill=(230, 185, 95))
    d.line([(222, 300), (378, 300)], fill=(240, 200, 90), width=9)             # royal diadem
    d.line([(238, 343), (286, 352)], fill=(90, 60, 25), width=8); d.line([(314, 352), (362, 343)], fill=(90, 60, 25), width=8)
    d.line([(298, 365), (292, 410), (306, 412)], fill=(170, 125, 100), width=4)
    d.line([(280, 432), (320, 432)], fill=(140, 70, 60), width=5)
    return im, [(268, 372), (332, 372)]

def hannibal():
    im = Image.new("RGBA", (PW0, PH0), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    body = [(30, 720), (70, 560), (150, 505), (250, 484), (350, 484), (450, 505), (530, 560), (570, 720)]
    d.polygon(body, fill=(78, 60, 42))                                         # linen-and-bronze armour
    for y in range(560, 720, 30): d.line([(60, y), (540, y)], fill=(120, 92, 55), width=4)
    d.polygon([(30, 720), (70, 560), (150, 505), (235, 488), (185, 610), (160, 720)], fill=(100, 30, 130))   # Tyrian purple cloak
    d.polygon([(570, 720), (530, 560), (450, 505), (365, 488), (415, 610), (440, 720)], fill=(80, 22, 105))
    d.rectangle((270, 420, 330, 470), fill=(150, 108, 76))
    d.ellipse((206, 246, 394, 472), fill=(192, 142, 102))
    d.chord((206, 246, 394, 472), -70, 90, fill=(162, 118, 84))
    rng = random.Random(9)
    d.chord((200, 330, 400, 520), 0, 180, fill=(34, 24, 18))                   # curly beard
    for _ in range(60):
        a = rng.uniform(.1, math.pi - .1); rr = rng.uniform(40, 98)
        x = 300 + math.cos(a) * rr; y = 425 + math.sin(a) * rr * .9
        d.ellipse((x - 9, y - 9, x + 9, y + 9), fill=rng.choice([(48, 34, 26), (24, 17, 13)]))
    d.ellipse((262, 405, 338, 440), fill=(162, 118, 84)); d.line([(276, 432), (324, 432)], fill=(110, 55, 45), width=5)
    d.polygon([(250, 408), (300, 398), (350, 408), (330, 418), (300, 412), (270, 418)], fill=(30, 21, 16))   # moustache
    d.chord((196, 150, 404, 380), 180, 360, fill=(176, 126, 52))               # bronze helmet
    d.chord((196, 150, 404, 380), 270, 360, fill=(146, 100, 38))
    d.line([(204, 268), (396, 268)], fill=(220, 170, 80), width=8)
    for s_ in (-1, 1):                                                         # cheek guards
        d.polygon([(300 + s_ * 102, 262), (300 + s_ * 96, 360), (300 + s_ * 74, 400), (300 + s_ * 70, 300)], fill=(160, 112, 44))
    crest = [(300, 160)] + [(300 + 150 * math.cos(math.radians(a)), 205 - 120 * math.sin(math.radians(a))) for a in range(170, 9, -10)]
    d.polygon([(300 - 140, 220)] + [(300 + 140 * math.cos(math.radians(a)), 180 - 110 * math.sin(math.radians(a))) for a in range(180, -1, -10)] + [(300 + 140, 220), (300, 165)], fill=(150, 25, 40))
    d.line([(238, 343), (286, 356)], fill=(28, 20, 15), width=10); d.line([(314, 356), (362, 343)], fill=(28, 20, 15), width=10)
    d.line([(298, 368), (290, 402), (306, 404)], fill=(135, 95, 65), width=4)
    d.line([(214, 318), (390, 400)], fill=(20, 15, 12), width=6)               # eye-patch strap
    d.ellipse((310, 354, 360, 392), fill=(18, 14, 12), outline=(60, 45, 35), width=3)   # patch over one eye
    return im, [(266, 374)]

def _bake(fn, deep, light):
    im, eyes = fn()
    a = im.getchannel("A")
    # rim light on the silhouette edge
    edge = ImageChops.subtract(a, a.filter(ImageFilter.MinFilter(9))).filter(ImageFilter.GaussianBlur(3))
    rim = Image.new("RGBA", im.size, light + (0,)); rim.putalpha(edge.point(lambda v: min(255, v * 2)))
    # darken toward the bottom so the figure melts into the background
    grad = Image.linear_gradient("L").resize(im.size)
    shade = Image.new("RGBA", im.size, (0, 0, 0, 0)); shade.putalpha(ImageChops.multiply(grad.point(lambda v: int(max(0, v - 120) * 1.6)), a))
    out = im.copy(); out.alpha_composite(shade); out.alpha_composite(rim)
    return out, eyes
PORT = {"A": _bake(alexander, A["deep"], A["light"]), "B": _bake(hannibal, B["deep"], B["light"])}

# flame noise used to animate the aura
_fn = np.random.rand(40, 24)
FLAME = Image.fromarray((_fn * 255).astype(np.uint8)).resize((PW0 + 200, (PH0 + 200) * 2), Image.BICUBIC)

_aura_cache = {}
def portrait(side, scale, t, glow=1.0, grey=False, eyes=1.0):
    """Leader portrait with animated aura and glowing eyes, scaled."""
    base, eyepts = PORT[side]; L = A if side == "A" else B
    pad = 100; w, h = PW0 + 2 * pad, PH0 + 2 * pad
    key = side
    if key not in _aura_cache:
        m = Image.new("L", (w, h), 0); m.paste(base.getchannel("A"), (pad, pad))
        _aura_cache[key] = m.filter(ImageFilter.MaxFilter(21)).filter(ImageFilter.GaussianBlur(34))
    am = _aura_cache[key]
    off = int(t * 420) % (PH0 + 200)
    fl = FLAME.crop((0, off, w, off + h))
    aura_a = ImageChops.multiply(am, fl.point(lambda v: min(255, int(v * 1.5 * glow))))
    canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    if glow > 0 and not grey:
        au = Image.new("RGBA", (w, h), L["col"] + (0,)); au.putalpha(aura_a)
        core = Image.new("RGBA", (w, h), L["light"] + (0,)); core.putalpha(am.point(lambda v: int(v * .55 * glow)))
        canvas.alpha_composite(au); canvas.alpha_composite(core); canvas.alpha_composite(au)
    fig = base
    if grey:
        g = base.convert("LA").convert("RGBA"); g.putalpha(base.getchannel("A")); fig = g
    canvas.alpha_composite(fig, (pad, pad))
    if eyes > 0 and not grey:
        e = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ed = ImageDraw.Draw(e)
        for (x, y) in eyepts:
            x += pad; y += pad; L2 = 26 + 140 * max(0, eyes - 1)
            ed.line([(x - 22, y), (x + 22, y)], fill=WHITE + (255,), width=8)
            ed.line([(x - L2, y), (x + L2, y)], fill=L["light"] + (200,), width=4)
        g = e.filter(ImageFilter.GaussianBlur(10)); canvas.alpha_composite(g); canvas.alpha_composite(g); canvas.alpha_composite(e)
    if scale != 1: canvas = canvas.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.BILINEAR)
    return canvas

def paste_c(img, im, cx, cy):
    img.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

# ================================================================ map
def load(year):
    os.makedirs(DATA, exist_ok=True); p = os.path.join(DATA, f"world_{year}.geojson")
    if not os.path.exists(p):
        urllib.request.urlretrieve(f"https://raw.githubusercontent.com/aourednik/historical-basemaps/master/geojson/world_{year}.geojson", p)
    return json.load(open(p))["features"]
def polys(g):
    if g["type"] == "Polygon": yield g["coordinates"]
    elif g["type"] == "MultiPolygon": yield from g["coordinates"]

LON0, LON1, LAT0, LAT1 = -12, 78, 10, 55
KC = math.cos(math.radians(35)); PPD = 30                 # pixels per projected degree (hi-res map)
MAPW = int((LON1 - LON0) * KC * PPD); MAPH = int((LAT1 - LAT0) * PPD)
CELL = 5; GW, GH = MAPW // CELL + 1, MAPH // CELL + 1
def proj(lon, lat): return ((lon - LON0) * KC * PPD, (LAT1 - lat) * PPD)

def build_map():
    land = Image.new("L", (MAPW, MAPH), 0); own = Image.new("L", (GW, GH), 0)
    dl, do = ImageDraw.Draw(land), ImageDraw.Draw(own)
    for y in ("bc323", 2010):
        for f in load(y):
            for p in polys(f["geometry"]): dl.polygon([proj(*q[:2]) for q in p[0]], fill=255)
    g = lambda q: (proj(*q[:2])[0] / CELL, proj(*q[:2])[1] / CELL)
    for f in load("bc323"):
        code = {"Empire of Alexander": 2, "Carthaginian Empire": 3}.get(f["properties"].get("NAME") or "")
        if code:
            for p in polys(f["geometry"]): do.polygon([g(q) for q in p[0]], fill=code)
    landg = np.array(land.resize((GW, GH), Image.BILINEAR)) > 100
    G = np.where(landg, np.maximum(np.array(own), 1), 0).astype(np.int8)
    return land, G
LAND, G = build_map()

# terrain shading + sea with graticule (hi-res, built once)
def build_bg():
    nz = np.zeros((MAPH, MAPW))
    for s, amp in ((6, .5), (20, .3), (60, .2)):
        r = np.random.rand(MAPH // s + 2, MAPW // s + 2)
        nz += amp * np.array(Image.fromarray((r * 255).astype(np.uint8)).resize((MAPW, MAPH), Image.BICUBIC)) / 255
    terr = Image.fromarray(np.clip(nz * 255, 0, 255).astype(np.uint8))
    sea = Image.new("RGB", (MAPW, MAPH), tuple(SEA)); sd = ImageDraw.Draw(sea)
    for lo in range(-10, 130, 10): x, _ = proj(lo, 0); sd.line([(x, 0), (x, MAPH)], fill=(16, 24, 44), width=2)
    for la in range(20, 70, 10): _, y = proj(0, la); sd.line([(0, y), (MAPW, y)], fill=(16, 24, 44), width=2)
    coast = LAND.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.GaussianBlur(1.2))
    return terr, sea, coast
TERR, SEAIMG, COAST = build_bg()

# ================================================================ story
T_INTRO_END, T_DROP, T_FINAL, T_VERDICT, T_END = 4.6, 9.0, 45.0, 50.5, 59.0
# start, end, attacker, focus, radius(deg), rate, arrow(from,to), title, caption, camera(lon,lat,width-deg)
ROUNDS = [
    (9.0, 15.0, "B", (23, 31.5), 6, .45, ((13, 31.5), (23.5, 31.5)), "ROUND 1", "Hannibal's war elephants\nstorm east across Libya.", (21, 32, 30)),
    (15.0, 21.0, "A", (21, 31.5), 6, .45, ((31, 30.5), (21, 31.5)), "ROUND 2", "The Macedonian phalanx\ndrives them back west.", (23, 32, 30)),
    (21.0, 27.0, "B", (23, 38), 2.6, .45, ((10.6, 37.3), (22.2, 37.6)), "ROUND 3", "Carthage's navy lands an\narmy in Greece.", (17, 37.5, 30)),
    (27.0, 33.0, "A", (22.8, 38), 3.2, .5, ((23.2, 40.6), (22.9, 38.2)), "ROUND 4", "Alexander's Companion cavalry\nsmashes the invaders.", (22.5, 38.6, 20)),
    (33.0, 39.0, "B", (27.5, 31), 6, .45, ((19.5, 31.2), (29.5, 31)), "ROUND 5", "A Cannae-style trap encircles\na Macedonian army in Egypt.", (25, 31, 30)),
    (39.0, 45.0, "A", (26, 31), 7, .5, ((34, 30.2), (26, 31)), "ROUND 6", "Alexander arrives in person\nwith his army from Persia.", (27, 31, 32)),
    (45.0, 50.5, "A", (10, 35.8), 5, .55, ((22, 37), (10.6, 37)), "FINAL BATTLE", "Alexander's fleet lands\nat Carthage itself.", (13, 35.5, 30)),
]
BANNERS = ["WAR ELEPHANTS", "THE PHALANX", "NAVAL INVASION", "COMPANION CAVALRY", "THE TRAP", "THE KING ARRIVES", "FINAL BATTLE"]
LANDINGS = {2: (22.4, 37.65, .6), 6: (10.3, 36.85, .7)}   # round index -> amphibious landing (lon, lat, radius deg)
# one real fact per round, about the leader who attacks in that round
FACTS = [
    "Hannibal crossed the Alps in 218 BC\nwith an army and 37 war elephants.",
    "Alexander became king at 20, after his\nfather Philip II was assassinated.",
    "Hannibal lost the sight in one eye\nduring his invasion of Italy.",
    "Alexander's teacher as a teenager\nwas the philosopher Aristotle.",
    "At Cannae in 216 BC, Hannibal encircled\nand destroyed a much larger Roman army.",
    "Alexander founded many cities named\nAlexandria. The most famous is in Egypt.",
    "Alexander was never defeated in battle,\nfrom age 18 until his death at 32.",
]
CAM_KEYS = [(0, (31, 34, 72)), (T_DROP - .4, (31, 34, 72))]
for r in ROUNDS: CAM_KEYS += [(r[0] + .9, r[9]), (r[1] - .2, r[9])]
CAM_KEYS += [(T_VERDICT + 1.5, (31, 34, 70)), (T_END, (31, 34, 66))]
def camera(t):
    for (t0, a), (t1, b) in zip(CAM_KEYS, CAM_KEYS[1:]):
        if t0 <= t <= t1:
            k = einout((t - t0) / max(1e-6, t1 - t0)); return tuple(lerp(a[i], b[i], k) for i in range(3))
    return CAM_KEYS[-1][1]

CITIES = [("Pella", 22.52, 40.75), ("Athens", 23.73, 37.98), ("Sardis", 28.04, 38.49), ("Tyre", 35.2, 33.27), ("Alexandria", 29.92, 31.2),
          ("Babylon", 44.42, 32.54), ("Persepolis", 52.89, 29.93), ("Taxila", 72.8, 33.75), ("Cyrene", 21.86, 32.82),
          ("Carthage", 10.32, 36.85), ("Gades", -6.29, 36.53), ("Syracuse", 15.29, 37.08), ("Rome", 12.5, 41.9)]
CITY_CELLS = [(n, int(proj(lo, la)[0] / CELL), int(proj(lo, la)[1] / CELL)) for n, lo, la in CITIES]
STATS = [("EMPIRE", "GREECE TO INDIA", "AFRICA + SPAIN", 1.0, .45), ("SECRET WEAPON", "PHALANX", "ELEPHANTS", .9, .9),
         ("NAVY", "DECENT", "ELITE", .55, .95), ("BATTLES LOST", "ZERO", "ZAMA", 1.0, .8), ("AURA", "MAX", "MAX", 1.0, 1.0)]

def nb4(m):
    n = np.zeros_like(m); n[1:] |= m[:-1]; n[:-1] |= m[1:]; n[:, 1:] |= m[:, :-1]; n[:, :-1] |= m[:, 1:]; return n
YY, XX = np.mgrid[0:GH, 0:GW]

# ================================================================ simulation (precomputed)
N = int(T_END * FPS)
HIST, FLASH, CAPT, AURA, BATTLES = [], [], [], [], []
owner = {n: int(G[y, x]) for n, x, y in CITY_CELLS}
aura = {"A": 0, "B": 0}; nb = 0
for i in range(N):
    t = i / FPS
    for ri, (a, b, side, (flo, fla), rad, rate, *_rest) in enumerate(ROUNDS):
        if ri in LANDINGS and i == int((a + .9) * FPS):
            llo, lla, lr = LANDINGS[ri]; lx, ly = proj(llo, lla); lrc = lr * KC * PPD / CELL
            G[((XX - lx / CELL) ** 2 + (YY - ly / CELL) ** 2 < lrc ** 2) & (G > 0)] = 2 if side == "A" else 3
        if a + .9 <= t < b - .3:
            att = 2 if side == "A" else 3; enemy = 5 - att
            fx, fy = proj(flo, fla); fx /= CELL; fy /= CELL; rc = rad * KC * PPD / CELL
            wgt = np.exp(-((XX - fx) ** 2 + (YY - fy) ** 2) / rc ** 2)
            front = ((G == enemy) | (G == 1)) & nb4(G == att)
            G[front & (np.random.rand(GH, GW) < rate * wgt)] = att
            hot = front & (G == enemy) & (wgt > .15)
            if not hot.any(): hot = front & (wgt > .3)
            if np.random.rand() < .55:
                ys, xs = np.nonzero(hot)
                if len(xs):
                    k = np.random.randint(len(xs)); FLASH.append((i, xs[k], ys[k], side)); nb += 1; aura[side] += 37
    for n, x, y in CITY_CELLS:
        o = int(G[y, x])
        if o != owner[n] and o in (2, 3):
            owner[n] = o; s = "A" if o == 2 else "B"; aura[s] += 1000; CAPT.append((i, n, x, y, s))
    # fill pockets: a cell mostly surrounded by one side joins that side
    for o in (2, 3):
        m = (G == o).astype(np.int8); c = np.zeros_like(m)
        c[1:] += m[:-1]; c[:-1] += m[1:]; c[:, 1:] += m[:, :-1]; c[:, :-1] += m[:, 1:]
        G[(G > 0) & (G != o) & (c >= 3)] = o
    HIST.append(G.copy()); AURA.append(dict(aura)); BATTLES.append(nb)

# ================================================================ map rendering
MPX, MPY, MPW, MPH = 0, 430, W, 880          # map panel on screen
PAL = np.zeros((4, 3)); PAL[0] = SEA; PAL[1] = NEUT; PAL[2] = A["col"]; PAL[3] = B["col"]
def map_frame(Gf, t, cam):
    lon, lat, wd = cam
    cx, cy = proj(lon, lat); cw = wd * KC * PPD; ch = cw * MPH / MPW
    x0, y0 = cx - cw / 2, cy - ch / 2
    x0 = min(max(x0, 0), MAPW - cw); y0 = min(max(y0, 0), MAPH - ch)
    box = (x0, y0, x0 + cw, y0 + ch); gbox = tuple(v / CELL for v in box)
    tr = lambda im, b, m=Image.BILINEAR: im.transform((MPW, MPH), Image.EXTENT, b, m)
    col = Image.fromarray(PAL[Gf].astype(np.uint8))
    own = np.asarray(tr(col, gbox)).astype(np.float32)
    land = np.asarray(tr(LAND, box)).astype(np.float32)[..., None] / 255
    terr = np.asarray(tr(TERR, box)).astype(np.float32)[..., None] / 255
    sea = np.asarray(tr(SEAIMG, box)).astype(np.float32)
    shade = .62 + .55 * terr
    out = sea * (1 - land) + land * own * shade
    # borders between owners
    edge = (Gf[1:, :] != Gf[:-1, :]); e = np.zeros_like(Gf, dtype=np.uint8); e[1:, :] |= edge; e[:, 1:] |= (Gf[:, 1:] != Gf[:, :-1])
    e = np.asarray(tr(Image.fromarray(e * 255), gbox)).astype(np.float32)[..., None] / 255
    out = out * (1 - .55 * e)
    coast = np.asarray(tr(COAST, box)).astype(np.float32)[..., None] / 255
    out = out + coast * 60
    img = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).convert("RGBA")
    # glowing war front
    fr = ((Gf == 2) & nb4(Gf == 3)).astype(np.uint8) * 255
    frm = tr(Image.fromarray(fr), gbox)
    pulse = .75 + .25 * math.sin(t * 9)
    for r, k in ((9, 1.0), (3, 1.0)):
        lay = Image.new("RGBA", (MPW, MPH), GOLD + (0,)); lay.putalpha(frm.filter(ImageFilter.GaussianBlur(r)).point(lambda v: min(255, int(v * 2.2 * pulse * k))))
        img.alpha_composite(lay)
    s = MPW / cw
    to_scr = lambda gx, gy: ((gx * CELL + CELL / 2 - x0) * s, (gy * CELL + CELL / 2 - y0) * s)
    return img, to_scr, s, (x0, y0)

# ================================================================ fx helpers
EMBERS = [(random.random() * W, random.random() * H, random.uniform(.4, 1.2), random.random()) for _ in range(70)]
SNOW = [(random.random() * W, random.random() * H, random.uniform(.6, 1.4), random.random()) for _ in range(160)]
VIGN = None
def vignette():
    global VIGN
    if VIGN is None:
        y, x = np.mgrid[0:H, 0:W]; d = np.sqrt(((x - W / 2) / (W * .62)) ** 2 + ((y - H / 2) / (H * .62)) ** 2)
        a = np.clip((d - .55) * 1.6, 0, 1) * 235
        VIGN = Image.new("RGBA", (W, H), (0, 0, 0, 0)); VIGN.putalpha(Image.fromarray(a.astype(np.uint8)))
    return VIGN
GRAIN = [Image.fromarray((np.random.rand(H // 2, W // 2) * 255).astype(np.uint8)).resize((W, H)) for _ in range(4)]

def slam_k(t, t0, dur=.35):
    """1 at an impact, decaying: drives flash, shake and chromatic split."""
    return clamp(1 - (t - t0) / dur) if t >= t0 else 0.0
IMPACTS = [.45, 1.05, T_DROP] + [r[0] for r in ROUNDS[1:]] + [T_VERDICT]

def arrow(d, pts, col, width=16):
    if len(pts) < 2: return
    d.line(pts, fill=(0, 0, 0, 255), width=width + 10, joint="curve")
    d.line(pts, fill=col + (255,), width=width, joint="curve")
    (ax, ay), (bx, by) = pts[-2], pts[-1]; a = math.atan2(by - ay, bx - ax); L = width * 2.6
    tri = [(bx + math.cos(a) * width, by + math.sin(a) * width), (bx + math.cos(a + 2.5) * L, by + math.sin(a + 2.5) * L), (bx + math.cos(a - 2.5) * L, by + math.sin(a - 2.5) * L)]
    d.polygon(tri, fill=col + (255,), outline=(0, 0, 0, 255), width=5)

def bez(p0, p1, u, bend=.22):
    (x0, y0), (x1, y1) = p0, p1; mx, my = (x0 + x1) / 2 - (y1 - y0) * bend, (y0 + y1) / 2 + (x1 - x0) * bend
    return ((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1)

def token(img, x, y, side, s=1.0):
    L = A if side == "A" else B; r = 20 * s
    lay = Image.new("RGBA", (int(r * 4), int(r * 4)), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); c = r * 2
    d.ellipse((c - r - 4, c - r - 4, c + r + 4, c + r + 4), fill=(0, 0, 0, 255))
    d.ellipse((c - r, c - r, c + r, c + r), fill=L["col"] + (255,), outline=L["light"] + (255,), width=3)
    if side == "A":   # phalanx: three raised sarissas
        for k in (-1, 0, 1): d.line([(c + k * r * .35 - r * .3, c + r * .6), (c + k * r * .35 + r * .3, c - r * .65)], fill=WHITE, width=3)
        d.rectangle((c - r * .55, c + r * .15, c + r * .55, c + r * .5), fill=WHITE)
    else:             # war elephant
        d.ellipse((c - r * .6, c - r * .25, c + r * .35, c + r * .4), fill=WHITE)
        d.ellipse((c + r * .1, c - r * .45, c + r * .6, c + r * .1), fill=WHITE)
        d.line([(c + r * .55, c - r * .05), (c + r * .7, c + r * .5)], fill=WHITE, width=4)
        for lx in (-.45, -.1, .2): d.line([(c + r * lx, c + r * .3), (c + r * lx, c + r * .6)], fill=WHITE, width=4)
    img.alpha_composite(lay, (int(x - c), int(y - c)))

def fmt(n): return f"{n:,}"

# ================================================================ frame
def frame(i):
    t = i / FPS
    img = Image.new("RGBA", (W, H), BG + (255,))
    Gf = HIST[min(i, N - 1)]; au = AURA[min(i, N - 1)]
    imp = max(slam_k(t, x) for x in IMPACTS)
    winner_phase = t >= T_VERDICT

    # ---------------- map panel
    if t >= 2.2:
        cam = camera(t)
        mimg, to_scr, sc, _ = map_frame(Gf, t, cam)
        md = ImageDraw.Draw(mimg)
        # cities
        for n, gx, gy in CITY_CELLS:
            x, y = to_scr(gx, gy)
            if not (-40 < x < MPW + 40 and -40 < y < MPH + 40): continue
            o = Gf[gy, gx]; c = A["light"] if o == 2 else B["light"] if o == 3 else MUTED
            md.rectangle((x - 7, y - 7, x + 7, y + 7), fill=c, outline=(0, 0, 0), width=3)
            if sc > .9: text(mimg, n, (x, y - 24), 22, WHITE, "B", stroke=4)
        fx = Image.new("RGBA", (MPW, MPH), (0, 0, 0, 0)); fd = ImageDraw.Draw(fx)
        # explosions + smoke
        for (j, gx, gy, side) in FLASH:
            age = (i - j) / FPS
            if not 0 <= age < 1.2: continue
            x, y = to_scr(gx, gy)
            if age < .45:
                k = age / .45; r = 10 + k * 46 * sc
                fd.ellipse((x - r, y - r, x + r, y + r), fill=(255, 150, 40, int(200 * (1 - k))))
                r2 = r * .55; fd.ellipse((x - r2, y - r2, x + r2, y + r2), fill=(255, 245, 200, int(255 * (1 - k))))
            k = age / 1.2; r = (14 + k * 40) * sc
            fd.ellipse((x - r, y - r * 1.2 - k * 30, x + r, y + r * .8 - k * 30), fill=(60, 55, 60, int(120 * (1 - k))))
        # burning captured cities
        for (j, n, gx, gy, side) in CAPT:
            age = (i - j) / FPS
            if age < 0: continue
            x, y = to_scr(gx, gy)
            if age < 4:
                for q in range(6):
                    ph = (t * 3 + q / 6) % 1; fx_ = x + math.sin(q * 2.1 + t * 5) * 10; fy_ = y - ph * 50 * sc
                    r = (13 - ph * 10) * sc; fd.ellipse((fx_ - r, fy_ - r, fx_ + r, fy_ + r), fill=(255, int(120 + 100 * (1 - ph)), 30, int(230 * (1 - ph))))
            if age < 1.0:
                k = eout(age / .6); r = 12 + k * 70
                fd.ellipse((x - r, y - r, x + r, y + r), outline=(A if side == "A" else B)["light"] + (int(255 * (1 - age)),), width=7)
        glow = fx.filter(ImageFilter.GaussianBlur(6)); mimg.alpha_composite(glow); mimg.alpha_composite(fx)
        md = ImageDraw.Draw(mimg)
        # attack arrows + marching tokens
        for (a, b, side, foc, rad, rate, (p0, p1), title, cap, camr) in ROUNDS:
            if a <= t < b:
                L = A if side == "A" else B
                s0 = to_scr(*(v / CELL for v in proj(*p0))); s1 = to_scr(*(v / CELL for v in proj(*p1)))
                k = eout((t - a) / 1.1)
                pts = [bez(s0, s1, u / 30 * k) for u in range(31)]
                arrow(md, pts, L["col"], 18)
                for q in range(4):
                    u = ((t - a) * .35 + q / 4) % 1
                    if u <= k: tx, ty = bez(s0, s1, u); token(mimg, tx, ty, side, .9)
        # +AURA popups
        for (j, n, gx, gy, side) in CAPT:
            age = (i - j) / FPS
            if 0 <= age < 1.8:
                x, y = to_scr(gx, gy); L = A if side == "A" else B
                al = int(255 * clamp((1.8 - age) / .5))
                text(mimg, "+1000 AURA", (x, y - 60 - age * 40), 34, L["light"], stroke=5, alpha=al, glow=8)
                text(mimg, n.upper() + " FALLS", (x, y + 46), 24, WHITE, "XB", stroke=4, alpha=al)
        # round banner word
        for ri, r_ in enumerate(ROUNDS):
            if r_[0] <= t < r_[0] + 2.6:
                L = A if r_[2] == "A" else B; kb_ = back((t - r_[0]) / .4)
                text(mimg, BANNERS[ri], (MPW / 2, 80), 84 * kb_, L["light"], stroke=7, sfill=(0, 0, 0),
                     alpha=int(255 * clamp((r_[0] + 2.6 - t) / .5)), glow=14)
        # verdict darkening
        if winner_phase:
            mimg.alpha_composite(Image.new("RGBA", (MPW, MPH), (0, 0, 0, int(150 * clamp((t - T_VERDICT) / .8)))))
        # battles counter
        if T_DROP <= t < T_VERDICT:
            d2 = ImageDraw.Draw(mimg); d2.rounded_rectangle((22, MPH - 76, 330, MPH - 22), 16, fill=(0, 0, 0, 255))
            text(mimg, f"BATTLES  {BATTLES[min(i, N - 1)]}", (42, MPH - 49), 32, GOLD, anchor="lm")
        ka = clamp((t - 2.2) / .8)
        if ka < 1: mimg.putalpha(int(255 * ka))
        img.alpha_composite(mimg, (MPX, MPY))
        d = ImageDraw.Draw(img)
        d.line([(0, MPY), (W, MPY)], fill=GOLD + (255,), width=3); d.line([(0, MPY + MPH), (W, MPY + MPH)], fill=GOLD + (255,), width=3)

    # ---------------- header (after intro)
    if t >= T_INTRO_END - .3:
        k = eout((t - (T_INTRO_END - .3)) / .5)
        d = ImageDraw.Draw(img)
        d.rectangle((0, 0, W, MPY - 2), fill=(10, 8, 20))
        d.polygon([(0, 0), (W * .5 + 40, 0), (W * .5 - 40, MPY), (0, MPY)], fill=(52, 34, 4))
        d.polygon([(W * .5 + 40, 0), (W, 0), (W, MPY), (W * .5 - 40, MPY)], fill=(36, 9, 56))
        lost_a = winner_phase and False; lost_b = winner_phase
        pa = portrait("A", .30, t, glow=.9 + .6 * (winner_phase), eyes=1.0)
        pb = portrait("B", .30, t, glow=0 if lost_b else .9, grey=lost_b)
        paste_c(img, pa, 120 - (1 - k) * 300, 168); paste_c(img, pb, W - 120 + (1 - k) * 300, 168)
        text(img, A["name"], (240, 66), 46, A["light"], anchor="lm", stroke=5, sfill=(20, 12, 0))
        text(img, B["name"], (W - 240, 66), 46, B["light"], anchor="rm", stroke=5, sfill=(15, 0, 25))
        text(img, A["epi"], (240, 108), 22, GOLD, "XB", anchor="lm")
        text(img, "FATHER OF STRATEGY", (W - 240, 108), 22, GOLD, "XB", anchor="rm")
        text(img, "VS", (W / 2, 170), 52, WHITE, stroke=6, sfill=(30, 20, 0), glow=10)
        text(img, f"AURA {fmt(au['A'])}", (240, 150), 26, WHITE, "XB", anchor="lm")
        text(img, f"AURA {fmt(au['B'])}", (W - 240, 150), 26, WHITE, "XB", anchor="rm")
        # territory share bar
        ra = int((Gf == 2).sum()); rb = int((Gf == 3).sum()); ka_ = ra / max(1, ra + rb)
        x0, x1, y = 40, W - 40, 330; xm = x0 + (x1 - x0) * ka_
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((x0, y, x1, y + 50), 25, fill=B["col"]); d.rounded_rectangle((x0, y, xm, y + 50), 25, fill=A["col"])
        d.rectangle((xm - 3, y - 8, xm + 3, y + 58), fill=WHITE)
        text(img, f"{round(ka_ * 100)}%", (x0 + 22, y + 25), 30, WHITE, anchor="lm")
        text(img, f"{round((1 - ka_) * 100)}%", (x1 - 22, y + 25), 30, WHITE, anchor="rm")
        text(img, "TERRITORY", (W / 2, y + 25), 22, WHITE, "XB")
        text(img, "WHO'S THE GREATEST GENERAL?", (W / 2, 250), 34, WHITE, stroke=4, sfill=(0, 0, 0))

    # ---------------- lower panel
    py = MPY + MPH + 40
    if 4.8 <= t < T_DROP - .2:
        text(img, "TALE OF THE TAPE", (W / 2, py + 20), 36, GOLD, glow=6)
        d = ImageDraw.Draw(img)
        for r, (lab, va, vb, ba, bb) in enumerate(STATS):
            tr = 5.1 + r * .45
            if t < tr: continue
            kk = eout((t - tr) / .4); y = py + 92 + r * 84
            text(img, lab, (W / 2, y - 22), 22, MUTED, "B")
            wa = 380 * ba * kk; wb = 380 * bb * kk
            d.rounded_rectangle((W / 2 - 40 - wa, y - 2, W / 2 - 40, y + 30), 10, fill=A["col"])
            d.rounded_rectangle((W / 2 + 40, y - 2, W / 2 + 40 + wb, y + 30), 10, fill=B["col"])
            text(img, va, (W / 2 - 52, y + 14), 24, (40, 26, 0), anchor="rm")
            text(img, vb, (W / 2 + 52, y + 14), 24, WHITE, anchor="lm")
    for ri, (a, b, side, foc, rad, rate, arr, title, cap, camr) in enumerate(ROUNDS):
        if a <= t < b:
            L = A if side == "A" else B
            kk = back((t - a) / .45)
            mini = portrait(side, .24, t, glow=1.2)
            paste_c(img, mini, 115, py + 115)
            text(img, title, (W / 2 + 90, py + 25), 70 * kk, L["light"], stroke=7, sfill=(0, 0, 0), glow=12)
            al = int(255 * clamp((t - a - .3) / .4))
            for li, line in enumerate(cap.split("\n")):
                text(img, line, (W / 2 + 90, py + 105 + li * 50), 38, WHITE, "XB", alpha=al)
            text(img, ("ALEXANDER" if side == "A" else "HANNIBAL") + " ATTACKS", (W / 2 + 90, py + 205), 26, L["light"], "B", alpha=al)
            # fact card
            fk = eout((t - a - 1.1) / .5); fal = int(255 * clamp((t - a - 1.1) / .4) * clamp((b - t) / .3))
            if fal > 0:
                y0 = py + 250 + (1 - fk) * 40; fill = tuple(int(c * .22) for c in L["col"])
                card = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
                cd.rounded_rectangle((40, y0, W - 40, y0 + 150), 24, fill=fill + (235,), outline=L["light"] + (255,), width=3)
                cd.rounded_rectangle((70, y0 - 20, 330, y0 + 20), 20, fill=GOLD + (255,))
                card.putalpha(card.getchannel("A").point(lambda v: v * fal // 255)); img.alpha_composite(card)
                text(img, "DID YOU KNOW?", (200, y0), 24, (30, 20, 0), alpha=fal)
                for li, line in enumerate(FACTS[ri].split("\n")):
                    text(img, line, (W / 2, y0 + 55 + li * 46), 34, WHITE, "XB", alpha=fal)

    # ---------------- verdict
    if winner_phase:
        tv = t - T_VERDICT
        big = portrait("A", .9 * back(tv / .6), t, glow=1.8, eyes=1 + clamp((tv - .6) / .5))
        paste_c(img, big, W / 2, MPY + 420)
        text(img, "WINNER", (W / 2, MPY + 70), 60, GOLD, stroke=6, sfill=(30, 20, 0), glow=14, alpha=int(255 * clamp(tv / .4)))
        text(img, "ALEXANDER", (W / 2, py + 45), 120 * back((tv - .3) / .5), A["light"], stroke=9, sfill=(25, 15, 0), glow=18)
        if tv > .7: text(img, "THE GREAT", (W / 2, py + 125), 44, GOLD, stroke=4, sfill=(0, 0, 0), alpha=int(255 * clamp((tv - .7) / .4)), glow=8)
        if tv > 1.2:
            al = int(255 * clamp((tv - 1.2) / .5))
            text(img, "Even Hannibal reportedly called him", (W / 2, py + 190), 38, WHITE, "XB", alpha=al)
            text(img, "the greatest general of all time.", (W / 2, py + 238), 38, WHITE, "XB", alpha=al)
        if tv > 2.6:
            al = int(255 * clamp((tv - 2.6) / .5)); d = ImageDraw.Draw(img)
            g = tuple(int(BG[c] + (GOLD[c] - BG[c]) * al / 255) for c in range(3))
            d.rounded_rectangle((180, py + 290, W - 180, py + 370), 40, fill=g)
            text(img, "Agree? Comment below", (W / 2, py + 330), 40, (25, 18, 0), alpha=al)

    # ---------------- intro: full-screen VS
    if t < T_INTRO_END + .2:
        fade = 1 - clamp((t - (T_INTRO_END - .3)) / .5)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.polygon([(0, 0), (W * .55, 0), (W * .45, H), (0, H)], fill=(60, 40, 4, 255))
        ld.polygon([(W * .55, 0), (W, 0), (W, H), (W * .45, H)], fill=(40, 10, 62, 255))
        ka = back((t - .2) / .35); kb = back((t - .8) / .35)
        if t > .2: paste_c(lay, portrait("A", .9, t, glow=1.5, eyes=1 + slam_k(t, .45, .6)), W * .3 - (1 - ka) * 700, 760)
        if t > .8: paste_c(lay, portrait("B", .9, t, glow=1.5, eyes=1 + slam_k(t, 1.05, .6)), W * .7 + (1 - kb) * 700, 1080)
        if t > .3: text(lay, A["name"], (W * .32, 250), 96 * clamp(ka), A["light"], stroke=8, sfill=(25, 15, 0), glow=16)
        if t > .9: text(lay, B["name"], (W * .66, 1500), 96 * clamp(kb), B["light"], stroke=8, sfill=(15, 0, 25), glow=16)
        if t > .45: text(lay, "\u201c" + A["epi"] + "\u201d", (W * .32, 330), 44, GOLD, stroke=5, sfill=(0, 0, 0), alpha=int(255 * clamp((t - .45) / .3)), glow=8)
        if t > 1.05: text(lay, "\u201c" + B["epi"] + "\u201d", (W * .58, 1580), 44, GOLD, stroke=5, sfill=(0, 0, 0), alpha=int(255 * clamp((t - 1.05) / .3)), glow=8)
        if t > .3: text(lay, A["sub"], (W * .32, 390), 30, WHITE, "XB", alpha=int(255 * clamp((t - .6) / .4)))
        if t > .9: text(lay, B["sub"], (W * .62, 1640), 30, WHITE, "XB", alpha=int(255 * clamp((t - 1.2) / .4)))
        if t > 1.5:
            kv = back((t - 1.5) / .4)
            text(lay, "VS", (W / 2, 960), 230 * kv, GOLD, stroke=12, sfill=(40, 25, 0), glow=30)
            for q in range(5):
                rr = random.Random(int(t * 12) + q)
                pts = [(W / 2 + rr.uniform(-60, 60), 960 + rr.uniform(-60, 60))]
                for _ in range(5): pts.append((pts[-1][0] + rr.uniform(-90, 90), pts[-1][1] + rr.uniform(-90, 90)))
                ImageDraw.Draw(lay).line(pts, fill=(255, 240, 180, 200), width=3)
        if t > 2.4:
            text(lay, "WHO'S THE GREATEST GENERAL?", (W / 2, 1800), 48, WHITE, stroke=6, sfill=(0, 0, 0), alpha=int(255 * clamp((t - 2.4) / .4)))
        if fade < 1: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * fade)))
        img.alpha_composite(lay)

    # ---------------- atmosphere: embers, flash, vignette, grain
    ed = ImageDraw.Draw(img)
    for (x, y, sp, ph) in EMBERS:
        yy = (y - t * 90 * sp) % H; xx = x + math.sin(t * 1.5 + ph * 9) * 25; r = 1.5 + sp * 2.2
        c = GOLD if ph < .5 else (255, 120, 60)
        ed.ellipse((xx - r, yy - r, xx + r, yy + r), fill=c + (int(150 + 100 * math.sin(t * 4 + ph * 10)),))
    if imp > 0: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(150 * imp ** 2))))
    img.alpha_composite(vignette())
    out = img.convert("RGB")
    out = Image.blend(out, GRAIN[i % 4].convert("RGB"), .045)
    if imp > .05:   # shake + chromatic split on impacts
        s = int(18 * imp); dx, dy = random.randint(-s, s), random.randint(-s, s)
        out = ImageChops.offset(out, dx, dy)
        r, g, b = out.split(); o = int(10 * imp)
        out = Image.merge("RGB", (ImageChops.offset(r, o, 0), g, ImageChops.offset(b, -o, 0)))
    return out

# ================================================================ music: dark phonk "aura" track (synthesized)
def fft_filter(x, lo=None, hi=None):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR) + 1e-6; Hr = np.ones_like(f)
    if lo: Hr *= 1 / np.sqrt(1 + (lo / f) ** 4)
    if hi: Hr *= 1 / np.sqrt(1 + (f / hi) ** 4)
    return np.fft.irfft(X * Hr, len(x))

def make_music(path):
    n = int(T_END * SR); mix = np.zeros(n); send = np.zeros(n); duck = np.ones(n)
    def put(buf, sig, t0, g=1.0):
        s = int(t0 * SR)
        if s >= n or s + len(sig) <= 0: return
        a = max(0, -s); e = min(n, s + len(sig)); buf[s + a:e] += sig[a:e - s] * g
    tt = lambda d: np.arange(int(d * SR)) / SR
    def kick():
        x = tt(.45); f = 48 + 140 * np.exp(-x * 38); return np.tanh(2.5 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-x * 7)
    def b808(freq, d=1.1):
        x = tt(d); f = freq * (1 + .9 * np.exp(-x * 30)); s = np.sin(2 * np.pi * np.cumsum(f) / SR)
        return np.tanh(3.2 * s) * np.exp(-x * 1.4) * np.minimum(1, x * 300)
    def clap():
        x = tt(.35); e = np.exp(-x * 16) + sum(np.exp(-np.maximum(0, x - o) * 120) * (x >= o) for o in (0, .011, .023))
        return fft_filter(np.random.randn(len(x)) * e, 900, 5000) * .6
    def hat(d=.05):
        x = tt(d); return fft_filter(np.random.randn(len(x)), 7000, None) * np.exp(-x * 70) * .5
    def cowbell(freq, d=.32):
        x = tt(d); sq = lambda f: np.sign(np.sin(2 * np.pi * f * x))
        s = (sq(freq) + .8 * sq(freq * 1.48)) * np.exp(-x * 11) * (1 + 2 * np.exp(-x * 60))
        return np.tanh(fft_filter(s, 450, 3500) * 1.6) * .5
    def pad(freqs, d):
        x = tt(d); s = np.zeros(len(x))
        for f in freqs:
            for det in (-.12, 0, .13): s += 2 * ((x * f * (1 + det / 100 * 6)) % 1) - 1
        lfo = .6 + .4 * np.sin(2 * np.pi * x * .15)
        return fft_filter(s / (len(freqs) * 3), 60, 900) * lfo
    def boom():
        x = tt(2.5); f = 32 + 70 * np.exp(-x * 5); return np.tanh(2 * np.sin(2 * np.pi * np.cumsum(f) / SR)) * np.exp(-x * 1.6) + np.random.randn(len(x)) * np.exp(-x * 9) * .25

    bpm = 140; s16 = 60 / bpm / 4; bar = 16 * s16
    NOTE = {"C#": 69.3, "B": 61.7, "A": 55.0, "G#": 51.9, "E": 82.4, "F#": 92.5}
    prog = ["C#", "C#", "A", "B"]
    cb = 554.4 * .75  # cowbell root (scaled, phonk-style low bell)
    patA = [0, None, 0, None, 0, 3, None, 0, None, 7, None, 5, None, 3, None, 0]
    patB = [0, None, 0, None, 0, 3, None, 0, None, 10, None, 8, None, 7, None, 5]
    # --- intro: dark pad, muffled bell, slams, riser, gap, DROP
    put(send, pad([138.6, 164.8, 207.7, 277.2], T_END), 0, .55)
    put(mix, boom(), .45, .9); put(mix, boom(), 1.05, .9)
    for k in range(int((T_DROP - 2.4) / s16)):
        t0 = 2.4 + k * s16; st = k % 16; p = (patA if (k // 16) % 2 == 0 else patB)[st]
        if p is not None: put(send, fft_filter(cowbell(cb * 2 ** (p / 12)), None, 1200), t0, .5)
    r = tt(2.4); riser = fft_filter(np.random.randn(len(r)), 2000, None) * (r / 2.4) ** 3 * .45
    put(mix, riser, T_DROP - 2.6)
    # --- main beat from the drop to the verdict
    k = 0
    while T_DROP + k * s16 < T_VERDICT:
        t0 = T_DROP + k * s16; st = k % 16; b = k // 16; final = t0 >= T_FINAL
        if st in (0, 10) or (final and st == 6): put(mix, kick(), t0, .9); put(duck, -.65 * np.exp(-tt(.35) * 9), t0)
        if st in (0, 3, 10): put(mix, b808(NOTE[prog[b % 4]], 1.0 if st else 1.4), t0, .62)
        if st == 8: put(mix, clap(), t0, .9); put(send, clap(), t0, .3)
        if st % 2 == 0 or (st >= 12 and b % 2 == 1) or final: put(mix, hat(), t0, .35 if st % 4 == 2 else .22)
        p = (patA if b % 2 == 0 else patB)[st]
        if p is not None:
            c = cowbell(cb * 2 ** (p / 12)); put(mix, c, t0, .55); put(send, c, t0, .35)
            if final: put(mix, cowbell(cb * 2 * 2 ** (p / 12)), t0, .25)
        k += 1
    for x in [r_[0] for r_ in ROUNDS[1:]]: put(mix, boom(), x, .45)
    # --- verdict: drop out, huge hit, slow 808 and bell in reverb
    put(mix, boom(), T_VERDICT, 1.1)
    for j in range(6):
        t0 = T_VERDICT + .6 + j * bar / 2
        if t0 < T_END - 1: put(mix, b808(NOTE[prog[j % 4]], 1.6), t0, .5); put(send, cowbell(cb * 2 ** ([0, 7, 5, 3][j % 4] / 12), .5), t0 + bar / 4, .6)
    # sidechain, reverb, master
    duck = np.clip(duck, .25, 1); send *= duck
    ir = np.random.randn(int(2.6 * SR)) * np.exp(-np.arange(int(2.6 * SR)) / SR * 2.0)
    L = 1 << int(np.ceil(np.log2(n + len(ir))))
    wet = np.fft.irfft(np.fft.rfft(send, L) * np.fft.rfft(ir, L), L)[:n]
    wet = wet / (np.abs(wet).max() + 1e-9) * .5
    out = mix + send * .6 + wet
    fade = np.ones(n); fl = int(2.5 * SR); fade[-fl:] = np.linspace(1, 0, fl)
    out = np.tanh(out * 1.1) * fade
    out = out / (np.abs(out).max() + 1e-9) * .92
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())

# ================================================================ main
if __name__ == "__main__":
    only = os.environ.get("ONLY")
    if only:
        for s in only.split(","):
            frame(int(float(s) * FPS)).save(OUT.replace(".mp4", f"_{s}.png"))
        sys.exit()
    wav = OUT + ".wav"; make_music(wav)
    if os.environ.get("AUDIO_ONLY"): sys.exit()
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium", "-c:a", "aac", "-b:a", "192k",
                           "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    import time; t_start = time.time()
    for i in range(N):
        ff.stdin.write(frame(i).tobytes())
        if i % 30 == 0 or i == N - 1:   # progress meter: bar, percent, ETA
            k = (i + 1) / N; el = time.time() - t_start; eta = el / k - el
            bar = "#" * int(k * 30) + "-" * (30 - int(k * 30))
            print(f"[{bar}] {k * 100:5.1f}%  frame {i + 1}/{N}  elapsed {el / 60:4.1f} min  ETA {eta / 60:4.1f} min", flush=True)
    ff.stdin.close(); ff.wait(); os.remove(wav); print("wrote", OUT)
