"""What-if war: NAPOLEON vs GENGHIS KHAN, each with his empire at its peak.

Vertical 1080x1920 TikTok video: aura-style leader portraits, a camera that
flies over a war map, marching armies, explosions, burning cities, winter
snow, aura counters, and a synthesized dark phonk ("aura edit") soundtrack.

Usage:  python3 leaders_war.py out.mp4         (ONLY=12.5 renders one frame to out.png)
Borders come from the historical-basemaps project (downloaded on first run).
"""
import json, math, os, random, subprocess, sys, urllib.request, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

OUT = sys.argv[1] if len(sys.argv) > 1 else "napoleon_vs_genghis.mp4"
HERE = os.path.dirname(os.path.abspath(__file__)); DATA = os.path.join(HERE, "data")
W, H, FPS, SR = 1080, 1920, 30, 44100
random.seed(1812); np.random.seed(1227)

# ================================================================ leaders
A = dict(name="NAPOLEON", sub="Emperor of the French · 1812", col=(60, 130, 255), light=(150, 200, 255), deep=(8, 20, 60))
B = dict(name="GENGHIS KHAN", sub="Great Khan of the Mongols · 1227", col=(235, 55, 40), light=(255, 150, 105), deep=(60, 8, 6))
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
def napoleon():
    im = Image.new("RGBA", (PW0, PH0), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(40, 720), (80, 565), (150, 515), (250, 488), (350, 488), (450, 515), (520, 565), (560, 720)], fill=(20, 28, 70))
    d.polygon([(300, 490), (520, 565), (560, 720), (300, 720)], fill=(14, 20, 52))
    d.polygon([(255, 492), (345, 492), (322, 720), (278, 720)], fill=(222, 222, 230))
    for s in (-1, 1):
        d.polygon([(300 + s * 50, 492), (300 + s * 8, 610), (300 + s * 95, 720), (300 + s * 170, 720)], fill=(32, 44, 105))
        d.line([(300 + s * 50, 492), (300 + s * 8, 610), (300 + s * 95, 720)], fill=(175, 30, 40), width=7)
    for cx in (148, 452):
        for k in range(9): d.line([(cx - 52 + k * 13, 530), (cx - 54 + k * 13, 590)], fill=(205, 155, 45), width=5)
        d.ellipse((cx - 66, 498, cx + 66, 550), fill=(232, 185, 65), outline=(140, 95, 25), width=4)
    d.rounded_rectangle((236, 450, 364, 506), 16, fill=(165, 25, 35)); d.line([(240, 503), (360, 503)], fill=(232, 185, 65), width=5)
    d.rectangle((268, 420, 332, 460), fill=(180, 140, 115))
    d.ellipse((206, 238, 394, 468), fill=(224, 182, 150))
    d.chord((206, 238, 394, 468), -70, 90, fill=(190, 148, 120))
    for x0 in (225, 262, 300, 338):
        d.polygon([(x0, 292), (x0 + 40, 292), (x0 + 18, 330)], fill=(48, 32, 24))
    hat = [(55, 330), (110, 275), (190, 218), (300, 172), (410, 218), (490, 275), (545, 330), (470, 314), (400, 296), (300, 290), (200, 296), (130, 314)]
    d.polygon(hat, fill=(10, 10, 14)); d.line(hat[:7], fill=(60, 60, 75), width=4)
    for r, c in ((30, (30, 60, 180)), (21, (240, 240, 245)), (12, (200, 30, 40))): d.ellipse((300 - r, 232 - r, 300 + r, 232 + r), fill=c)
    d.line([(236, 343), (286, 356)], fill=(40, 25, 18), width=10); d.line([(314, 356), (364, 343)], fill=(40, 25, 18), width=10)
    d.line([(298, 365), (292, 410), (306, 412)], fill=(165, 120, 95), width=4)
    d.line([(278, 432), (322, 430)], fill=(120, 60, 50), width=5)
    return im, [(268, 372), (332, 372)]

def genghis():
    im = Image.new("RGBA", (PW0, PH0), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    body = [(30, 720), (70, 560), (150, 505), (250, 482), (350, 482), (450, 505), (530, 560), (570, 720)]
    d.polygon(body, fill=(82, 22, 18))
    plates = Image.new("RGBA", (PW0, PH0), (0, 0, 0, 0)); pd = ImageDraw.Draw(plates)
    for row, y in enumerate(range(520, 720, 24)):
        for x in range(30 + (row % 2) * 14, 580, 28): pd.rounded_rectangle((x, y, x + 24, y + 22), 5, outline=(160, 105, 45), width=3)
    m = Image.new("L", (PW0, PH0), 0); ImageDraw.Draw(m).polygon(body, fill=255)
    plates.putalpha(ImageChops.multiply(plates.getchannel("A"), m)); im.alpha_composite(plates)
    d.polygon([(300, 482), (450, 505), (530, 560), (570, 720), (300, 720)], fill=(0, 0, 0, 70))
    for s in (-1, 1):
        x0, x1 = (60, 235) if s < 0 else (365, 540)
        d.rounded_rectangle((x0, 500, x1, 575), 30, fill=(125, 34, 26), outline=(215, 160, 60), width=5)
    d.rounded_rectangle((240, 448, 360, 500), 14, fill=(215, 160, 60))
    d.rectangle((268, 420, 332, 462), fill=(160, 112, 78))
    d.ellipse((200, 240, 400, 472), fill=(198, 148, 106))
    d.chord((200, 240, 400, 472), -70, 90, fill=(165, 118, 82))
    d.ellipse((222, 108, 378, 292), fill=(120, 20, 20)); d.chord((222, 108, 378, 292), -90, 90, fill=(95, 14, 14))
    d.polygon([(290, 122), (300, 52), (310, 122)], fill=(225, 175, 70)); d.ellipse((290, 42, 310, 62), fill=(240, 195, 85))
    d.ellipse((170, 238, 430, 312), fill=(100, 68, 42))
    rng = random.Random(5)
    for _ in range(420):
        a = rng.random() * math.tau; rr = rng.random() ** .5
        x = 300 + math.cos(a) * 128 * rr; y = 275 + math.sin(a) * 36 * rr
        c = rng.choice([(130, 92, 58), (78, 50, 30), (150, 110, 72)])
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=c)
    d.line([(232, 342), (284, 360)], fill=(25, 18, 15), width=11); d.line([(316, 360), (368, 342)], fill=(25, 18, 15), width=11)
    d.line([(298, 368), (290, 410), (306, 414)], fill=(140, 95, 65), width=4)
    for s in (-1, 1):
        d.polygon([(300, 418), (300 + s * 40, 420), (300 + s * 62, 455), (300 + s * 66, 520), (300 + s * 54, 520), (300 + s * 44, 462), (300 + s * 22, 434)], fill=(26, 20, 18))
    d.polygon([(284, 448), (316, 448), (308, 528), (292, 528)], fill=(26, 20, 18))
    return im, [(266, 376), (334, 376)]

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
PORT = {"A": _bake(napoleon, A["deep"], A["light"]), "B": _bake(genghis, B["deep"], B["light"])}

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

LON0, LON1, LAT0, LAT1 = -12, 125, 16, 64
KC = math.cos(math.radians(45)); PPD = 24                 # pixels per projected degree (hi-res map)
MAPW = int((LON1 - LON0) * KC * PPD); MAPH = int((LAT1 - LAT0) * PPD)
CELL = 6; GW, GH = MAPW // CELL + 1, MAPH // CELL + 1
def proj(lon, lat): return ((lon - LON0) * KC * PPD, (LAT1 - lat) * PPD)

NAP_OUT = {"Kingdom of Great Britain", "Kingdom of Ireland", "Denmark-Norway", "Sweden", "Portugal", "Ottoman Empire", "Russian Empire", "Finnmark"}
GEN_IN = {"Mongol Empire", "Kara Khitai Khaganate", "Khwarazmian dynasty", "Xixia"}
def centroid(ring):
    xs = [q[0] for q in ring]; ys = [q[1] for q in ring]; return sum(xs) / len(xs), sum(ys) / len(ys)

def build_map():
    land = Image.new("L", (MAPW, MAPH), 0); own = Image.new("L", (GW, GH), 0)
    dl, do = ImageDraw.Draw(land), ImageDraw.Draw(own)
    feats = {y: load(y) for y in (1200, 1279, 1800)}
    for y in feats:
        for f in feats[y]:
            for p in polys(f["geometry"]):
                dl.polygon([proj(*q[:2]) for q in p[0]], fill=255)
    g = lambda q: (proj(*q[:2])[0] / CELL, proj(*q[:2])[1] / CELL)
    for f in feats[1200]:
        if (f["properties"].get("NAME") or "") in GEN_IN:
            for p in polys(f["geometry"]): do.polygon([g(q) for q in p[0]], fill=3)
    for f in feats[1800]:
        n = f["properties"].get("NAME") or ""
        if n in NAP_OUT: continue
        for p in polys(f["geometry"]):
            lo, la = centroid(p[0])
            if -10 <= lo <= 25 and 36 <= la <= 56: do.polygon([g(q) for q in p[0]], fill=2)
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
    (9.0, 15.0, "B", (56, 35), 12, .42, ((70, 41), (54, 34)), "ROUND 1", "Genghis sweeps through Persia.\nHorse archers ride 100 km a day.", (58, 38, 48)),
    (15.0, 21.0, "A", (34, 54), 13, .48, ((20, 52), (36, 55.5)), "ROUND 2", "Napoleon marches on Moscow\nwith 600,000 men.", (30, 51, 46)),
    (21.0, 27.0, "B", (46, 46), 13, .48, ((60, 44), (44, 48)), "ROUND 3", "Mongol riders flood the steppe\nand cross the Volga.", (46, 47, 46)),
    (27.0, 33.0, "A", (40, 49), 9, .40, ((30, 51), (42, 48)), "ROUND 4", "Cannons vs arrows. French artillery\nshreds the cavalry charge.", (39, 50, 36)),
    (33.0, 39.0, "B", (37, 54), 10, .40, ((50, 52), (37, 54.5)), "ROUND 5", "Winter hits. Napoleon's supply\nlines freeze. Moscow burns.", (40, 53, 38)),
    (39.0, 45.0, "A", (41, 51), 10, .42, ((28, 52), (40, 52)), "ROUND 6", "Napoleon regroups.\nThe muskets hold the line.", (40, 51, 38)),
    (45.0, 50.5, "A", (50, 47), 12, .55, ((38, 49), (52, 47)), "FINAL BATTLE", "The Volga. 1,000 cannons\nagainst the Mongol horde.", (48, 48, 32)),
]
# one real fact per round, about the leader who attacks in that round
FACTS = [
    "He was born Temujin around 1162.\n\"Genghis Khan\" is a title he took in 1206.",
    "About 600,000 men invaded Russia in 1812.\nFewer than 100,000 made it back.",
    "Mongol riders brought 3 to 4 spare horses\neach, swapping mounts to keep moving.",
    "Napoleon trained as an artillery officer.\nCannons were his speciality.",
    "A 2003 DNA study suggested 16 million\nmen alive today may descend from him.",
    "He wasn't short: about 1.69 m (5'7\"),\naverage for a Frenchman of his time.",
    "His Napoleonic Code still shapes the\nlaws of many countries today.",
]
CAM_KEYS = [(0, (55, 41, 82)), (T_DROP - .4, (55, 41, 82))]
for r in ROUNDS: CAM_KEYS += [(r[0] + .9, r[9]), (r[1] - .2, r[9])]
CAM_KEYS += [(T_VERDICT + 1.5, (45, 45, 80)), (T_END, (45, 45, 76))]
def camera(t):
    for (t0, a), (t1, b) in zip(CAM_KEYS, CAM_KEYS[1:]):
        if t0 <= t <= t1:
            k = einout((t - t0) / max(1e-6, t1 - t0)); return tuple(lerp(a[i], b[i], k) for i in range(3))
    return CAM_KEYS[-1][1]

CITIES = [("Paris", 2.35, 48.86, ), ("Madrid", -3.7, 40.4), ("Rome", 12.5, 41.9), ("Vienna", 16.4, 48.2), ("Berlin", 13.4, 52.5),
          ("Warsaw", 21.0, 52.2), ("Moscow", 37.6, 55.75), ("Kiev", 30.5, 50.45), ("Constantinople", 29.0, 41.0),
          ("Tsaritsyn", 44.5, 48.7), ("Tabriz", 46.3, 38.1), ("Baghdad", 44.4, 33.3), ("Isfahan", 51.7, 32.65),
          ("Samarkand", 66.97, 39.65), ("Bukhara", 64.4, 39.8), ("Karakorum", 102.8, 47.2), ("Zhongdu", 116.4, 39.9)]
CITY_CELLS = [(n, int(proj(lo, la)[0] / CELL), int(proj(lo, la)[1] / CELL)) for n, lo, la in CITIES]
STATS = [("ARMY", "600K", "130K", .9, .55), ("FIREPOWER", "CANNONS", "BOWS", .95, .45), ("SPEED", "MARCH", "100 KM/DAY", .55, 1.0),
         ("TACTICS", "GENIUS", "GENIUS", 1.0, 1.0), ("AURA", "MAX", "MAX", 1.0, 1.0)]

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
    for (a, b, side, (flo, fla), rad, rate, *_rest) in ROUNDS:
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
    if side == "A":   # cannon
        d.line([(c - r * .55, c + r * .1), (c + r * .6, c - r * .35)], fill=WHITE, width=int(r * .32))
        d.ellipse((c - r * .5, c, c - r * .05, c + r * .45), outline=WHITE, width=3)
    else:             # bow and arrow
        d.arc((c - r * .7, c - r * .6, c + r * .2, c + r * .6), -70, 70, fill=WHITE, width=3)
        d.line([(c - r * .5, c), (c + r * .6, c)], fill=WHITE, width=3)
        d.polygon([(c + r * .7, c), (c + r * .45, c - r * .18), (c + r * .45, c + r * .18)], fill=WHITE)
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
        # winter
        snowy = any(r[7] == "ROUND 5" and r[0] <= t < r[1] for r in ROUNDS)
        if snowy or (ROUNDS[4][1] <= t < ROUNDS[4][1] + .8):
            k = clamp(min(t - ROUNDS[4][0], ROUNDS[4][1] + .8 - t) / .8)
            tint = Image.new("RGBA", (MPW, MPH), (170, 210, 255, int(70 * k))); mimg.alpha_composite(tint)
            sd = ImageDraw.Draw(mimg)
            for (x, y, sp, ph) in SNOW:
                yy = (y + t * 160 * sp) % MPH; xx = (x + math.sin(t * 2 + ph * 6) * 20) % MPW; r = 2 + sp * 2
                sd.ellipse((xx - r, yy - r, xx + r, yy + r), fill=(255, 255, 255, int(220 * k)))
            if t < ROUNDS[4][0] + 2.5:
                text(mimg, "WINTER", (MPW / 2, 90), 90, (220, 240, 255), stroke=6, sfill=(10, 20, 40), alpha=int(255 * clamp((ROUNDS[4][0] + 2.5 - t) / .6)), glow=14)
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
        d.polygon([(0, 0), (W * .5 + 40, 0), (W * .5 - 40, MPY), (0, MPY)], fill=(10, 22, 60))
        d.polygon([(W * .5 + 40, 0), (W, 0), (W, MPY), (W * .5 - 40, MPY)], fill=(55, 10, 10))
        lost_a = winner_phase and False; lost_b = winner_phase
        pa = portrait("A", .30, t, glow=.9 + .6 * (winner_phase), eyes=1.0)
        pb = portrait("B", .30, t, glow=0 if lost_b else .9, grey=lost_b)
        paste_c(img, pa, 120 - (1 - k) * 300, 168); paste_c(img, pb, W - 120 + (1 - k) * 300, 168)
        text(img, "NAPOLEON", (250, 80), 46, A["light"], anchor="lm", stroke=5, sfill=(0, 0, 20))
        text(img, "GENGHIS", (W - 250, 80), 46, B["light"], anchor="rm", stroke=5, sfill=(20, 0, 0))
        text(img, "VS", (W / 2, 150), 52, GOLD, stroke=6, sfill=(30, 20, 0), glow=10)
        text(img, f"AURA {fmt(au['A'])}", (250, 140), 28, WHITE, "XB", anchor="lm")
        text(img, f"AURA {fmt(au['B'])}", (W - 250, 140), 28, WHITE, "XB", anchor="rm")
        # territory share bar
        ra = int((Gf == 2).sum()); rb = int((Gf == 3).sum()); ka_ = ra / max(1, ra + rb)
        x0, x1, y = 40, W - 40, 330; xm = x0 + (x1 - x0) * ka_
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((x0, y, x1, y + 50), 25, fill=B["col"]); d.rounded_rectangle((x0, y, xm, y + 50), 25, fill=A["col"])
        d.rectangle((xm - 3, y - 8, xm + 3, y + 58), fill=WHITE)
        text(img, f"{round(ka_ * 100)}%", (x0 + 22, y + 25), 30, WHITE, anchor="lm")
        text(img, f"{round((1 - ka_) * 100)}%", (x1 - 22, y + 25), 30, WHITE, anchor="rm")
        text(img, "TERRITORY", (W / 2, y + 25), 22, WHITE, "XB")
        text(img, "WHO CONQUERS THE WORLD?", (W / 2, 245), 34, GOLD, stroke=4, sfill=(0, 0, 0))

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
            text(img, va, (W / 2 - 52, y + 14), 24, WHITE, anchor="rm")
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
            text(img, ("NAPOLEON" if side == "A" else "GENGHIS") + " ATTACKS", (W / 2 + 90, py + 205), 26, L["light"], "B", alpha=al)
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
        text(img, "NAPOLEON", (W / 2, py + 50), 120 * back((tv - .3) / .5), A["light"], stroke=9, sfill=(0, 0, 25), glow=18)
        if tv > 1.2:
            al = int(255 * clamp((tv - 1.2) / .5))
            text(img, "Gunpowder beats the bow.", (W / 2, py + 165), 44, WHITE, "XB", alpha=al)
            text(img, "But the steppe nearly broke him.", (W / 2, py + 220), 38, MUTED, "XB", alpha=al)
        if tv > 2.6:
            al = int(255 * clamp((tv - 2.6) / .5)); d = ImageDraw.Draw(img)
            g = tuple(int(BG[c] + (GOLD[c] - BG[c]) * al / 255) for c in range(3))
            d.rounded_rectangle((180, py + 275, W - 180, py + 355), 40, fill=g)
            text(img, "Agree? Comment below", (W / 2, py + 315), 40, (25, 18, 0), alpha=al)

    # ---------------- intro: full-screen VS
    if t < T_INTRO_END + .2:
        fade = 1 - clamp((t - (T_INTRO_END - .3)) / .5)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
        ld.polygon([(0, 0), (W * .55, 0), (W * .45, H), (0, H)], fill=(10, 22, 70, 255))
        ld.polygon([(W * .55, 0), (W, 0), (W, H), (W * .45, H)], fill=(70, 10, 10, 255))
        ka = back((t - .2) / .35); kb = back((t - .8) / .35)
        if t > .2: paste_c(lay, portrait("A", .9, t, glow=1.5, eyes=1 + slam_k(t, .45, .6)), W * .3 - (1 - ka) * 700, 760)
        if t > .8: paste_c(lay, portrait("B", .9, t, glow=1.5, eyes=1 + slam_k(t, 1.05, .6)), W * .7 + (1 - kb) * 700, 1080)
        if t > .3: text(lay, "NAPOLEON", (W * .3, 300), 92 * clamp(ka), A["light"], stroke=8, sfill=(0, 0, 25), glow=16)
        if t > .9: text(lay, "GENGHIS KHAN", (W * .62, 1560), 92 * clamp(kb), B["light"], stroke=8, sfill=(25, 0, 0), glow=16)
        if t > .3: text(lay, A["sub"], (W * .3, 385), 30, WHITE, "XB", alpha=int(255 * clamp((t - .5) / .4)))
        if t > .9: text(lay, B["sub"], (W * .62, 1645), 30, WHITE, "XB", alpha=int(255 * clamp((t - 1.1) / .4)))
        if t > 1.5:
            kv = back((t - 1.5) / .4)
            text(lay, "VS", (W / 2, 960), 230 * kv, GOLD, stroke=12, sfill=(40, 25, 0), glow=30)
            for q in range(5):
                rr = random.Random(int(t * 12) + q)
                pts = [(W / 2 + rr.uniform(-60, 60), 960 + rr.uniform(-60, 60))]
                for _ in range(5): pts.append((pts[-1][0] + rr.uniform(-90, 90), pts[-1][1] + rr.uniform(-90, 90)))
                ImageDraw.Draw(lay).line(pts, fill=(255, 240, 180, 200), width=3)
        if t > 2.4:
            text(lay, "WHO CONQUERS THE WORLD?", (W / 2, 1800), 50, WHITE, stroke=6, sfill=(0, 0, 0), alpha=int(255 * clamp((t - 2.4) / .4)))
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
