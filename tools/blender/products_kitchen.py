"""Kitchen products. Each builder returns a list of objects at real size."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from lib import *  # noqa: F401,F403


# ---------------------------------------------------------------- perforated steel

def perforated_mat(name, hole=0.56, tone=(196, 199, 200), rough=0.24, px=256):
    """Tiling hexagonal hole pattern. One tile is 2 pitches wide and sqrt(3) * 2 / 2 * 2 tall."""
    w, h = px * 2, int(round(px * math.sqrt(3)))
    ss = 2
    yy, xx = np.mgrid[0:h * ss, 0:w * ss] / (px * ss)
    d = np.full(xx.shape, 9.0)
    s3 = math.sqrt(3)
    for j in range(-1, 4):
        for i in range(-1, 4):
            cx = i + (0.5 if j % 2 else 0.0)
            cy = j * s3 / 2
            d = np.minimum(d, np.hypot(xx - cx, yy - cy))
    r = hole / 2
    alpha = np.clip((d - r) * px * ss / 2 + 0.5, 0, 1)
    ring = np.clip(1 - (d - r) / 0.09, 0, 1) * 0.28
    rgb = np.array(tone)[None, None] * (1 - ring)[..., None]
    rgb = np.where(d[..., None] < r, 26, rgb)
    im = Image.fromarray(np.dstack([rgb, alpha * 255]).astype("uint8"), "RGBA").resize((w, h), Image.LANCZOS)
    return mat(name, metal=1, rough=rough, image=save(im, name), clip=True, double=True)


def bowl_uv(o, profile, pitch):
    """UVs for a pattern punched into a flat disc and then drawn into a bowl."""
    s, table = 0.0, {}
    prev = profile[0]
    for p in profile:
        s += math.hypot(p[0] - prev[0], p[1] - prev[1])
        table[(round(p[0], 5), round(p[1], 5))] = s
        prev = p
    keys = np.array(list(table))
    vals = np.array(list(table.values()))
    me = o.data
    layer = me.uv_layers.active or me.uv_layers.new(name="UVMap")
    uv = []
    for v in me.vertices:
        r = math.hypot(v.co.x, v.co.y)
        k = ((keys - (r, v.co.z)) ** 2).sum(1).argmin()
        a = math.atan2(v.co.y, v.co.x)
        uv.append((vals[k] * math.cos(a) / (pitch * 2), vals[k] * math.sin(a) / (pitch * math.sqrt(3))))
    for lp in me.loops:
        layer.data[lp.index].uv = uv[lp.vertex_index]
    return o


def punched_band(name, point, cols, rows, hole, material):
    """A wall with real round holes in staggered rows. point(u, v) maps 0..1 onto the surface."""
    verts, faces, index = [], [], {}

    def vid(u, v):
        key = (round((u % 1.0) * 1e5) % 100000, round(v * 1e5))
        if key not in index:
            index[key] = len(verts)
            verts.append(point(u % 1.0, v))
        return index[key]

    for j in range(rows):
        for i in range(cols):
            u0 = (i + (0.5 if j % 2 else 0)) / cols
            du, v0, dv = 1 / cols, j / rows, 1 / rows
            edge = [(0, 0), (.5, 0), (1, 0), (1, .5), (1, 1), (.5, 1), (0, 1), (0, .5)]
            b = [vid(u0 + x * du, v0 + y * dv) for x, y in edge]
            c = Vector(point((u0 + du / 2) % 1.0, v0 + dv / 2))
            eu = (Vector(point((u0 + du * .51) % 1.0, v0 + dv / 2)) - c) / (du * 0.01)
            ev = (Vector(point((u0 + du / 2) % 1.0, v0 + dv * .51)) - c) / (dv * 0.01)
            h = []
            for k in range(16):
                a = math.radians(-135 + k * 22.5)
                h.append(vid(u0 + du / 2 + hole * math.cos(a) / eu.length,
                             v0 + dv / 2 + hole * math.sin(a) / ev.length))
            for k in range(8):
                k2 = (k + 1) % 8
                faces += [(b[k], b[k2], h[2 * k + 1]), (b[k], h[2 * k + 1], h[2 * k]),
                          (b[k2], h[(2 * k + 2) % 16], h[2 * k + 1])]
    o = mesh_obj(name, verts, faces, material, angle=50)
    # A single two-sided layer. The metal's real 0.8 mm thickness is too thin to see.
    weld(o, 1e-6)
    return shade(o, 50)


# ---------------------------------------------------------------- colanders and bowls

def rosle():
    """Roesle 16024: one-piece polished cone, about 24 cm, with flat wing grips."""
    m = steel("polished")
    sheet = mat("steel_sheet", "#d3d6d8", 1, 0.09, double=True)
    R, r, H = 0.120, 0.083, 0.112
    z0, z1 = 0.014, 0.050
    at = lambda z: r + (R - r) * (z - 0.010) / (H - 0.010)
    parts = [punched_band("holes", lambda u, v: (at(z0 + (z1 - z0) * v) * math.cos(2 * math.pi * u),
                                                 at(z0 + (z1 - z0) * v) * math.sin(2 * math.pi * u),
                                                 z0 + (z1 - z0) * v), 56, 5, 0.0017, sheet)]
    # Up the outside, out along the underside of the rim, back over its top, then down the inside.
    upper = [(at(z1), z1), (at(0.08), 0.08), (R, H - 0.002), (R + 0.001, H - 0.001), (R + 0.007, H - 0.0002),
             (R + 0.0078, H + 0.0008), (R + 0.007, H + 0.0018), (R + 0.0015, H + 0.0012),
             (R - 0.0005, H - 0.0005), (R - 0.0014, H - 0.004), (at(0.08) - 0.001, 0.08), (at(z1) - 0.0008, z1)]
    parts.append(lathe("wall", upper, m, 80))
    base = [(0, 0.0012)] + [(x, 0.0012) for x in (0.02, 0.04, 0.06, r - 0.012)]
    fillet = arc_pts(r - 0.010, 0.0112, 0.010, -90, -10, 6)
    disc = lathe("base", base, perforated_mat("rosle_base", 0.30, rough=0.12), 64)
    parts.append(bowl_uv(disc, base, 0.0095))
    parts.append(solid_shell("fillet", [(r - 0.012, 0.0012), *fillet, (at(z0), z0)], 0.0008, m, 64))
    for s in (1, -1):
        pts = [(0.108, -0.046), (0.128, -0.040), (0.150, -0.035), (0.163, -0.030)]
        pts += arc_pts(0.160, -0.018, 0.013, -70, 0, 5) + arc_pts(0.160, 0.018, 0.013, 0, 70, 5)
        pts += [(0.163, 0.030), (0.150, 0.035), (0.128, 0.040), (0.108, 0.046)]
        pts += [(0.1215 * math.cos(a), 0.1215 * math.sin(a)) for a in np.linspace(0.38, -0.38, 12)]
        g = extrude("grip", pts, 0.0012, m, edge=0.0004)
        apply(g)
        for v in g.data.vertices:
            v.co.z += H + 0.0008 - max(0, v.co.x - 0.150) ** 2 * 9
        parts.append(move(shade(g, 40), rot=(0, 0, 0 if s > 0 else 180)))
    ring = [(0.1335 + 0.0075 * math.cos(a), 0.0075 * math.sin(a), H + 0.001)
            for a in np.linspace(0, 2 * math.pi, 20, endpoint=False)]
    parts.append(move(tube("ring", ring, 0.0014, m, 8, closed=True), rot=(0, 0, 118)))
    return parts


def solid_shell(name, profile, t, material, segs=64):
    o = lathe(name, profile, material, segs, angle=60)
    solidify(o, t, 0)
    return shade(apply(o), 60)


def hemi(R, H, n=22, power=2.15, flat=0.0):
    """Bowl profile from the centre of the base out to the rim."""
    out = [(0.0, 0.0)]
    for i in range(1, n + 1):
        a = math.pi / 2 * i / n
        rr = math.sin(a) ** (2 / power)
        zz = 1 - math.cos(a) ** (2 / power)
        out.append((flat + (R - flat) * rr if flat else R * rr, H * zz))
    return out


def rsvp():
    """RSVP PUNCH-5: 5 qt fine-pierced bowl on a conical foot with two loop handles."""
    m, poly = steel("satin"), steel("polished")
    R, H, lift = 0.139, 0.112, 0.024
    prof = [(a, z + lift) for a, z in hemi(R, H)]
    b = lathe("bowl", prof, perforated_mat("rsvp_perf", 0.58), 72, angle=70)
    bowl_uv(b, prof, 0.0036)
    top = H + lift
    band = [(R - 0.0012, top - 0.010), (R + 0.0012, top - 0.010), (R + 0.0015, top), (R - 0.0008, top)]
    roll = arc_pts(R + 0.0030, top, 0.0032, 0, 360, 12)
    parts = [b, lathe("rim", band, m, 72), lathe("roll", roll, m, 96, angle=60)]
    foot = [(0.056, lift + 0.011), (0.058, lift + 0.004), (0.063, 0.010), (0.072, 0.003), (0.0745, 0.0012),
            (0.0742, 0), (0.0715, 0.0008), (0.062, 0.0075), (0.0565, lift), (0.054, lift + 0.010)]
    parts.append(lathe("foot", foot, poly, 72))
    for s in (1, -1):
        x = R + 0.001
        p = [(x - 0.004, -0.036, 0.117), (x + 0.010, -0.036, 0.128), (x + 0.028, -0.034, 0.129),
             (x + 0.036, -0.027, 0.129), (x + 0.0375, 0, 0.129), (x + 0.036, 0.027, 0.129),
             (x + 0.028, 0.034, 0.129), (x + 0.010, 0.036, 0.128), (x - 0.004, 0.036, 0.117)]
        parts.append(move(tube("handle", p, 0.0026, m, 12, smooth=4), rot=(0, 0, 0 if s > 0 else 180)))
        for y in (-0.036, 0.036):
            tab = box("tab", (0.0016, 0.011, 0.020), (R - 0.0015, y, 0.110), m, 0.0006, 2, rot=(0, 12, 0))
            parts.append(move(tab, rot=(0, 0, 0 if s > 0 else 180)))
    return parts


def yanagi():
    """Sori Yanagi 16 cm mixing bowl with its punched strainer nested inside."""
    out, rim_m = steel("brushed"), steel("satin")
    R, H = 0.080, 0.078
    outer = hemi(R, H, 22, 2.25)
    lip = [(R + 0.0005, H + 0.0001), (R + 0.0085, H + 0.0003), (R + 0.0095, H + 0.0009),
           (R + 0.0085, H + 0.0015), (R + 0.0010, H + 0.0012)]
    inner = [(max(0, a - 0.001), z + 0.001) for a, z in reversed(outer[:-1])]
    parts = [lathe("bowl", outer + lip + [(R - 0.001, H - 0.002)] + inner, out, 80, angle=50)]
    r2, h2 = 0.0765, 0.070
    prof = [(a, z + 0.007) for a, z in hemi(r2, h2, 20, 2.25)]
    s = lathe("strainer", prof, perforated_mat("yanagi_perf", 0.60, (186, 189, 189)), 72, angle=70)
    bowl_uv(s, prof, 0.0031)
    z = h2 + 0.007
    band = [(r2 + 0.0006, z), (r2 + 0.0014, z + 0.0014), (R + 0.0015, H + 0.0016), (R + 0.0088, H + 0.0017),
            (R + 0.0096, H + 0.0022), (R + 0.0088, H + 0.0027), (R + 0.0012, H + 0.0026), (r2, z + 0.0024), (r2, z)]
    parts += [s, lathe("strainer_rim", band, rim_m, 80)]
    return parts


# ---------------------------------------------------------------- spoons

def spoon(L, bl, bw, depth, material, rise=0.020, tail=0.0085):
    """A sauce spoon running along +X. The rim of the bowl is level and the handle has a soft S curve."""
    nx, ny = 56, 12
    verts, faces = [], []
    for i in range(nx + 1):
        t = i / nx
        x = L * (0.55 * t + 0.45 * (1 - math.cos(math.pi * t)) / 2)  # more rows at both ends
        if x < bl:
            q = x / bl
            hw = bw / 2 * (max(0.0, 1 - abs(2 * q ** 0.90 - 1) ** 2.25)) ** 0.5
            neck = max(0.0, (q - 0.80) / 0.20)
            hw = max(hw, 0.0046 * neck ** 0.6)
            dp = depth * math.sin(math.pi * min(1, q ** 0.82)) ** 0.75
            zc = 0.0
        else:
            q = (x - bl) / (L - bl)
            hw = 0.0046 + (tail - 0.0046) * (q ** 1.25)
            if q > 0.955:
                hw *= math.sqrt(max(0.0, 1 - ((q - 0.955) / 0.045) ** 2)) * 0.995 + 0.005
            dp = -0.0011 * min(1, q * 6)
            zc = rise * (math.sin(min(1.0, q * 1.28) * math.pi / 2) ** 1.35) - 0.011 * max(0, q - 0.55) ** 1.4
        for j in range(ny + 1):
            s = j / ny * 2 - 1
            verts.append((x, hw * s, zc - dp * (1 - abs(s) ** 2.3)))
    for i in range(nx):
        for j in range(ny):
            a = i * (ny + 1) + j
            faces.append((a, a + ny + 1, a + ny + 2, a + 1))
    o = mesh_obj("spoon", verts, faces, material, angle=70)
    weld(o, 2e-5)
    solidify(o, 0.0018, 0)
    bevel(o, 0.0005, 2, 50)
    apply(o)
    shade(o, 60)
    return move(o, (0, 0, depth + 0.0010))


def jbprince():
    """JB Prince Kunz spoons, 9 and 7.5 inches, on their open canvas roll."""
    m = steel("polished")
    white = mat("roll_canvas", "#d9d4c8", rough=0.95,
                normal=noise_normal("roll_n", 256, 0.35, 0.5, 4, (1, 2.4)), normal_strength=0.5)
    black = mat("roll_black", "#17181c", rough=0.92)
    rng = random.Random(3)
    bumps = [(rng.uniform(-.16, -.03), rng.uniform(-.05, .05), rng.uniform(.018, .035), rng.uniform(.003, .009))
             for _ in range(9)]

    def sheet(name, x0, x1, hw, z, material, wav):
        nx, ny, v, f = 34, 15, [], []
        for i in range(nx + 1):
            for j in range(ny + 1):
                x, y = x0 + (x1 - x0) * i / nx, -hw + 2 * hw * j / ny
                h = z + wav * (math.sin(x * 46 + y * 18) * .5 + math.sin(y * 58 - x * 21) * .5 + 1)
                if wav > 0.001:
                    h += sum(a * math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / s ** 2) for cx, cy, s, a in bumps)
                v.append((x, y, h))
        for i in range(nx):
            for j in range(ny):
                a = i * (ny + 1) + j
                f.append((a, a + ny + 1, a + ny + 2, a + 1))
        o = mesh_obj(name, v, f, material, angle=80)
        uv_plane(o, bounds=(0, 0, 0.03, 0.03))
        solidify(o, 0.0014, 1)
        bevel(o, 0.0005, 2)
        return apply(o)

    parts = [sheet("liner", -0.185, 0.185, 0.066, 0.0, black, 0.0004),
             sheet("canvas", -0.183, 0.006, 0.064, 0.0016, white, 0.0013),
             sheet("pocket", 0.000, 0.183, 0.0635, 0.0016, black, 0.0005)]
    for pts in ([(0.06, 0.064, .002), (0.10, 0.088, .004), (0.13, 0.092, .002), (0.155, 0.110, .002)],
                [(-0.01, -0.064, .002), (-0.035, -0.082, .003), (-0.06, -0.085, .002), (-0.082, -0.103, .002)]):
        parts.append(ribbon("tie", pts, 0.013, 0.0012, black, (0.6, -0.8, 0)))
    parts.append(move(spoon(0.2286, 0.086, 0.054, 0.0115, m, 0.019), (-0.060, -0.052, 0.0055), (0, 0, 14)))
    parts.append(move(spoon(0.1905, 0.070, 0.044, 0.0095, m, 0.016), (-0.012, 0.043, 0.0065), (0, 0, -24)))
    return parts


def loeff():
    """Loeff & Lee: two matching 9 inch spoons, one resting across the other."""
    m = mat("spoon_mirror", "#cfd2d4", 1, 0.06)
    a = spoon(0.2286, 0.084, 0.051, 0.0125, m, 0.023)
    b = spoon(0.2286, 0.084, 0.051, 0.0125, m, 0.023)
    move(a, (-0.114, -0.024, 0), (0, 0, 5))
    move(b, (-0.110, 0.034, 0), (0, 0, -7))
    return [a, b]


# ---------------------------------------------------------------- grinders

def grinder(label_img, salt, seed):
    m, poly = mat("grinder_steel", "#dedcd8", 1, 0.27), mat("grinder_cap", "#e2e0dc", 1, 0.18)
    k = 0.172 / 518
    R = 33.5 * k
    parts = [lathe("base", [(0, 0), (40 * k, 0), (42 * k, 2 * k), (42 * k, 113 * k), (40.5 * k, 116 * k),
                            (36 * k, 117 * k), (36 * k, 123 * k), (R, 124 * k), (R, 173 * k), (R - .001, 175 * k),
                            (0, 175 * k)], m, 56),
             lathe("collar", [(36.4 * k, 117 * k), (37.6 * k, 118 * k), (37.6 * k, 122 * k), (36.4 * k, 123 * k)],
                   poly, 56),
             lathe("body", [(0, 224 * k), (R - .001, 224 * k), (R, 226 * k), (R, 433 * k), (R - .0012, 436 * k),
                            (25 * k, 437 * k), (24 * k, 438 * k), (24 * k, 497 * k), (0, 497 * k)], m, 56),
             lathe("cap", [(0, 496 * k), (26.5 * k, 496 * k), (28.5 * k, 499 * k), (28.5 * k, 508 * k),
                           (27 * k, 513 * k), (20 * k, 517 * k), (0, 518 * k)], poly, 56),
             lathe("window", [(R - .0007, 174 * k), (R - .0007, 225 * k)],
                   mat("acrylic", "#f5efe6", 0, 0.05, alpha=0.16), 40)]
    rng = random.Random(seed)
    v, f = [], []
    for _ in range(64):
        a, d = rng.uniform(0, 2 * math.pi), (R - .0026) * math.sqrt(rng.uniform(.25, 1))
        c = Vector((d * math.cos(a), d * math.sin(a), rng.uniform(178, 216) * k))
        s = rng.uniform(.0014, .0026)
        base = len(v)
        for p in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
            v.append(c + Vector(p) * s * rng.uniform(.6, 1.2) + Vector([rng.uniform(-.3, .3) * s for _ in range(3)]))
        f += [tuple(base + q for q in t) for t in
              ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
    parts.append(mesh_obj("salt", v, f, mat("salt_" + str(seed), salt, rough=0.32), smooth=False))
    lm = mat("ff_label_" + str(seed), rough=0.5, alpha=0.99, image=label_img)
    w = 0.0225
    with Image.open(label_img) as im:
        h = w * im.height / im.width
    parts.append(wrap_decal("label", R + 0.00008, w, h, lm, 384 * k - h / 2 + 0.004))
    return parts


def firecracker():
    """Firecracker Farm Double Barrel: two push grinders. The printing is lifted from the product photo."""
    def printed(box_px, out):
        g = photo("firecracker-double-barrel.jpg").crop(box_px).convert("L")
        g = g.resize((g.width * 3, g.height * 3), Image.LANCZOS)
        a = np.asarray(g).astype(float)
        base = np.asarray(g.filter(ImageFilter.GaussianBlur(40))).astype(float)
        dark = np.clip((base * 0.74 - a) / (base * 0.22 + 1), 0, 1)
        im = np.zeros((*a.shape, 4), "uint8")
        im[..., :3] = (22, 20, 19)
        im[..., 3] = dark * 255
        return save(Image.fromarray(im, "RGBA"), out)

    a = grinder(printed((584, 480, 694, 568), "ff_a"), "#e0a06a", 1)
    # The gap between the grinders runs through the second label, so rebuild it from clean pieces.
    logo = Image.open(printed((584, 480, 694, 568), "ff_logo")).crop((8, 0, 322, 206))
    flame = Image.open(printed((762, 490, 872, 762), "ff_flame")).crop((60, 462, 232, 652))
    clean = Image.new("RGBA", (330, 816), (22, 20, 19, 0))
    clean.paste(logo, (8, 0))
    clean.paste(flame, (79, 440))
    ImageDraw.Draw(clean).text((165, 672), "HOTTER STUFF", anchor="mm", fill=(22, 20, 19, 255),
                               font=font(58, name="/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf"))
    b = grinder(save(clean, "ff_b"), "#c4552c", 2)
    move_all(a, loc=(-0.0165, 0, 0))
    move_all(b, loc=(0.0165, 0.004, 0))
    return a + b


# ---------------------------------------------------------------- pump kit

def plusroc():
    """PlusRoc pump kit: pump, coiled hose, wall adapter and leads."""
    nylon = mat("nylon", "#e6e5df", rough=0.55)
    motor = mat("motor_can", "#c9cbcc", 1, 0.3)
    black = mat("abs_black", "#141416", rough=0.5)
    hose = mat("silicone", "#eef2f2", 0, 0.12, alpha=0.42)
    tin = steel("polished")
    pump = [cyl("can", 0.0135, 0.034, (0, 0, 0), motor, 40, 0.0012),
            cyl("collar", 0.0152, 0.007, (0, 0, 0.001), nylon, 40, 0.0008),
            cyl("collar2", 0.0158, 0.010, (0, 0, 0.032), nylon, 40, 0.0008),
            cyl("head", 0.0138, 0.020, (0, 0, 0.042), nylon, 32, 0.001),
            cyl("cap", 0.0118, 0.007, (0, 0, 0.061), nylon, 32, 0.001),
            cyl("boss", 0.003, 0.003, (0, 0, -0.003), tin, 16, 0.0004)]
    for a in (0, 72, 144, 216, 288):
        pump.append(move(box("slot", (0.0006, 0.009, 0.0022), (0.0137, 0, 0.052), black), rot=(0, 0, a)))
    for y, z in ((-0.012, 0.066), (0.0, 0.070)):
        barb = lathe("barb", [(0, 0), (.0034, 0), (.0034, .010), (.0044, .0115), (.0034, .016), (.0022, .016),
                              (.0022, .004)], nylon, 20)
        pump.append(move(barb, (0, y, z - 0.004), (62 if y else 0, 0, 0)))
    for z in (0.0035, 0.037):
        for s in (1, -1):
            pump.append(box("arm", (0.018, 0.005, 0.006), (s * 0.022, -0.010, z), nylon, 0.0015))
            pump.append(cyl("foot", 0.0052, 0.005, (s * 0.032, -0.0075, z), nylon, 20, 0.001, rot=(90, 0, 0)))

    def draw(d, w, h):
        d.rectangle((0, 0, w, h), fill=(205, 208, 210, 255))
        d.text((w / 2, 44), "PLUSROC", font=font(54, True), fill=(20, 22, 24), anchor="mm")
        for i, t in enumerate(("DC 12V", "Do not submerge the pump")):
            d.text((w / 2, 104 + i * 40), t, font=font(28), fill=(30, 32, 34), anchor="mm")
    pl = mat("pump_label", metal=0.4, rough=0.4, image=label("pump_label", (512, 190), draw))
    pump.append(wrap_decal("plabel", 0.01358, 0.032, 0.0125, pl, 0.0205, center=90))
    for s in (1, -1):
        pump.append(tube("lead", [(s * .004, 0, 0), (s * .005, .001, -.012), (s * .004, -.004, -.030),
                                  (.003 * s + .004, -.0098, -.055), (.012, -.0118, -.085)], 0.0009, black, 8, smooth=5))
    move_all(pump, rot=(90, 0, 0))
    move_all(pump, loc=(0.035, -0.010, 0.0128), rot=(0, 0, -38))
    parts = pump
    turns, pts = 4.2, []
    for i in range(int(turns * 30)):
        a = 2 * math.pi * i / 30
        r = 0.054 + 0.004 * math.sin(a * 0.31) + 0.0016 * (i % 3 == 0) * 0.2
        pts.append((0.085 + r * math.cos(a), 0.085 + r * 0.92 * math.sin(a),
                    0.0048 + 0.0072 * (i / 30) * 0.62 + 0.0012 * math.sin(a * 2.3)))
    pts.append((0.16, 0.06, 0.006))
    parts.append(tube("hose", pts, 0.0046, hose, 12, caps=False))
    brick = loft("brick", [[(x, y, z) for x, y in superellipse(w, d, 5, 32)] for w, d, z in
                           ((.0195, .0145, 0), (.021, .016, .0015), (.0212, .0162, .020), (.0205, .0155, .040),
                            (.0212, .0160, .060), (.0200, .0150, .0685), (.018, .013, .070))], black)
    ad = [brick, box("face", (0.034, 0.012, 0.034), (0, -0.019, 0.024), black, 0.0025)]
    for s in (1, -1):
        ad.append(box("blade", (0.0015, 0.016, 0.0063), (s * 0.0063, -0.032, 0.026), tin, 0.0004, 2))
    ad.append(tube("relief", [(0, 0, 0.069), (0, 0, 0.082)], [0.0042, 0.0024], black, 12))
    move_all(ad, rot=(0, 90, 0))
    move_all(ad, loc=(-0.125, 0.045, 0.0212), rot=(0, 0, 24))
    parts += ad
    parts.append(tube("cord", [(-.050, .078, .0205), (-.030, .085, .006), (-.005, .062, .002), (-.028, .020, .002),
                               (-.075, .004, .002), (-.105, -.022, .002), (-.082, -.052, .002), (-.055, -.056, .0055)],
                      0.0015, black, 8, smooth=7))
    plug = [cyl("pl", 0.0050, 0.026, (0, 0, 0), black, 24, 0.0012, r2=0.0056),
            cyl("tip", 0.00275, 0.0095, (0, 0, 0.026), tin, 24, 0.0004)]
    for i in range(4):
        plug.append(cyl("rib", 0.0042 - i * .0004, 0.0017, (0, 0, -0.003 - i * 0.0028), black, 16, 0.0005))
    move_all(plug, rot=(0, 90, 0))
    move_all(plug, loc=(-0.055, -0.056, 0.0056), rot=(0, 0, -4))
    jack = [lathe("jk", [(0, 0), (.0046, 0), (.0054, .004), (.0056, .027), (.0030, .027), (.0030, .012), (0, .012)],
                  black, 24)]
    move_all(jack, rot=(0, -90, 0))
    move_all(jack, loc=(0.030, -0.060, 0.0056), rot=(0, 0, -8))
    parts += plug + jack
    parts.append(tube("cord2", [(.030, -.060, .0056), (.038, -.064, .003), (.050, -.075, .002), (.066, -.082, .0015)],
                      0.0015, black, 8, smooth=6))
    return parts


# ---------------------------------------------------------------- apron

def apron():
    """Hedley & Bennett apron, hung by its neck strap. The cloth uses the real flat product photo."""
    src = photo("apron.jpg")
    x0, y0, x1, y1 = 148, 150, 602, 650
    im = np.asarray(src).astype(float)
    R_, G_, B_ = im[..., 0], im[..., 1], im[..., 2]
    strap = (R_ > 120) & (G_ > 78) & (R_ - B_ > 45)
    pale = (R_ > 165) & (G_ > 150) & (B_ > 140)
    keep = np.zeros(strap.shape, bool)
    keep[210:290, 296:372] = True
    keep[575:632, 160:218] = True
    keep[200:235, 425:450] = True
    bad = (strap | pale) & ~keep
    bad = np.asarray(Image.fromarray((bad * 255).astype("uint8")).filter(ImageFilter.MaxFilter(11))) > 0
    bad &= ~keep
    cloth = ~bad & (R_ < 150) & (G_ < 80)
    w = cloth.astype(float)
    blur = blur_array
    den = blur(w, 14) + 1e-4
    fill = np.dstack([blur(im[..., c] * w, 14) / den for c in range(3)])
    fill = np.where((den > 0.004)[..., None], fill, np.array([104, 30, 38]))
    fill += np.random.default_rng(2).normal(0, 2.2, im.shape[:2])[..., None]
    soft = blur(bad.astype(float), 1.2)[..., None]
    tex = Image.fromarray(np.clip(im * (1 - soft) + fill * soft, 0, 255).astype("uint8"))
    tex = tex.crop((x0, y0, x1, y1)).resize((930, 1024), Image.LANCZOS)
    weave = noise_normal("canvas_n", 256, 0.3, 0.6, 9)
    front = mat("apron_front", rough=0.92, image=save(tex, "apron_front"))
    back = mat("apron_back", "#5f1d25", rough=0.95, normal=weave, normal_strength=0.4)
    gold = mat("strap_gold", "#b9812f", rough=0.9)
    navy = mat("strap_navy", "#1c2440", rough=0.9)
    k = 0.686 / 437
    cx, by = 373, 643
    half = [(161, 80), (168, 80), (200, 83), (235, 92), (268, 108), (292, 124), (311, 160), (315, 200), (318, 217),
            (643, 219)]
    ys, hs = zip(*half)

    nx, ny, v, f, uv = 34, 46, [], [], []
    for j in range(ny + 1):
        py = 161 + (643 - 161) * j / ny
        hw = float(np.interp(py, ys, hs))
        drop = j / ny
        for i in range(nx + 1):
            s = i / nx * 2 - 1
            px = cx + s * hw
            X, Z = (px - cx) * k, (by - py) * k
            amp = 0.004 + 0.022 * drop ** 1.5
            Y = amp * (math.sin(X * 17 + 0.6) * 0.65 + math.sin(X * 31 - 1.1) * 0.35) - 0.020 * drop
            Y += 0.030 * abs(s) ** 2.2 * (0.35 + drop * 0.65)
            v.append((X * (1 - 0.055 * drop), Y, Z))
            uv.append(((px - x0) / (x1 - x0), 1 - (py - y0) / (y1 - y0)))
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            f.append((a, a + nx + 1, a + nx + 2, a + 1))
    fr = mesh_obj("apron_front", v, f, front, angle=80)
    layer = fr.data.uv_layers.new(name="UVMap")
    for lp in fr.data.loops:
        layer.data[lp.index].uv = uv[lp.vertex_index]
    bk = mesh_obj("apron_back", [(x, y + 0.0014, z) for x, y, z in v], [tuple(reversed(q)) for q in f], back, angle=80)
    uv_plane(bk, (1, 0, 0), (0, 0, 1), (0, 0, 0.05, 0.05))
    n1, edge = nx + 1, []
    border = ([i for i in range(n1)] + [j * n1 + nx for j in range(1, ny + 1)]
              + [ny * n1 + i for i in range(nx - 1, -1, -1)] + [j * n1 for j in range(ny - 1, 0, -1)])
    nv = len(v)
    ev = v + [(x, y + 0.0014, z) for x, y, z in v]
    for a, b in zip(border, border[1:] + border[:1]):
        edge.append((a, b, b + nv, a + nv))
    hem = mesh_obj("hem", ev, edge, back, angle=80)
    hem.data.materials[0] = back
    parts = [fr, bk, hem]
    top = (by - 161) * k
    bx = 76 * k
    hook = (0, 0.012, top + 0.235)
    parts.append(ribbon("neck_l", [(-bx, 0.003, top - 0.012), (-bx, 0.004, top + 0.05), (-bx * .72, 0.008, top + 0.125),
                                   (-bx * .25, 0.011, top + 0.215), hook], 0.025, 0.0018, gold, (1, 0, 0.15)))
    parts.append(ribbon("neck_r", [(bx, 0.003, top - 0.012), (bx, 0.004, top + 0.05), (bx * .72, 0.008, top + 0.125),
                                   (bx * .25, 0.011, top + 0.215), hook], 0.025, 0.0018, gold, (1, 0, -0.15)))
    parts.append(ribbon("neck_navy", [(-bx, 0.0015, top - 0.014), (-bx, 0.0025, top + 0.052)], 0.0262, 0.0022, navy,
                        smooth=0))
    sl = box("slider", (0.032, 0.0035, 0.010), (bx * .80, 0.0065, top + 0.105), steel("satin"), 0.0012, 2, rot=(0, 14, 0))
    parts.append(sl)
    sx, sz = 214 * k, (by - 322) * k
    for s in (1, -1):
        pts = [(s * (sx - .004), 0.012, sz), (s * (sx + .022), 0.022, sz - .012), (s * (sx + .034), 0.024, sz - .085),
               (s * (sx + .026), 0.020, sz - .20), (s * (sx + .030), 0.026, sz - .30), (s * (sx + .022), 0.022, sz - .41)]
        parts.append(ribbon("waist", pts, 0.025, 0.0018, gold, (0.35, 0.94, 0)))
    return parts


BUILD = {
    "apron": apron,
    "rosle-16024": rosle,
    "rsvp-punch5": rsvp,
    "sori-yanagi-bowl-strainer": yanagi,
    "jbprince-kunz": jbprince,
    "loeff-lee-kunz": loeff,
    "firecracker-double-barrel": firecracker,
    "plusroc": plusroc,
}
