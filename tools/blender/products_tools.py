"""Workshop tools and 3D print finishing tools."""
import math
import random

import numpy as np
from PIL import Image

from lib import *  # noqa: F401,F403

ALU = lambda: mat("alu", "#c9cacb", 1, 0.34)
BLACK = lambda: mat("abs_matte", "#17181a", rough=0.55)
GUN = lambda: mat("gunmetal", "#3a3c40", 0.5, 0.42)


def flat_tex(name, size, draw, bg, **kw):
    return mat(name, image=label(name + "_img", size, draw, bg), **kw)


def poly(name, pts, depth, m, edge=.0005, loc=(0, 0, 0), rot=(0, 0, 0), holes=()):
    return move(extrude(name, pts, depth, m, edge, holes), loc, rot)


# ---------------------------------------------------------------- HOZO measuring

def jaw_module(fixed=True, gauge=True):
    """One jaw of the NeoCaliper. The ruler would run along +Y through it."""
    a, dk, parts = ALU(), steel("dark"), []
    if fixed:
        blade = [(.018, .0015), (.034, .0000), (.060, .0000), (.0665, .0020), (.0665, .0046), (.056, .0090),
                 (.034, .0190), (.018, .0215)]
        small = [(-.018, .0020), (-.032, .0000), (-.0425, .0000), (-.0440, .0030), (-.034, .0130), (-.018, .0170)]
        parts += [poly("blade", blade, .0050, a, .0007, (0, 0, .0025)), poly("small", small[::-1], .0034, a, .0006, (0, 0, .0030))]
        parts.append(poly("block", rrect(.046, .0240, .0025, 4, 0, .0125), .0130, a, .0012))
        parts.append(box("slot", (.0130, .0040, .0090), (-.008, .0015, .0075), dk, .0004))
        parts.append(cyl("roller", .0046, .0100, (-.013, .0020, .0070), steel("satin"), 28, .0008, rot=(0, 90, 0)))
        for i in range(20):
            t = 2 * math.pi * i / 20
            parts.append(box("knurl", (.0092, .0006, .0006), (-.008, .0020 + .0047 * math.cos(t),
                                                              .0070 + .0047 * math.sin(t)), dk))
        parts.append(box("cover", (.036, .0120, .0008), (0, .0155, .0132), mat("jaw_face", "#b4b6b8", 1, .45), .0003))
    else:
        blade = [(.018, .0300), (.018, .0100), (.034, .0120), (.056, .0222), (.0665, .0266), (.0665, .0290),
                 (.060, .0310), (.034, .0310)]
        small = [(-.018, .0280), (-.018, .0130), (-.034, .0180), (-.0440, .0275), (-.0425, .0305), (-.032, .0305)]
        parts += [poly("blade", blade[::-1], .0050, a, .0007, (0, 0, .0025)), poly("small", small, .0034, a, .0006, (0, 0, .0030))]
        win = rrect(.0290, .0330, .0020, 4, 0, .0310)
        parts.append(poly("frame", rrect(.046, .0500, .0030, 4, 0, .0320), .0130, a, .0012, holes=[win[::-1]]))
        parts.append(box("rail", (.0060, .0500, .0040), (-.0235, .0320, .0110), a, .0010, 2))
        parts.append(poly("ear", rrect(.0200, .0180, .0050, 5, .0270, .0500), .0080, a, .0010))
        parts.append(cyl("knob", .0092, .0070, (.0300, .0500, .0085), steel("satin"), 44, .0010))
        parts.append(move(lathe("knobring", [(.0070, .0156), (.0074, .0158), (.0078, .0156)], dk, 40), (.0300, .0500, 0)))
        if gauge:
            parts.append(box("gauge", (.0285, .0325, .0014), (0, .0310, .0040), mat("gauge", "#1d3a63", rough=.4), .0003))
            for i in range(14):
                parts.append(box("tick", (.016 if i % 4 == 0 else .010, .0005, .0002), (0, .0175 + i * .0021, .0048),
                                 mat("tick_blue", "#8fb6dd", rough=.5)))
    return parts


def ruler_body(L=.345, W=.036):
    a, parts = ALU(), []
    parts.append(box("frame", (W, L, .0070), (0, 0, .0035), a, .0010, 2))
    parts.append(box("slot", (.0050, L * .965, .0006), (-.0118, 0, .00705), mat("slot_dark", "#0e1013", rough=.5)))
    parts.append(box("face", (.0205, L * .985, .0012), (.0055, 0, .0073), mat("neo_face", "#34363a", .2, .38), .0005, 2))
    blue = mat("led_scale", "#5f8fd0", emit="#3f74c4", emit_strength=.8)
    for i in range(30):
        parts.append(box("led", (.0022, .0080, .0003), (-.0118, -L * .46 + i * L * .0317, .0075), blue))

    def draw(d, w, h):
        d.rounded_rectangle((4, 4, w - 4, h - 4), 18, fill=(8, 10, 12, 255))
        d.rounded_rectangle((28, 70, w - 28, 120), 25, fill=(31, 201, 188, 255))
        d.text((w / 2, 95), "172.11", font=font(34, True), fill=(6, 20, 22, 255), anchor="mm")
        d.text((w / 2, 45), "inch", font=font(24), fill=(230, 232, 232, 255), anchor="mm")
        d.text((w / 2, 146), "1:72", font=font(24), fill=(230, 232, 232, 255), anchor="mm")
    scr = flat_tex("neo_screen", (200, 180), draw, (0, 0, 0, 255), rough=.15)
    nt = scr.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    img = next(n for n in nt.nodes if n.type == "TEX_IMAGE")
    nt.links.new(img.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = .9
    parts.append(quad("screen", .0165, .0150, scr, (.0030, L / 2 - .026 - .0310, .00800), (0, 0, 90)))
    mark = mat("neo_btn", "#202226", rough=.4)
    parts.append(cyl("b1", .0022, .0005, (.0055, -L * .425, .0079), mark, 20))
    parts.append(box("b2", (.0040, .0040, .0005), (.0055, -L * .400, .0081), mark, .0002))
    parts.append(cyl("b3", .0026, .0005, (.0055, -L * .450, .0079), mark, 3))
    return parts


def neoruler():
    """NeoRuler Premium Combo: ruler with its jaws fitted, hard case and four clip-on modules."""
    L, parts = .345, ruler_body()
    j1 = move_all(jaw_module(True), rot=(0, 0, 180))
    move_all(j1, loc=(0, L / 2 + .004, -.0012))
    j2 = move_all(jaw_module(False, gauge=False), rot=(0, 0, 180))
    move_all(j2, loc=(0, L / 2 - .026, -.0012))
    parts += j1 + j2
    move_all(parts, loc=(.045, 0, .0014), rot=(0, 0, -5))
    sh = mat("case_shell", "#141517", rough=.38)
    W, H = .112, .385
    prof = [(.0, .000), (.0015, .0), (.0, .0030), (.0, .0185), (.0012, .0240), (.0050, .0285), (.0110, .0305)]
    rings = [[(x, y, z) for x, y in rrect(W - 2 * i, H - 2 * i, max(.004, .020 - i), 7)] for i, z in prof[1:]]
    case = [loft("case", rings, sh, angle=50)]
    case.append(tube("zip", [(x, y, .0160) for x, y in rrect(W + .0006, H + .0006, .0203, 7)], .0013,
                     mat("zip", "#050506", rough=.8), 8, closed=True))
    case.append(poly("groove", rrect(.021, .300, .0104, 10), .0004, mat("groove", "#040405", rough=.5), 0,
                     (0, .012, .0303)))
    case.append(tube("groove_lip", [(x, y + .012, .0306) for x, y in rrect(.0222, .3012, .0110, 10)], .0009, sh, 8,
                     closed=True))
    pr = mat("case_print", "#a7a9ab", rough=.5)
    for k, (n, r) in enumerate(((3, .0033), (24, .0030), (4, .0036))):
        case.append(cyl("ic", r, .0002, (.024 + 0, -.165 + k * .013, .0305), pr, n))
    case.append(text("ct", "Neoruler", .0075, pr, .0002, loc=(.024, -.112, .0307), rot=(0, 0, 90)))
    for k in (0, 1):
        pts = [(.0568, -.100 - k * .012, .016), (.066, -.104 - k * .012, .012), (.075, -.107 - k * .011, .006)]
        case.append(tube("pull", pts, [.0012, .0026, .0030], mat("pull", "#26272a", rough=.6), 10))
    move_all(case, loc=(-.062, 0, 0), rot=(0, 0, -4))
    parts += case
    dark = GUN()
    for i in range(4):
        pts = [(-.0085, 0), (.0085, 0), (.0085, .010), (.0055, .0195), (-.0055, .0195), (-.0085, .010)]
        hole = [(.0032 * math.cos(t), .0125 + .0032 * math.sin(t)) for t in np.linspace(0, -2 * math.pi, 20)[:-1]]
        m = [poly("mod", pts, .0075, dark, .0010, holes=[hole] if i < 3 else [])]
        m.append(box("lip", (.0165, .0050, .0035), (0, .0028, .0090), dark, .0009, 2))
        if i == 3:
            m.append(cyl("pin", .0007, .012, (0, .0195, .0035), steel("satin"), 10, r2=.0002, rot=(-90, 0, 0)))
        parts += move_all(m, loc=(.108, .062 - i * .040, 0), rot=(0, 0, 8 - i * 6))
    return parts


def neocaliper():
    """NeoCaliper Kit: the two jaws, as if they were on a ruler. No ruler is included in the kit."""
    a = jaw_module(True)
    b = move_all(jaw_module(False), loc=(0, .030, 0))
    return move_all(a + b, rot=(0, 0, 18))


# ---------------------------------------------------------------- HOZO finishing

def neosander():
    """HOZO NeoSander: soft oval body, dark cap, striped slider and a clear sanding head."""
    grey = mat("sander_grey", "#8b8d91", .85, .34)
    dark = mat("sander_dark", "#26282b", .3, .42)
    sec = lambda st, n=40: [[(x, y, z) for x, y in superellipse(w, d, p, n)] for z, w, d, p in st]
    parts = [loft("body", sec([(.020, .0080, .0080, 2), (.0215, .0092, .0090, 2), (.030, .0104, .0100, 2.1),
                               (.038, .0135, .0122, 2.3), (.045, .0152, .0136, 2.4), (.052, .0157, .0140, 2.5),
                               (.128, .0165, .0146, 2.5)]), grey, angle=60),
             loft("cap", sec([(.1282, .0164, .0145, 2.5), (.137, .0164, .0145, 2.5), (.144, .0152, .0134, 2.4),
                              (.149, .0122, .0106, 2.3), (.1515, .0075, .0064, 2.2), (.152, .002, .0018, 2)]), dark,
                  angle=60),
             loft("seam", sec([(.1276, .0166, .01465, 2.5), (.1282, .0166, .01465, 2.5)]), dark),
             lathe("nose", [(0, .016), (.0052, .016), (.0078, .0185), (.0080, .0205)], dark, 36),
             cyl("shaft", .0026, .012, (0, 0, .006), steel("satin"), 20, .0004),
             cyl("collet", .0036, .004, (0, 0, .012), steel("dark"), 20, .0005)]
    clear = mat("head_clear", "#0b1412", 0, .05, alpha=.16)
    blade = loft("head", [[(x * w, y * t + o, z) for x, y in superellipse(1, 1, 2.4, 24)] for z, w, t, o in
                          ((.009, .0022, .0022, 0), (.003, .0021, .0021, 0), (-.001, .0034, .0017, 0),
                           (-.010, .0043, .0013, -.0004), (-.018, .0038, .0010, -.001), (-.0235, .0018, .0006, -.0016))],
                 clear, angle=60)
    parts.append(blade)
    parts.append(move(poly("sw", rrect(.0078, .0220, .0039, 8), .0004, dark, 0), (0, 0, 0), (90, 0, 0)))
    move(parts[-1], (0, -.01405, .1080))

    def stripes(d, w, h):
        for i in range(-6, 14):
            d.line((i * 24, h, i * 24 + h, 0), fill=(94, 149, 205, 255), width=9)
    sm = flat_tex("slider", (128, 170), stripes, (25, 49, 84, 255), rough=.4)
    s = extrude("slide", rrect(.0068, .0100, .0034, 8), .0012, sm, .0004)
    uv_plane(s)
    parts.append(move(move(s, rot=(90, 0, 0)), (0, -.0140, .1130)))
    ink = mat("ink", "#1c1d20", rough=.5)
    parts.append(move(text("t1", "HOZO", .0085, ink, .0002, rot=(90, 0, 0)), rot=(0, -90, 0)))
    move(parts[-1], (-.0035, -.01425, .078))
    parts.append(move(text("t2", "NeoSander | Sonic Sanding Tool", .0030, ink, .0002, rot=(90, 0, 0)), rot=(0, -90, 0)))
    move(parts[-1], (.0035, -.01415, .080))
    move_all(parts, loc=(0, 0, .024))
    move_all(parts, rot=(-90, 0, 0))
    move_all(parts, loc=(0, -.088, .0148))
    return move_all(parts, rot=(0, 0, -34))


def hozo():
    """HOZO Hobby Knife: its case open as a cutting mat, with blades, knife and storage."""
    tray = mat("hozo_tray", "#8794a8", rough=.5)
    deep = mat("hozo_deep", "#5f6b7e", rough=.55)
    W, D, H = .250, .178, .0155
    parts = [poly("tray", rrect(W, D, .013, 8), H, tray, .0022)]

    def grid(d, w, h):
        for i in range(0, 25):
            x = 24 + i * (w - 48) / 24
            d.line((x, 24, x, h - 24), fill=(206, 210, 214, 255), width=4 if i % 4 == 0 else 2)
        for j in range(0, 11):
            y = 24 + j * (h - 48) / 10
            d.line((24, y, w - 24, y), fill=(206, 210, 214, 255), width=4 if j % 5 == 0 else 2)
        for i in range(0, 7):
            d.text((34 + i * (w - 48) / 6, 40), str(i), font=font(22), fill=(225, 228, 230, 255))
    m = flat_tex("cut_mat", (1200, 500), grid, (83, 88, 94, 255), rough=.82)
    parts.append(poly("matbase", rrect(W - .012, .096, .004, 4), .0010, mat("mat_edge", "#50555b", rough=.8), .0003,
                      (0, .034, H - .0002)))
    parts.append(quad("mat", W - .014, .094, m, (0, .034, H + .00088)))
    parts.append(poly("bladewell", rrect(.150, .034, .004, 5), .0003, deep, 0, (-.038, -.038, H)))
    parts.append(poly("knifewell", rrect(.196, .0170, .003, 5), .0003, mat("well_dark", "#2c323c", rough=.6), 0,
                      (-.018, -.069, H)))
    st = steel("satin")
    shapes = [[(0, 0), (.006, 0), (.006, .017), (.0035, .024), (.0005, .017)],
              [(0, 0), (.006, 0), (.006, .014), (0, .024)],
              [(0, 0), (.006, 0), (.0060, .015), (.0052, .0245), (.0010, .016)],
              [(0, 0), (.006, 0), (.006, .016), (.0042, .016), (.0042, .024), (.0018, .024), (.0018, .016), (0, .016)],
              [(0, 0), (.006, 0), (.006, .0235), (0, .0235)]]
    for i in range(10):
        x = -.105 + i * .0148
        parts.append(box("rib", (.0016, .030, .0016), (x - .0048, -.038, H + .0008), tray, .0004, 2))
        sh = [(a, .026 - b) for a, b in shapes[i % 5]]
        parts.append(poly("blade", sh[::-1], .0006, st, .0001, (x, -.0515, H + .0007), (6, 0, 0)))
    knife = [cyl("k1", .0046, .092, (0, 0, 0), ALU(), 28, .0008), cyl("k2", .0050, .052, (0, 0, .092), BLACK(), 28, .0008),
             cyl("k3", .0038, .012, (0, 0, .144), steel("dark"), 24, .0006),
             box("k4", (.0050, .0008, .022), (0, 0, .166), st, .0002), box("kb", (.0050, .0020, .012), (0, -.0046, .112),
                                                                          steel("satin"), .0007, 2)]
    move_all(knife, rot=(0, 90, 0))
    parts += move_all(knife, loc=(-.112, -.069, H + .0046))
    parts.append(poly("lid", rrect(.060, .036, .004, 5), .0026, mat("smoke", "#20262c", 0, .18, alpha=.72), .0007,
                      (.083, -.037, H)))
    for x in (.066, .083, .100):
        parts.append(box("div", (.0010, .030, .0004), (x, -.037, H + .0028), deep))
    parts.append(poly("ringpad", rrect(.0180, .0180, .003, 5), .0012, GUN(), .0003, (.1065, -.0715, H)))
    parts.append(lathe("ring", [(.0052, .0012), (.0062, .0020), (.0068, .0012)],
                       mat("ring_blue", "#4b9be0", emit="#2f7fd0", emit_strength=.6), 32))
    move(parts[-1], (.1065, -.0715, H))
    parts.append(cyl("ringhole", .0050, .0004, (.1065, -.0715, H + .0011), mat("hole_black", "#020203", rough=.9), 28))
    parts.append(poly("notch", rrect(.046, .0060, .003, 6), .0003, deep, 0, (-.05, -D / 2 + .0028, H - .0003)))
    return parts


# ---------------------------------------------------------------- power tools

def wen():
    """WEN 6307: belt arm, angled motor body and cord."""
    body, rub = mat("wen_body", "#1a1b1d", rough=.62), mat("wen_grip", "#101112", rough=.85)
    org, zinc = mat("wen_orange", "#f0691c", rough=.5), mat("zinc", "#b4b9bd", .9, .36)
    ring = lambda x, w, h, cz=0, p=2.5: [(x, y, z + cz) for y, z in superellipse(w, h, p, 36)]
    parts = [loft("motor", [ring(0, .020, .022), ring(.003, .025, .027), ring(.020, .027, .029), ring(.028, .0285, .031),
                            ring(.030, .0300, .0325), ring(.100, .0300, .0325), ring(.112, .0285, .0310, .000),
                            ring(.122, .0265, .0290, -.001)], body, angle=45)]
    h, path = [], [(.118, 0.0, 0), (.140, -.003, 8), (.162, -.012, 24), (.185, -.026, 33), (.215, -.047, 36),
                   (.240, -.064, 36), (.246, -.068, 36)]
    size = [(.0268, .0290), (.0262, .0290), (.0250, .0285), (.0235, .0255), (.0225, .0230), (.0215, .0215), (.0150, .0150)]
    for (x, z, a), (w, t) in zip(path, size):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        h.append([(x + zz * s, y, z + zz * c) for y, zz in superellipse(w, t, 2.5, 36)])
    parts.append(loft("handle", h, rub, angle=50))
    for i in range(3):
        for sd in (1, -1):
            parts.append(box("vent", (.0028, .0020, .0230), (.088 + i * .0075, sd * .0295, .003), mat("vent", "#020202"),
                             .0006, 2, rot=(0, 22, 0)))
    for i in range(5):
        parts.append(move(box("rib", (.0020, .0470, .0016), (0, 0, 0), rub, .0006, 2, rot=(0, 36, 0)),
                          (.190 + i * .0095, 0, -.0035 - i * .0069)))
    im = photo("wen-6307.jpg").crop((912, 148, 1042, 282)).resize((780, 804), Image.LANCZOS)
    a = np.asarray(im).astype(float)
    al = np.clip((a[..., 0] - a[..., 2] - 60) / 70, 0, 1)
    art = np.dstack([np.full(al.shape, 240), np.full(al.shape, 105), np.full(al.shape, 28), al * 255])
    badge = Image.fromarray(art.astype("uint8"), "RGBA").rotate(-21, resample=Image.BICUBIC)
    bm = mat("wen_badge", rough=.5, alpha=.99, image=save(badge, "wen_badge"))
    parts.append(quad("badge", .040, .0412, bm, (.058, -.03035, 0), (90, 0, 0)))
    parts.append(tube("boot", [(.240, 0, -.063), (.266, 0, -.083)], [.0085, .0045], rub, 14))
    gear = [(-.052, -.020), (.004, -.026), (.004, .026), (-.030, .026), (-.060, .016), (-.064, -.006)]
    parts.append(move(move(extrude("gear", gear, .036, body, .003), rot=(90, 0, 0)), (0, .018, 0)))
    parts.append(cyl("hub", .0190, .006, (-.034, -.018, 0), rub, 40, .0015, rot=(90, 0, 0)))
    parts.append(cyl("hub2", .0100, .004, (-.034, -.024, 0), body, 32, .001, rot=(90, 0, 0)))
    guard = [(-.034 + .0215 * math.cos(math.radians(t)), -.0225, .0215 * math.sin(math.radians(t)))
             for t in range(-70, 131, 10)]
    parts.append(tube("trim", guard, .0011, zinc, 8))
    for i in range(4):
        parts.append(box("slot", (.0030, .003, .0100), (-.020 + i * .0065, -.0180, .0150), mat("vent", "#020202"), .0005))
    xa, xb, r1, r2 = -.030, -.232, .0145, .0078
    top = [(xa, r1), (xb, r2)]
    out = arc_pts(xb, 0, r2, 90, 270, 12) + arc_pts(xa, 0, r1, 270, 450, 12)
    inn = arc_pts(xb, 0, r2 - .0009, 90, 270, 12) + arc_pts(xa, 0, r1 - .0009, 270, 450, 12)
    grit = mat("belt", "#5f3327", rough=.95, normal=noise_normal("grit_n", 256, .12, 1.0, 11), normal_strength=.8)
    belt = extrude("belt", out, .0127, grit, 0, [inn[::-1]])
    uv_plane(belt, (1, 0, 0), (0, 0, 1), (0, 0, .02, .02))
    parts.append(move(move(belt, rot=(90, 0, 0)), (0, .00635, 0)))
    arm = [(-.060, -.0075), (-.060, .0080), (-.150, .0062), (-.226, .0046), (-.236, 0), (-.226, -.0046), (-.150, -.0055)]
    win = lambda x0, x1: [(x0, -.0022), (x0, .0022), (x1, .0022), (x1, -.0022)]
    for y in (-.0076, .0092):
        parts.append(move(move(extrude("arm", arm[::-1], .0016, zinc, .0003, [win(-.172, -.136), win(-.128, -.105)]),
                               rot=(90, 0, 0)), (0, y, 0)))
    parts.append(box("platen", (.120, .0120, .0016), (-.130, 0, .0095), zinc, .0004, 2, rot=(0, 1.9, 0)))
    parts.append(box("cover", (.066, .0050, .0190), (-.072, -.0105, -.001), body, .0020, 2, rot=(0, 2, 0)))
    for x in (-.232, -.212, -.196, -.094):
        parts.append(cyl("scr", .0036 if x < -.2 else .0026, .0022, (x, -.0090, 0), steel("satin"), 20, .0004,
                         rot=(90, 0, 0)))
    parts.append(cyl("tiproll", .0068, .0128, (xb, .0064, 0), rub, 24, rot=(90, 0, 0)))
    parts.append(box("rail", (.060, .014, .0040), (-.066, 0, .0215), zinc, .0008, 2, rot=(0, -9, 0)))
    parts.append(cyl("knob", .0075, .0120, (-.048, 0, .0265), org, 10, .0018))
    parts.append(box("trig", (.026, .012, .006), (.150, 0, .0270), org, .002, 2, rot=(0, 14, 0)))
    move_all(parts, rot=(0, -9.5, 0))
    low = min((o.matrix_world @ v.co).z for o in parts for v in o.data.vertices)
    move_all(parts, loc=(0, 0, -low))
    parts.append(tube("cord", [(.268, 0, -.038 - low), (.284, .002, .0060), (.300, .012, .0036), (.314, .040, .0036),
                               (.300, .080, .0036), (.250, .098, .0036), (.190, .096, .0036)], .0034, rub, 10,
                      smooth=6))
    return parts


def fanttik():
    """Fanttik F2 Pro: open bit case, cordless tool and clear shield."""
    case, inner = mat("f_case", "#3a3c40", .1, .52), mat("f_inner", "#1e1f22", rough=.6)
    ylw, st = mat("f_yellow", "#f4d81c", rough=.45), steel("satin")
    W = .262
    side = [(-.058, 0), (.056, 0), (.056, .056), (.020, .056), (.014, .050), (-.040, .022), (-.058, .012)]
    base = extrude("base", side, W, case, .0022)
    move(base, rot=(90, 0, 90))
    parts = [move(base, (-W / 2, 0, 0))]
    parts.append(box("well", (W - .026, .030, .0010), (0, .038, .0560), mat("f_deep", "#0a0a0b", rough=.8), .0003))
    parts.append(box("rack", (W - .036, .026, .0020), (0, -.0150, .0355), inner, .0008, 2, rot=(27.5, 0, 0)))
    pink, grey, red = (mat("stone_pink", "#c77fb4", rough=.95), mat("stone_grey", "#b9b5ac", rough=.95),
                       mat("stone_red", "#a03a3a", rough=.8))
    rng = random.Random(8)
    for i in range(19):
        x = -W / 2 + .030 + i * (W - .060) / 18
        bit = [cyl("sh", .0012, .038, (0, 0, 0), st, 12)]
        z = .038
        if i < 3:
            prof = ([(0, z), (.0030, z), (.0036, z + .006), (.0022, z + .012), (0, z + .0145)] if i < 2 else
                    [(0, z), (.0040, z), (.0040, z + .012), (0, z + .012)])
            bit.append(lathe("tip", prof, pink, 18))
        elif i < 5:
            bit.append(lathe("tip", [(0, z), (.0034, z), (.0034, z + .009), (.002, z + .012), (0, z + .0125)], grey, 18))
        elif i < 8:
            bit.append(cyl("tip", .0030, .005, (0, 0, z), red if i == 5 else BLACK(), 16, .0006))
        else:
            r = rng.uniform(.0011, .0022)
            bit.append(lathe("tip", [(0, z - .002), (.0009, z - .002), (r, z + .004), (r * rng.uniform(.4, 1), z + .009),
                                     (0, z + .0115)], steel("brushed" if i % 2 else "dark"), 12))
        move_all(bit, rot=(16, 0, 0))
        parts += move_all(bit, loc=(x, -.0165, .0250))
    lid = []
    outer, inn = rrect(W, .112, .012, 6), rrect(W - .012, .100, .008, 6)
    lid.append(loft("lidwall", [[(x, y, 0) for x, y in outer], [(x, y, .040) for x, y in outer],
                                [(x, y, .040) for x, y in inn], [(x, y, .004) for x, y in inn]], case, angle=30))

    def guide(d, w, h):
        d.text((28, 20), "Fanttik", font=font(46, True), fill=(244, 216, 28, 255))
        d.text((28, 74), "QUICK", font=font(34, True), fill=(235, 235, 235, 255))
        d.text((28, 110), "GUIDE", font=font(34, True), fill=(235, 235, 235, 255))
        for i in range(7):
            x = 262 + i * 100
            d.rounded_rectangle((x, 40, x + 24, 140), 8, outline=(220, 220, 220, 255), width=4)
            d.ellipse((x + 5, 60, x + 19, 74), outline=(220, 220, 220, 255), width=3)
            d.line((x + 12, 20, x + 12, 40), fill=(220, 220, 220, 255), width=4)
    gm = flat_tex("f_guide", (1000, 170), guide, (24, 25, 28, 255), rough=.6)
    lid.append(quad("panel", W - .014, .098, inner, (0, 0, .0044)))
    lid.append(quad("guide", W - .020, .0412, gm, (0, -.0270, .0048)))
    for cx, w in ((-.060, .110), (.072, .092)):
        lid.append(box("tr", (w, .0030, .0300), (cx, -.004, .019), inner, .001, 2))
        lid.append(box("tr2", (w, .040, .0030), (cx, .016, .033), mat("f_tray", "#2a2b2f", rough=.5), .001, 2))
    for i in range(4):
        c = cyl("drum", .0068, .0150, (-.098 + (i % 2) * .0150, -.001, .0400 + (i // 2) * .0145),
                mat("drum", "#5a3a30", rough=.95), 24, .0006, rot=(-90, 0, 0))
        lid += [c, cyl("dcore", .0035, .0004, (-.098 + (i % 2) * .0150, .0142, .0400 + (i // 2) * .0145), grey, 18,
                       rot=(-90, 0, 0))]
    lid += [cyl("tin", .0125, .0150, (-.048, 0, .050), mat("tin", "#aeb7c2", .6, .3), 36, .001, rot=(-90, 0, 0)),
            cyl("tincap", .0130, .0050, (-.048, .0145, .050), BLACK(), 36, .001, rot=(-90, 0, 0)),
            cyl("disc", .0120, .0010, (.070, .030, .046), steel("satin"), 40, .0002, rot=(-90, 0, 0)),
            cyl("dstem", .0012, .030, (.070, 0, .046), st, 12, rot=(-90, 0, 0)),
            cyl("mand", .0050, .009, (.045, .020, .046), BLACK(), 24, .001, rot=(-90, 0, 0)),
            cyl("mstem", .0012, .022, (.045, 0, .046), st, 12, rot=(-90, 0, 0)),
            lathe("collet", [(0, 0), (.0022, 0), (.0022, .008), (.0038, .010), (.0020, .018), (0, .018)], st, 16)]
    move(lid[-1], rot=(-90, 0, 0))
    move(lid[-1], (.094, 0, .046))
    move_all(lid, rot=(102, 0, 0))
    parts += move_all(lid, loc=(0, .080, .1130))
    tool = [lathe("t", [(0, .006), (.0060, .006), (.0128, .0075), (.0135, .009), (.0135, .042), (.0150, .050),
                        (.0168, .056), (.0170, .060), (.0170, .096)], mat("f_body", "#202225", .35, .4), 48, 40),
            lathe("t2", [(.0170, .0965), (.0172, .0970), (.0172, .142), (.0168, .144)], mat("f_body", "#202225"), 48, 40),
            lathe("knob", [(.0162, .144), (.0170, .145), (.0170, .160), (.0158, .162), (0, .162)],
                  mat("f_knob", "#8d9094", .9, .4), 48, 40),
            lathe("led", [(.0065, .0056), (.0112, .0056), (.0122, .0066)],
                  mat("f_led", "#e9f4ff", emit="#dcefff", emit_strength=1.6), 40),
            cyl("collar", .0056, .0120, (0, 0, -.006), BLACK(), 14, .0008),
            cyl("chuck", .0034, .0060, (0, 0, -.011), steel("dark"), 12, .0005)]
    for i in range(40):
        a = 2 * math.pi * i / 40
        tool.append(box("kn", (.0008, .0008, .0130), (.0171 * math.cos(a), .0171 * math.sin(a), .1525),
                        mat("f_knob", "#8d9094")))
    tool.append(cyl("ybtn", .0062, .0018, (0, -.0125, .020), ylw, 28, .0007, rot=(90, 0, 0)))
    tool.append(cyl("pbtn", .0050, .0010, (0, -.0166, .130), BLACK(), 28, .0004, rot=(90, 0, 0)))
    tool.append(move(text("brand", "Fanttik", .0115, ylw, .0002, rot=(90, 0, 0)), rot=(0, -90, 0)))
    move(tool[-1], (0, -.01712, .078))
    for i in range(5):
        tool.append(box("lv", (.0012, .0004, .0030), (.004, -.0169, .104 + i * .0038),
                        mat("f_green", "#4be04b", emit="#33dd33", emit_strength=1.2)))
    move_all(tool, rot=(-90, 0, 0))
    move_all(tool, rot=(0, 0, -72))
    parts += move_all(tool, loc=(-.050, -.132, .0172))
    clear = mat("shield", "#0b1412", 0, .04, alpha=.12)
    shield = [lathe("sring", [(.0095, 0), (.0135, 0), (.0135, .0090), (.0095, .0090), (.0095, 0)], clear, 36),
              poly("sflap", rrect(.026, .034, .005, 5), .0016, clear, .0004, (0, -.026, 0))]
    parts += move_all(shield, loc=(-.098, -.116, .0005), rot=(0, 0, -50))
    return parts


# ---------------------------------------------------------------- hand tools

def norske():
    """Norske 3 inch (76 mm) magnetic bit holder with its sliding screw sleeve."""
    blk, blue, sat = mat("phosphate", "#26272a", .7, .46), mat("norske_blue", "#1d1c5c", .4, .38), steel("satin")
    k = .0762 / 675
    hexr = .00635 / math.sqrt(3)
    ring = lambda z, r, n=6: [(r * math.cos(math.radians(60 * i + 30)), r * math.sin(math.radians(60 * i + 30)), z)
                              for i in range(6)]
    parts = [loft("hex", [ring(0, hexr * .80), ring(.0014, hexr), ring(.0062, hexr), ring(.0072, hexr * .80),
                          ring(.0100, hexr * .80), ring(.0112, hexr), ring(.0195, hexr), ring(.0208, hexr * .9)], blk,
                  angle=20),
             lathe("neck", [(0, .0200), (.0032, .0200), (.0027, .0225), (.0027, .0370), (.0034, .0395), (0, .0395)],
                   blue, 32, 40),
             loft("collar", [ring(.0390, hexr * .95), ring(.0400, hexr * 1.02), ring(.0425, hexr * 1.02)], blk, angle=20),
             lathe("sleeve", [(.0030, .0420), (.0050, .0420), (.0054, .0426), (.0054, .0756), (.0050, .0762),
                              (.0036, .0762), (.0034, .0700), (0, .0700)], sat, 48, 35)]
    parts.append(move(text("n", "NORSKE", .0034, mat("norske_etch", "#6d6a64", .6, .6), .0001, rot=(90, 0, 0)),
                      rot=(0, 90, 0)))
    move(parts[-1], (0, -.00542, .0600))
    parts.append(move(text("n2", "NORSKE", .0026, mat("norske_white", "#dfe0ea", rough=.5), .0001, rot=(90, 0, 0)),
                      rot=(0, 90, 0)))
    move(parts[-1], (0, -.00275, .0298))
    move_all(parts, rot=(-90, 0, 0))
    move_all(parts, loc=(0, -.038, .0054))
    return move_all(parts, rot=(0, 0, 118))


def craighill():
    """Craighill Metrolog: satin aluminium rule with a black sliding arm, partly extended."""
    al, blk = mat("craig_alu", "#e2e3e2", .75, .38), mat("craig_black", "#141414", .2, .55)
    k = .2032 / 369
    Y = lambda p: (319 - p) * k
    w = 46 * k
    body = [(-w / 2, Y(470)), (w / 2, Y(470)), (w / 2, Y(72))] + arc_pts(w / 2 - .010, Y(72), .010, 0, 78, 8) \
        + [(-w / 2, Y(53))]
    slot = rrect(.0050, .0520, .0025, 6, -w / 2 + .0075, Y(112))
    parts = [poly("rule", body, .0040, al, .0005, holes=[slot[::-1]])]
    ink = mat("craig_ink", "#2a2b2c", rough=.6)
    for i in range(9):
        y = Y(97 + i * 369 / 8)
        parts.append(box("t", (.0065, .00045, .0001), (w / 2 - .0036, y, .00404), ink))
        parts.append(text("n", str(i), .0036, ink, .0001, loc=(w / 2 - .0098, y, .00404), rot=(0, 0, -90)))
        for q in range(1, 4):
            if i < 8:
                parts.append(box("t", (.0030, .0003, .0001), (w / 2 - .0018, y - q * 369 / 32 * k, .00404), ink))
    xa = -w / 2 + .0075
    parts.append(poly("arm", rrect(.0098, (560 - 145) * k, .0049, 8, xa, Y(352)), .0030, blk, .0005, (0, 0, .0040)))
    dot = mat("craig_dot", "#2f3031", .5, .5)
    v, f = [], []
    for i in range(64):
        for x in (-.0022, 0, .0022):
            b = len(v)
            for a in range(6):
                v.append((xa + x + .00050 * math.cos(a * math.pi / 3), Y(185 + i * 5.4) + .00050 * math.sin(a * math.pi / 3),
                          .00705))
            f.append(tuple(range(b, b + 6)))
    parts.append(mesh_obj("dots", v, f, dot, smooth=False))
    for p in (152, 553):
        parts.append(cyl("sc", .0030, .0010, (xa, Y(p), .0068), steel("satin"), 24, .0003))
        parts.append(cyl("sch", .0013, .0003, (xa, Y(p), .0077), blk, 6))
    parts.append(cyl("dot", .0021, .0008, (xa, Y(167), .0068), mat("craig_yellow", "#f0c419", rough=.4), 24, .0002))
    foot = [(-w / 2, Y(584)), (w / 2 - .016, Y(584))] + arc_pts(w / 2 - .016, Y(584) + .016, .016, -90, 0, 8) \
        + [(w / 2, Y(540)), (-w / 2, Y(540))]
    parts.append(poly("foot", foot, .0040, al, .0005))
    return move_all(parts, rot=(0, 0, 74))


def klein():
    """Klein KNECT: orange case, clear lid, ratchet, driver handle and two rows of sockets."""
    org = mat("klein_orange", "#f0581a", rough=.5)
    blk, imp = BLACK(), mat("impact_black", "#1d1e20", .45, .5)
    W, D, H = .300, .148, .042
    oct_ = lambda w, d, c: [(-w / 2 + c, -d / 2), (w / 2 - c, -d / 2), (w / 2, -d / 2 + c), (w / 2, d / 2 - c),
                            (w / 2 - c, d / 2), (-w / 2 + c, d / 2), (-w / 2, d / 2 - c), (-w / 2, -d / 2 + c)]
    parts = [loft("tub", [[(x, y, z) for x, y in oct_(W - 2 * i, D - 2 * i, .014)] for i, z in
                          ((.004, 0), (.0025, .0015), (0, .006), (0, H), (.004, H), (.0045, H - .006))], org, angle=25)]
    parts.append(box("latch", (.054, .006, .040), (0, -D / 2 - .003, .024), blk, .0015, 2))
    for i, t in enumerate(("MOD", "BOX")):
        parts.append(text("mb", t, .0105, mat("klein_emboss", "#33353a", rough=.5), .0008,
                          loc=(0, -D / 2 - .0062, .0300 - i * .0115), rot=(90, 0, 0)))
    for x in (-.075, .075):
        parts.append(box("foot", (.030, .010, .005), (x, -D / 2 + .002, .0035), org, .0015, 2))
        parts.append(box("hinge", (.034, .008, .008), (x, D / 2 + .002, H), org, .0015, 2))
    white = mat("klein_print", "#d8d9da", rough=.5)
    top = H - .006
    rings = {"y": "#e8d44a", "b": "#2f8fd8", "n": "#9a6a32", "r": "#d83a3a", "g": "#19a58a", "p": "#8a5ad0",
             "l": "#7fd45a", "k": "#4a4b4e", "w": "#e8e8e8", "e": "#2f9d4a"}

    def socket(x, y, r, h, name, c):
        hx = [(r * .60 * math.cos(math.radians(60 * i)), r * .60 * math.sin(math.radians(60 * i))) for i in range(6)]
        out = [(r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 29)[:-1]]
        s = [poly("sk", out, h, imp, .0007, holes=[hx[::-1]]), cyl("skf", r * .7, .0006, (0, 0, h * .45), blk, 12),
             lathe("band", [(r, h * .30), (r + .00018, h * .31), (r + .00018, h * .45), (r, h * .46)],
                   mat("band_" + c, rings[c], rough=.5), 28)]
        s.append(wrap_text(name, r + .0001, h * .74, white, min(.0052, r * .62)))
        return move_all(s, loc=(x, y, top))

    def wrap_text(s, r, z, m, size):
        o = text("num", s, size, m, .0001, rot=(90, 0, 0))
        for v in o.data.vertices:
            a, d = v.co.x / r, -v.co.y
            v.co.x, v.co.y = (r + d) * math.sin(a), -(r + d) * math.cos(a)
        o.data.update()
        return move(o, (0, 0, z))

    back = [("8", "y"), ("10", "b"), ("11", "n"), ("12", "r"), ("13", "g"), ("14", "p"), ("15", "l"), ("17", "k")]
    front = [("1/4", "r"), ("5/16", "y"), ("3/8", "b"), ("7/16", "n"), ("1/2", "k"), ("9/16", "r"), ("5/8", "p"),
             ("11/16", "w"), ("3/4", "e")]
    x = -.052
    for i, (n, c) in enumerate(back):
        r = .0088 + i * .00062
        parts += socket(x + r, .008, r, .022 + i * .0007, n, c)
        x += 2 * r + .0031
    x = -.112
    for i, (n, c) in enumerate(front):
        r = .0082 + i * .00070
        parts += socket(x + r, -.053, r, .020 + i * .0011, n, c)
        x += 2 * r + .0026
    parts += [cyl("ad", .0088, .012, (-.133, -.053, top), imp, 28, .001),
              box("adq", (.0070, .0070, .0120), (-.133, -.053, top + .018), imp, .0008, 2)]
    rat = [poly("rhead", [(.0185 * math.cos(t), .0185 * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 41)[:-1]],
                .0130, imp, .0016, holes=[[(.0105 * (1 + .09 * (i % 2)) * math.cos(-i * math.pi / 12),
                                            .0105 * (1 + .09 * (i % 2)) * math.sin(-i * math.pi / 12))
                                           for i in range(24)]]),
           poly("rbar", [(.0150, -.0090), (.0400, -.0065), (.1900, -.0085), (.2060, -.0060), (.2090, 0), (.2060, .0060),
                         (.1900, .0085), (.0400, .0065), (.0150, .0090)], .0085, imp, .0014, (0, 0, .0022))]
    rat.append(text("kt", "KLEIN TOOLS", .0115, white, .0002, loc=(.120, 0, .0109),
                    font="/System/Library/Fonts/Supplemental/Rockwell.ttc"))
    parts += move_all(rat, loc=(-.108, -.0225, top + .001))
    grip = [lathe("grip", [(0, 0), (.0110, 0), (.0135, .004), (.0135, .060), (.0120, .068), (.0125, .076), (.0110, .080),
                           (0, .080)], mat("klein_grip", "#26272a", rough=.8), 24, 30),
            lathe("collar", [(0, .080), (.0105, .080), (.0112, .084), (.0112, .098), (.0125, .100), (.0125, .112),
                             (.0090, .114), (0, .114)], mat("klein_lime", "#c3d21f", rough=.45), 12, 20)]
    move_all(grip, rot=(0, -90, 0))
    parts += move_all(grip, loc=(.136, .045, top + .0130))
    ext = [cyl("e1", .0105, .030, (0, 0, 0), imp, 30, .001), cyl("e2", .0072, .042, (0, 0, .030), imp, 28, .0008),
           cyl("e3", .0060, .014, (0, 0, .072), imp, 6, .0006)]
    move_all(ext, rot=(0, 90, 0))
    parts += move_all(ext, loc=(-.135, .050, top + .0105))
    bh = [cyl("b1", .0085, .018, (0, 0, 0), imp, 28, .001), cyl("b2", .0040, .050, (0, 0, .018), steel("satin"), 20, .0006)]
    move_all(bh, rot=(0, 90, 0))
    parts += move_all(bh, loc=(-.132, .026, top + .0085))
    for i in range(5):
        parts.append(lathe("bit", [(0, 0), (.0030, 0), (.0030, .0080), (.0018, .0120), (.0004, .0145), (0, .0145)], imp,
                           6, 20))
        move(parts[-1], (-.130 + i * .0130, .008, top))
    clear = mat("klein_lid", "#0d1212", 0, .06, alpha=.13)
    lw, ld = W - .004, D - .002
    lid = [loft("lid", [[(x, y, z) for x, y in oct_(lw - 2 * i, ld - 2 * i, .014)] for i, z in
                        ((0, 0), (0, .024), (.003, .029))], clear, angle=25)]
    for y in (-.045, .045):
        lid.append(box("lrib", (lw * .62, .0022, .0020), (0, y, .0298), clear, .0005))
    lid.append(box("lrim", (lw - .030, .0030, .0040), (0, -ld / 2, .002), clear, .0008))
    for i, t in enumerate(("KLEIN", "TOOLS")):
        lid.append(move(text("lt", t, .0165, mat("klein_lid_text", "#39424a", 0, .2, alpha=.5), .0010), rot=(0, 180, 0)))
        move(lid[-1], (0, .012 - i * .0175, .0285), (0, 0, 0))
    move_all(lid, loc=(0, ld / 2, 0))
    move_all(lid, rot=(100, 0, 0))
    parts += move_all(lid, loc=(0, D / 2 + .006, H + .002))
    return parts


BUILD = {
    "neoruler": neoruler,
    "neocaliper": neocaliper,
    "neosander": neosander,
    "wen-6307": wen,
    "fanttik-f2-pro": fanttik,
    "hozo": hozo,
    "magnetic-bit-sleeve": norske,
    "craighill-metrolog-ruler": craighill,
    "klein-knect-essential": klein,
}
