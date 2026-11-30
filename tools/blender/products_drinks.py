"""Coffee, tea and grooming products."""
import math

import numpy as np
from PIL import Image

from lib import *  # noqa: F401,F403

GLASS = lambda: mat("glass", "#0b1412", 0, 0.03, alpha=0.07)  # dark base: reflections only, no haze
CHINA = lambda: mat("porcelain", "#f1eee6", 0, 0.16, coat=0.6)


# ---------------------------------------------------------------- coffee

def wood_tex(name, base=(120, 74, 44), dark=(74, 42, 24), size=(256, 512), seed=5):
    w, h = size
    rng = np.random.default_rng(seed)
    x = np.linspace(0, 1, w)[None].repeat(h, 0)
    y = np.linspace(0, 1, h)[:, None].repeat(w, 1)
    warp = blur_array(rng.standard_normal((h, w)), 22) * 1.8
    g = 0.5 + 0.5 * np.sin((x * 5 + warp * 5.0 + 0.3 * np.sin(y * 4)) * 2 * math.pi)
    fine = rng.standard_normal((1, w)).repeat(h, 0) * 0.16 + blur_array(rng.standard_normal((h, w)), 1.2) * 0.5
    t = np.clip(g * 0.38 + fine * 0.9 + 0.22, 0, 1)[..., None]
    return save(Image.fromarray((np.array(base) * (1 - t) + np.array(dark) * t).astype("uint8")), name)


def groundd():
    """GROUNDD xpress: glass brew cup, walnut side grips and a brass plunger rod."""
    R = 0.0372
    walnut = mat("walnut", rough=0.5, image=wood_tex("walnut", (170, 112, 74), (112, 68, 42)))
    brass = mat("brass", "#c9a04f", 1, 0.22)
    parts = [lathe("cup", [(0, 0.0008), (R - 0.004, 0.0008), (R - 0.001, 0.003), (R, 0.007), (R, 0.126),
                           (R - 0.0018, 0.129), (R - 0.0018, 0.131), (R, 0.133), (R - 0.0012, 0.1345),
                           (R - 0.0012, 0.136), (R, 0.1375), (R, 0.156), (R - 0.0012, 0.158),
                           (R - 0.0026, 0.1565), (R - 0.0026, 0.007), (0, 0.006)], GLASS(), 64, angle=50),
             lathe("coffee", [(0, 0.0065), (R - 0.0034, 0.0072), (R - 0.003, 0.010), (R - 0.003, 0.082),
                              (0, 0.082)], mat("coffee", "#1d0e07", 0, 0.12), 48),
             lathe("crema", [(0, 0.0828), (R - 0.0032, 0.0828), (R - 0.0029, 0.0818)],
                   mat("crema", "#9a6a3c", 0, 0.6), 48),
             cyl("press", R - 0.0032, 0.0028, (0, 0, 0.088), steel("satin"), 48, 0.0008),
             cyl("gasket", R - 0.0029, 0.0022, (0, 0, 0.0912), mat("gasket", "#15110f", rough=0.6), 48, 0.0008),
             cyl("hub", 0.0065, 0.006, (0, 0, 0.0934), steel("satin"), 28, 0.0012),
             cyl("rod", 0.0028, 0.105, (0, 0, 0.092), brass, 20),
             lathe("knob", [(0, 0.196), (0.006, 0.196), (0.0155, 0.1985), (0.0170, 0.2010), (0.0165, 0.2040),
                            (0.0140, 0.2055), (0, 0.2060)], steel("satin"), 40, angle=60)]
    for s in (0, 180):
        ring_o, ring_i = R + 0.0030, R + 0.0003
        span, n, z0, z1, cr = 50, 18, 0.050, 0.121, 0.010
        verts, faces = [], []
        for i in range(n + 1):
            a = -span + 2 * span * i / n
            d = (span - abs(a)) * math.pi / 180 * R
            cut = cr - math.sqrt(max(0, cr * cr - max(0, cr - d) ** 2)) if d < cr else 0
            c, sn = math.cos(math.radians(a)), math.sin(math.radians(a))
            for rr, z in ((ring_i, z0 + cut), (ring_o, z0 + cut), (ring_o, z1 - cut), (ring_i, z1 - cut)):
                verts.append((rr * c, rr * sn, z))
        for i in range(n):
            for k in range(4):
                faces.append((i * 4 + k, (i + 1) * 4 + k, (i + 1) * 4 + (k + 1) % 4, i * 4 + (k + 1) % 4))
        faces += [(0, 1, 2, 3), tuple(n * 4 + k for k in (3, 2, 1, 0))]
        g = mesh_obj("grip", verts, faces, walnut, smooth=False)
        normals(g)
        uv_plane(g, (0, 0, 1), (0, 1, 0))
        shade(g, 40)
        parts.append(move(g, rot=(0, 0, s)))
    def draw(d, w, h):  # The gold print catches the light unevenly in the photo, so it is redrawn here.
        f = font(250, name="/System/Library/Fonts/Supplemental/DIN Condensed Bold.ttf")
        d.text((w / 2, h * .58), "GRŌUNDD", font=f, fill=(222, 178, 98, 255), anchor="mm")
    lm = mat("groundd_logo", rough=0.35, metal=0.6, alpha=0.99, image=label("groundd_logo", (760, 363), draw))
    parts.append(wrap_decal("logo", R + 0.0001, 0.036, 0.0172, lm, 0.030))
    return parts


def orange_sunset():
    """SL.OW Orange Sunset box. The front is the real label from the photo."""
    W, D, H = 0.112, 0.052, 0.168
    im = photo("orange-sunset.jpg").crop((176, 37, 728, 864)).resize((684, 1024), Image.LANCZOS)
    card = mat("slow_card", "#e9e8da", rough=0.72)
    front = mat("slow_front", rough=0.66, image=save(im, "slow_front"))
    parts = [box("carton", (W, D, H), (0, 0, H / 2), card, 0.0012, 2),
             quad("front", W - 0.0016, H - 0.0016, front, (0, -D / 2 - 0.00012, H / 2), (90, 0, 0)),
             box("flap", (W - 0.004, 0.0004, 0.0004), (0, -D / 2 + 0.011, H), mat("slow_seam", "#b9b8a8", rough=0.8))]
    return parts


def bottlecup():
    """Bottlecup: steel bottle, navy cup over its base, yellow band and a wire loop."""
    navy = mat("bc_navy", "#1c2c49", 0.15, 0.48)
    yellow = mat("bc_yellow", "#f2b51d", rough=0.55)
    st = steel("brushed")
    parts = [lathe("base", [(0, 0), (.0335, 0), (.0348, .0012), (.0350, .0150), (.0343, .0156)], st, 64),
             lathe("cup", [(.0343, .0152), (.0360, .0158), (.0364, .018), (.0364, .104), (.0358, .112), (.0340, .120),
                           (.0336, .126), (.0346, .134), (.0350, .137), (.0345, .1385), (.0325, .1385)], navy, 64, 60),
             lathe("sleeve", [(.0325, .137), (.0325, .146)], st, 64),
             lathe("band", [(.0330, .1445), (.0362, .1450), (.0372, .1465), (.0372, .1600), (.0362, .1615),
                            (.0330, .1620)], yellow, 64, 60)]
    shoulder = smooth_path([(.0345, .160), (.0348, .186), (.0342, .204), (.0318, .219), (.0268, .231), (.0208, .238),
                            (.0180, .243), (.0176, .250)], 5)
    parts.append(lathe("body", shoulder, st, 64, 60))
    parts.append(lathe("cap", [(.0170, .2495), (.0212, .2500), (.0220, .2512), (.0220, .2690), (.0210, .2705),
                               (.0190, .2708), (.0182, .2694), (0, .2690)], steel("satin"), 56))
    pts = [(.0222 * math.cos(a) * 1.0, .0222 * math.sin(a), .258) for a in (0.0,)]
    loop = [(.0215, 0, .2600), (.0262, 0, .2600), (.0280, .006, .2560), (.0255, .0165, .2480), (.0140, .0262, .2420),
            (0, .0295, .2400), (-.0140, .0262, .2420), (-.0255, .0165, .2480), (-.0280, .006, .2560),
            (-.0262, 0, .2600), (-.0215, 0, .2600)]
    parts.append(tube("loop", loop, 0.0013, steel("satin"), 10, smooth=6))

    def draw(d, w, h):
        c = w / 2
        for i in range(15):
            a = math.radians(-82 + i * 11.5)
            d.line((c + 92 * math.cos(a), c + 92 * math.sin(a), c + 128 * math.cos(a), c + 128 * math.sin(a)),
                   fill=(226, 224, 214, 255), width=5)
    p = label("bc_logo", (320, 320), draw)
    im = Image.open(p)
    for i, ch in enumerate("BOTTLECUP"):
        g = Image.new("RGBA", (64, 64), (226, 224, 214, 0))
        ImageDraw.Draw(g).text((32, 32), ch, font=font(38, True), fill=(226, 224, 214, 255), anchor="mm")
        ang = 100 + i * 20
        g = g.rotate(-(ang + 90), resample=Image.BICUBIC)
        a = math.radians(ang)
        im.alpha_composite(g, (int(160 + 112 * math.cos(a) - 32), int(160 + 112 * math.sin(a) - 32)))
    lm = mat("bc_logo", rough=0.5, alpha=0.99, image=save(im, "bc_logo"))
    parts.append(wrap_decal("logo", 0.03652, 0.024, 0.024, lm, 0.046))
    return parts


# ---------------------------------------------------------------- tea

def koi_set():
    """Koi gaiwan set laid out in front of its octagonal box. The artwork comes from the photo."""
    china, yellow = CHINA(), mat("glaze_yellow", "#f3a713", 0, 0.2, coat=0.5)
    red, gold = mat("box_red", "#b5161b", rough=0.6), mat("box_gold", "#ee9a1c", rough=0.6)
    foam = mat("foam", "#141315", rough=0.96)
    src = photo("mcdonalds-koi-tea-set.jpg")

    def lifted(px, out, size):
        return save(saturated(src.crop(px).resize(size, Image.LANCZOS)), out)

    koi = mat("koi", rough=0.2, alpha=0.99, image=lifted((120, 486, 226, 586), "koi", (424, 400)))
    scene = mat("koi_scene", rough=0.2, alpha=0.99, image=lifted((338, 632, 530, 806), "koi_scene", (768, 696)))
    parts = []
    bowl = [(0.0, .0060), (.0165, .0060), (.0170, 0), (.0200, 0), (.0205, .0065)]
    side = smooth_path([(.0205, .0065), (.0300, .0130), (.0370, .0260), (.0400, .0400), (.0430, .0500),
                        (.0475, .0565)], 4)
    inner = [(max(0, r - .0020), z + .0012) for r, z in reversed(side[2:])]
    parts.append(lathe("gaiwan", bowl + side[1:] + [(.0472, .0575)] + inner + [(0, .0095)], china, 48, 60))
    parts.append(lathe("rim", [(.0462, .0572), (.0476, .0572), (.0477, .0564)], yellow, 64))
    parts.append(profile_decal("scene", side, .0095, .0530, .060, scene, -90, 0.00012, 20, 14))
    lid = smooth_path([(.0412, .0530), (.0405, .0570), (.0340, .0650), (.0220, .0700), (.0125, .0720)], 5)
    parts.append(lathe("lid", lid + [(.0105, .0728), (.0118, .0775), (.0130, .0800), (.0118, .0803), (.0095, .0788),
                                     (0, .0782)], china, 56, 60))
    saucer = [(0, .0035), (.018, .0035), (.0185, 0), (.0215, 0), (.0225, .0035), (.038, .0070), (.0530, .0135),
              (.0535, .0143), (.0520, .0146), (.0370, .0088), (.0230, .0055), (0, .0052)]
    g = parts[:]
    move_all(g, loc=(0, 0, .0052))
    g.append(lathe("saucer", saucer, china, 64, 60))
    move_all(g, loc=(-0.030, -0.035, 0))
    parts = g

    n, prof = 40, smooth_path([(.0265, 0), (.0275, .012), (.0290, .040), (.0320, .064), (.0385, .088)], 4)
    rings = []
    for r, z in prof:
        ring = []
        for i in range(n):
            a = 2 * math.pi * i / n
            k = max(0, math.cos(a)) ** 14 * max(0, (z - .052) / .036) ** 1.5 * .016
            ring.append(((r + k) * math.cos(a), (r + k) * math.sin(a), z + k * .28))
        rings.append(ring)
    inner_r = [[(x * .93, y * .93, z - (.0003 if j == len(rings) - 1 else -.003)) for x, y, z in ring]
               for j, ring in enumerate(rings)]
    pit = loft("pitcher", rings + inner_r[::-1], yellow, angle=60)
    parts.append(move(pit, (0.086, -0.012, 0), (0, 0, -150)))

    cup_side = smooth_path([(.0120, .0045), (.0210, .0100), (.0270, .0190), (.0312, .0300)], 3)
    for x, y in ((-0.110, -0.092), (-0.036, -0.118), (0.040, -0.114), (0.112, -0.086)):
        inn = [(max(0, r - .0016), z + .0012) for r, z in reversed(cup_side)]
        c = [lathe("cup", [(0, .004), (.0105, .004), (.0110, 0), (.0132, 0), (.0135, .0045)] + cup_side[1:]
                   + [(.0308, .0308)] + inn + [(0, .0058)], china, 32, 60),
             lathe("crim", [(.0300, .0306), (.0313, .0306), (.0314, .0298)], yellow, 32)]
        c.append(quad("koi", .0225, .0212, koi, (0, 0, .0072)))
        parts += move_all(c, loc=(x, y, 0))

    def octagon(r):
        return [(r * math.cos(math.radians(22.5 + 45 * i)), r * math.sin(math.radians(22.5 + 45 * i))) for i in range(8)]

    def tray(r, h, outm, inm, floor):
        o, i_ = octagon(r), octagon(r - .004)
        rings = [[(x, y, 0) for x, y in o], [(x, y, h) for x, y in o], [(x, y, h) for x, y in i_],
                 [(x, y, floor) for x, y in i_]]
        a = loft("tray_o", rings[:2], outm, cap=False, angle=20)
        b = loft("tray_i", rings[1:], inm, cap=False, angle=20)
        f1 = mesh_obj("bot", rings[0], [tuple(reversed(range(8)))], outm, smooth=False)
        return [a, b, f1], i_

    R = 0.165
    bx, inner_oct = tray(R, .085, red, gold, .052)
    bx.append(extrude("foam", [(x * .995, y * .995) for x, y in inner_oct], .052, foam, 0.0006))
    for x, y, r in ((-.085, .045, .034), (.085, .045, .034), (-.088, -.045, .034), (.088, -.045, .034), (0, -.030, .046),
                    (0, .070, .036)):
        bx.append(cyl("well", r, .0006, (x, y, .0520), mat("well", "#070708", rough=1), 36))
    lid_parts, li = tray(R + .004, .050, red, gold, .004)
    lid_parts.append(extrude("lid_in", [(x * .995, y * .995) for x, y in li], .004, gold))
    move_all(bx, loc=(0, 0.160, 0))
    move_all(lid_parts, rot=(84, 0, 0))
    move_all(lid_parts, loc=(0.02, 0.372, 0.158))
    return parts + bx + lid_parts


# ---------------------------------------------------------------- grooming

def foil_mat(name="foil"):
    w = 128
    yy, xx = np.mgrid[0:w, 0:w] / w * 4
    d = np.full(xx.shape, 9.0)
    for j in range(-1, 10):
        for i in range(-1, 6):
            d = np.minimum(d, np.hypot(xx - i - (0.5 if j % 2 else 0), yy - j * 0.5))
    v = np.clip((d - 0.16) * 14, 0, 1)
    rgb = (40 + v * 165)[..., None].repeat(3, -1)
    return mat(name, metal=1, rough=0.28, image=save(Image.fromarray(rgb.astype("uint8")), name))


def foil_bar(L, r, material, tile=0.0022):
    n = 12
    verts = [(x, r * math.cos(math.pi * i / n), r * 0.9 * math.sin(math.pi * i / n)) for x in (-L / 2, L / 2)
             for i in range(n + 1)]
    faces = [(i, i + 1, n + 2 + i, n + 1 + i) for i in range(n)]
    faces += [tuple(range(n, -1, -1)), tuple(range(n + 1, 2 * n + 2))]
    o = mesh_obj("foil", verts, faces, material, angle=50)
    normals(o)
    layer = o.data.uv_layers.new(name="UVMap")
    for lp in o.data.loops:
        k = lp.vertex_index
        layer.data[lp.index].uv = (verts[k][0] / tile, (k % (n + 1)) / n * math.pi * r / tile)
    return o


def sect(stations, n=40):
    """Rings from (z, half width, half depth, y offset, squareness)."""
    return [[(x, y + oy, z) for x, y in superellipse(w, d, p, n)] for z, w, d, oy, p in stations]


def braun():
    """Braun Series 9 PRO+ with its SmartCare center, cartridge and PowerCase."""
    body_m = mat("braun_body", "#6d717b", 0.9, 0.3)
    black = mat("braun_black", "#0d0e10", rough=0.22, coat=0.4)
    satin, gold = steel("satin"), mat("trim_gold", "#cba75a", 1, 0.3)
    st = [(0.000, .0130, .0100, 0, 2.6), (0.002, .0165, .0130, 0, 2.6), (0.012, .0190, .0150, 0, 2.7),
          (0.040, .0208, .0160, 0, 2.8), (0.075, .0222, .0165, 0, 2.8), (0.098, .0228, .0165, 0, 2.8),
          (0.113, .0215, .0155, 0, 2.6), (0.119, .0180, .0130, 0, 2.4), (0.123, .0150, .0110, 0, 2.2)]
    parts = [loft("body", sect(st), body_m, angle=50)]
    hd = [(0.122, .0170, .0110, -.0005, 2.4), (0.126, .0260, .0150, -.001, 2.6), (0.134, .0300, .0168, -.001, 3),
          (0.144, .0290, .0160, -.001, 3.2), (0.149, .0262, .0146, -.001, 3.4), (0.1505, .0250, .0138, -.001, 3.4)]
    parts.append(loft("head", sect(hd), body_m, angle=50))
    parts.append(loft("head_band", sect([(0.1290, .0285, .0163, -.001, 2.8), (0.1300, .0293, .0168, -.001, 2.8),
                                         (0.1312, .0298, .0171, -.001, 2.9)]), black, angle=50))
    parts.append(loft("cassette", sect([(0.150, .0245, .0132, -.001, 5), (0.154, .0238, .0126, -.001, 5)]), black))
    for y, m, r, L, up in ((-.0085, foil_mat(), .0038, .044, .1535), (-.0003, gold, .0024, .044, .1545),
                           (.0075, foil_mat(), .0038, .044, .1535)):
        parts.append(move(foil_bar(L, r, m), (0, y, up)))
    for s in (1, -1):
        parts.append(box("endcap", (.0030, .0235, .0060), (s * .0236, -.001, .1545), satin, .001, 2))
    im = photo("braun-9677cc.jpg").crop((652, 512, 844, 1250)).resize((384, 1476), Image.LANCZOS)
    fm = mat("braun_front", rough=0.3, alpha=0.99, image=save(pill_mask(im), "braun_front"))
    zs = [s[0] for s in st]
    rows, cols, v, f = 20, 6, [], []
    for j in range(rows + 1):
        z = .0175 + .0815 * j / rows
        W_, D_ = (float(np.interp(z, zs, [s[k] for s in st])) for k in (1, 2))
        for i in range(cols + 1):
            x = (i / cols - .5) * .0212
            y = -D_ * (1 - min(1, abs(x) / W_) ** 2.75) ** (1 / 2.75) - .00025
            v.append((x, y, z))
    for j in range(rows):
        for i in range(cols):
            a = j * (cols + 1) + i
            f.append((a, a + 1, a + cols + 2, a + cols + 1))
    front = mesh_obj("front", v, f, fm, angle=80)
    uv_plane(front, (1, 0, 0), (0, 0, 1))
    parts.append(front)
    white = mat("print_white", "#e6e7e8", rough=0.5)
    parts.append(text("logo", "BRAUN", .0052, mat("print_dark", "#1b1d20", rough=.5), .0002,
                      loc=(0, -.0154, .0105), rot=(84, 0, 0)))
    move_all(parts, loc=(-0.045, -0.02, 0), rot=(0, 0, 8))
    dock = [lathe("dock", [(0, 0), (.0460, 0), (.0475, .0015), (.0480, .006), (.0470, .062), (.0480, .066),
                           (.0485, .070)], mat("dock_black", "#17181a", rough=0.42), 64, 40),
            lathe("dock_ring", [(.0482, .0645), (.0487, .0655), (.0482, .0665)], satin, 64)]
    cut = [[(x, y, z + max(0, (y + .048)) * k) for x, y in superellipse(.0485, .0485, 2, 64)]
           for z, k in ((.070, 0), (.084, .42))]
    dock.append(loft("dock_top", cut, mat("dock_black", "#17181a"), angle=40))
    dock.append(box("well", (.050, .034, .004), (0, .010, .1105), mat("dock_well", "#050506", rough=.6), .0015, 2,
                    rot=(23, 0, 0)))
    for s in (1, -1):
        dock.append(box("post", (.008, .020, .030), (s * .033, .022, .116), black, .003, 3))
    dock.append(cyl("btn", .0052, .0012, (0, -.030, .0915), black, 28, .0004, rot=(23, 0, 0)))
    for i in range(3):
        dock.append(cyl("led", .0007, .0006, (.010 + i * .003, -.024, .0945),
                        mat("led_blue", "#9fd0ff", emit="#7fbfff", emit_strength=3), 10, rot=(23, 0, 0)))
    dock.append(text("dl", "BRAUN", .0085, white, .0002, loc=(0, -.04805, .040), rot=(90, 0, 0)))
    dock.append(text("ds", "SmartCare", .0046, white, .0002, loc=(0, -.04805, .031), rot=(90, 0, 0)))
    move_all(dock, loc=(0.045, 0.022, 0), rot=(0, 0, -6))
    blue = mat("cartridge", "#2f9fd6", 0, 0.12, alpha=0.78)
    cart = [box("c1", (.040, .026, .030), (0, 0, .015), blue, .004, 3),
            box("c2", (.042, .028, .003), (0, 0, .0315), mat("cart_cap", "#6fc3ea", rough=.3), .001, 2),
            cyl("c3", .007, .004, (-.009, 0, .033), mat("cart_cap", "#6fc3ea"), 28, .001),
            cyl("c4", .005, .004, (.012, 0, .033), mat("cart_cap", "#6fc3ea"), 28, .001)]
    move_all(cart, loc=(0.052, -0.052, 0), rot=(0, 0, -14))
    case = [loft("case", sect([(0, .020, .016, 0, 3), (.002, .0265, .0210, 0, 3), (.010, .0300, .0235, 0, 3),
                               (.085, .0300, .0235, 0, 3), (.155, .0270, .0210, 0, 3), (.168, .0220, .0165, 0, 3),
                               (.172, .0150, .0100, 0, 3)]), mat("case_grey", "#8b8a85", 0.35, 0.42), angle=50),
            text("pc", "BRAUN  PowerCase", .0070, mat("print_dark", "#1b1d20"), .0002, loc=(.008, -.0240, .085),
                 rot=(0, -90, 0))]
    pc = case[1]
    move(pc, (-.008, .0240, -.085))
    move(pc, rot=(0, 0, 0))
    bpy.data.objects.remove(pc, do_unlink=True)
    t = text("pc", "BRAUN  PowerCase", .0070, mat("print_dark", "#1b1d20"), .0002, rot=(0, 0, 90))
    case = [case[0], move(move(t, rot=(90, 0, 0)), (.004, -.02365, .080))]
    move_all(case, rot=(-7, 0, 0))
    move_all(case, loc=(-0.100, 0.030, 0.002), rot=(0, 0, 10))
    return parts + dock + cart + case


def laifen():
    """Laifen T1 Pro with three clear guards and a spare foil head."""
    al = mat("laifen_al", "#cfcfcd", 0.55, 0.42)
    trim = mat("laifen_panel", "#dedddb", 0.2, 0.35)
    dark, sat = mat("print_grey", "#55565a", rough=.5), steel("satin")
    st = [(0, .0115, .0115, 0, 2.5), (.0015, .0127, .0127, 0, 2.5), (.004, .0130, .0130, 0, 2.5),
          (.088, .0132, .0130, 0, 2.5), (.098, .0140, .0130, 0, 2.5), (.108, .0185, .0128, 0, 2.6),
          (.118, .0238, .0126, 0, 2.8), (.126, .0258, .0124, 0, 3), (.140, .0262, .0120, 0, 3),
          (.149, .0256, .0112, 0, 3), (.1535, .0238, .0098, 0, 3), (.1548, .0225, .0088, 0, 3)]
    parts = [loft("body", sect(st, 44), al, angle=50),
             loft("seam", sect([(.1383, .02625, .01205, 0, 3), (.1387, .02625, .01205, 0, 3)], 44),
                  mat("seam", "#7d7d7c", rough=.6), angle=50)]
    parts.append(box("cass", (.0430, .0120, .0040), (0, 0, .1560), sat, .0012, 2))
    parts.append(move(foil_bar(.0400, .0048, foil_mat()), (0, 0, .1578)))
    panel = extrude("panel", rrect(.0135, .0400, .00675, 8), .0010, trim, .0004)
    parts.append(move(move(panel, rot=(90, 0, 0)), (0, -.0124, .0820)))
    ring = lambda r, t: lathe("ring", [(r, 0), (r + t, 0), (r + t, .0002), (r, .0002)], dark, 28)
    parts.append(move(move(ring(.0021, .0004), rot=(90, 0, 0)), (0, -.0136, .0940)))
    parts.append(box("pw", (.0005, .0003, .0026), (0, -.01365, .0962), dark))
    parts.append(move(move(ring(.0017, .0004), rot=(90, 0, 0)), (0, -.0136, .0680)))
    parts.append(text("logo", "laifen", .0062, dark, .0002, loc=(0, -.01312, .020), rot=(90, 0, 0)))
    move_all(parts, loc=(-.035, .008, 0))
    clear = mat("guard_clear", "#f2f5f5", 0, 0.08, alpha=0.36)
    for k in range(3):
        g = [box("bar", (.050, .0022, .0030), (0, y, .0016), clear, .0007, 2) for y in (-.0055, .0055)]
        for i in range(9):
            pts = [(-.022 + i * .0055, y, z) for y, z in ((-.0055, .003), (-.004, .0075 + k * .001),
                                                          (.004, .0075 + k * .001), (.0055, .003))]
            g.append(tube("tooth", pts, .0009, clear, 8, smooth=3))
        parts += move_all(g, loc=(.033, -.020 + k * .022, 0), rot=(0, 0, 4))
    head = [box("h1", (.048, .019, .010), (0, 0, .005), al, .004, 3), box("h2", (.043, .012, .003), (0, 0, .0108), sat, .001, 2),
            move(foil_bar(.040, .0046, foil_mat()), (0, 0, .0118))]
    return parts + move_all(head, loc=(.033, -.048, 0), rot=(0, 0, -5))


BUILD = {
    "groundd": groundd,
    "orange-sunset": orange_sunset,
    "bottlecup": bottlecup,
    "mcdonalds-koi-tea-set": koi_set,
    "braun-9677cc": braun,
    "laifen-t1-pro": laifen,
}
