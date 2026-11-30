"""Shared modelling helpers for the 3D world.

Units are metres and Z is up. Every product is built at real size, sitting on z=0.
"""
import math
import os

import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PHOTOS = os.path.join(ROOT, "images")
WORK = os.environ.get("WORLD_WORK", os.path.join(ROOT, ".world-work"))
TEX = os.path.join(WORK, "tex")
os.makedirs(TEX, exist_ok=True)

MM = 0.001
_mats = {}


# ---------------------------------------------------------------- scene

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _mats.clear()
    sc = bpy.context.scene
    sc.unit_settings.system = "METRIC"
    return sc


def use_gpu(samples=64):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    try:
        prefs.compute_device_type = "METAL"
        prefs.get_devices()
        for d in prefs.devices:
            d.use = d.type == "METAL"
        sc.cycles.device = "GPU"
    except Exception:
        sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    return sc


# ---------------------------------------------------------------- materials

def lin(c):
    """'#rrggbb' to linear RGB."""
    if not isinstance(c, str):
        return tuple(c)
    c = c.lstrip("#")
    out = []
    for i in (0, 2, 4):
        v = int(c[i:i + 2], 16) / 255
        out.append(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return tuple(out)


def mat(name, color="#888888", metal=0.0, rough=0.5, alpha=1.0, emit=None, emit_strength=1.0,
        image=None, double=False, clip=False, coat=0.0, normal=None, normal_strength=1.0):
    if name in _mats:
        return _mats[name]
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree
    b = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if b is None:
        nt.nodes.clear()
        b = nt.nodes.new("ShaderNodeBsdfPrincipled")
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(b.outputs["BSDF"], o.inputs["Surface"])
    b.inputs["Base Color"].default_value = (*lin(color), 1)
    b.inputs["Metallic"].default_value = metal
    b.inputs["Roughness"].default_value = rough
    b.inputs["Alpha"].default_value = alpha
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.08
    if emit:
        b.inputs["Emission Color"].default_value = (*lin(emit), 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    if image:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(image, check_existing=True)
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
        if alpha < 1 or clip:
            if clip:
                gt = nt.nodes.new("ShaderNodeMath")
                gt.operation = "GREATER_THAN"
                gt.inputs[1].default_value = 0.5
                nt.links.new(t.outputs["Alpha"], gt.inputs[0])
                nt.links.new(gt.outputs[0], b.inputs["Alpha"])
            else:
                nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if normal:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(normal, check_existing=True)
        t.image.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = normal_strength
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    m.use_backface_culling = not double
    if alpha < 1 and not clip:
        try:
            m.surface_render_method = "BLENDED"
        except (AttributeError, TypeError):
            pass
    _mats[name] = m
    return m


def steel(kind="brushed"):
    return {
        "polished": lambda: mat("steel_polished", "#d3d6d8", 1, 0.09),
        "satin": lambda: mat("steel_satin", "#c6c8c8", 1, 0.26),
        "brushed": lambda: mat("steel_brushed", "#bcbdbc", 1, 0.36),
        "dark": lambda: mat("steel_dark", "#4b4d50", 1, 0.42),
    }[kind]()


# ---------------------------------------------------------------- objects

def link(o):
    if o.name not in bpy.context.scene.collection.objects:
        bpy.context.scene.collection.objects.link(o)
    return o


def mesh_obj(name, verts, faces, material=None, smooth=True, angle=35):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    o = link(bpy.data.objects.new(name, me))
    if material:
        me.materials.append(material)
    if smooth:
        shade(o, angle)
    return o


def active(o):
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def shade(o, angle=35):
    active(o)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
    return o


def apply(o):
    """Bake an object's modifiers and transform into its mesh."""
    active(o)
    if o.type in {"CURVE", "FONT"}:
        bpy.ops.object.convert(target="MESH")
        o = bpy.context.object
    for m in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return o


def normals(o):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    face_out(bm)
    bm.to_mesh(o.data)
    bm.free()
    return o


def face_out(bm):
    """Point faces outward. A sealed shape with negative volume is inside out, so flip it."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.faces and all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)


def bevel(o, width, segs=2, angle=30):
    m = o.modifiers.new("bevel", "BEVEL")
    m.width = width
    m.segments = segs
    m.limit_method = "ANGLE"
    m.angle_limit = math.radians(angle)
    m.harden_normals = False
    return o


def solidify(o, t, offset=0.0):
    m = o.modifiers.new("solid", "SOLIDIFY")
    m.thickness = t
    m.offset = offset
    return o


def subsurf(o, levels=2):
    m = o.modifiers.new("sub", "SUBSURF")
    m.levels = levels
    m.render_levels = levels
    return o


def boolean(o, cutter, op="DIFFERENCE"):
    """Cut `cutter` out of `o`, then remove the cutter."""
    apply(o)
    apply(cutter)
    m = o.modifiers.new("bool", "BOOLEAN")
    m.operation = op
    m.solver = "EXACT"
    m.object = cutter
    active(o)
    bpy.ops.object.modifier_apply(modifier=m.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
    return o


def move(o, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0):
    """Transform an object in world space. Rotation is in degrees, XYZ order."""
    s = (scale,) * 3 if not hasattr(scale, "__len__") else scale
    r = [math.radians(a) for a in rot]
    m = (Matrix.Translation(loc) @ Matrix.Rotation(r[2], 4, "Z") @ Matrix.Rotation(r[1], 4, "Y")
         @ Matrix.Rotation(r[0], 4, "X") @ Matrix.Diagonal((*s, 1)))
    o.matrix_world = m @ o.matrix_world
    bpy.context.view_layer.update()
    return o


def move_all(objs, **kw):
    for o in objs:
        move(o, **kw)
    return objs


def join(objs, name):
    objs = [apply(o) for o in objs if o]
    for o in objs:  # Joining drops UVs when the first part has none, so give every part a layer.
        uv = o.data.uv_layers
        if not uv:
            uv.new(name="UVMap")
        else:
            uv[0].name = "UVMap"
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    if len(objs) > 1:
        bpy.ops.object.join()
    o = bpy.context.object
    o.name = name
    o.data.name = name
    return o


# ---------------------------------------------------------------- shapes

def box(name, size, loc=(0, 0, 0), material=None, r=0.0, segs=3, rot=(0, 0, 0)):
    """A box centred on loc, with rounded edges of radius r."""
    x, y, z = (s / 2 for s in size)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z),
         (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    o = mesh_obj(name, v, f, material, smooth=False)
    if r:
        bevel(o, min(r, min(size) * 0.49), segs)
        apply(o)
        shade(o, 40)
    return move(o, loc, rot)


def cyl(name, r, h, loc=(0, 0, 0), material=None, segs=40, edge=0.0, r2=None, rot=(0, 0, 0), esegs=2):
    """A cylinder or cone standing on loc."""
    r2 = r if r2 is None else r2
    e = min(edge, h * 0.49, r * 0.9, r2 * 0.9 if r2 else edge)
    prof = [(0, 0)]
    if e:
        for i in range(esegs + 1):
            a = math.pi / 2 * i / esegs
            prof.append((r - e + e * math.sin(a), e - e * math.cos(a)))
        for i in range(esegs + 1):
            a = math.pi / 2 * i / esegs
            prof.append((r2 - e + e * math.cos(a), h - e + e * math.sin(a)))
    else:
        prof += [(r, 0), (r2, h)]
    prof.append((0, h))
    return move(lathe(name, prof, material, segs), loc, rot)


def lathe(name, profile, material=None, segs=48, angle=32, arc=360, start=0):
    """Spin (radius, z) points around Z. Points on the axis become a single vertex."""
    full = abs(arc - 360) < 1e-6
    cols = segs if full else segs + 1
    verts, rows = [], []
    for r, z in profile:
        if abs(r) < 1e-7 and full:
            rows.append([len(verts)] * cols)
            verts.append((0, 0, z))
        else:
            row = []
            for i in range(cols):
                a = math.radians(start + arc * i / segs)
                row.append(len(verts))
                verts.append((r * math.cos(a), r * math.sin(a), z))
            rows.append(row)
    faces = []
    for a, b in zip(rows, rows[1:]):
        for i in range(segs):
            j = (i + 1) % cols if full else i + 1
            f = []
            for v in (a[i], a[j], b[j], b[i]):
                if v not in f:
                    f.append(v)
            if len(f) >= 3:
                faces.append(f)
    if inward(profile):
        faces = [tuple(reversed(f)) for f in faces]
    return shade(mesh_obj(name, verts, faces, material, smooth=False), angle)


def inward(profile):
    """Would these lathe faces point inward? Blender guesses wrong on thin open shapes, so work it out.

    Faces point out when the profile runs anticlockwise: up the outside and down the inside.
    """
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(profile, [*profile[1:], profile[0]])) / 2
    span = max(max(p[i] for p in profile) - min(p[i] for p in profile) for i in (0, 1))
    if abs(area) > span * span * 1e-4:
        return area < 0
    rise, reach = profile[-1][1] - profile[0][1], profile[-1][0] - profile[0][0]
    return rise < 0 if abs(rise) > abs(reach) else reach > 0  # straight walls face out, flat discs face up


def arc_pts(cx, cy, r, a0, a1, n=8):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def smooth_path(pts, n=8, closed=False):
    """Catmull-Rom curve through 2D or 3D points."""
    p = [Vector(q) for q in pts]
    out = []
    count = len(p) if closed else len(p) - 1
    for i in range(count):
        if closed:
            a, b, c, d = (p[(i + k) % len(p)] for k in (-1, 0, 1, 2))
        else:
            b, c = p[i], p[i + 1]
            a = p[i - 1] if i else b * 2 - c
            d = p[i + 2] if i + 2 < len(p) else c * 2 - b
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                              + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-1])
    return [tuple(v) for v in out]


def rrect(w, h, r, n=6, cx=0, cy=0):
    """Counter-clockwise rounded rectangle outline."""
    r = min(r, w / 2 - 1e-6, h / 2 - 1e-6)
    x, y = w / 2 - r, h / 2 - r
    out = []
    for sx, sy, a in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        out += arc_pts(cx + sx * x, cy + sy * y, r, a, a + 90, n)
    return out


def superellipse(rx, ry, n=2.6, segs=40):
    out = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        c, s = math.cos(a), math.sin(a)
        out.append((rx * math.copysign(abs(c) ** (2 / n), c), ry * math.copysign(abs(s) ** (2 / n), s)))
    return out


def extrude(name, outline, depth, material=None, edge=0.0, holes=(), segs=2, angle=35):
    """Fill a 2D outline in XY, with optional holes, and extrude it up from z=0."""
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    e = min(edge, depth * 0.49)
    cu.extrude = depth / 2 - e
    cu.bevel_depth = e
    cu.bevel_resolution = max(0, segs - 1)
    cu.offset = -e
    for pts in [outline, *holes]:
        sp = cu.splines.new("POLY")
        sp.points.add(len(pts) - 1)
        for p, q in zip(sp.points, pts):
            p.co = (q[0], q[1], 0, 1)
        sp.use_cyclic_u = True
    o = link(bpy.data.objects.new(name, cu))
    if material:
        cu.materials.append(material)
    o = apply(o)
    weld(o)
    shade(o, angle)
    return move(o, (0, 0, depth / 2))


def weld(o, d=1e-6):
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=d)
    face_out(bm)
    bm.to_mesh(o.data)
    bm.free()
    return o


def loft(name, rings, material=None, cap=True, closed=True, angle=40):
    """Skin a list of 3D rings that all have the same number of points."""
    n = len(rings[0])
    verts = [p for ring in rings for p in ring]
    faces = []
    for k in range(len(rings) - 1):
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            faces.append((k * n + i, k * n + j, (k + 1) * n + j, (k + 1) * n + i))
    if cap and closed:
        faces.append(tuple(reversed(range(n))))
        faces.append(tuple((len(rings) - 1) * n + i for i in range(n)))
    o = mesh_obj(name, verts, faces, material, smooth=False)
    if cap and closed:
        normals(o)
    return shade(o, angle)


def tube(name, pts, r, material=None, sides=10, closed=False, smooth=0, caps=True):
    """A round tube along 3D points. r can be one number or one per point."""
    if smooth:
        pts = smooth_path(pts, smooth, closed)
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = 1.0
    cu.bevel_resolution = max(0, sides // 4 - 1)
    cu.use_fill_caps = caps and not closed
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    rs = r if hasattr(r, "__len__") else [r] * len(pts)
    for p, q, rad in zip(sp.points, pts, rs):
        p.co = (*q, 1)
        p.radius = rad
    sp.use_cyclic_u = closed
    o = link(bpy.data.objects.new(name, cu))
    if material:
        cu.materials.append(material)
    o = apply(o)
    return shade(o, 50)


def ribbon(name, pts, width, thick, material=None, side=(1, 0, 0), smooth=6):
    """A flat strap that follows 3D points, as wide as `width` along `side`."""
    pts = smooth_path(pts, smooth) if smooth else pts
    s = Vector(side).normalized() * width / 2
    verts, faces = [], []
    for p in pts:
        p = Vector(p)
        verts += [p - s, p + s]
    for i in range(len(pts) - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    o = mesh_obj(name, verts, faces, material, angle=60)
    solidify(o, thick)
    return apply(o)


def text(name, s, size, material, depth=0.0002, font=None, loc=(0, 0, 0), rot=(0, 0, 0), align="CENTER"):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = s
    cu.size = size
    cu.extrude = depth / 2
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.resolution_u = 2
    if font and os.path.exists(font):
        cu.font = bpy.data.fonts.load(font, check_existing=True)
    cu.materials.append(material)
    o = apply(link(bpy.data.objects.new(name, cu)))
    return move(o, loc, rot)


# ---------------------------------------------------------------- UVs and decals

def uv_plane(o, axis_u=(1, 0, 0), axis_v=(0, 1, 0), bounds=None):
    """Project UVs along two axes, fitted to the mesh or to (u0, v0, u1, v1)."""
    me = o.data
    u, v = Vector(axis_u), Vector(axis_v)
    co = [(u.dot(x.co), v.dot(x.co)) for x in me.vertices]
    if bounds is None:
        us, vs = zip(*co)
        bounds = (min(us), min(vs), max(us), max(vs))
    u0, v0, u1, v1 = bounds
    layer = me.uv_layers.active or me.uv_layers.new(name="UVMap")
    for lp in me.loops:
        a, b = co[lp.vertex_index]
        layer.data[lp.index].uv = ((a - u0) / (u1 - u0), (b - v0) / (v1 - v0))
    return o


def quad(name, w, h, material, loc=(0, 0, 0), rot=(0, 0, 0)):
    """A flat textured rectangle in XY that faces +Z."""
    o = mesh_obj(name, [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (w / 2, h / 2, 0), (-w / 2, h / 2, 0)],
                 [(0, 1, 2, 3)], material, smooth=False)
    uv_plane(o)
    return move(o, loc, rot)


def wrap_decal(name, r, width, height, material, z, center=-90, segs=16, r2=None):
    """A label curved around a vertical cylinder or cone, facing `center` degrees."""
    r2 = r if r2 is None else r2
    span = width / r
    verts, faces = [], []
    for i in range(segs + 1):
        a = math.radians(center) - span / 2 + span * i / segs
        verts.append((r * math.cos(a), r * math.sin(a), z - height / 2))
        verts.append((r2 * math.cos(a), r2 * math.sin(a), z + height / 2))
    for i in range(segs):
        faces.append((2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1))
    o = mesh_obj(name, verts, faces, material, angle=80)
    layer = o.data.uv_layers.new(name="UVMap")
    for lp in o.data.loops:
        k = lp.vertex_index
        layer.data[lp.index].uv = ((k // 2) / segs, k % 2)
    return o


def profile_decal(name, profile, z0, z1, width, material, center=-90, lift=0.00008, segs=16, rows=10):
    """A label that follows a lathe profile, for curved pots and cups. Profile must rise in z."""
    zs, rs = [p[1] for p in profile], [p[0] for p in profile]
    mid = float(np.interp((z0 + z1) / 2, zs, rs))
    span = width / mid
    verts, faces = [], []
    for j in range(rows + 1):
        z = z0 + (z1 - z0) * j / rows
        r = float(np.interp(z, zs, rs)) + lift
        for i in range(segs + 1):
            a = math.radians(center) - span / 2 + span * i / segs
            verts.append((r * math.cos(a), r * math.sin(a), z))
    n = segs + 1
    for j in range(rows):
        for i in range(segs):
            a = j * n + i
            faces.append((a, a + 1, a + n + 1, a + n))
    o = mesh_obj(name, verts, faces, material, angle=80)
    layer = o.data.uv_layers.new(name="UVMap")
    for lp in o.data.loops:
        k = lp.vertex_index
        layer.data[lp.index].uv = ((k % n) / segs, (k // n) / rows)
    return o


# ---------------------------------------------------------------- images

def font(size, bold=False, name=None):
    names = [name] if name else []
    names += ["/System/Library/Fonts/Supplemental/Arial Bold.ttf" if bold
              else "/System/Library/Fonts/Supplemental/Arial.ttf",
              "/System/Library/Fonts/Helvetica.ttc"]
    for n in names:
        if n and os.path.exists(n):
            return ImageFont.truetype(n, size)
    return ImageFont.load_default()


def photo(name):
    return Image.open(os.path.join(PHOTOS, name)).convert("RGB")


def save(img, name):
    p = os.path.join(TEX, name + ".png")
    img.save(p)
    return p


def crop(photo_name, box_px, out, size=None):
    im = photo(photo_name).crop(box_px)
    if size:
        im = im.resize(size, Image.LANCZOS)
    return save(im, out)


def key_out(im, key, lo=18, hi=60):
    """Turn a flat background colour transparent, with a soft edge."""
    a = np.asarray(im.convert("RGB")).astype(float)
    d = np.sqrt(((a - np.array(key)) ** 2).sum(-1))
    alpha = np.clip((d - lo) / (hi - lo), 0, 1)
    return Image.fromarray(np.dstack([a, alpha * 255]).astype("uint8"), "RGBA")


def saturated(im, lo=0.16, hi=0.42):
    """Keep only the coloured parts of a picture, such as paint on white china."""
    a = np.asarray(im.convert("RGB")).astype(float)
    sat = (a.max(-1) - a.min(-1)) / (a.max(-1) + 1)
    alpha = np.clip((sat - lo) / (hi - lo), 0, 1)
    return Image.fromarray(np.dstack([a, alpha * 255]).astype("uint8"), "RGBA")


def pill_mask(im, r=None):
    """Round the corners of a picture."""
    im = im.convert("RGBA")
    m = Image.new("L", (im.width * 4, im.height * 4), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, m.width - 1, m.height - 1), (r or min(im.size) / 2) * 4, fill=255)
    im.putalpha(m.resize(im.size, Image.LANCZOS))
    return im


def blur_array(a, sigma):
    """Gaussian blur for a 2D float array (Pillow cannot blur float images)."""
    r = int(sigma * 3) + 1
    x = np.arange(-r, r + 1)
    k = np.exp(-x ** 2 / (2 * sigma ** 2))
    k /= k.sum()
    p = np.pad(np.asarray(a, float), r, mode="edge")
    p = np.apply_along_axis(lambda m: np.convolve(m, k, "valid"), 0, p)
    return np.apply_along_axis(lambda m: np.convolve(m, k, "valid"), 1, p)


def label(out, size, draw, bg=(0, 0, 0, 0)):
    """Draw a label texture. `draw` receives (ImageDraw, width, height)."""
    im = Image.new("RGBA", size, bg)
    draw(ImageDraw.Draw(im), *size)
    return save(im, out)


def noise_normal(out, size=256, scale=2.0, strength=1.0, seed=1, stretch=(1, 1)):
    """A small tiling normal map for leather, canvas or cast textures."""
    rng = np.random.default_rng(seed)
    f = np.fft.fft2(rng.standard_normal((size, size)))
    fy, fx = np.meshgrid(np.fft.fftfreq(size) * stretch[1], np.fft.fftfreq(size) * stretch[0], indexing="ij")
    h = np.real(np.fft.ifft2(f * np.exp(-((fx ** 2 + fy ** 2) * (scale * 6) ** 2))))
    h = (h - h.mean()) / (h.std() + 1e-9) * strength
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / 2
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) / 2
    n = np.dstack([-dx, dy, np.ones_like(h)])
    n /= np.linalg.norm(n, axis=2, keepdims=True)
    return save(Image.fromarray(((n * 0.5 + 0.5) * 255).astype("uint8")), out)


# ---------------------------------------------------------------- preview

def preview(objs, path, res=520, az=-58, el=24, samples=48, zoom=1.0):
    """Render one product on a plain grey sweep, framed to fit."""
    sc = use_gpu(samples)
    sc.cycles.use_denoising = True
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    c, rad = (lo + hi) / 2, (hi - lo).length / 2
    extra = [box("pv_floor", (rad * 60, rad * 60, rad * 0.02), (c.x, c.y, lo.z - rad * 0.0101),
                 mat("pv_floor", "#8f8d88", rough=0.7))]
    w = bpy.data.worlds.new("pv")
    sc.world = w
    if w.node_tree is None:
        w.use_nodes = True
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.30, 0.31, 0.33, 1)
    bg.inputs[1].default_value = 1.0
    for d, size, power, col in (((-1.6, -1.2, 2.2), 1.8, 260, (1, 0.93, 0.84)),
                                ((2.2, -0.6, 1.2), 1.0, 90, (0.85, 0.92, 1)),
                                ((0.3, 2.2, 1.8), 1.8, 140, (1, 1, 1))):
        li = bpy.data.lights.new("pv", "AREA")
        li.size = size * rad
        li.energy = power * rad * rad
        li.color = col
        lo_ = link(bpy.data.objects.new("pv_light", li))
        lo_.location = c + Vector(d) * rad * 1.5
        lo_.rotation_euler = (c - lo_.location).to_track_quat("-Z", "Y").to_euler()
        extra.append(lo_)
    cam = bpy.data.cameras.new("pv")
    cam.lens = 70
    cam.clip_start = rad * 0.01
    cam.clip_end = rad * 200
    co = link(bpy.data.objects.new("pv_cam", cam))
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
    co.location = c + d * rad * 4.3 / zoom
    co.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.camera = co
    sc.render.resolution_x = sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = "AgX"
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    for o in [*extra, co]:
        bpy.data.objects.remove(o, do_unlink=True)


def tris(objs):
    n = 0
    for o in objs:
        o.data.calc_loop_triangles()
        n += len(o.data.loop_triangles)
    return n
