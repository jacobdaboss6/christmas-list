"""Outdoor, home, tech and gift card products. The SunShade is built with the truck in place.py."""
import math

import numpy as np
from PIL import Image

from lib import *  # noqa: F401,F403


def campfire():
    """Happy Caveman Campfire: a twisted glowing column on folding sheet-metal legs."""
    z = mat("cave_zinc", "#9aa3aa", .85, .42)
    dark = mat("cave_dark", "#2b2d30", .7, .5)
    glow = mat("cave_glow", "#5a0f08", 0, .6, emit="#ff3a1a", emit_strength=2.2)
    parts, n, rows = [], 48, 56
    H0, H1, rad = .315, .915, .0385
    v, f = [], []
    for j in range(rows + 1):
        t = j / rows
        for i in range(n):
            a = 2 * math.pi * i / n
            r = rad * (1 + .085 * math.cos(4 * a - t * 8.4))
            v.append((r * math.cos(a), r * math.sin(a), H0 + (H1 - H0) * t))
    for j in range(rows):
        for i in range(n):
            f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    col = mesh_obj("column", v, f, glow, angle=80)

    ramp = Image.new("RGB", (64, 256))
    px = ramp.load()
    for y in range(256):
        t = 1 - y / 255
        for x in range(64):
            s = .5 + .5 * math.cos((x / 64) * 8 * math.pi - t * 8.4)
            k = (.62 + .38 * s) * (.72 + .28 * math.sin(min(1, t * 1.6) * math.pi / 2)) * (1 if t < .9 else 1 - (t - .9) * 3)
            px[x, y] = (int(255 * min(1, k * 1.05)), int(84 * k ** 2.2), int(34 * k ** 2.6))
    path = save(ramp, "cave_ramp")
    nt = glow.node_tree
    b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED")
    tn = nt.nodes.new("ShaderNodeTexImage")
    tn.image = bpy.data.images.load(path, check_existing=True)
    nt.links.new(tn.outputs["Color"], b.inputs["Emission Color"])
    layer = col.data.uv_layers.new(name="UVMap")
    for p in col.data.polygons:
        seam = any(col.data.loops[k].vertex_index % n == 0 for k in p.loop_indices) and \
            any(col.data.loops[k].vertex_index % n == n - 1 for k in p.loop_indices)
        for k in p.loop_indices:
            vi = col.data.loops[k].vertex_index
            u = (vi % n) / n
            layer.data[k].uv = (1.0 if seam and vi % n == 0 else u, (vi // n) / rows)
    parts.append(col)
    parts.append(lathe("top", [(rad * .80, H1 - .002), (rad * 1.07, H1), (rad * 1.07, H1 + .004), (rad * .8, H1 + .004)],
                       dark, 40))
    parts.append(cyl("cap", rad * .86, .003, (0, 0, H1 - .004), dark, 40))
    parts.append(cyl("burner", .030, .030, (0, 0, .288), dark, 40, .002))
    sq = lambda s, zz: [(x, y, zz) for x, y in rrect(s, s, .004, 3)]
    parts.append(loft("post", [sq(.054, .105), sq(.054, .300), sq(.050, .300), sq(.050, .110)], z, cap=False, angle=30))
    for side in range(4):
        for zz in (.150, .185, .220, .255, .280):
            for x in ((-.013, .013) if zz > .2 else (0,)):
                h = cyl("hole", .0038, .0006, (x, -.0272, zz), mat("cave_hole", "#050505", rough=1), 16, rot=(90, 0, 0))
                parts.append(move(h, rot=(0, 0, 90 * side)))
    for a in (20, 140, 260):
        leg = [box("leg", (.300, .034, .003), (0, 0, 0), z, .0008, 2), box("l1", (.300, .003, .018), (0, .0155, -.0085), z),
               box("l2", (.300, .003, .018), (0, -.0155, -.0085), z),
               box("pad", (.030, .036, .004), (.148, 0, -.018), dark, .001, 2)]
        for i in range(4):
            leg.append(cyl("lh", .0050, .0005, (-.07 + i * .05, 0, .0015), mat("cave_hole", "#050505"), 16))
        move_all(leg, loc=(.158, 0, 0))
        move_all(leg, rot=(0, 20, 0))
        move_all(leg, loc=(.012, 0, .128))
        parts += move_all(leg, rot=(0, 0, a))
    parts.append(cyl("valve", .009, .030, (-.027, 0, .140), mat("brass2", "#b8923f", 1, .3), 20, .001, rot=(0, -90, 0)))
    parts.append(tube("yellow", [(-.02, -.02, .112), (-.015, -.05, .07), (.015, -.06, .035), (.045, -.035, .05),
                                 (.03, -.01, .10)], .0028, mat("cave_yellow", "#e3b21c", rough=.5), 8, smooth=6))
    hose = [(-.055, 0, .140), (-.100, .010, .125), (-.170, .030, .060), (-.260, .060, .012), (-.40, .12, .0075),
            (-.54, .10, .0075), (-.68, .19, .0075), (-.80, .30, .0075)]
    parts.append(tube("hose", hose, .0068, mat("hose_black", "#131415", rough=.7), 10, smooth=6))
    low = min((o.matrix_world @ q.co).z for o in parts for q in o.data.vertices)
    return move_all(parts, loc=(0, 0, -low))


def paper_tex(name, size=512, seed=12):
    """Crumpled Japanese paper: long fibres and soft creases."""
    rng = np.random.default_rng(seed)
    h = np.zeros((size, size))
    yy, xx = np.mgrid[0:size, 0:size] / size
    for _ in range(26):
        a, o = rng.uniform(0, math.pi), rng.uniform(-.2, 1.2)
        d = np.abs(xx * math.cos(a) + yy * math.sin(a) - o + .03 * np.sin(xx * rng.uniform(3, 9) + yy * 5))
        h += np.exp(-d * rng.uniform(45, 110)) * rng.uniform(-1, 1)
    h += blur_array(rng.standard_normal((size, size)), 5) * 3.2 + blur_array(rng.standard_normal((size, size)), 1.4) * .5
    h = (h - h.min()) / (h.max() - h.min())
    v = (0.80 + 0.20 * h)[..., None] * np.array([255, 244, 222])
    return save(Image.fromarray(np.clip(v, 0, 255).astype("uint8")), name)


def shade_lamp():
    """Paul Cocksedge Shade: a paper cone hanging on three fine wires. Hangs down from z=height."""
    tex = paper_tex("washi")
    m = mat("washi", "#f6ead2", rough=.9, image=tex, double=True, emit="#ffdca0", emit_strength=.62)
    nt = m.node_tree
    b = next(q for q in nt.nodes if q.type == "BSDF_PRINCIPLED")
    img = next(q for q in nt.nodes if q.type == "TEX_IMAGE")
    nt.links.new(img.outputs["Color"], b.inputs["Emission Color"])
    R, r, H, n, rows = .140, .073, .226, 72, 14
    rng = np.random.default_rng(4)
    ph = rng.uniform(0, 6.28, 6)
    v, f = [], []
    for j in range(rows + 1):
        t = j / rows
        for i in range(n + 1):
            a = 2 * math.pi * i / n
            rr = R + (r - R) * t
            w = .0011 * math.sin(math.pi * t) * (math.sin(7 * a + ph[0] + 4 * t) + math.sin(13 * a + ph[1] - 6 * t))
            v.append(((rr + w) * math.cos(a), (rr + w) * math.sin(a), H * t))
    for j in range(rows):
        for i in range(n):
            q = j * (n + 1) + i
            f.append((q, q + 1, q + n + 2, q + n + 1))
    cone = mesh_obj("cone", v, f, m, angle=80)
    layer = cone.data.uv_layers.new(name="UVMap")
    for lp in cone.data.loops:
        layer.data[lp.index].uv = ((lp.vertex_index % (n + 1)) / n * 2, (lp.vertex_index // (n + 1)) / rows)
    weld(cone, 1e-5)
    edge = mat("shade_edge", "#d9c39a", rough=.7)
    parts = [cone]
    for rr, zz in ((R, 0), (r, H)):
        parts.append(tube("hoop", [(rr * math.cos(a), rr * math.sin(a), zz)
                                   for a in np.linspace(0, 2 * math.pi, 64, endpoint=False)], .0009, edge, 8, closed=True))
    wire = mat("wire", "#8f8f8c", 1, .4)
    for k in range(3):
        a = math.radians(30 + 120 * k)
        parts.append(tube("wire", [(r * math.cos(a), r * math.sin(a), H), (.004 * math.cos(a), .004 * math.sin(a), H + .33)],
                          .00035, wire, 6))
    parts.append(cyl("mount", .020, .008, (0, 0, H + .330), mat("mount", "#e8e4da", rough=.6), 36, .002))
    parts.append(cyl("led", .026, .006, (0, 0, .004), mat("led_body", "#d8d4ca", .3, .4), 36, .0015))
    parts.append(cyl("ledface", .021, .0008, (0, 0, .0102), mat("led_face", "#fff2d4", emit="#ffe2ae", emit_strength=9), 32))
    for k in range(3):
        a = math.radians(90 + 120 * k)
        parts.append(tube("stay", [(.022 * math.cos(a), .022 * math.sin(a), .007), (R * math.cos(a), R * math.sin(a), 0)],
                          .0005, wire, 6))
    return parts


def ssd():
    """Samsung P7: leather-grained black shell with a USB-C port, status bar and its cable."""
    W, D, T = .088, .074, .0118
    grain = mat("ssd_shell", "#1b1c1e", .1, .56, normal=noise_normal("leather_n", 256, .28, .55, 21), normal_strength=.55)
    prof = [(y, z) for y, z in rrect(D, T, .0056, 8)]
    body = loft("body", [[(x, y * k, z * k2 + T / 2) for y, z in prof] for x, k, k2 in
                         ((-W / 2, .975, .84), (-W / 2 + .0006, .992, .95), (-W / 2 + .0016, 1, 1), (W / 2 - .0016, 1, 1),
                          (W / 2 - .0006, .992, .95), (W / 2, .975, .84))], grain, angle=50)
    uv_plane(body, bounds=(0, 0, .022, .022))
    grey = mat("ssd_print", "#9c9ea1", .5, .4)
    parts = [body, text("logo", "SAMSUNG", .0082, grey, .0002, loc=(W / 2 - .0195, -D / 2 + .0125, T + .00005),
                        font="/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
             box("bar", (.0011, .0125, .0004), (-W / 2 + .0105, D / 2 - .0150, T), mat("ssd_bar", "#c4c8cc", .6, .3,
                                                                                    emit="#8fb4d8", emit_strength=.5), .0002)]
    port = extrude("port", rrect(.0092, .0034, .0017, 8), .0008, mat("port", "#030304", rough=.6))
    move(port, rot=(90, 0, 90))
    parts.append(move(port, (-W / 2 - .0002, -.004, T / 2)))
    plug, cable = mat("plug", "#1a1b1d", rough=.5), mat("cable", "#141517", rough=.75)
    c = [poly_plug(plug, (-.070, -.004, T / 2), 0)]
    path = [(-.081, -.004, T / 2), (-.094, -.004, .0040), (-.108, .006, .0021), (-.112, .034, .0021), (-.090, .058, .0021),
            (-.052, .062, .0021), (-.030, .072, .0021)]
    c.append(tube("cable", path, .0019, cable, 10, smooth=6))
    c.append(poly_plug(plug, (-.018, .0775, .0034), 24))
    tip = extrude("tip", rrect(.0083, .0025, .00125, 6), .0062, steel("satin"), .0002)
    move(tip, rot=(90, 0, 90))
    c.append(move(tip, (-.008, .0820, .0034), (0, 0, 24)))
    return parts + c


def poly_plug(m, loc, ang):
    p = extrude("plug", rrect(.0118, .0062, .0030, 6), .0225, m, .0008)
    move(p, rot=(90, 0, 90))
    move(p, (-.01125, 0, 0))
    return move(p, loc, (0, 0, ang))


def gift_card():
    """Amazon gift card, using the artwork the list page already draws. Leans back on a fold-out stand."""
    def draw(d, w, h):
        for x in range(w):
            t = x / w
            d.line((x, 0, x, h), fill=tuple(int(a + (b - a) * t) for a, b in zip((35, 47, 62), (55, 71, 90))) + (255,))
        d.text((w / 2, h * .40), "amazon", font=font(150, True), fill=(255, 255, 255, 255), anchor="mm")
        d.arc((w / 2 - 170, h * .34, w / 2 + 170, h * .62), 25, 155, fill=(255, 153, 0, 255), width=13)
        d.text((w / 2, h * .78), "Gift Card", font=font(64), fill=(232, 235, 238, 255), anchor="mm")
    W, H = .0856, .0540
    face = mat("card_face", rough=.32, coat=.4, image=label("gift_card", (1024, 646), draw))
    c = extrude("card", rrect(W, H, .0032, 8), .00076, face)
    uv_plane(c)
    move(c, (0, H / 2, 0))
    move(c, rot=(74, 0, 0))
    back = box("stand", (.020, .0006, .034), (0, .0180, .0165), mat("card_stand", "#e6dfcf", rough=.8), rot=(22, 0, 0))
    parts = [c, back]
    low = min((o.matrix_world @ q.co).z for o in parts for q in o.data.vertices)
    return move_all(parts, loc=(0, 0, -low))


BUILD = {
    "happy-caveman-campfire": campfire,
    "cocksedge-shade-mini": shade_lamp,
    "samsung-p7-1tb": ssd,
    "amazon-gift-card": gift_card,
}
