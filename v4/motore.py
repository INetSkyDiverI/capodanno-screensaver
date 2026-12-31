"""Capodanno versione 4: mare mosso, luci vive, luna che ruota, stelle, cuori finali.

CAPO_FMT=pano|wide|vert  python motore.py fondale | audio | rendi [fotogramma ...]
"""
import math
import os
import sys
import wave
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import fuochi as f

FMT = os.environ.get('CAPO_FMT', 'pano')
W, H, QUAY, DUR, MID, MOON = {
    'pano': (3840, 1080, 849, 90, 18.0, (3420, 165, 78)),
    'wide': (1920, 1080, 740, 90, 18.0, (1700, 170, 82)),
    'vert': (1080, 1920, 1600, 60, 14.0, (880, 200, 92))}[FMT]
OUT = HERE / FMT
f.W, f.H, f.QUAY, f.DURATION, f.MIDNIGHT, f.SW, f.SH = W, H, QUAY, DUR, MID, W // 4, H // 4
FPS = 30
# cuori grandi finali: (x, y, grandezza); la firma sta al loro centro
CUORI = {'pano': [(960, 340, 1.15), (2880, 340, 1.15)], 'wide': [(960, 345, 1.2)], 'vert': [(540, 720, 1.8)]}[FMT]


# ---------------------------------------------------------------- programma

def programme():
    rng = np.random.default_rng({'pano': 2027, 'wide': 2028, 'vert': 1227}[FMT])
    shells = []
    short = ['peonia', 'peonia', 'doppio', 'anello', 'lampeggio', 'crepitio']
    dense = {'pano': 1.0, 'wide': .6, 'vert': .5}[FMT]
    top, bottom = {'pano': (130, 500), 'wide': (130, 430), 'vert': (260, 1100)}[FMT]

    def add(t, x=None, y=None, **kw):
        x = rng.uniform(W * .08, W * .92) if x is None else x
        y = rng.uniform(top, bottom) if y is None else y
        shells.append(f.Shell(rng, t, x, y, **kw))

    scale = .8 if FMT == 'vert' else 1.0
    t = 1.3
    while t < MID - 10:
        add(t, size=.7 * scale)
        t += rng.uniform(.5, .85)
    centres = (960, 2880) if FMT == 'pano' else (W / 2,)
    spread = 640 if FMT == 'pano' else W * .32
    for n in range(10):
        for c in centres:
            for side in (-1, 1):
                add(MID - 10 + n + .05 + .04 * side, c + side * spread + rng.uniform(-60, 60),
                    rng.uniform(top + 60, bottom - 60), kind='peonia' if n < 7 else 'crisantemo',
                    size=(.55 + n * .03) * scale)
    for i in range(int(56 * dense)):
        add(MID + .1 + i * .09 / dense + rng.uniform(0, .1), size=rng.uniform(.85, 1.25) * scale)
    stop = 72.0 if DUR == 90 else 46.0
    t = MID + 6.3
    while t < stop:
        add(t, size=rng.uniform(.7, 1.05) * scale)
        t += rng.uniform(.24, .46) / max(.65, dense)
    # gran finale, solo colpi brevi: il cielo deve essere pulito per i cuori
    first, last = (72.3, 79.0) if DUR == 90 else (46.3, 49.6)
    for t in np.arange(first, last, .085 / dense):
        add(t + rng.uniform(0, .08), size=rng.uniform(.85, 1.25) * scale, kind=str(rng.choice(short)))
    # ultimi fuochi: tutti a cuore
    base = 80.3 if DUR == 90 else 50.6
    spots = {'pano': [(380, 300), (3460, 420), (1620, 260), (2220, 330), (960, 250), (2880, 260)],
             'wide': [(330, 300), (1560, 380), (720, 230), (1220, 250)],
             'vert': [(270, 480), (800, 700), (400, 1050), (720, 330)]}[FMT]
    for i, (x, y) in enumerate(spots):
        add(base + i * (.42 if FMT == 'pano' else .55), x, y, kind='cuore', size=.8 * scale,
            color=(f.RED, f.PINK, f.PURPLE, f.GOLD)[i % 4])
    big = 84.0 if DUR == 90 else 53.9
    for x, y, size in CUORI:
        add(big, x, y, kind='cuorefinale', size=size, color=f.RED)
        add(big + .12, x, y, kind='cuorefinale', size=size * .9, color=f.PINK)
    return shells


f.SHELLS = programme()


# ---------------------------------------------------------------- fondale

def fondale():
    OUT.mkdir(exist_ok=True)
    if FMT in ('pano', 'vert'):
        source = ROOT / ('citta.png' if FMT == 'pano' else 'vert/citta.png')
        (OUT / 'citta.png').write_bytes(source.read_bytes())
        return
    pano = cv2.imread(str(ROOT / 'terracina.png'))          # 16:9: tutta la costa, cielo prolungato
    k = 1920 / pano.shape[1]
    photo = cv2.resize(pano, (1920, round(pano.shape[0] * k)), interpolation=cv2.INTER_LANCZOS4)
    water = round(483 * k)
    offset = QUAY - water
    sky = cv2.blur(cv2.resize(photo[:6], (1920, 1), interpolation=cv2.INTER_AREA), (401, 1))
    canvas = np.repeat(sky, 1080, axis=0)
    part = photo[:1080 - offset]
    canvas[offset:offset + len(part)] = part
    ramp = np.linspace(0, 1, 100)[:, None, None]
    canvas[offset:offset + 100] = canvas[offset - 1:offset] * (1 - ramp) + canvas[offset:offset + 100] * ramp
    cwd = os.getcwd()
    os.chdir(ROOT)
    scope = {}
    text = (ROOT / 'fondale.py').read_text(encoding='utf-8')
    exec('import cv2, numpy as np\n' + text[text.index('def land_mask'):text.index('def save')], scope)
    os.chdir(cwd)
    cv2.imwrite(str(OUT / 'citta.png'), np.dstack([canvas, scope['land_mask'](canvas, QUAY)]))


# ---------------------------------------------------------------- scritte piatte

def cards():
    """(nome, inizio, fine, x, z, altezza, larghezza massima): le unità sono quelle delle vecchie scritte."""
    out = []
    if FMT == 'vert':
        out += [('addio', .5, 3.9, 0, -2.5, 2.2, 16), ('grande', MID + 1.0, MID + 5.2, 0, -1.0, 4.0, 17),
                ('grande', 49.4, 53.6, 0, 5.0, 4.0, 17), ('finale', 49.9, 53.6, 0, 1.3, 2.2, 17),
                ('firma_v', 54.3, 61, 0, 3.45, 5.6, 12.5)]
        for i in range(30):
            begin = MID + 5.2 + i * .96
            out.append((f'a{i:02d}', begin, begin + 2.86, 0, (6.5, 1.5, -3.5)[i % 3], 3.0, 15.5))
        return out
    sides = (-16, 16) if FMT == 'pano' else (0,)
    for side in sides:
        out += [('addio', 1.5, 7.8, side, -2.2, 2.6, 19), ('grande', MID + 1.0, MID + 6.6, side, -2.3, 4.8, 25),
                ('grande', 76.6, 82.6, side, 3.0, 4.8, 26), ('finale', 77.2, 82.6, side, -.3, 2.5, 27),
                ('firma_v', 84.4, 91, side * .95, 2.75, 3.9, 8.6)]
    spots = [(-7.3, 2.6), (7.3, -.9), (7.3, 3.2), (-7.3, -1.6)]
    for i in range(30):
        begin = MID + 6.8 + i * 1.56
        sx, sz = spots[((i // 2) if FMT == 'pano' else i) % 4]
        centre = (-16 if i % 2 == 0 else 16) if FMT == 'pano' else 0
        out.append((f'a{i:02d}', begin, begin + 6.2, centre + sx, sz, 3.3, 13.0))
    return out


def load_cards():
    loaded = []
    for name, start, end, x, z, height, width in cards():
        png = cv2.imread(str(ROOT / 'testi' / f'{name}.png'), cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
        k = min(height / png.shape[0], width / png.shape[1]) * 63
        a = png[..., 3:]
        small = cv2.resize(np.dstack([png[..., 2::-1] * a, a]).astype(np.float32),
                           (round(png.shape[1] * k), round(png.shape[0] * k)), interpolation=cv2.INTER_AREA)
        loaded.append((start, end, round(W / 2 + x * 63 - small.shape[1] / 2),
                       round(H / 2 - z * 63 - small.shape[0] / 2), small))
    return loaded


def write_cards(out, t):
    for start, end, x, y, image in G['cards']:
        if not start <= t < end:
            continue
        fade = min(1.0, (t - start) / .5, (end - t) / .5)
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + image.shape[1]), min(H, y + image.shape[0])
        part = image[y0 - y:y1 - y, x0 - x:x1 - x] * fade
        out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - part[..., 3:]) + part[..., :3]
    return out


# ---------------------------------------------------------------- scena

G = {}


def setup():
    cv2.setNumThreads(1)
    G['cards'] = load_cards()
    city = cv2.imread(str(OUT / 'citta.png'), cv2.IMREAD_UNCHANGED)
    rgb = f.to_linear(city[..., 2::-1])
    alpha = (city[..., 3].astype(np.float32) / 255)[..., None]
    G['city'], G['alpha'] = rgb, alpha
    rng = np.random.default_rng(11)

    # cielo di notte: più scuro in alto, fascia di stelle appena accennata
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    h = np.clip(yy / QUAY, 0, 1)[..., None]
    grey = (rgb @ np.array([.2, .3, .5], np.float32))[..., None]
    clouds = np.clip(grey / (cv2.blur(grey[..., 0], (301, 61))[..., None] + 1e-4), .7, 1.15)     # le nuvole della foto restano
    low = h ** 3.2
    night = (np.array([.0016, .0026, .0085], np.float32) * (1 - low)
             + np.array([.010, .019, .060], np.float32) * low) * clouds
    sky = night.astype(np.float32)
    band = np.exp(-(((yy - QUAY * .62) + (xx - W * .45) * .22 * (1080 / H)) / (QUAY * .13)) ** 2)
    dust = f.noise(21, W, H, 90) * .6 + f.noise(22, W, H, 23) * .4
    sky += (band * np.clip(dust - .35, 0, 1) * .030 * (1 - h[..., 0]))[..., None] * np.array([.75, .8, 1.0], np.float32)
    G['sky'] = sky.astype(np.float32)

    # stelle che scintillano
    n = int(W * QUAY / 520)
    x, y = rng.uniform(2, W - 3, n), rng.uniform(2, QUAY * .8, n)
    keep = alpha[y.astype(int), x.astype(int), 0] < .05
    keep &= np.hypot(x - MOON[0], y - MOON[1]) > MOON[2] * 1.5
    x, y = x[keep], y[keep]
    n = len(x)
    level = np.minimum(rng.pareto(1.7, n) * .075 + .022, 1.0) * np.clip(1.2 - y / (QUAY * .8), 0, 1)
    tone = np.array([[.75, .83, 1.0], [1.0, 1.0, 1.0], [1.0, .86, .66]])[rng.choice(3, n, p=[.4, .45, .15])]
    G['stars'] = (x, y, level, tone, rng.uniform(0, f.TAU, n), rng.uniform(1.2, 5.5, n))

    # luci della città: ogni punto luminoso è una lampada a sé, ne brilla solo una parte
    lum = rgb @ np.array([.3, .6, .1], np.float32)
    spot = lum - cv2.GaussianBlur(lum, (0, 0), 4)            # piccoli punti, non le facciate illuminate
    point = ((spot > .035) & (lum > .07) & (alpha[..., 0] > .9)).astype(np.uint8)
    point[QUAY + 4:] = 0
    count, label = cv2.connectedComponents(cv2.dilate(point, np.ones((3, 3), np.uint8)))
    r = np.random.default_rng(31)
    live = r.random(count) < .45
    live[0] = False
    G['label'], G['count'] = label, count
    G['live'] = live
    G['phase'] = r.uniform(0, f.TAU, count)
    G['speed'] = r.uniform(1.6, 5.5, count)
    G['lamp'] = cv2.GaussianBlur((label > 0).astype(np.float32), (0, 0), .7)[..., None]
    # i lampioni più forti: raggi di bagliore
    peak = (lum == cv2.dilate(lum, np.ones((15, 15)))) & (lum > .5) & (np.arange(H)[:, None] < QUAY + 2)
    peak &= alpha[..., 0] > .9
    ys, xs = np.nonzero(peak)
    order = np.argsort(-lum[ys, xs])
    chosen = []
    for i in order:
        if all(abs(xs[i] - a) + abs(ys[i] - b) > 34 for a, b, *_ in chosen):
            colour = rgb[ys[i], xs[i]] / max(.01, rgb[ys[i], xs[i]].max())
            chosen.append((int(xs[i]), int(ys[i]), colour, rng.uniform(0, f.TAU)))
        if len(chosen) == int(W / 30):
            break
    G['glare'] = chosen
    start = {'pano': 40, 'wide': 25, 'vert': 0}[FMT]
    G['cars'] = [(rng.uniform(start, W), rng.uniform(22, 48) * (1 if i % 2 else -1), i % 2, rng.uniform(0, 1))
                 for i in range(max(8, W // 240))]

    # mare: coordinate in prospettiva
    top = QUAY + 8
    sh = H - top
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(sh, dtype=np.float32))
    G['sea'] = (gx, gy, 34 * np.log(gy + 16), gx / (gy + 60) * 9, np.clip(gy / sh, 0, 1),
                np.clip(gy / 40, 0, 1))
    tex = f.noise(41, 1024, 1024, 32) * .6 + f.noise(42, 1024, 1024, 11) * .4
    G['tex'] = np.tile(tex, (1, 1)).astype(np.float32)

    disc = cv2.imread(str(ROOT / 'luna' / 'luna.png'), cv2.IMREAD_UNCHANGED)
    G['moon'] = cv2.resize(disc, (MOON[2] * 4, MOON[2] * 4), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    d = np.maximum(np.hypot(xx - MOON[0], yy - MOON[1]) - MOON[2], 0)
    G['halo'] = ((np.exp(-d / 12) * .075 + np.exp(-d / 55) * .028 + np.exp(-d / 260) * .010)[..., None]
                 * np.array([.50, .65, 1.0], np.float32)).astype(np.float32)
    veil = f.noise(51, W * 2, MOON[2] * 6, 44) * .65 + f.noise(52, W * 2, MOON[2] * 6, 15) * .35
    veil = cv2.resize(cv2.resize(veil, (W // 4, MOON[2])), (W * 2, MOON[2] * 6), interpolation=cv2.INTER_CUBIC)
    fall = np.exp(-((np.arange(MOON[2] * 6) - MOON[2] * 3.4) / (MOON[2] * .9)) ** 2)[:, None]
    G['veil'] = (np.clip((veil - .48) * 3, 0, 1) * fall).astype(np.float32)
    f.NOISE = np.clip((f.noise(3, W // 4, H // 4, 24) * .65 + f.noise(4, W // 4, H // 4, 7) * .35 - .25) * 1.5,
                      0, 1.4).astype(np.float32)


def draw_moon(sky, t):
    """La luna gira piano: rotola di 40 gradi e oscilla sul suo asse."""
    mx, my, r = MOON
    u, v = np.meshgrid((np.arange(2 * r, dtype=np.float32) + .5) / r - 1, (np.arange(2 * r, dtype=np.float32) + .5) / r - 1)
    rr = u * u + v * v
    z = np.sqrt(np.clip(1 - rr, 0, 1))
    roll = math.radians(48) * t / DUR
    u2, v2 = u * math.cos(roll) - v * math.sin(roll), u * math.sin(roll) + v * math.cos(roll)
    yaw = math.radians(16) * math.sin(t * f.TAU / 30)
    u3 = u2 * math.cos(yaw) + z * math.sin(yaw)
    tex = G['moon']
    half = tex.shape[0] / 2
    sample = cv2.remap(tex, ((u3 * .985 + 1) * half).astype(np.float32), ((v2 * .985 + 1) * half).astype(np.float32),
                       cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    alpha = np.clip((1 - np.sqrt(rr)) * r, 0, 1)[..., None]
    alpha = np.clip((1 - np.sqrt(rr)) * r / 2.5, 0, 1)[..., None]
    rgb = sample[..., 2::-1] ** 1.9 * np.array([.80, .84, .90], np.float32) * (.42 + .58 * z ** .6)[..., None]
    sky += G['halo']
    view = sky[my - r:my + r, mx - r:mx + r]
    view[:] = view * (1 - alpha) + (rgb + view * .8) * alpha            # il cielo vela anche il disco
    # nuvole sottili che scorrono, illuminate dalla luna
    x0, x1 = max(0, mx - r * 4), min(W, mx + r * 4)
    y0, y1 = max(0, my - r * 3), min(H, my + r * 3)
    shift = int(t * r * .11) % W
    veil = G['veil'][y0 - (my - r * 3):y1 - (my - r * 3), x0 + shift:x1 + shift]
    gx, gy = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32))
    dist = np.hypot(gx - mx, gy - my)
    veil = (veil * np.clip((r * 4 - np.abs(gx - mx)) / r, 0, 1))[..., None]
    lit = np.array([.006, .010, .024], np.float32) + np.exp(-dist / (r * 1.1))[..., None] * np.array([.11, .13, .19], np.float32)
    part = sky[y0:y1, x0:x1]
    part[:] = part * (1 - veil * .6) + lit * veil * .6


def lights(t):
    """La città con le luci che tremolano, i bagliori e le auto sul lungomare."""
    lamp = G['lamp']
    wave_ = np.sin(t * G['speed'] + G['phase'])
    flash = np.clip(np.sin(t * G['speed'] * .63 + G['phase'] * 4), 0, 1) ** 8        # guizzo breve
    gain = np.where(G['live'], .95 + .6 * wave_ + 1.3 * flash, 1.0).astype(np.float32)
    gain[0] = 1
    city = G['city'] * (1 + lamp * (gain[G['label']] - 1)[..., None])
    extra = G['city'] * lamp * np.clip(gain[G['label']] - 1, 0, None)[..., None]      # alone solo quando brilla
    small = cv2.resize(extra, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    glow = cv2.GaussianBlur(small, (0, 0), 1.0) * 1.6 + cv2.GaussianBlur(small, (0, 0), 3.5) * .9
    base = cv2.resize(cv2.resize(G['city'] * lamp, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (W, H))
    city = city + cv2.resize(glow, (W, H), interpolation=cv2.INTER_LINEAR) + cv2.GaussianBlur(base, (0, 0), 3) * .5
    rays = np.zeros_like(city)
    for i, (x, y, colour, phase) in enumerate(G['glare']):
        k = .75 + .45 * math.sin(t * 3.1 + phase) + .2 * math.sin(t * 8.3 + phase * 2) if i % 2 else .7
        length = int(5 + 7 * k)
        tone = tuple(float(c) * .16 * k for c in colour)
        for dx, dy in ((length, 0), (0, length)):
            cv2.line(rays, (x - dx, y - dy), (x + dx, y + dy), tone, 1, cv2.LINE_AA)
        cv2.circle(rays, (x, y), 2, tuple(float(c) * .6 * k for c in colour), -1, cv2.LINE_AA)
    for x0, speed, red, lane in G['cars']:
        x = (x0 + speed * t) % W
        y = QUAY - 3 - int(lane * 4)
        colour = (.9, .06, .02) if red else (1.0, .95, .8)
        cv2.circle(rays, (int(x), y), 2, colour, -1, cv2.LINE_AA)
        cv2.circle(rays, (int(x - math.copysign(7, speed)), y), 1, colour, -1, cv2.LINE_AA)
    city += rays + cv2.GaussianBlur(rays, (0, 0), 3)
    return city


def sea(city, t):
    """Onde in prospettiva: i riflessi si spezzano e scorrono, le creste prendono luce."""
    gx, gy, far, side, d, near = G['sea']
    top = QUAY + 8
    tex = G['tex']

    def field(sx, sy, vx, vy):
        return cv2.remap(tex, ((gx * sx + t * vx) % 1023).astype(np.float32),
                         ((far * sy + t * vy) % 1023).astype(np.float32), cv2.INTER_LINEAR) - .5

    n1, n2 = field(.45, 2.6, 9, 31), field(.9, 4.3, -23, 57)
    w1 = np.sin(far * 1.0 - t * 2.9 + side * .7 + n1 * 7)
    w2 = np.sin(far * 1.9 - t * 4.3 - side * 1.6 + n2 * 8)
    amp = .35 + d
    mx = gx + near * amp * (6.5 * w2 * .6 + 9 * n1 + 4 * w1)
    my = gy + near * amp * (3.6 * w1 + 2.2 * w2 + 5 * n2)
    water = cv2.remap(city[top:], mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR,
                      borderMode=cv2.BORDER_REFLECT)
    crest = np.clip(w1 * .6 + w2 * .4 + n1, -1, 1) * near
    water = water * (1 + .42 * crest)[..., None]
    water += (np.clip(crest - .25, 0, 1) * (.012 + .012 * d))[..., None] * np.array([.35, .5, 1.0], np.float32)
    # scia di luna
    width = 26 + 150 * d
    path = np.exp(-((gx - MOON[0]) / width) ** 2)
    glint = np.clip((w2 * .3 + n2 * 3.2 + n1 * 2.2) - .75, 0, 1) * near
    water += (path * (glint * .28 + .012))[..., None] * np.array([.85, .88, 1.0], np.float32)
    city[top:] = water
    return city


def render(job):
    frame, folder = job
    t = frame / FPS
    fire = np.zeros((H, W, 3), np.float32)
    flash = np.zeros((2, 3), np.float32)
    for shell in f.SHELLS:
        if shell.burst - shell.rise > t or t - shell.burst > 7:
            continue
        f.draw_shell(shell, t, fire)
        age = t - shell.burst
        if 0 <= age < 2:
            power = math.exp(-age * 2.6) * min(shell.size, 1.2)
            colour = shell.color if shell.kind not in ('salice', 'palma') else np.array(f.GOLD, np.float32)
            share = shell.x / W
            flash[0] += colour * power * (1 - share)
            flash[1] += colour * power * share
            if age < .14:
                k = 1 - age / .14
                cv2.circle(fire, (int(shell.x), int(shell.y)), int(4 + 12 * k),
                           tuple(float(v) for v in (colour * .5 + .5) * 3 * k), -1, cv2.LINE_AA)
    f.flush(fire)
    flash = flash / (1 + flash * .45)
    ramp = np.linspace(0, 1, W, dtype=np.float32)[None, :, None]
    tint = flash[0] * (1 - ramp) + flash[1] * ramp

    glow = f.bloom(fire)
    sky = G['sky'].copy()
    x, y, level, tone, phase, speed = G['stars']
    twinkle = level * (.68 + .32 * np.sin(t * speed + phase) + .12 * np.sin(t * speed * 2.3 + phase * 5))
    colour = twinkle[:, None] * tone
    f.splat(sky, x, y, colour)
    big = level > .22
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        f.splat(sky, x[big] + dx, y[big] + dy, colour[big] * .4)
    f.flush(sky)
    draw_moon(sky, t)
    sky += f.smoke_layer(t) * .7 + tint * .003
    base = sky + fire + glow * .75
    city = sea(lights(t), t) * (1 + tint * .34) + tint * .003
    alpha = G['alpha']
    scene = base * (1 - alpha) + (city + glow * .30) * alpha

    depth = H - QUAY
    source = fire + glow * .6
    mirrored = cv2.resize(source[max(0, QUAY - depth * 4):QUAY][::-1], (W, depth), interpolation=cv2.INTER_AREA)
    mirrored = cv2.blur(mirrored, (3, 9)) * 4.5
    xx, yy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(depth, dtype=np.float32))
    close = .4 + yy / depth * 1.6
    mx = xx + close * (7 * np.sin(yy * .42 - t * 3.1 + np.sin(xx * .013 + t)) + 4 * np.sin(yy * 1.13 + t * 4.7 + xx * .031))
    my = yy + close * 3.5 * np.sin(xx * .021 + yy * .25 - t * 2.3)
    mirrored = cv2.remap(mirrored, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REFLECT)
    ripple = .55 + .45 * np.sin(yy * .9 + 2.0 * np.sin(xx * .017 - t * 1.7) - t * 3.5)
    scene[QUAY:] += mirrored * (ripple * (.85 - .35 * yy / depth))[..., None]

    scene = np.where(scene < .45, scene, .45 + .55 * (1 - np.exp(-(scene - .45) / .55)))
    out = np.clip(scene, 0, 1) ** (1 / 2.2)

    overlay = cv2.imread(str(OUT / 'scritte' / f'f{frame:05d}.png'), cv2.IMREAD_UNCHANGED)
    if overlay is not None:
        a = overlay[..., 3:4].astype(np.float32) / 255
        if a.any():
            rgb = overlay[..., 2::-1].astype(np.float32) / 255
            halo = cv2.resize(cv2.GaussianBlur(cv2.resize(rgb * a, (W // 4, H // 4)), (0, 0), 5), (W, H))
            out = out * (1 - a) + rgb * a
            wide = cv2.resize(cv2.GaussianBlur(cv2.resize(rgb * a, (W // 16, H // 16)), (0, 0), 5), (W, H))
            out = 1 - (1 - out) * (1 - np.clip(halo * .38 + wide * .34, 0, 1))
            out = f.sparkles(out, rgb, a[..., 0], t)
    out = write_cards(out, t)
    fade = min(1.0, t / 1.0, max(0.0, (DUR - t) / .7))
    out = out * fade + (f.hash01(np.arange(W, dtype=np.float32) + frame)[None, :, None] - .5) / 255
    cv2.imwrite(str(Path(folder) / f'f{frame:05d}.jpg'),
                (np.clip(out, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
    return frame


# ---------------------------------------------------------------- audio

def soundtrack():
    import verticale as v                       # ritaglio dei botti veri (Freesound, CC0)
    f.SHELLS = programme()                      # l'importazione di verticale cambia il motore
    R = v.RATE
    out = np.zeros((R * DUR, 2), np.float32)
    rng = np.random.default_rng(5)

    def put(t, sound, pan, gain):
        i = int(t * R)
        if i < 0:
            sound, i = sound[-i:], 0
        sound = sound[:len(out) - i]
        side = np.array([math.cos(pan * math.pi / 2), math.sin(pan * math.pi / 2)], np.float32) * 1.35
        out[i:i + len(sound)] += sound * side * gain

    booms = v.events(('607248', '158727', '434284', '190700', '244770'), 40, 2.2)
    crackles = v.events(('453131', '158727', '434284'), 12, 2.0, sharp=True)
    bed = v.load('607248')
    bed = v.fades(bed[20 * R:(20 + DUR) * R], attack=1.0, release=1.5)
    put(0, bed / np.abs(bed).max(), .5, .26)
    last = -1.0
    for shell in sorted(f.SHELLS, key=lambda s: s.burst):
        pan = .15 + .7 * shell.x / W
        dense = shell.burst - last < .2
        last = shell.burst
        gain = .24 if dense else .42
        if shell.kind == 'cuorefinale':
            gain = .55
        put(shell.burst - .03, booms[rng.integers(len(booms))], pan, gain * min(shell.size, 1.2) * rng.uniform(.8, 1.1))
        if shell.kind in ('crepitio', 'salice', 'crisantemo', 'cuorefinale') and rng.random() < .7:
            put(shell.burst + .7, crackles[rng.integers(len(crackles))], pan, .22)
    cheer = v.fades(v.load('861407'), attack=.4, release=2.0)
    cheer /= np.abs(cheer).max()
    put(MID, cheer[:9 * R], .5, .40)
    put(DUR - 6.5, cheer[-6 * R:], .5, .30)
    out = np.tanh(out * 1.1)
    out *= .95 / np.abs(out).max()
    out[-R // 2:] *= np.linspace(1, 0, R // 2)[:, None]
    with wave.open(str(OUT / 'audio.wav'), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(R)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


if __name__ == '__main__':
    mode = sys.argv[1]
    OUT.mkdir(exist_ok=True)
    if mode == 'fondale':
        fondale()
    elif mode == 'audio':
        soundtrack()
    else:
        folder = Path(sys.argv[2])
        folder.mkdir(parents=True, exist_ok=True)
        frames = [int(a) for a in sys.argv[3:]] or [i for i in range(FPS * DUR) if not (folder / f'f{i:05d}.jpg').exists()]
        with Pool(min(int(os.environ.get('CAPO_PROC', 6)), len(frames) or 1), initializer=setup) as pool:
            for n, _ in enumerate(pool.imap_unordered(render, [(i, str(folder)) for i in frames])):
                if n % 200 == 0:
                    print('fatti', n + 1, 'di', len(frames), flush=True)
