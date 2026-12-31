"""Numeri d'oro e auguri, sfondo trasparente, per i due monitor (Blender 5.3).

blender -b --factory-startup -P spettacolo.py -- cartella_uscita [fotogramma ...]
Senza numeri rende tutto, saltando i fotogrammi già presenti (si può interrompere).
"""
import math
import random
import sys
from pathlib import Path

import bpy

args = sys.argv[sys.argv.index('--') + 1:]
FMT, OUT = args[0], Path(args[1])
OUT.mkdir(parents=True, exist_ok=True)
ONLY = [int(a) for a in args[2:]]
HERE = Path(__file__).resolve().parent.parent       # testo3d.py e scritte3d.json stanno sopra

FPS = 30
DURATION = 60 if FMT == 'vert' else 90
MIDNIGHT = 14.0 if FMT == 'vert' else 18.0
RES = {'pano': (3840, 1080), 'wide': (1920, 1080), 'vert': (1080, 1920)}[FMT]
WIDTH, HEIGHT = RES[0] / 60, RES[1] / 60
SIDES = (-16, 16) if FMT == 'pano' else (0,)
WATER = -6.2
AUGURI = 30

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
rng = random.Random(2027)


def link(obj):
    scene.collection.objects.link(obj)
    return obj


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def back(x):
    """Arrivo con un piccolo rimbalzo."""
    x = min(1.0, max(0.0, x)) - 1
    return 1 + 2.7 * x ** 3 + 1.7 * x ** 2


# ---------------------------------------------------------------- materiali

def material(name, build, blend=False):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    tree.nodes.clear()
    out = tree.nodes.new('ShaderNodeOutputMaterial')
    tree.links.new(build(tree), out.inputs['Surface'])
    if blend:
        mat.surface_render_method = 'BLENDED'
        mat.use_transparency_overlap = False
    return mat


def emission(color, strength=1.0):
    def build(tree):
        node = tree.nodes.new('ShaderNodeEmission')
        node.inputs['Color'].default_value = (*color, 1)
        node.inputs['Strength'].default_value = strength
        return node.outputs[0]
    return build


cam_data = bpy.data.cameras.new('camera')
cam_data.lens = 36 * 40 / max(WIDTH, HEIGHT)
camera = link(bpy.data.objects.new('camera', cam_data))
camera.location = (0, -40, 0)
camera.rotation_euler = (math.pi / 2, 0, 0)
scene.camera = camera

# ---------------------------------------------------------------- scritte

sys.path.insert(0, str(HERE))
from testo3d import Card, studio
studio()


CARDS = []                  # auguri e firma sono scritte piatte, le disegna motore.py

# ---------------------------------------------------------------- numeri d'oro 3D

from testo3d import shiny
gold = shiny('oro', (1.0, .80, .30), (1.0, .34, .02), -2.2, 2.2, .7, glow=.22)
FONT = next((bpy.data.fonts.load(p) for p in (
    'C:/Windows/Fonts/seguibl.ttf', 'C:/Windows/Fonts/ariblk.ttf',
    '/usr/share/fonts/truetype/noto/NotoSans-Black.ttf',
    '/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf') if Path(p).exists()), None)


def text3d(body, size):
    curve = bpy.data.curves.new(body, 'FONT')
    curve.body = body
    curve.size = size
    curve.align_x, curve.align_y = 'CENTER', 'CENTER'
    curve.extrude = size * .09
    curve.bevel_depth = size * .016
    curve.bevel_resolution = 2
    if FONT:
        curve.font = FONT
    curve.materials.append(gold)
    obj = link(bpy.data.objects.new(body, curve))
    obj.rotation_euler = (math.pi / 2, 0, 0)
    return obj


SIZE = 5.4 if FMT == 'vert' else 8.0
DIGIT = SIZE * .66
year = [text3d(c, SIZE) for c in '202']
old, new = text3d('6', SIZE), text3d('7', SIZE)
numbers = [[text3d(str(n), 9.0) for n in range(10, 0, -1)] for _ in SIDES]


def place_numbers(t):
    for i, obj, side in [(i, o, side) for group, side in zip(numbers, SIDES) for i, o in enumerate(group)]:
        a = t - (MIDNIGHT - 10 + i)
        obj.hide_render = not 0 <= a < 1
        if not obj.hide_render:
            s = .4 + .6 * back(a / .35) + .25 * smooth((a - .7) / .3)
            obj.location = (side, -1 - 4 * smooth((a - .75) / .25), 1.2)
            obj.scale = (s, s, s)
            obj.rotation_euler = (math.pi / 2, 0, (1 - smooth(a / .4)) * 1.4)

    # 2026 in attesa, 2027 dopo la mezzanotte (grande al centro, poi piccolo in alto)
    waiting = MIDNIGHT - 10
    leave = 49.6 if FMT == 'vert' else 76.8
    visible = t < waiting or MIDNIGHT <= t < leave
    up = smooth((t - MIDNIGHT - 5.5) / 1.4)
    scale = 1 - .62 * up
    low, high = (2.0, 12.0) if FMT == 'vert' else (1.6, 6.8)
    z = low + (high - low) * up
    if t < waiting:
        scale = .85 + .02 * math.sin(t * 2)
        scale *= 1 - smooth((t - waiting + .5) / .5)
        z = low
    elif t >= MIDNIGHT:
        scale *= .35 + .65 * back((t - MIDNIGHT) / .9)
        scale *= 1 - smooth((t - leave + .6) / .6)
    turn = .28 * math.sin(t * .8) * (1 - .6 * up)
    for i, obj in enumerate(year + [old, new]):
        slot = min(i, 3)
        x = ((slot - 1.5) * DIGIT + (0 if FMT == 'vert' else .55 if slot > 1 else -.55)) * scale     # spazio per la cornice
        obj.hide_render = not visible
        obj.location = (x, x * math.sin(turn) * -.5, z)
        obj.scale = (scale, scale, scale)
        obj.rotation_euler = (math.pi / 2, 0, turn)
    # il 6 gira, cade via, e arriva il 7
    flip = smooth((t - MIDNIGHT - .6) / 1.2)
    if t >= MIDNIGHT:
        old.hide_render = not visible or flip >= .999
        new.hide_render = not visible or flip < .35
        x, y0, z0 = old.location
        old.location = (x + 2.5 * flip, y0 - 6 * flip, z0 - 11 * flip * flip)
        old.rotation_euler = (math.pi / 2 + 4 * flip, 2.5 * flip, turn)
        drop = 1 - back((flip - .35) / .65)
        new.location.z += 8 * drop
        new.rotation_euler.z += 6.28 * (1 - smooth((flip - .35) / .65))
    else:
        new.hide_render = True


# ---------------------------------------------------------------- resa

scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x, scene.render.resolution_y = RES
scene.render.film_transparent = True
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.render.image_settings.compression = 30
scene.view_settings.view_transform = 'Standard'
scene.eevee.taa_render_samples = 16

for frame in ONLY or range(FPS * DURATION):
    path = OUT / f'f{frame:05d}.png'
    if path.exists() and not ONLY:
        continue
    t = frame / FPS
    for card in CARDS:
        card.update(t)
    place_numbers(t)
    if all(o.hide_render for o in scene.collection.objects if o.type in ('MESH', 'FONT', 'CURVE')):
        continue
    gold.node_tree.nodes['lampo'].outputs[0].default_value = ((t % 3.0) / 1.4 - .5) * 14
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
