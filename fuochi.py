"""Fuochi d'artificio HDR e montaggio finale, 3840 x 1080.

python fuochi.py cartella_uscita [fotogramma ...]
Strati: cielo, fumo, fuochi con alone, città (citta.png), riflesso, scritte (scritte/fNNNNN.png).
"""
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE                     # resta fisso anche quando HERE cambia (versione verticale)
W, H, FPS, DURATION = 3840, 1080, 30, 90
MIDNIGHT = 18.0
QUAY = 849                      # riga del pelo dell'acqua
PX = 60.0                       # pixel per unità
TAU = math.tau

# colori in RGB lineare (stelle al bario, stronzio, rame...)
RED, ORANGE, GOLD, GREEN = (1.0, .07, .03), (1.0, .34, .02), (1.0, .55, .13), (.08, 1.0, .18)
CYAN, BLUE, PURPLE, PINK, SILVER = (.05, .75, 1.0), (.10, .18, 1.0), (.55, .08, 1.0), (1.0, .08, .42), (.85, .90, 1.0)
COLORS = [RED, ORANGE, GOLD, GREEN, CYAN, BLUE, PURPLE, PINK, SILVER]


# ---------------------------------------------------------------- programma dello spettacolo

class Shell:
    def __init__(self, rng, burst, x, y, kind=None, size=1.0, color=None):
        self.burst, self.x, self.y = burst, x, y                  # x, y in pixel
        self.kind = kind or str(rng.choice(['peonia', 'peonia', 'crisantemo', 'crisantemo', 'salice',
                                            'doppio', 'crepitio', 'palma', 'anello', 'lampeggio']))
        pick = rng.permutation(len(COLORS))
        self.color = np.array(color or COLORS[pick[0]], np.float32)
        self.second = np.array(COLORS[pick[1]], np.float32)
        self.seed = int(rng.integers(1, 2 ** 31))
        self.rise = rng.uniform(1.1, 1.6)
        self.x0 = x + rng.uniform(-90, 90)
        self.size = size


def programme():
    rng = np.random.default_rng(2027)
    shells = []

    def add(t, left=150, right=W - 150, top=130, bottom=520, **kw):
        shells.append(Shell(rng, t, rng.uniform(left, right), rng.uniform(top, bottom), **kw))

    t = 1.2
    while t < 8:                                   # attesa
        add(t, size=.75)
        t += rng.uniform(.5, .9)
    for n in range(10):                            # conto alla rovescia: un colpo per schermo
        for centre in (960, 2880):
            for side in (-1, 1):
                add(8 + n + .05, centre + side * 640 - 90, centre + side * 640 + 90, 180, 460,
                    kind='peonia' if n < 7 else 'crisantemo', size=.55 + n * .035)
    for i in range(64):                            # mezzanotte
        add(MIDNIGHT + .1 + i * .09 + rng.uniform(0, .1), size=rng.uniform(.9, 1.3))
    t = MIDNIGHT + 6.3
    while t < 75.5:                                # auguri dal mondo
        add(t, size=rng.uniform(.7, 1.05))
        t += rng.uniform(.24, .46)
    for i in range(120):                           # gran finale
        add(76 + i * .075 + rng.uniform(0, .12), size=rng.uniform(.85, 1.3))
    for x in (300, 960, 1620, 2220, 2880, 3540):
        shells.append(Shell(rng, 84.4 + rng.uniform(0, .25), x, rng.uniform(190, 270), kind='salice', size=1.35))
    return shells


SHELLS = programme()


# ---------------------------------------------------------------- particelle

PENDING = []


def splat(canvas, x, y, color):
    """Mette da parte i punti luminosi; flush() li somma tutti in una volta."""
    ok = (x >= 0) & (x < W - 1) & (y >= 0) & (y < H - 1)
    if ok.any():
        PENDING.append((x[ok].astype(np.float32), y[ok].astype(np.float32), color[ok].astype(np.float32)))


def flush(canvas):
    """Somma con antialiasing bilineare."""
    if not PENDING:
        return
    x, y, color = (np.concatenate(part) for part in zip(*PENDING))
    PENDING.clear()
    ix, iy = x.astype(np.int64), y.astype(np.int64)
    fx, fy = x - ix, y - iy
    index = iy * W + ix
    flat = canvas.reshape(-1, 3)
    size = (int(iy.max()) + 2) * W
    weights = [(1 - fx) * (1 - fy), fx * (1 - fy), (1 - fx) * fy, fx * fy]
    index = np.concatenate([index, index + 1, index + W, index + W + 1])
    for c in range(3):
        value = np.concatenate([color[:, c] * w for w in weights])
        total = np.bincount(index, value, size)[:W * H]
        flat[:len(total), c] += total.astype(np.float32)


def hash01(a):
    return np.modf(np.abs(np.sin(a * 12.9898 + 4.137) * 43758.5453))[0]


SPEC = {   # stelle, velocità, attrito, gravità, vita, scia (s), campioni, scintille
    'peonia':     (520, 760, 2.1, 95, 2.2, .10, 14, 0),
    'crisantemo': (360, 780, 2.0, 100, 2.6, .42, 40, 1),
    'salice':     (300, 620, 1.7, 165, 4.6, 1.15, 70, 1),
    'doppio':     (560, 780, 2.2, 95, 2.3, .14, 16, 0),
    'crepitio':   (380, 700, 2.1, 100, 2.4, .12, 12, 2),
    'palma':      (34, 720, 1.6, 180, 2.8, .65, 90, 1),
    'anello':     (110, 700, 2.0, 90, 2.3, .12, 12, 0),
    'lampeggio':  (260, 620, 2.3, 80, 3.2, .05, 6, 0),
    'cuore':      (240, 640, 2.0, 60, 2.6, .12, 14, 0),
    'cuorefinale': (430, 640, 2.4, 10, 6.0, .09, 10, 0),
}


def draw_shell(shell, t, canvas):
    rng = np.random.default_rng(shell.seed)
    age = t - shell.burst
    if age < 0:                                                   # razzo in salita con coda di scintille
        u = 1 + age / shell.rise
        if u <= 0:
            return None
        back = np.arange(70) / 70 * .22
        v = np.clip(u - back, 0, 1)
        x = shell.x0 + (shell.x - shell.x0) * v + 3 * np.sin(v * 38 + shell.seed % 7)
        y = QUAY + (shell.y - QUAY) * (1 - (1 - v) ** 2)
        tick = np.floor((t - back * shell.rise) * 90)
        x = x + (hash01(tick) - .5) * back * 90
        fade = (1 - back / .22) ** 1.6 * (.5 + hash01(tick + 9))
        splat(canvas, x, y, (fade * 1.7)[:, None] * np.array([1.0, .50, .16], np.float32))
        return None

    count, speed, drag, gravity, life, trail, samples, sparks = SPEC[shell.kind]
    if age > life * 1.35 + trail:
        return None
    n = max(20, int(count * shell.size))
    speed *= shell.size
    color = shell.color
    # direzioni
    if shell.kind == 'anello':
        a = np.arange(n) / n * TAU
        tilt, squash = rng.uniform(-.7, .7), rng.uniform(.3, .75)
        cx, cy = np.cos(a), np.sin(a) * squash
        vx, vy = cx * math.cos(tilt) - cy * math.sin(tilt), cx * math.sin(tilt) + cy * math.cos(tilt)
    elif shell.kind.startswith('cuore'):
        a = np.arange(n) / n * TAU
        vx = np.sin(a) ** 3
        vy = -(13 * np.cos(a) - 5 * np.cos(2 * a) - 2 * np.cos(3 * a) - np.cos(4 * a)) / 16
    elif shell.kind == 'palma':
        a = np.arange(n) / n * TAU + rng.uniform(0, 1)
        vx, vy = np.cos(a), np.sin(a) * .8 - .25
    else:                                                         # sfera vista di fronte
        u, a = rng.uniform(-1, 1, n), rng.uniform(0, TAU, n)
        flat = np.sqrt(1 - u * u)
        vx, vy = flat * np.cos(a), u
    v = speed * rng.uniform(.90, 1.04, n)
    colors = np.tile(color, (n, 1))
    if shell.kind == 'doppio':
        inner = np.arange(n) % 3 == 0
        v[inner] *= .48
        colors[inner] = shell.second
    if shell.kind in ('salice', 'palma'):
        colors[:] = GOLD
    life_i = life * rng.uniform(.78, 1.2, n)
    vx, vy = vx * v, vy * v
    phase = rng.uniform(0, 1, n)

    # ogni stella campionata lungo la scia (sfocatura di movimento)
    back = (np.arange(samples) / samples)[None, :] * trail
    ages = age - back
    alive = (ages > 0) & (ages < life_i[:, None])
    index, step = np.nonzero(alive)
    if len(index):
        a = ages[0, step]
        e = (1 - np.exp(-drag * a)) / drag
        x = shell.x + vx[index] * e
        y = shell.y + vy[index] * e + gravity / drag * (a - e)
        rel = a / life_i[index]
        along = step / samples                                    # 0 = testa della scia
        fade = np.clip((1 - rel) / .35, 0, 1) * (1 - along) ** (1.3 if trail > .3 else .8)
        hot = np.clip(1 - a / .30, 0, 1)[:, None]                 # appena accesa: bianca
        col = colors[index] * (1 - hot * .8) + hot * .8 * np.array([1.0, .92, .75])
        if shell.kind == 'crisantemo':                            # scia di brace, testa colorata
            tail = np.clip(along * 2.2, 0, 1)[:, None]
            col = col * (1 - tail) + tail * np.array(ORANGE)
        if shell.kind in ('salice', 'palma'):
            ember = np.clip(rel + along * .5, 0, 1)[:, None]
            col = col * (1 - ember) + ember * np.array([.75, .22, .02])
        if shell.kind in ('peonia', 'anello') and shell.seed % 3 == 0:     # cambio di colore
            col[rel > .5] = shell.second
        power = 1.15 * fade * (1 + 2.5 * np.exp(-a * 4)) * (.75 + .5 * hash01(index * 7.1 + np.floor(t * 30)))
        if shell.kind == 'lampeggio':
            power *= np.where((t * 7 + phase[index] * 3) % 1 < .28, 3.5, .06) + np.exp(-a * 3)
        if shell.kind in ('salice', 'crisantemo', 'palma'):
            power *= (14 / samples) * 2.4
        if shell.kind == 'cuorefinale':
            power = power * 1.7
        if shell.kind == 'palma':
            jitter = 2.5 + 5 * along
            x = x + (hash01(index * 3.3 + step) - .5) * jitter * 2
            y = y + (hash01(index * 5.7 + step) - .5) * jitter * 2
            power *= 2.2
        splat(canvas, x, y, (power[:, None] * col).astype(np.float32))
        head = step == 0                                          # testa più grossa
        for dx, dy in ((1.0, 0), (0, 1.0), (-1.0, 0), (0, -1.0)):
            splat(canvas, x[head] + dx, y[head] + dy, (power[head, None] * col[head] * .55).astype(np.float32))

    if sparks == 1:                                               # pioggia di glitter staccata dalle stelle
        born = (np.arange(36) + .5) / 36 * life * .9
        born = born[born < age]
        if len(born):
            i = np.repeat(np.arange(n), len(born))
            b = np.tile(born, n)
            old = age - b
            keep = (old < .9) & (b < life_i[i])
            i, b, old = i[keep], b[keep], old[keep]
            e = (1 - np.exp(-drag * b)) / drag
            r = i * 91.7 + b * 1000
            x = shell.x + vx[i] * e + (hash01(r) - .5) * 34 * old
            y = shell.y + vy[i] * e + gravity / drag * (b - e) + (hash01(r + 1) - .5) * 30 * old + 32 * old ** 2
            twinkle = np.where(hash01(r + np.floor(t * 24)) > .72, 2.6, .12)
            power = twinkle * (1 - old / .9) * .8
            splat(canvas, x, y, (power[:, None] * np.array([1.0, .66, .28])).astype(np.float32))
    if sparks == 2 and age > .7:                                  # crepitio finale
        i = np.repeat(np.arange(n), 3)
        k = np.tile(np.arange(3), n)
        r = i * 17.3 + k * 311.7
        when = .8 + hash01(r) * 1.6
        old = age - when
        keep = (old > 0) & (old < .14)
        i, r, when = i[keep], r[keep], when[keep]
        e = (1 - np.exp(-drag * when)) / drag
        x = shell.x + vx[i] * e + (hash01(r + 2) - .5) * 50
        y = shell.y + vy[i] * e + gravity / drag * (when - e) + (hash01(r + 3) - .5) * 50
        flash = np.tile(np.array([5.0, 4.6, 3.6], np.float32), (len(x), 1))
        for dx, dy in ((0, 0), (1.5, 0), (-1.5, 0), (0, 1.5), (0, -1.5)):
            splat(canvas, x + dx, y + dy, flash * (1 if dx == dy == 0 else .5))
    return None


# ---------------------------------------------------------------- cielo, fumo, scena

def make_sky():
    """Il cielo è quello della fotografia; in più qualche stella e la luna vera."""
    photo = cv2.imread(str(HERE / 'citta.png'), cv2.IMREAD_UNCHANGED)
    sky = to_linear(photo[..., 2::-1]) * np.array([.62, .62, .66], np.float32)
    free = photo[..., 3] < 10
    rng = np.random.default_rng(7)
    x, y = rng.uniform(0, W - 2, 2200), rng.uniform(0, QUAY * .7, 2200)
    keep = free[y.astype(int), x.astype(int)]
    level = np.minimum(rng.pareto(2.2, 2200) * .06, .8) * (1 - y / QUAY)
    splat(sky, x[keep], y[keep], np.repeat(level[keep, None], 3, axis=1).astype(np.float32))
    flush(sky)
    moon(sky, 3420, 165, 62)
    return sky.astype(np.float32)


def moon(sky, mx, my, r):
    """La luna vera (mappa NASA LRO) con un alone leggero."""
    disc = cv2.imread(str(ROOT / 'luna' / 'luna.png'), cv2.IMREAD_UNCHANGED)
    disc = cv2.resize(disc, (2 * r, 2 * r), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
    alpha = disc[..., 3:]
    rgb = disc[..., 2::-1] ** 2.2 * np.array([.92, .88, .80], np.float32)
    if mx + r > W or my + r > H:
        return
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.maximum(np.hypot(xx - mx, yy - my) - r, 0)
    sky += (np.exp(-d / 60) * .022)[..., None] * np.array([.55, .65, 1.0], np.float32)
    view = sky[my - r:my + r, mx - r:mx + r]
    view[:] = view * (1 - alpha) + rgb * alpha


def noise(seed, w, h, scale):
    n = np.random.default_rng(seed).random((max(2, h // scale), max(2, w // scale))).astype(np.float32)
    return cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)


SW, SH = 960, 270
NOISE = None


def smoke_layer(t):
    """Nuvole di fumo a bassa risoluzione, illuminate dallo scoppio che le ha prodotte."""
    layer = np.zeros((SH, SW, 3), np.float32)
    yy, xx = np.mgrid[0:SH, 0:SW].astype(np.float32)
    for shell in SHELLS:
        age = t - shell.burst
        if not 0 < age < 7:
            continue
        cx = shell.x / 4 + age * 5.0
        cy = shell.y / 4 + age * 2.0
        radius = (22 + 30 * (1 - math.exp(-age * 1.2)) + age * 4) * shell.size
        x0, x1 = max(0, int(cx - radius * 2)), min(SW, int(cx + radius * 2))
        y0, y1 = max(0, int(cy - radius * 2)), min(SH, int(cy + radius * 2))
        if x0 >= x1 or y0 >= y1:
            continue
        d2 = ((xx[y0:y1, x0:x1] - cx) ** 2 + (yy[y0:y1, x0:x1] - cy) ** 2) / radius ** 2
        puff = np.exp(-d2 * 2.2)
        glow = .20 * math.exp(-age * 2.4)                 # lampo colorato
        grey = .010 * min(1, age) * (1 - age / 7)
        colour = shell.color if shell.kind not in ('salice', 'palma') else np.array(GOLD, np.float32)
        layer[y0:y1, x0:x1] += puff[..., None] * (colour * glow + np.array([.55, .50, .75], np.float32) * grey)
    drift = int(t * 4) % SW
    layer *= (np.roll(NOISE, drift, axis=1) * 1.6)[..., None]
    return cv2.resize(layer, (W, H), interpolation=cv2.INTER_LINEAR)


def bloom(light):
    out = np.zeros_like(light)
    small = light
    for divisor, weight in ((2, .34), (4, .30), (8, .24), (16, .22), (32, .18)):
        small = cv2.resize(small, (W // divisor, H // divisor), interpolation=cv2.INTER_AREA)
        out += weight * cv2.resize(cv2.GaussianBlur(small, (0, 0), 2.0), (W, H), interpolation=cv2.INTER_LINEAR)
    return out


def to_linear(img):
    return (img.astype(np.float32) / 255) ** 2.2


SKY = CITY = CITY_A = None


def setup():
    global SKY, CITY, CITY_A, NOISE
    cv2.setNumThreads(1)
    SKY = make_sky()
    city = cv2.imread(str(HERE / 'citta.png'), cv2.IMREAD_UNCHANGED)
    CITY = to_linear(city[..., 2::-1])
    CITY_A = (city[..., 3].astype(np.float32) / 255)[..., None]
    n = noise(3, SW, SH, 24) * .65 + noise(4, SW, SH, 7) * .35
    NOISE = np.clip((n - .25) * 1.5, 0, 1.4).astype(np.float32)


def sparkles(out, rgb, alpha, t):
    """Scintillii a stella sui punti più luminosi delle scritte."""
    lum = (rgb @ np.array([.3, .6, .1], np.float32)) * alpha
    ys, xs = np.nonzero(lum[::3, ::3] > .80)
    if not len(ys):
        return out
    layer = np.zeros_like(out)
    for k in range(26):                                   # ciascuno si accende e si spegne
        period = t * 2.2 + k * .37
        rng = np.random.default_rng(int(period) * 101 + k)
        i = rng.integers(len(ys))
        power = math.sin(math.pi * (period % 1)) ** 2
        x, y, size = int(xs[i] * 3), int(ys[i] * 3), int(10 + 22 * power * rng.uniform(.5, 1))
        colour = (float(power), float(power * .95), float(power * .8))
        for dx, dy in ((size, 0), (0, size), (size // 3, size // 3), (size // 3, -(size // 3))):
            cv2.line(layer, (x - dx, y - dy), (x + dx, y + dy), colour, 1, cv2.LINE_AA)
        cv2.circle(layer, (x, y), 2, colour, -1, cv2.LINE_AA)
    layer += cv2.GaussianBlur(layer, (0, 0), 3) * 2
    return 1 - (1 - out) * (1 - np.clip(layer, 0, 1))


def render(job):
    frame, folder = job
    t = frame / FPS
    fire = np.zeros((H, W, 3), np.float32)
    flash = np.zeros((2, 3), np.float32)                  # luce sulla città, per schermo
    for shell in SHELLS:
        if shell.burst - shell.rise > t or t - shell.burst > 7:
            continue
        draw_shell(shell, t, fire)
        age = t - shell.burst
        if 0 <= age < 2:
            power = math.exp(-age * 2.6) * shell.size
            colour = shell.color if shell.kind not in ('salice', 'palma') else np.array(GOLD, np.float32)
            share = min(1.0, max(0.0, (shell.x - 960) / 1920))
            flash[0] += colour * power * (1 - share)
            flash[1] += colour * power * share
            if age < .14:                                 # lampo dello scoppio
                k = 1 - age / .14
                cv2.circle(fire, (int(shell.x), int(shell.y)), int(4 + 12 * k),
                           tuple(float(v) for v in (colour * .5 + .5) * 3 * k), -1, cv2.LINE_AA)
    flush(fire)
    flash = flash / (1 + flash * .45)                     # mai accecante
    ramp = np.clip((np.arange(W, dtype=np.float32) - 960) / 1920, 0, 1)[None, :, None]
    tint = flash[0] * (1 - ramp) + flash[1] * ramp

    glow = bloom(fire)
    sky = SKY + smoke_layer(t) * .7 + tint * .003
    base = sky + fire + glow * .75
    city = CITY * (1 + tint * .34) + tint * .003
    # il mare della foto si muove piano
    sea_h = H - QUAY - 8
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(sea_h, dtype=np.float32))
    deep = .3 + gy / sea_h
    gx2 = gx + deep * 2.2 * np.sin(gy * .33 - t * 2.4 + 1.7 * np.sin(gx * .009 + t * .6))
    gy2 = gy + deep * 1.3 * np.sin(gx * .017 + gy * .21 - t * 1.8)
    city[QUAY + 8:] = cv2.remap(city[QUAY + 8:], gx2.astype(np.float32), gy2.astype(np.float32), cv2.INTER_LINEAR,
                                borderMode=cv2.BORDER_REFLECT)
    scene = base * (1 - CITY_A) + (city + glow * .30) * CITY_A

    # riflesso dei fuochi: specchiato, stirato in verticale e increspato
    depth = H - QUAY
    source = fire + glow * .6
    mirrored = cv2.resize(source[max(0, QUAY - depth * 4):QUAY][::-1], (W, depth), interpolation=cv2.INTER_AREA)
    mirrored = cv2.blur(mirrored, (3, 9)) * 4.5
    xx, yy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(depth, dtype=np.float32))
    near = .4 + yy / depth * 1.6
    mx = xx + near * (5 * np.sin(yy * .42 - t * 3.1 + np.sin(xx * .013 + t)) + 3 * np.sin(yy * 1.13 + t * 4.7
                                                                                       + xx * .031))
    my = yy + near * 2.5 * np.sin(xx * .021 + yy * .25 - t * 2.3)
    mirrored = cv2.remap(mirrored, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR,
                         borderMode=cv2.BORDER_REFLECT)
    ripple = .55 + .45 * np.sin(yy * .9 + 2.0 * np.sin(xx * .017 - t * 1.7) - t * 3.5)
    scene[QUAY:] += mirrored * (ripple * (.85 - .35 * yy / depth))[..., None]

    # esposizione filmica e gamma
    scene = np.where(scene < .45, scene, .45 + .55 * (1 - np.exp(-(scene - .45) / .55)))
    out = np.clip(scene, 0, 1) ** (1 / 2.2)

    overlay = cv2.imread(str(HERE / 'scritte' / f'f{frame:05d}.png'), cv2.IMREAD_UNCHANGED)
    if overlay is not None:
        alpha = overlay[..., 3:4].astype(np.float32) / 255
        if alpha.any():
            rgb = overlay[..., 2::-1].astype(np.float32) / 255
            halo = cv2.resize(cv2.GaussianBlur(cv2.resize(rgb * alpha, (W // 4, H // 4)), (0, 0), 5), (W, H))
            out = out * (1 - alpha) + rgb * alpha
            wide = cv2.resize(cv2.GaussianBlur(cv2.resize(rgb * alpha, (W // 16, H // 16)), (0, 0), 5), (W, H))
            out = 1 - (1 - out) * (1 - np.clip(halo * .38 + wide * .34, 0, 1))
            out = sparkles(out, rgb, alpha[..., 0], t)
    fade = min(1.0, t / 1.0, max(0.0, (DURATION - t) / 1.2))
    out = out * fade + (hash01(np.arange(W, dtype=np.float32) + frame)[None, :, None] - .5) / 255     # dithering
    cv2.imwrite(str(Path(folder) / f'f{frame:05d}.jpg'),
                (np.clip(out, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 93])
    return frame


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    folder.mkdir(parents=True, exist_ok=True)
    frames = [int(a) for a in sys.argv[2:]]
    if not frames:
        frames = [f for f in range(FPS * DURATION) if not (folder / f'f{f:05d}.jpg').exists()]
    with Pool(min(6, len(frames) or 1), initializer=setup) as pool:
        for n, frame in enumerate(pool.imap_unordered(render, [(f, str(folder)) for f in frames])):
            if n % 100 == 0:
                print('fatti', n + 1, 'di', len(frames), flush=True)
