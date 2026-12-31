"""Versione 1080 x 1920 da 60 secondi per lo stato di WhatsApp: fuochi, montaggio e audio.

python verticale.py prepara | audio | rendi [fotogramma ...]
Riusa il motore di fuochi.py cambiandone formato e scaletta.
"""
import math
import sys
import wave
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np

import fuochi as f

ROOT = Path(__file__).resolve().parent
f.HERE = ROOT / 'vert'
f.W, f.H, f.QUAY, f.DURATION, f.MIDNIGHT = 1080, 1920, 1600, 60, 14.0


def programme():
    rng = np.random.default_rng(1227)
    shells = []

    def add(t, left=130, right=950, top=230, bottom=1100, **kw):
        shells.append(f.Shell(rng, t, rng.uniform(left, right), rng.uniform(top, bottom), **kw))

    t = 1.3
    while t < 4:
        add(t, size=.7)
        t += rng.uniform(.5, .8)
    for n in range(10):
        add(4 + n + .05, 150, 350, 350, 800, kind='peonia', size=.45 + n * .025)
        add(4 + n + .12, 730, 930, 350, 800, kind='peonia', size=.45 + n * .025)
    for i in range(30):
        add(14.1 + i * .13, size=rng.uniform(.75, 1.05))
    t = 19.0
    while t < 49:
        add(t, size=rng.uniform(.6, .9))
        t += rng.uniform(.38, .68)
    for i in range(48):
        add(50 + i * .12, size=rng.uniform(.7, 1.05))
    for x, y in ((230, 420), (850, 420), (540, 300)):
        shells.append(f.Shell(rng, 55.6, x, y, kind='salice', size=1.2))
    return shells


f.SHELLS = programme()

base_sky = f.make_sky


def tall_sky():
    sky = base_sky()
    rng = np.random.default_rng(99)
    x, y = rng.uniform(0, f.W - 2, 1500), rng.uniform(0, 1500, 1500)
    level = np.minimum(rng.pareto(2.2, 1500) * .07, 1.0) * (1 - y / 1700)
    f.splat(sky, x, y, np.repeat(level[:, None], 3, axis=1).astype(np.float32))
    f.flush(sky)
    f.moon(sky, 880, 185, 70)
    return sky.astype(np.float32)


f.make_sky = tall_sky


RATE = 48000


def load(name):
    with wave.open(str(ROOT / 'suoni' / (name + '.wav'))) as w:
        assert w.getframerate() == RATE and w.getnchannels() == 2
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32) / 32768


def fades(x, attack=.005, release=.4):
    x = x.copy()
    a, r = min(len(x), int(attack * RATE)), min(len(x), int(release * RATE))
    x[:a] *= np.linspace(0, 1, a)[:, None]
    x[len(x) - r:] *= np.linspace(1, 0, r)[:, None] ** 1.5
    return x


def events(names, count, length, sharp=False):
    """Ritaglia dalle registrazioni i colpi più netti (o i tratti più crepitanti)."""
    found = []
    hop = RATE // 100
    for name in names:
        sound = load(name)
        mono = sound.mean(axis=1)
        if sharp:                                  # solo le alte frequenze: scoppiettii
            mono = np.diff(mono, prepend=0)
        n = len(mono) // hop
        level = np.sqrt((mono[:n * hop].reshape(n, hop) ** 2).mean(axis=1))
        total = np.concatenate([[0], np.cumsum(level)])
        for i in range(30, n - int(length * 100) - 1):
            before = (total[i] - total[i - 30]) / 30
            if sharp:
                score = (total[i + 100] - total[i]) / 100
            else:
                if level[i] < level[i - 1] or level[i] < level[i + 1:i + 6].max() * .6:
                    continue
                score = level[i] * min(6.0, level[i] / (before + .004))
            found.append((score, name, i * hop, sound))
    found.sort(key=lambda e: -e[0])
    chosen = []
    for score, name, start, sound in found:
        if all(other != name or abs(start - where) > length * RATE for _, other, where, _ in chosen):
            chosen.append((score, name, start, sound))
        if len(chosen) == count:
            break
    clips = []
    for _, _, start, sound in chosen:
        clip = fades(sound[max(0, start - int(.03 * RATE)):start + int(length * RATE)], release=length * .6)
        clips.append(clip / max(.05, np.abs(clip).max()))
    return clips


def soundtrack():
    """Botti, crepitii, ambiente e applausi veri (Freesound, CC0), a tempo con gli scoppi."""
    out = np.zeros((RATE * 60, 2), np.float32)
    rng = np.random.default_rng(5)

    def put(t, sound, pan, gain):
        i = int(t * RATE)
        if i < 0:
            sound, i = sound[-i:], 0
        sound = sound[:len(out) - i]
        side = np.array([math.cos(pan * math.pi / 2), math.sin(pan * math.pi / 2)], np.float32) * 1.35
        out[i:i + len(sound)] += sound * side * gain

    booms = events(('607248', '158727', '434284', '190700', '244770'), 40, 2.2)
    crackles = events(('453131', '158727', '434284'), 12, 2.0, sharp=True)
    print('botti', len(booms), 'crepitii', len(crackles))
    bed = load('607248')
    bed = fades(bed[20 * RATE:80 * RATE], attack=1.5, release=1.5)
    put(0, bed / np.abs(bed).max(), .5, .22)                        # spettacolo vero in sottofondo
    last = -1.0
    for shell in f.SHELLS:
        pan = .15 + .7 * shell.x / 1080
        dense = shell.burst - last < .2                             # nelle raffiche si abbassa
        last = shell.burst
        put(shell.burst - .03, booms[rng.integers(len(booms))], pan,
            (.24 if dense else .42) * shell.size * rng.uniform(.8, 1.1))
        if shell.kind in ('crepitio', 'salice', 'crisantemo') and rng.random() < .6:
            put(shell.burst + .7, crackles[rng.integers(len(crackles))], pan, .22)
    cheer = fades(load('861407'), attack=.4, release=2.0)
    cheer /= np.abs(cheer).max()
    put(14.0, cheer[:9 * RATE], .5, .42)                            # mezzanotte
    put(52.0, cheer[-8 * RATE:], .5, .34)
    out = np.tanh(out * 1.1)
    out *= .95 / np.abs(out).max()
    out[-RATE:] *= np.linspace(1, 0, RATE)[:, None]
    with wave.open(str(ROOT / 'vert' / 'botti.wav'), 'wb') as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((out * 32767).astype(np.int16).tobytes())


if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'audio':
        soundtrack()
    else:
        folder = ROOT / 'vert' / 'fotogrammi'
        folder.mkdir(parents=True, exist_ok=True)
        frames = [int(a) for a in sys.argv[2:]] or list(range(30 * 60))
        with Pool(min(6, len(frames)), initializer=f.setup) as pool:
            for n, _ in enumerate(pool.imap_unordered(f.render, [(i, str(folder)) for i in frames])):
                if n % 200 == 0:
                    print('fatti', n + 1, 'di', len(frames), flush=True)
