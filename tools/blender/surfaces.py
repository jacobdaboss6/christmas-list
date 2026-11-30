"""Procedural surfaces for the place. They use world coordinates, so nothing needs hand-made UVs."""
from lib import *  # noqa: F401,F403
from lib import _mats


def _base(name, rough=0.7):
    m = mat(name, "#808080", rough=rough)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    return m, nt, b, tc


def _map(nt, tc, scale=(1, 1, 1), rot=(0, 0, 0)):
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale
    mp.inputs["Rotation"].default_value = [math.radians(a) for a in rot]
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _noise(nt, vec, scale, detail=4, rough=0.55):
    n = nt.nodes.new("ShaderNodeTexNoise")
    n.inputs["Scale"].default_value = scale
    n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough
    nt.links.new(vec, n.inputs["Vector"])
    return next(o for o in n.outputs if o.name in ("Fac", "Factor"))


def _ramp(nt, fac, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    while len(e) < len(stops):
        e.new(0.5)
    for el, (p, c) in zip(e, stops):
        el.position = p
        el.color = (*lin(c), 1)
    nt.links.new(fac, r.inputs["Fac"])
    return r.outputs["Color"]


def _mul(nt, a, b, f=1.0):
    n = nt.nodes.new("ShaderNodeMixRGB")
    n.blend_type = "MULTIPLY"
    n.inputs["Fac"].default_value = f
    nt.links.new(a, n.inputs[1])
    nt.links.new(b, n.inputs[2])
    return n.outputs[0]


def mottled(name, c1, c2, scale=6, rough=0.85, detail=5, lo=0.35, hi=0.65):
    if name in _mats:
        return _mats[name]
    m, nt, b, tc = _base(name, rough)
    col = _ramp(nt, _noise(nt, _map(nt, tc), scale, detail), [(lo, c1), (hi, c2)])
    nt.links.new(col, b.inputs["Base Color"])
    return m


def wood(name, c1, c2, along="x", scale=5, rough=0.5):
    if name in _mats:
        return _mats[name]
    m, nt, b, tc = _base(name, rough)
    s = {"x": (.09, 1.6, 1.6), "y": (1.6, .09, 1.6), "z": (1.6, 1.6, .09)}[along]
    g = _noise(nt, _map(nt, tc, s), scale * 5, 6, 0.62)
    col = _ramp(nt, g, [(0.30, c2), (0.52, c1), (0.72, c2)])
    nt.links.new(col, b.inputs["Base Color"])
    return m


def planks(name, c1, c2, along="x", plane="xy", width=0.14, length=1.6, gap="#1a120c", rough=0.5):
    """Boards with their own tone, fine grain and dark gaps."""
    if name in _mats:
        return _mats[name]
    m, nt, b, tc = _base(name, rough)
    rot = {("x", "xy"): (0, 0, 0), ("y", "xy"): (0, 0, 90), ("x", "xz"): (-90, 0, 0), ("z", "xz"): (-90, 0, 90),
           ("y", "yz"): (-90, 0, 90), ("z", "yz"): (0, 90, 0)}[(along, plane)]
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = 0.37
    br.inputs["Color1"].default_value = (*lin(c1), 1)
    br.inputs["Color2"].default_value = (*lin(c2), 1)
    br.inputs["Mortar"].default_value = (*lin(gap), 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = min(0.0035, width * .03)
    br.inputs["Brick Width"].default_value = length
    br.inputs["Row Height"].default_value = width
    nt.links.new(_map(nt, tc, rot=rot), br.inputs["Vector"])
    s = {"x": (.09, 1.6, 1.6), "y": (1.6, .09, 1.6), "z": (1.6, 1.6, .09)}[along]
    grain = _ramp(nt, _noise(nt, _map(nt, tc, s), 26, 6, .62), [(0.28, "#8f8a84"), (0.7, "#ffffff")])
    nt.links.new(_mul(nt, br.outputs["Color"], grain, 0.85), b.inputs["Base Color"])
    return m


def tiles(name, c1, c2, plane="xz", w=0.15, h=0.075, grout="#b9b2a4", rough=0.25, offset=0.5, size=0.0025):
    if name in _mats:
        return _mats[name]
    m, nt, b, tc = _base(name, rough)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.offset = offset
    br.inputs["Color1"].default_value = (*lin(c1), 1)
    br.inputs["Color2"].default_value = (*lin(c2), 1)
    br.inputs["Mortar"].default_value = (*lin(grout), 1)
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Mortar Size"].default_value = size
    br.inputs["Brick Width"].default_value = w
    br.inputs["Row Height"].default_value = h
    rot = {"xy": (0, 0, 0), "xz": (-90, 0, 0), "yz": (-90, 0, 90)}[plane]
    nt.links.new(_map(nt, tc, rot=rot), br.inputs["Vector"])
    nt.links.new(br.outputs["Color"], b.inputs["Base Color"])
    return m


def _sand(nt, tc):
    """Decomposed granite and gravel, with darker damp sand by the water."""
    v = _map(nt, tc)
    big = _ramp(nt, _noise(nt, v, .32, 5), [(0.32, "#8a6a4c"), (0.5, "#a58360"), (0.7, "#b99873")])
    grit = _ramp(nt, _noise(nt, v, 16, 8, .72), [(0.34, "#6d645b"), (0.6, "#ffffff")])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    wet = _range(nt, sep.outputs["Z"], -0.16, 0.02)
    damp = _ramp(nt, wet, [(0.0, "#4a3f36"), (1.0, "#ffffff")])
    return _mul(nt, _mul(nt, big, grit, .75), damp, 1)


def _rock(nt, tc):
    """Banded red rock."""
    bands = _noise(nt, _map(nt, tc, (.02, .02, .75)), 2.2, 5, .6)
    col = _ramp(nt, bands, [(0.28, "#5a3428"), (0.42, "#8f563b"), (0.54, "#b0764e"), (0.7, "#744432")])
    grit = _ramp(nt, _noise(nt, _map(nt, tc), 2.4, 8, .7), [(0.3, "#6f6a66"), (0.65, "#ffffff")])
    return _mul(nt, col, grit, .7)


def _range(nt, value, lo, hi):
    r = nt.nodes.new("ShaderNodeMapRange")
    r.interpolation_type = "SMOOTHSTEP"
    r.inputs["From Min"].default_value = lo
    r.inputs["From Max"].default_value = hi
    nt.links.new(value, r.inputs["Value"])
    return r.outputs[0]


def terrain(name="terrain"):
    """Sand on flat ground and rock on steep ground behind the property, blended with a ragged edge."""
    if name in _mats:
        return _mats[name]
    m, nt, b, tc = _base(name, 0.95)
    geo, sn, so = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeSeparateXYZ", "ShaderNodeSeparateXYZ"))
    nt.links.new(geo.outputs["Normal"], sn.inputs[0])
    nt.links.new(tc.outputs["Object"], so.inputs[0])

    def math2(op, p, q):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for i, val in enumerate((p, q)):
            if isinstance(val, (int, float)):
                n.inputs[i].default_value = val
            else:
                nt.links.new(val, n.inputs[i])
        return n.outputs[0]

    ragged = math2("MULTIPLY", math2("SUBTRACT", _noise(nt, _map(nt, tc), 1.1, 7, .65), 0.5), 0.34)
    steep = _range(nt, math2("ADD", math2("SUBTRACT", 1.0, sn.outputs["Z"]), ragged), 0.02, 0.14)
    behind = _range(nt, math2("ADD", so.outputs["Y"], math2("MULTIPLY", ragged, 14.0)), 17.5, 25.0)
    mix = nt.nodes.new("ShaderNodeMixRGB")
    nt.links.new(math2("MULTIPLY", steep, behind), mix.inputs["Fac"])
    nt.links.new(_sand(nt, tc), mix.inputs[1])
    nt.links.new(_rock(nt, tc), mix.inputs[2])
    nt.links.new(mix.outputs[0], b.inputs["Base Color"])
    return m


def rug(name, c1, c2, c3, cell=0.30):
    """A woven stepped-diamond rug."""
    if name in _mats:
        return _mats[name]
    m, nt, b, tc = _base(name, 0.95)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])

    def op(kind, a, q=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = kind
        for i, val in enumerate((a, q)):
            if val is None:
                continue
            if isinstance(val, (int, float)):
                n.inputs[i].default_value = val
            else:
                nt.links.new(val, n.inputs[i])
        return n.outputs[0]

    def tri(o):
        stepped = op("SNAP", o, cell / 10)
        return op("PINGPONG", stepped, cell / 2)
    d = op("DIVIDE", op("ADD", tri(sep.outputs["X"]), tri(sep.outputs["Y"])), cell)
    col = _ramp(nt, d, [(0.0, c3), (0.22, c3), (0.23, c1), (0.48, c1), (0.49, c2), (0.74, c2), (0.75, c3)])
    weave = _ramp(nt, _noise(nt, _map(nt, tc, (1, 4, 1)), 90, 2), [(0.3, "#a9a39a"), (0.7, "#ffffff")])
    nt.links.new(_mul(nt, col, weave, .8), b.inputs["Base Color"])
    return m


def glow(name, color, strength):
    return mat(name, color, rough=0.8, emit=color, emit_strength=strength)
