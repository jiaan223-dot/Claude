"""What-if war map: Roman Empire (117 AD) vs Mongol Empire (1279 AD).

Renders a vertical 1080x1920 TikTok video with an animated territory war,
on-screen narration and a synthesized war-drum soundtrack.

Usage:  python3 rome_vs_mongols.py out.mp4
Borders come from the historical-basemaps project (downloaded on first run).
"""
import json, math, os, random, subprocess, sys, urllib.request, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

OUT = sys.argv[1] if len(sys.argv) > 1 else "rome_vs_mongols.mp4"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
W, H, FPS = 1080, 1920, 30
SR = 44100
random.seed(117); np.random.seed(1279)

# ---------------------------------------------------------------- fonts
FD = "/usr/share/fonts/opentype/inter/"
_fc = {}
def font(size, w="Black"):
    k = (size, w)
    if k not in _fc:
        name = {"Black": "InterDisplay-Black.otf", "XB": "InterDisplay-ExtraBold.otf",
                "SB": "Inter-SemiBold.otf", "B": "Inter-Bold.otf"}[w]
        try: _fc[k] = ImageFont.truetype(FD + name, size)
        except OSError: _fc[k] = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
    return _fc[k]

ROME = (214, 40, 66); ROME_L = (255, 120, 135)
MONG = (32, 178, 214); MONG_L = (130, 230, 255)
GOLD = (255, 208, 77); WHITE = (245, 245, 250); MUTED = (170, 168, 195)
SEA = (9, 16, 34); NEUTRAL = (58, 58, 72); BG = (12, 10, 26)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def eout(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x):
    x = clamp(x); c = 1.7
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2

# ---------------------------------------------------------------- map data
def load(year):
    os.makedirs(DATA, exist_ok=True)
    p = os.path.join(DATA, f"world_{year}.geojson")
    if not os.path.exists(p):
        url = f"https://raw.githubusercontent.com/aourednik/historical-basemaps/master/geojson/world_{year}.geojson"
        urllib.request.urlretrieve(url, p)
    return json.load(open(p))["features"]

LON0, LON1, LAT0, LAT1 = -12, 72, 22, 58
KC = math.cos(math.radians(40))
MW = W; MH = round(MW * (LAT1 - LAT0) / ((LON1 - LON0) * KC))   # 604
MY = 560                                                         # map top on screen
CELL = 4; GW, GH = MW // CELL, math.ceil(MH / CELL)

def proj(lon, lat, s=1.0):
    return ((lon - LON0) / (LON1 - LON0) * MW * s, (LAT1 - lat) / (LAT1 - LAT0) * MH * s)

def polys(g):
    if g["type"] == "Polygon": yield g["coordinates"]
    elif g["type"] == "MultiPolygon": yield from g["coordinates"]

MONGOL_NAMES = {"Chagatai Khanate", "Ilkhanate", "Khanate of the Golden Horde"}
def rasterize(scale):
    w, h = round(MW * scale), round(MH * scale)
    land = Image.new("L", (w, h), 0); own = Image.new("L", (w, h), 0)
    dl, do = ImageDraw.Draw(land), ImageDraw.Draw(own)
    for f in load(1279) + load(100):
        for p in polys(f["geometry"]):
            for ring_i, ring in enumerate(p):
                dl.polygon([proj(*q[:2], scale) for q in ring], fill=0 if ring_i else 255)
    for f in load(1279):
        if (f["properties"].get("NAME") or "") in MONGOL_NAMES:
            for p in polys(f["geometry"]): do.polygon([proj(*q[:2], scale) for q in p[0]], fill=3)
    for f in load(100):
        if (f["properties"].get("NAME") or "") == "Roman Empire":
            for p in polys(f["geometry"]): do.polygon([proj(*q[:2], scale) for q in p[0]], fill=2)
    return np.array(land) > 127, np.array(own)

LAND_HI, _ = rasterize(1.0)
land_g, own_g = rasterize(1 / CELL)
LAND_G = land_g[:GH, :GW]
G = np.where(LAND_G, np.maximum(own_g[:GH, :GW], 1), 0).astype(np.int8)   # 0 sea 1 neutral 2 rome 3 mongol
TOTAL0 = int((G == 2).sum() + (G == 3).sum())

def cell_of(lon, lat):
    x, y = proj(lon, lat); return int(x // CELL), int(y // CELL)
YY, XX = np.mgrid[0:GH, 0:GW]

# ---------------------------------------------------------------- story
# each round: start, end, attacker, focus (lon,lat), radius (deg), rate, arrow (from -> to), title, caption
ROUNDS = [
    (9.0, 15.0, 3, (44, 33), 8, .30, ((56, 36), (43, 33.5)), "ROUND 1", "The horde hits Mesopotamia.\nLegions can't catch horse archers."),
    (15.0, 21.0, 3, (39, 39), 9, .30, ((47, 41), (37, 39)), "ROUND 2", "Armenia and Anatolia fall.\nFake retreats lure legions into traps."),
    (21.0, 27.0, 2, (37, 35.5), 6, .26, ((31, 31), (37.5, 35)), "ROUND 3", "Rome strikes back.\nFortress cities and roads hold Syria."),
    (27.0, 33.0, 3, (26, 44.5), 7, .30, ((33, 48), (25, 44)), "ROUND 4", "The Golden Horde crosses the Danube.\nDacia and Thrace are overrun."),
    (33.0, 39.0, 3, (23, 41), 6, .28, ((27, 44), (22.5, 40.5)), "ROUND 5", "Mongol siege engineers\ncrack the Balkan forts."),
    (39.0, 45.0, 2, (24, 39.5), 5, .22, ((14, 38), (22.5, 39)), "ROUND 6", "But the sea stops them.\nRome's navy keeps Italy, Africa, Spain."),
]
T_VERDICT, T_END = 45.0, 53.0
CITIES = [("Rome", 12.5, 41.9), ("Carthage", 10.3, 36.9), ("Alexandria", 29.9, 31.2), ("Antioch", 36.2, 36.2),
          ("Ctesiphon", 44.6, 33.1), ("Byzantium", 29.0, 41.0), ("Athens", 23.7, 38.0), ("Tabriz", 46.3, 38.1),
          ("Sarai", 47.5, 46.8)]
CITY_CELLS = [(n, *cell_of(lo, la)) for n, lo, la in CITIES]
STATS = [("Peak year", "117 AD", "1279 AD"), ("Land", "5M km²", "24M km²"), ("People", "~60M", "~110M"),
         ("Best unit", "Legion", "Horse archer"), ("Weakness", "Slow", "No navy")]

def neighbors_of(mask):
    n = np.zeros_like(mask)
    n[1:, :] |= mask[:-1, :]; n[:-1, :] |= mask[1:, :]; n[:, 1:] |= mask[:, :-1]; n[:, :-1] |= mask[:, 1:]
    return n

# ---------------------------------------------------------------- simulation (precomputed per frame)
N = int(T_END * FPS)
history, flashes, captures, battles = [], [], [], []
owner_city = {n: int(G[y, x]) for n, x, y in CITY_CELLS}
nb = 0
for i in range(N):
    t = i / FPS
    for (a, b, att, (flo, fla), rad, rate, _, _, _) in ROUNDS:
        if a + .8 <= t < b - .3:
            dfn = 5 - att
            fx, fy = proj(flo, fla); fx /= CELL; fy /= CELL
            rc = rad * MW / ((LON1 - LON0)) / CELL
            w = np.exp(-(((XX - fx) ** 2 + (YY - fy) ** 2) / rc ** 2))
            front = (G == dfn) & neighbors_of(G == att)
            flip = front & (np.random.rand(GH, GW) < rate * w)
            G[flip] = att
            if np.random.rand() < .35:
                ys, xs = np.nonzero(front & (w > .25))
                if len(xs):
                    k = np.random.randint(len(xs)); flashes.append((i, xs[k], ys[k], att)); nb += 1
    for n, x, y in CITY_CELLS:
        if G[y, x] != owner_city[n] and G[y, x] in (2, 3):
            owner_city[n] = int(G[y, x]); captures.append((i, n, x, y, owner_city[n]))
    history.append(G.copy()); battles.append(nb)

# ---------------------------------------------------------------- drawing helpers
CUR = [None]  # the frame being drawn, so faded text can be blended onto it
def text(d, s, xy, size, fill, w="Black", anchor="mm", stroke=0, sfill=(0, 0, 0)):
    if len(fill) == 4 and fill[3] < 255:
        if fill[3] <= 0: return
        lay = Image.new("RGBA", CUR[0].size, (0, 0, 0, 0))
        ImageDraw.Draw(lay).text(xy, s, font=font(size, w), fill=fill[:3] + (255,), anchor=anchor, stroke_width=stroke, stroke_fill=sfill)
        lay.putalpha(lay.getchannel("A").point(lambda v: v * fill[3] // 255))
        CUR[0].alpha_composite(lay); return
    d.text(xy, s, font=font(size, w), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)

def glow_layer(img, layer, r=12, k=1.0):
    g = layer.filter(ImageFilter.GaussianBlur(r))
    if k != 1.0: g.putalpha(g.getchannel("A").point(lambda v: min(255, int(v * k))))
    img.alpha_composite(g); img.alpha_composite(layer)

LAND_IMG = Image.fromarray((LAND_HI * 255).astype(np.uint8))
COAST = LAND_IMG.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 40 else 0)
PAL = np.array([SEA, NEUTRAL, ROME, MONG], dtype=np.uint8)

# subtle paper texture so flat fields don't look plastic
TEX = (np.random.rand(MH, MW) * 14 - 7).astype(np.int16)

def render_map(Gf, t):
    col = PAL[Gf]
    big = np.array(Image.fromarray(col).resize((GW * CELL, GH * CELL), Image.NEAREST))[:MH, :MW].astype(np.int16)
    big = np.clip(big + TEX[..., None] * LAND_HI[..., None], 0, 255).astype(np.uint8)
    big[~LAND_HI] = SEA
    m = Image.fromarray(big).convert("RGBA")
    # front line glow
    fr = ((Gf == 2) & neighbors_of(Gf == 3))
    fl = Image.fromarray((fr * 255).astype(np.uint8)).resize((GW * CELL, GH * CELL), Image.NEAREST).crop((0, 0, MW, MH))
    pulse = .7 + .3 * math.sin(t * 8)
    lay = Image.new("RGBA", (MW, MH), GOLD + (0,)); lay.putalpha(fl.point(lambda v: int(v * pulse)))
    m.alpha_composite(lay.filter(ImageFilter.GaussianBlur(5))); m.alpha_composite(lay.filter(ImageFilter.GaussianBlur(1.5)))
    coast = Image.new("RGBA", (MW, MH), (255, 255, 255, 0)); coast.putalpha(COAST.point(lambda v: v // 5))
    m.alpha_composite(coast)
    return m

def arrow(d, p0, p1, k, col):
    x0, y0 = proj(*p0); x1, y1 = proj(*p1); y0 += MY; y1 += MY
    mx, my = (x0 + x1) / 2 - (y1 - y0) * .25, (y0 + y1) / 2 + (x1 - x0) * .25
    pts = []
    for j in range(31):
        u = j / 30 * k
        pts.append(((1 - u) ** 2 * x0 + 2 * (1 - u) * u * mx + u * u * x1, (1 - u) ** 2 * y0 + 2 * (1 - u) * u * my + u * u * y1))
    if len(pts) < 2: return
    d.line(pts, fill=(0, 0, 0), width=22, joint="curve")
    d.line(pts, fill=col + (255,), width=13, joint="curve")
    (ax, ay), (bx, by) = pts[-2], pts[-1]
    a = math.atan2(by - ay, bx - ax); L = 34
    tri = [(bx + math.cos(a) * 14, by + math.sin(a) * 14), (bx + math.cos(a + 2.5) * L, by + math.sin(a + 2.5) * L), (bx + math.cos(a - 2.5) * L, by + math.sin(a - 2.5) * L)]
    d.polygon(tri, fill=col + (255,), outline=(0, 0, 0, 220), width=4)

def bar_share(d, Gf, y):
    r = int((Gf == 2).sum()); m = int((Gf == 3).sum()); tot = r + m
    kr = r / tot
    x0, x1 = 60, W - 60; xm = x0 + (x1 - x0) * kr
    d.rounded_rectangle((x0, y, x1, y + 44), 22, fill=(44, 40, 66))
    d.rounded_rectangle((x0, y, xm, y + 44), 22, fill=ROME)
    d.rounded_rectangle((xm, y, x1, y + 44), 22, fill=MONG)
    d.rectangle((xm - 3, y - 6, xm + 3, y + 50), fill=WHITE)
    text(d, f"{round(kr * 100)}%", (x0 + 20, y + 22), 28, WHITE, anchor="lm")
    text(d, f"{round((1 - kr) * 100)}%", (x1 - 20, y + 22), 28, (5, 30, 45), anchor="rm")
    return kr

# ---------------------------------------------------------------- frame
def frame(i):
    t = i / FPS
    img = Image.new("RGBA", (W, H), BG + (255,)); CUR[0] = img
    d = ImageDraw.Draw(img)
    # background bands of each side's colour
    d.polygon([(0, 0), (W * .58, 0), (W * .42, 520), (0, 520)], fill=(48, 14, 30, 255))
    d.polygon([(W * .58, 0), (W, 0), (W, 520), (W * .42, 520)], fill=(10, 40, 56, 255))

    # title
    k = back(t / .6)
    text(d, "ROMAN EMPIRE", (W / 2, 120 - (1 - k) * 80), 92, ROME_L, stroke=8, sfill=(20, 0, 8))
    if t > .35:
        kv = back((t - .35) / .4)
        text(d, "VS", (W / 2, 212), int(30 + 40 * kv), GOLD, stroke=6, sfill=(30, 20, 0))
    if t > .6:
        km = back((t - .6) / .6)
        text(d, "MONGOL EMPIRE", (W / 2, 300 + (1 - km) * 80), 92, MONG_L, stroke=8, sfill=(0, 14, 24))
    if t > 1.2:
        a = int(255 * clamp((t - 1.2) / .5))
        text(d, "Both at their peak. Who wins?", (W / 2, 392), 40, (255, 255, 255, a), "XB")

    Gf = history[min(i, N - 1)]
    # share bar
    if t > 1.6:
        bar_share(d, Gf, 450)

    # map
    ka = clamp((t - .9) / .8)
    m = render_map(Gf, t)
    if ka < 1: m.putalpha(int(255 * ka))
    img.alpha_composite(m, (0, MY))
    d = ImageDraw.Draw(img)
    d.rectangle((0, MY - 2, W, MY), fill=(255, 255, 255, 40)); d.rectangle((0, MY + MH, W, MY + MH + 2), fill=(255, 255, 255, 40))

    # labels on territories (fixed points inside each core)
    if t > 1.5:
        for lbl, lo, la, col in (("ROME", 10, 46.5, ROME_L), ("MONGOLS", 60, 47, MONG_L)):
            x, y = proj(lo, la); text(d, lbl, (x, y + MY), 44, col, stroke=6, sfill=(0, 0, 0))
        text(d, "to China & Korea →", (W - 30, MY + 40), 24, MONG_L, "B", anchor="rm", stroke=3)

    # cities
    for n, x, y in CITY_CELLS:
        own = Gf[y, x]
        cx, cy = x * CELL + CELL / 2, y * CELL + CELL / 2 + MY
        c = ROME_L if own == 2 else MONG_L if own == 3 else MUTED
        d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=c, outline=(0, 0, 0), width=3)
        if t > 1.8:
            text(d, n, (cx, cy - 22), 22, WHITE, "B", stroke=3)

    # battle flashes
    fx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fx)
    for (j, x, y, att) in flashes:
        age = (i - j) / FPS
        if 0 <= age < .6:
            cx, cy = x * CELL + 2, y * CELL + 2 + MY; r = 8 + age * 60; a = int(255 * (1 - age / .6))
            col = ROME_L if att == 2 else MONG_L
            fd.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col + (a,), width=4)
            if age < .2:
                s = 14
                fd.line((cx - s, cy - s, cx + s, cy + s), fill=(255, 255, 255, a), width=4)
                fd.line((cx - s, cy + s, cx + s, cy - s), fill=(255, 255, 255, a), width=4)
    for (j, n, x, y, o) in captures:
        age = (i - j) / FPS
        if 0 <= age < 1.6:
            cx, cy = x * CELL + 2, y * CELL + 2 + MY; a = int(255 * clamp((1.6 - age) / .4))
            col = ROME_L if o == 2 else MONG_L
            r = 10 + eout(age / .5) * 40
            fd.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col + (a,), width=6)
            lbl = ("RETAKEN: " if o == 2 else "FALLS: ") + n.upper()
            tw = fd.textlength(lbl, font=font(26, "Black"))
            bx = min(max(cx, tw / 2 + 20), W - tw / 2 - 20)
            fd.rounded_rectangle((bx - tw / 2 - 14, cy + 22, bx + tw / 2 + 14, cy + 64), 12, fill=(0, 0, 0, int(a * .8)))
            fd.text((bx, cy + 43), lbl, font=font(26, "Black"), fill=col + (a,), anchor="mm")
    img.alpha_composite(fx)
    d = ImageDraw.Draw(img)

    # round arrows
    for (a, b, att, _, _, _, (p0, p1), _, _) in ROUNDS:
        if a <= t < b:
            col = ROME if att == 2 else MONG
            arrow(d, p0, p1, eout((t - a) / 1.0), col)

    # battles counter (bottom-left corner of map)
    if t > 9:
        d.rounded_rectangle((24, MY + MH - 70, 300, MY + MH - 18), 14, fill=(8, 8, 16))
        text(d, f"BATTLES: {battles[min(i, N - 1)]}", (42, MY + MH - 44), 30, GOLD, anchor="lm")

    # lower panel: stats intro, rounds, verdict
    py = MY + MH + 60
    if 2.4 <= t < 9:
        text(d, "TALE OF THE TAPE", (W / 2, py + 10), 34, GOLD)
        for r, (lab, a, b) in enumerate(STATS):
            tr = 2.8 + r * .55
            if t < tr: continue
            kk = eout((t - tr) / .35); y = py + 80 + r * 92; off = (1 - kk) * 200
            d.rounded_rectangle((40, y - 38, W - 40, y + 38), 20, fill=(30, 27, 50))
            text(d, a, (230 - off, y), 40, ROME_L)
            text(d, lab.upper(), (W / 2, y), 26, MUTED, "B")
            text(d, b, (W - 230 + off, y), 40, MONG_L)
    for (a, b, att, _, _, _, _, title, cap) in ROUNDS:
        if a <= t < b:
            kk = back((t - a) / .45)
            col = ROME_L if att == 2 else MONG_L
            text(d, title, (W / 2, py + 30), int(70 * kk) + 1, col, stroke=6, sfill=(0, 0, 0))
            al = int(255 * clamp((t - a - .3) / .4))
            for li, line in enumerate(cap.split("\n")):
                text(d, line, (W / 2, py + 130 + li * 64), 46, (255, 255, 255, al), "XB")
            who = "ROME ATTACKS" if att == 2 else "MONGOLS ATTACK"
            text(d, who, (W / 2, py + 290), 28, col + (al,), "B")
    if t >= T_VERDICT:
        k1 = back((t - T_VERDICT) / .6)
        text(d, "VERDICT", (W / 2, py + 20), 40, GOLD)
        text(d, "MONGOLS WIN", (W / 2, py + 105), int(104 * k1) + 1, MONG_L, stroke=9, sfill=(0, 10, 20))
        if t > T_VERDICT + 1.0:
            al = int(255 * clamp((t - T_VERDICT - 1) / .5))
            text(d, "They take the East and the Balkans,", (W / 2, py + 205), 40, (255, 255, 255, al), "XB")
            text(d, "but never reach Rome itself.", (W / 2, py + 255), 40, (255, 255, 255, al), "XB")
        if t > T_VERDICT + 2.4:
            al = int(255 * clamp((t - T_VERDICT - 2.4) / .5))
            g = tuple(int(BG[c] + (GOLD[c] - BG[c]) * al / 255) for c in range(3))
            d.rounded_rectangle((170, py + 315, W - 170, py + 395), 40, fill=g)
            text(d, "Agree? Comment below", (W / 2, py + 355), 40, (25, 18, 0) if al >= 255 else (25, 18, 0, al))
    if t > 2:
        text(d, "What-if scenario · borders: historical-basemaps", (W / 2, H - 40), 20, (150, 148, 175), "SB")
    return img.convert("RGB")

# ---------------------------------------------------------------- audio
def make_audio(path):
    n = int(T_END * SR); a = np.zeros(n)
    tt = np.arange(int(SR * .6)) / SR
    kick = np.sin(2 * np.pi * (55 + 90 * np.exp(-tt * 25)) * tt) * np.exp(-tt * 7)
    snare = np.random.randn(len(tt)) * np.exp(-tt * 22) * .5
    boom = np.sin(2 * np.pi * (40 + 60 * np.exp(-np.arange(SR * 2) / SR * 4)) * np.arange(SR * 2) / SR) * np.exp(-np.arange(SR * 2) / SR * 2.2)
    def put(sig, t0, g):
        s = int(t0 * SR); e = min(n, s + len(sig))
        if s < n: a[s:e] += sig[:e - s] * g
    bpm = 96; beat = 60 / bpm
    b = 0
    while b * beat < T_END - 1:
        t0 = b * beat
        intensity = .5 if t0 < 9 else .9
        put(kick, t0, .55 * intensity)
        if b % 4 in (1, 3) and t0 > 2.4: put(snare, t0, .25 * intensity)
        if t0 > 9 and b % 2 == 1: put(kick, t0 + beat / 2, .3)
        b += 1
    for t0 in [0.05, 9.0] + [r[0] for r in ROUNDS[1:]] + [T_VERDICT]:
        put(boom, t0, .8)
    clash_t = np.arange(int(SR * .12)) / SR
    clash = np.random.randn(len(clash_t)) * np.exp(-clash_t * 40)
    last = -1
    for (j, _, _, _) in flashes:
        if j - last > 4: put(clash, j / FPS, .12); last = j
    a = np.tanh(a * 1.2) * .8
    with wave.open(path, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((a * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    wav = OUT + ".wav"; make_audio(wav)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "medium", "-c:a", "aac", "-b:a", "160k",
                           "-shortest", "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
    only = os.environ.get("ONLY")  # e.g. ONLY=12.5 renders just that second to a PNG for checking
    if only:
        frame(int(float(only) * FPS)).save(OUT.replace(".mp4", ".png")); ff.stdin.close(); ff.kill(); os.remove(wav); sys.exit()
    for i in range(N):
        ff.stdin.write(frame(i).tobytes())
        if i % 150 == 0: print(f"{i / FPS:.0f}s", flush=True)
    ff.stdin.close(); ff.wait(); os.remove(wav)
    print("wrote", OUT)
