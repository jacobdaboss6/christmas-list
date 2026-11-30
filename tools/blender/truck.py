"""An unbadged full-size crew-cab pickup, plus the SunShade panels fitted to its glass.

Built around its own origin: nose toward -Y, wheels on z=0, centred on x=0.
"""
from lib import *  # noqa: F401,F403

# Cab cross-sections: (height, front y, rear y, half width)
CAB = [(1.200, 1.90, 4.14, .955), (1.215, 1.915, 4.13, .950), (1.50, 2.270, 4.07, .885), (1.80, 2.665, 3.99, .800),
       (1.875, 2.800, 3.93, .770), (1.925, 2.980, 3.80, .690), (1.948, 3.200, 3.60, .520)]

# Side window corners as (y, z): bottom-rear, bottom-front, top-front, top-rear.
SIDES = {
    "front": [(3.06, 1.235), (2.20, 1.235), (2.74, 1.790), (3.05, 1.800)],
    "rear": [(4.02, 1.240), (3.16, 1.235), (3.15, 1.800), (3.88, 1.795)],
}


def cab_half_width(z):
    return float(np.interp(z, [c[0] for c in CAB], [c[3] for c in CAB]))


def windshield(u, v, inset=0.0):
    """A point on the windshield. u runs -1..1 across and v runs 0..1 up."""
    half = .80 - .115 * v
    bow = .115 * (1 - u * u) * (1 - .25 * v)
    return (u * half, 1.885 + .800 * v - bow + inset * .80, 1.205 + .600 * v + .020 * (1 - u * u) - inset * .60)


def glass_patch(name, fn, m, nu=20, nv=8, flip=False):
    v = [fn(i / nu, j / nv) for j in range(nv + 1) for i in range(nu + 1)]
    f = []
    for j in range(nv):
        for i in range(nu):
            a = j * (nu + 1) + i
            q = (a, a + 1, a + nu + 2, a + nu + 1)
            f.append(tuple(reversed(q)) if flip else q)
    return mesh_obj(name, v, f, m, angle=80)


def side_fn(key, s, off=0.0):
    """A point on a side window, `off` metres outside the painted cab. Uses the cab's own shape."""
    c = [Vector((0, *p)) for p in SIDES[key]]

    def fn(u, v):
        p = (c[0].lerp(c[1], u)).lerp(c[3].lerp(c[2], u), v)
        return ((cab_half_width(p.z) + off) * s, p.y, p.z)
    return fn


def build():
    paint = mat("truck_paint", "#3d4a50", 0.35, 0.34, coat=0.6)
    trim, rubber = mat("truck_trim", "#111315", rough=.55), mat("tyre", "#121314", rough=.9)
    dark, alloy = mat("truck_dark", "#060708", rough=.8), mat("alloy", "#8b9094", .85, .38)
    P = []
    # Lower body: a loft from nose to tail. Each station is (y, half width, bottom, top, crown).
    st = [(.03, .80, .60, 1.02, .00), (.06, .88, .53, 1.10, .01), (.16, .945, .47, 1.155, .02), (.45, .985, .44, 1.185, .035),
          (1.00, .995, .42, 1.205, .045), (1.70, .995, .40, 1.215, .040), (1.95, .995, .40, 1.205, .020),
          (3.00, .995, .40, 1.215, .010), (4.16, .995, .40, 1.225, .005)]

    def ring(y, w, z0, z1, crown):
        half = [(0, z0), (w * .80, z0), (w * .95, z0 + .05), (w * .985, z0 + .16), (w, (z0 + z1) / 2 + .03),
                (w * .992, z1 - .16), (w * .965, z1 - .055), (w * .91, z1 - .012), (w * .70, z1 + crown * .55),
                (w * .36, z1 + crown * .95), (0, z1 + crown)]
        return [(x, y, z) for x, z in half] + [(-x, y, z) for x, z in reversed(half[1:-1])]
    body = loft("body", [ring(*s) for s in st], paint, angle=28)
    P.append(body)
    bed = loft("bed", [ring(4.20, .995, .42, 1.225, 0), ring(5.0, .995, .44, 1.235, 0), ring(5.78, .990, .48, 1.24, 0),
                       ring(5.83, .965, .52, 1.22, 0)], paint, angle=28)
    boolean(bed, box("cut", (1.66, 1.48, .62), (0, 5.00, 1.07)))
    bed = shade(bed, 28)
    P += [bed, box("liner", (1.655, 1.475, .012), (0, 5.00, .768), trim)]
    for i in range(9):
        P.append(box("rib", (.045, 1.46, .012), (-.72 + i * .18, 5.00, .778), trim))
    for wy in (.98, 4.72):
        for s in (1, -1):
            c = cyl("arch", .455, .34, (s * .83, wy, .405), dark, 40, rot=(0, 90 * s, 0))
            tgt = P[0] if wy < 3 else P[1]
            boolean(tgt, c)
            shade(tgt, 28)
            pts = [(s * 1.000, wy + .468 * math.cos(math.radians(a)), .405 + .468 * math.sin(math.radians(a)))
                   for a in range(-8, 189, 8)]
            P.append(tube("flare", pts, .030, trim, 8))
            P.append(cyl("well", .450, .02, (s * .665, wy, .405), dark, 32, rot=(0, 90 * s, 0)))
            P += wheel(s, wy, rubber, alloy, dark)
    # Cab: pillars and roof as one loft, with the glass laid over it.
    rings = []
    for z, y0, y1, w in CAB:
        r = rrect(2 * w, y1 - y0, min(.10, w * .2), 5, 0, (y0 + y1) / 2)
        rings.append([(x, y - (.095 * (1 - (x / w) ** 2) if y < (y0 + y1) / 2 and z < 1.9 else 0), z) for x, y in r])
    P.append(loft("cab", rings, paint, angle=32))
    for s in (1, -1):
        for yy in (2.02, 3.11, 4.10):
            P.append(box("doorgap", (.004, .008, .62), (s * .9965, yy, .87), dark))
        P.append(box("sill", (.03, 2.16, .012), (s * .965, 3.06, 1.196), trim, .004, 1))
        for yy in (2.92, 3.96):
            P.append(box("handle", (.030, .165, .030), (s * 1.005, yy, 1.035), paint, .010, 2))
        P.append(box("mirror_arm", (.12, .05, .05), (s * 1.00, 2.20, 1.245), trim, .012, 2))
        P.append(box("mirror", (.185, .095, .225), (s * 1.135, 2.19, 1.320), trim, .030, 3))
        P.append(tube("step", [(s * .93, 1.62, .36), (s * 1.02, 1.74, .345), (s * 1.02, 4.02, .345), (s * .93, 4.12, .36)],
                      .040, trim, 10, smooth=4))
        P.append(box("lamp", (.33, .16, .165), (s * .735, .070, .985), mat("lens", "#39444b", 0, .1), .035, 3,
                     rot=(0, 0, s * 13)))
        P.append(box("lampbar", (.27, .03, .024), (s * .735, -.012, 1.030), mat("drl", "#aab6bf", rough=.3), .006, 2,
                     rot=(0, 0, s * 13)))
        P.append(box("fog", (.15, .04, .055), (s * .70, .035, .565), dark, .015, 2, rot=(0, 0, s * 10)))
        P.append(box("tail", (.10, .05, .34), (s * .935, 5.800, 1.02), mat("tail_red", "#5c0f12", rough=.2), .02, 2))
    P.append(box("grille", (1.16, .08, .42), (0, .040, .900), trim, .06, 3))
    for i in range(5):
        P.append(box("slat", (1.04, .03, .026), (0, -.004, .770 + i * .066), mat("slat", "#2a2d30", .5, .4), .008, 1))
    P.append(box("bumper", (1.84, .17, .22), (0, .045, .575), mat("bumper", "#43484c", .85, .38), .06, 3))
    P.append(box("skid", (1.30, .12, .12), (0, .10, .435), trim, .03, 2))
    P.append(box("rbumper", (1.82, .14, .18), (0, 5.88, .60), alloy, .04, 2))
    P.append(box("cowl", (1.56, .13, .014), (0, 1.795, 1.238), trim, .004, 1, rot=(10, 0, 0)))
    for s in (-.36, .30):
        P.append(box("wiper", (.60, .012, .010), (s, 1.80, 1.262), dark, .003, 1, rot=(6, 0, 4)))

    black_glass = mat("cabin_dark", "#07090b", rough=.4)
    P.append(glass_patch("ws_back", lambda u, v: windshield(u * 2 - 1, v, .030), black_glass))
    for key in SIDES:
        for s in (1, -1):
            P.append(glass_patch("sw_back", side_fn(key, s, .004), black_glass, 8, 8, flip=s > 0))
    return P


def wheel(s, y, rubber, alloy, dark):
    tyre = lathe("tyre", [(.245, -.125), (.330, -.132), (.385, -.122), (.403, -.095), (.405, 0), (.403, .095),
                          (.385, .122), (.330, .132), (.245, .125)], rubber, 48, 50)
    rim = lathe("rim", [(0, .055), (.050, .060), (.060, .085), (.066, .050), (.215, .035), (.236, .095), (.250, .118),
                        (.256, .110), (.256, -.100), (.20, -.100)], dark, 40, 40)
    parts = [tyre, rim, cyl("cap", .048, .020, (0, 0, .082), dark, 24, .005)]
    for i in range(6):
        sp = box("spoke", (.190, .058, .030), (.148, 0, .088), alloy, .010, 2, rot=(0, 4, 0))
        parts.append(move(sp, rot=(0, 0, 60 * i)))
    parts.append(lathe("lip", [(.232, .095), (.250, .121), (.257, .116), (.250, .100)], alloy, 48))
    for i in range(44):
        parts.append(move(box("lug", (.012, .022, .070), (.402, 0, .078 if i % 2 else -.078), rubber),
                          rot=(0, 0, 360 / 44 * i)))
    move_all(parts, rot=(0, 90 * s, 0))
    return move_all(parts, loc=(s * .855, y, .405))


def glass():
    """See-through outer glass, kept apart so the phone can draw it with live reflections."""
    g = mat("glass_truck", "#06090a", 0, .03, alpha=.10)
    out = [glass_patch("g_ws", lambda u, v: windshield(u * 2 - 1, v, -.012), g)]
    for key in SIDES:
        for s in (1, -1):
            out.append(glass_patch("g_side", side_fn(key, s, .022), g, 8, 8, flip=s > 0))
    return out


def quilt_tex():
    """Soft reflective foam with sewn fold lines."""
    w, h = 1024, 512
    x = np.arange(w)[None].repeat(h, 0) / w * 9
    y = np.arange(h)[:, None].repeat(w, 1) / h
    fold = np.minimum(x % 1, 1 - x % 1)
    v = 214 - 70 * np.exp(-(fold / .014) ** 2) + 12 * np.sin((x % 1) * math.pi) + 5 * np.sin(y * 9 + x * 2)
    v += blur_array(np.random.default_rng(6).standard_normal((h, w)), 3) * 34
    rgb = np.clip(v, 0, 255)[..., None] * np.array([1, 1.003, 1.012])
    return save(Image.fromarray(np.clip(rgb, 0, 255).astype("uint8")), "quilt")


def sunshade():
    """WeatherTech SunShade. Returns (windshield panel, extra panels in the full kit)."""
    foil = mat("shade_foil", "#e4e7ea", .30, .48, image=quilt_tex())
    edge = mat("shade_edge_band", "#17181a", rough=.8)

    def panel(name, fn, nu, nv, notch=False):
        o = glass_patch(name, fn, foil, nu, nv)
        layer = o.data.uv_layers.new(name="UVMap")
        for lp in o.data.loops:
            k = lp.vertex_index
            layer.data[lp.index].uv = ((k % (nu + 1)) / nu, (k // (nu + 1)) / nv)
        rim = [fn(i / 24, 0) for i in range(25)] + [fn(1, i / 10) for i in range(1, 11)]
        rim += [fn(1 - i / 24, 1) for i in range(1, 25)] + [fn(0, 1 - i / 10) for i in range(1, 10)]
        return [o, tube("band", rim, .0065, edge, 8, closed=True)]

    def ws(u, v):
        uu, vv = (u * 2 - 1) * .965, .025 + v * .945
        notch = .13 * math.exp(-((uu / .115) ** 4)) * max(0, (v - .55) / .45)
        p = windshield(uu, vv - notch, .012)
        crease = abs(((u * 9) % 1) - .5) * 2
        return (p[0], p[1] + .006 * crease, p[2] - .004 * crease)
    front = panel("windshield", ws, 54, 14)
    kit = []
    for key in SIDES:
        for s in (1, -1):
            f = side_fn(key, s, .013)
            g = (lambda f_: lambda u, v: f_(.03 + .94 * u, .03 + .94 * v))(f)
            side = panel("side", g, 12, 8)
            if s > 0:
                side[0].data.flip_normals()
            kit += side
    return front, kit
