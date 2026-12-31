"""Scritte estruse in 3D con faccia metallica luminosa e lampo di luce che le attraversa."""
import colorsys
import json
import math
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / 'scritte3d.json').read_text())
AUGURI = 30


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def back(x):
    x = min(1.0, max(0.0, x)) - 1
    return 1 + 2.7 * x ** 3 + 1.7 * x ** 2


def math_node(tree, op, a, b=None):
    node = tree.nodes.new('ShaderNodeMath')
    node.operation = op
    for i, value in enumerate((a, b)):
        if value is None:
            continue
        if isinstance(value, (int, float)):
            node.inputs[i].default_value = value
        else:
            tree.links.new(value, node.inputs[i])
    return node.outputs[0]


def shiny(name, top, bottom, low, high, width, glow=.26):
    """Metallo colorato: sfumatura dall'alto al basso e una striscia di luce mobile."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = next(n for n in tree.nodes if n.type == 'BSDF_PRINCIPLED')
    coord = tree.nodes.new('ShaderNodeTexCoord')
    split = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(coord.outputs['Object'], split.inputs[0])
    ramp = tree.nodes.new('ShaderNodeValToRGB')
    level = math_node(tree, 'DIVIDE', math_node(tree, 'SUBTRACT', split.outputs['Y'], low), high - low)
    tree.links.new(level, ramp.inputs['Fac'])
    stops = ramp.color_ramp.elements
    stops[0].position, stops[0].color = .15, (*bottom, 1)
    stops[1].position, stops[1].color = .9, (*top, 1)
    tree.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Metallic'].default_value = .75
    bsdf.inputs['Roughness'].default_value = .22
    # lampo: gaussiana inclinata che scorre in orizzontale
    position = tree.nodes.new('ShaderNodeValue')
    position.name = 'lampo'
    position.outputs[0].default_value = -999
    tilted = math_node(tree, 'ADD', split.outputs['X'], math_node(tree, 'MULTIPLY', split.outputs['Y'], -.6))
    d = math_node(tree, 'DIVIDE', math_node(tree, 'SUBTRACT', tilted, position.outputs[0]), width)
    band = math_node(tree, 'POWER', 2.718, math_node(tree, 'MULTIPLY', math_node(tree, 'MULTIPLY', d, d), -1))
    # la faccia davanti brilla, fianchi e smussi restano metallo
    normal = tree.nodes.new('ShaderNodeSeparateXYZ')
    tree.links.new(coord.outputs['Normal'], normal.inputs[0])
    front = math_node(tree, 'GREATER_THAN', math_node(tree, 'ABSOLUTE', normal.outputs['Z']), .92)
    strength = math_node(tree, 'ADD', math_node(tree, 'ADD', .06, math_node(tree, 'MULTIPLY', front, glow)),
                         math_node(tree, 'MULTIPLY', band, 1.8))
    mix = tree.nodes.new('ShaderNodeMix')
    mix.data_type = 'RGBA'
    tree.links.new(band, mix.inputs['Factor'])
    tree.links.new(ramp.outputs['Color'], mix.inputs[6])
    mix.inputs[7].default_value = (1, 1, .95, 1)
    tree.links.new(mix.outputs[2], bsdf.inputs['Emission Color'])
    tree.links.new(strength, bsdf.inputs['Emission Strength'])
    return mat


DARK = None


def dark():
    global DARK
    if DARK is None:
        DARK = bpy.data.materials.new('bordo')
        DARK.use_nodes = True
        bsdf = next(n for n in DARK.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        bsdf.inputs['Base Color'].default_value = (.012, .008, .03, 1)
        bsdf.inputs['Roughness'].default_value = .5
    return DARK


def outline(name, data, scale, extrude, bevel, offset, material, key='polys'):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '2D'
    curve.fill_mode = 'BOTH'
    cx, cy = data['w'] / 2, data['h'] / 2
    for poly in data[key]:
        spline = curve.splines.new('POLY')
        spline.points.add(len(poly) - 1)
        for point, (x, y) in zip(spline.points, poly):
            point.co = ((x - cx) * scale, (cy - y) * scale, 0, 1)
        spline.use_cyclic_u = True
    curve.extrude, curve.bevel_depth, curve.bevel_resolution, curve.offset = extrude, bevel, 2, offset
    curve.materials.append(material)
    obj = bpy.data.objects.new(name, curve)
    bpy.context.scene.collection.objects.link(obj)
    return obj


class Card:
    """Una scritta 3D visibile tra start e end."""

    def __init__(self, name, start, end, x, z, height, max_width):
        data = DATA[name]
        w, h = data['w'], data['h']
        scale = min(height / h, max_width / w)
        if name.startswith('a') and name[1:].isdigit():
            hue = (.11 + int(name[1:]) * .618) % 1
        else:
            hue = .115
        top = tuple(c ** 2.2 for c in colorsys.hsv_to_rgb(hue, .34, 1))
        bottom = tuple(c ** 2.2 for c in colorsys.hsv_to_rgb((hue - .03) % 1, .92, 1))
        self.width, self.tall = w * scale, h * scale
        self.mat = shiny(name, top, bottom, -self.tall * .35, self.tall * .35, self.tall * .16)
        self.root = bpy.data.objects.new(name + '_perno', None)
        bpy.context.scene.collection.objects.link(self.root)
        front = outline(name, data, scale, .13, .022, -.004, self.mat)
        rim = outline(name + '_bordo', data, scale, .04, .0, .055, dark())
        front.location.z, rim.location.z = .10, -.10
        self.parts = [front, rim]
        if data['small']:                      # nome della lingua: rilievo leggero, resta leggibile
            label = outline(name + '_lingua', data, scale, .025, .004, .0, self.mat, 'small')
            shade = outline(name + '_ombra', data, scale, .01, .0, .022, dark(), 'small')
            label.location.z, shade.location.z = .06, -.04
            self.parts += [label, shade]
        for part in self.parts:
            part.parent = self.root
        self.start, self.end, self.x, self.z = start, end, x, z

    def update(self, t):
        visible = self.start <= t < self.end
        for part in self.parts:
            part.hide_render = not visible
        if not visible:
            return
        a, left = t - self.start, self.end - t
        grow = back(a / .8)
        gone = 1 - smooth(left / .6)
        s = (.2 + .8 * grow + .025 * a / 5) * max(.001, 1 - gone)
        self.root.location = (self.x, -2.0 - gone * 3, self.z + .12 * math.sin(a * 2) + gone * 1.5)
        self.root.scale = (s, s, s)
        swing = (1 - smooth(a / 1.1)) * 1.3 + .16 * math.sin(a * 1.3) + gone * 1.4
        self.root.rotation_euler = (math.pi / 2 - .06 * math.sin(a * .9), 0, swing)
        # il lampo passa ogni 2,4 secondi
        cycle = ((a - .5) % 2.4) / 1.1
        self.mat.node_tree.nodes['lampo'].outputs[0].default_value = (cycle - .5) * (self.width + 3)


def studio():
    """Luci e ambiente per i riflessi del metallo."""
    world = bpy.data.worlds.new('ambiente')
    bpy.context.scene.world = world
    world.use_nodes = True
    node = world.node_tree.nodes['Background']
    node.inputs['Color'].default_value = (.10, .14, .42, 1)
    node.inputs['Strength'].default_value = 1.0
    for rotation, color, energy in (((48, 0, -35), (1.0, .93, .82), 1.5), ((70, 0, 62), (.45, .6, 1.0), 1.0),
                                    ((118, 0, 10), (1.0, .55, .22), 1.2)):
        sun = bpy.data.lights.new('sole', 'SUN')
        sun.color, sun.energy = color, energy
        obj = bpy.data.objects.new('sole', sun)
        obj.rotation_euler = tuple(math.radians(v) for v in rotation)
        bpy.context.scene.collection.objects.link(obj)
