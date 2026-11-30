"""Build the whole place: cabin, workshop, carport, shore, dock, desert and lights.

    python place.py [wide] [tall] [place name ...]

Renders test shots into the work folder. Set SPP for samples and EXPOSURE for brightness.
"""
import random

import layout as L
import truck
from surfaces import *  # noqa: F401,F403
from layout import F

ZONES = {}
LIGHTS = []
rnd = random.Random(26)
WARM, LAMP = "#ffb469", "#ffc98c"


def add(zone, weight, *objs):
    """Put objects in a zone. A higher weight gives them more texture detail."""
    for o in objs:
        for q in (o if isinstance(o, (list, tuple)) else [o]):
            ZONES.setdefault(zone, []).append((q, weight))


def light(kind, loc, power, color, size=.1, rot=None, **kw):
    li = bpy.data.lights.new("li", kind)
    li.energy, li.color = power, lin(color)
    if kind == "AREA":
        li.shape = "RECTANGLE"
        li.size, li.size_y = size if hasattr(size, "__len__") else (size, size)
    elif kind != "SUN":
        li.shadow_soft_size = size
    for k, v in kw.items():
        setattr(li, k, v)
    o = link(bpy.data.objects.new("li", li))
    o.location = loc
    if rot:
        o.rotation_euler = [math.radians(a) for a in rot]
    LIGHTS.append(o)
    return o


def principled(m):
    return next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")


# ---------------------------------------------------------------- small props

def mug(x, y, z, c, turn=0):
    m = mat("mug_" + c, c, rough=.35)
    body = lathe("mug", [(0, 0), (.034, 0), (.038, .004), (.040, .088), (.0375, .088), (.0355, .008), (0, .007)],
                 m, 24, 50)
    ear = tube("ear", [(.038, 0, .070), (.062, 0, .068), (.064, 0, .030), (.038, 0, .024)], .005, m, 8, smooth=3)
    return move_all([body, ear], loc=(x, y, z), rot=(0, 0, turn))


def bottle(x, y, z, glass_c, cap_c, h=.16, r=.021, lab="#d8cfb8"):
    m = mat("sauce_" + glass_c, glass_c, rough=.12, coat=.5)
    o = [lathe("b", [(0, 0), (r, 0), (r, h * .58), (r * .5, h * .74), (r * .42, h * .86), (0, h * .86)], m, 20, 40),
         cyl("cap", r * .52, h * .16, (0, 0, h * .84), mat("cap_" + cap_c, cap_c, rough=.4), 16, .001),
         lathe("lab", [(r + .0004, h * .12), (r + .0004, h * .48)], mat("lab_" + lab, lab, rough=.8), 20)]
    return move_all(o, loc=(x, y, z))


def chili(x, y, z, c, turn, s=1.0):
    pts = [(0, 0, .009), (.018 * s, .002, .010), (.040 * s, .007 * s, .009), (.060 * s, .018 * s, .006)]
    o = [tube("ch", pts, [.0065 * s, .0085 * s, .0062 * s, .0012], mat("chili" + c, c, rough=.25, coat=.4), 10),
         tube("st", [(0, 0, .009), (-.008, 0, .012), (-.016, .002, .018)], .0016, mat("stem", "#49652e", rough=.7), 6)]
    return move_all(o, loc=(x, y, z), rot=(0, 0, turn))


def book(x, y, z, w, d, h, c, title=None, ink="#d8b45e"):
    cover, page = mat("bk" + c, c, rough=.6), mat("pages", "#e6dcc2", rough=.9)
    o = [box("bk", (w, d, h), (0, 0, h / 2), cover, .0015, 1),
         box("pg", (w * .78, .004, h * .97), (0, d / 2 - .001, h / 2), page)]
    if title:
        t = text("sp", title, min(w * .52, .018), mat("foil" + ink, ink, .4, .45), .0004, rot=(90, 0, 0))
        move(t, rot=(0, 90, 0))
        o.append(move(t, (0, -d / 2 - .0004, h / 2)))
    return move_all(o, loc=(x, y, z))


def spool(x, y, z, c):
    r = [lathe("sp", [(.028, -.032), (.098, -.032), (.100, -.030), (.100, -.028), (.052, -.028), (.052, .028),
                      (.100, .028), (.100, .030), (.098, .032), (.028, .032), (.028, -.032)],
               mat("spool", "#26282b", rough=.6), 28, 30),
         lathe("fil", [(.052, -.026), (.084, -.026), (.087, 0), (.084, .026), (.052, .026)],
               mat("fil" + c, c, rough=.4), 28)]
    move_all(r, rot=(0, 90, 0))
    return move_all(r, loc=(x, y, z))


def cushion(name, w, d, h, m, loc, rot=(0, 0, 0)):
    o = box(name, (w, d, h), (0, 0, 0), m)
    bevel(o, min(h * .42, .07), 3)
    apply(o)
    for v in o.data.vertices:
        k = max(0, 1 - (2 * v.co.x / w) ** 2) * max(0, 1 - (2 * v.co.y / d) ** 2)
        v.co.z += math.copysign(h * .16 * k, v.co.z)
    return move(shade(o, 60), loc, rot)


def gift(x, y, z, w, d, h, paper, rib, turn):
    p, r = mat("wrap" + paper, paper, rough=.55), mat("rib" + rib, rib, rough=.35)
    o = [box("g", (w, d, h), (0, 0, h / 2), p, .003, 1),
         box("r1", (.028, d + .003, h + .003), (0, 0, h / 2), r),
         box("r2", (w + .003, .028, h + .003), (0, 0, h / 2), r)]
    return move_all(o, loc=(x, y, z), rot=(0, 0, turn))


def bow(x, y, z, rib, turn=0):
    r, o = mat("rib" + rib, rib, rough=.35), []
    for a in (25, 155, 205, 335):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        pts = [(0, 0, .004), (.030 * c, .030 * s, .030), (.066 * c, .066 * s, .026), (.060 * c, .060 * s, .006),
               (0, 0, .004)]
        o.append(ribbon("bow", pts, .022, .0012, r, (-s, c, 0), 4))
    return move_all(o, loc=(x, y, z), rot=(0, 0, turn))


def luminaria_mat():
    """Paper that glows brightest near the candle."""
    m = mat("luminaria", "#e2b06a", rough=.9, emit="#ff9a3c", emit_strength=2.6)
    if m.get("ready"):
        return m
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.0
    mr.inputs["From Max"].default_value = 0.30
    nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
    r = nt.nodes.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    e.new(.4)
    for el, (p, c) in zip(e, ((0.0, "#ffc46a"), (.4, "#ff9a3a"), (1.0, "#8a4312"))):
        el.position, el.color = p, (*lin(c), 1)
    nt.links.new(mr.outputs[0], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], principled(m).inputs["Emission Color"])
    m["ready"] = True
    return m


def lantern(x, y, z=0):
    """A luminaria: a folded paper bag, weighted with sand, with a candle inside."""
    m = luminaria_mat()
    w, d, h = .062, .045, .255
    rings = []
    for zz, k in ((0, 1), (.10, 1.03), (.20, 1.0), (h, 1.06)):
        rings.append([(px * k, py * k, zz + (.006 * ((i % 2) * 2 - 1) if zz == h else 0))
                      for i, (px, py) in enumerate(rrect(2 * w, 2 * d, .006, 1))])
    outer = loft("bag", rings, m, cap=False, angle=25)
    inner = loft("bag_in", [[(a * .96, b * .96, c) for a, b, c in r] for r in rings[::-1]], m, cap=False, angle=25)
    light("POINT", (x, y, z + .13), 1.5, "#ff9440", .05)
    return move_all([outer, inner], loc=(x, y, z), rot=(0, 0, rnd.uniform(-25, 25)))


def bulbs(path, zone="plants", step=.22, sag=0.0, r=.011, color="#ffce85"):
    """A run of small warm bulbs along a wire."""
    pts = [Vector(p) for p in path]
    wire = []
    for a, b in zip(pts, pts[1:]):
        n = max(2, int((b - a).length / step))
        for i in range(n):
            t = i / n
            p = a.lerp(b, t)
            p.z -= sag * 4 * t * (1 - t)
            wire.append(p)
    wire.append(pts[-1])
    g = glow("bulb" + color, color, 9)
    for p in wire:
        o = lathe("bulb", [(0, -r * 1.7), (r * .8, -r * .8), (r, 0), (r * .6, r), (0, r * 1.2)], g, 6, 80)
        add(zone, 1, move(o, tuple(p)))
    add(zone, 1, tube("wire", [tuple(p) for p in wire], .0026, mat("wire_dark", "#0d0f0c", rough=.8), 4))


# ---------------------------------------------------------------- cabin

def cabin():
    K, H = "kitchen", "home"
    floor = planks("floor", "#8a5a36", "#6d4429", "x", "xy", .13, 1.9)
    log = planks("logs", "#8b6443", "#744f33", "x", "xz", .21, 3.4, "#2a1c12", .7)
    log_y = planks("logs_y", "#8b6443", "#744f33", "y", "yz", .21, 3.4, "#2a1c12", .7)
    cap = mat("cut_cap", "#d9c9a6", rough=.85)
    beam = wood("beam", "#6f4a2d", "#523420", "x", 4, .7)
    beam_y = wood("beam_y", "#6f4a2d", "#523420", "y", 4, .7)
    post = wood("post", "#6f4a2d", "#523420", "z", 4, .7)
    plaster = mottled("plaster", "#d9cdb4", "#cbbd9f", 2.2, .92)
    base = mottled("foundation", "#6d655c", "#8b8174", 5, .95)
    for zone, x0, x1 in ((K, -5.0, -.70), (H, -.70, 5.0)):
        cx, w = (x0 + x1) / 2, x1 - x0
        add(zone, 1.1, box("floor", (w, 7.4, .06), (cx, 3.7, F - .03), floor))
        add(zone, .5, box("base", (w, 7.5, F - .06), (cx, 3.7, (F - .06) / 2), base))
        add(zone, .8, box("back", (w, .16, 2.6), (cx, 7.48, F + 1.3), log))
        add(zone, .5, box("backcap", (w, .17, .02), (cx, 7.48, F + 2.61), cap))
        add(zone, .5, box("sill", (w, .12, .10), (cx, -.02, F + .05), beam))
    add(K, .8, box("left", (.16, 7.56, 2.6), (-5.08, 3.78, F + 1.3), log_y))
    add(K, .5, box("leftcap", (.17, 7.56, .02), (-5.08, 3.78, F + 2.61), cap))
    add(H, .5, box("rsill", (.12, 7.4, .10), (5.02, 3.7, F + .05), beam_y))
    for x, y in ((-5, -.02), (5.02, -.02), (5.02, 4.2), (5.02, 7.42)):
        add(K if x < 0 else H, .5, box("post", (.16, .16, 2.6), (x, y, F + 1.3), post, .01, 1))
    # The apron hangs on this post behind the island, so one view can show every kitchen gift.
    add(K, .6, box("hookpost", (.14, .14, 2.22), (-1.84, 6.02, F + 1.11), post, .01, 1))
    add(K, 1, cyl("hook", .007, .075, (-1.84, 5.96, 2.132), mat("iron", "#1b1c1e", .6, .5), 12, .002, rot=(90, 0, 0)))
    add(K, .4, box("beam", (4.3, .13, .18), (-2.85, 2.25, 2.51), beam, .01, 1))
    for y in (2.25, 4.2):
        add(H, .4, box("beam", (5.72, .13, .18), (2.16, y, 2.51), beam, .01, 1))
    add(H, .4, box("rbeam", (.13, 7.5, .18), (5.02, 3.7, 2.82), beam_y, .01, 1))
    # Inside walls are cut low so the back rooms can be seen.
    add(H, .8, box("part", (5.6, .10, 1.0), (2.2, 4.22, F + .5), plaster),
        box("partcap", (5.6, .13, .03), (2.2, 4.22, F + 1.015), cap))
    for x in (-.70, 1.50):
        add(H, .8, box("part", (.10, 2.0, 1.1), (x, 6.4, F + .55), plaster),
            box("pc", (.13, 2.0, .03), (x, 6.4, F + 1.115), cap))
    night, frame = glow("night_glass", "#2c4a78", .55), mat("win_frame", "#e0d6c0", rough=.6)

    def window(zone, cx, y, z, w, h, axis="x"):
        o = [box("pane", (w, .02, h), (0, 0, 0), night), box("mv", (.03, .05, h), (0, -.01, 0), frame),
             box("mh", (w, .05, .03), (0, -.01, 0), frame)]
        for s in (1, -1):
            o += [box("fv", (.07, .07, h + .14), (s * (w / 2 + .035), -.01, 0), frame, .006, 1),
                  box("fh", (w, .07, .07), (0, -.01, s * (h / 2 + .035)), frame, .006, 1)]
        if axis == "y":
            move_all(o, rot=(0, 0, 90))
        add(zone, 1, move_all(o, loc=(cx, y, z)))

    window(K, -1.72, 7.39, F + 1.62, 1.05, .85)
    window(H, 2.72, 7.39, F + 1.78, 1.15, .75)
    window(K, -4.99, 3.95, F + 1.50, 1.1, .95, "y")
    kitchen(K)
    coffee(K)
    tea(K)
    bath(H)
    study(H)
    living(H)
    step = mottled("step", "#7d7468", "#978c7d", 4, .95)
    add(H, .7, box("step1", (2.0, .42, .20), (.85, -.30, .10), step, .015, 1),
        box("step2", (2.3, .42, .10), (.85, -.68, .05), step, .015, 1))
    bulbs([(-5.0, -.08, 2.86), (-1.7, -.08, 2.86), (1.7, -.08, 2.86), (5.06, -.08, 2.86)], sag=.22, step=.20)
    bulbs([(5.10, 0, 2.80), (5.10, 3.7, 2.80), (5.10, 7.4, 2.80)], sag=.18, step=.20)


def cabinet_mats():
    return (mat("cabinet", "#33503f", rough=.5), mat("cabinet_dark", "#263d30", rough=.5),
            mat("brass_set", "#b08d45", .9, .35))


def kitchen(Z):
    cab, cabd, brass = cabinet_mats()
    top = wood("butcher", "#a8764a", "#84552f", "x", 5, .42)
    soap = mottled("soapstone", "#3b4142", "#525a5a", 7, .4)
    iron = mat("iron", "#1b1c1e")
    add(Z, 3.2, box("island_top", (2.06, 1.00, .045), (-2.75, 5.15, L.ISLAND - .0225), top, .006, 2))
    add(Z, .8, box("island", (1.90, .84, .80), (-2.75, 5.15, F + .475), cab),
        box("kick", (1.8, .74, .08), (-2.75, 5.15, F + .04), cabd))
    for i in range(3):
        x = -3.37 + i * .62
        add(Z, .9, box("door", (.56, .02, .62), (x, 4.72, F + .48), cabd, .004, 1),
            box("pull", (.14, .02, .012), (x, 4.70, F + .73), brass, .004, 1))
    add(Z, .9, box("run", (4.1, .60, .86), (-2.80, 7.09, F + .43), cab),
        box("runtop", (4.16, .65, .04), (-2.80, 7.07, F + .88), soap, .005, 1),
        box("splash", (4.1, .012, .52), (-2.80, 7.392, F + 1.16), tiles("subway", "#d8d1bd", "#c9c1aa")))
    for i in range(6):
        add(Z, .7, box("door", (.62, .02, .70), (-4.50 + i * .68, 6.78, F + .46), cabd, .004, 1),
            box("pull", (.14, .02, .012), (-4.50 + i * .68, 6.76, F + .76), brass, .004, 1))
    add(Z, 1, box("range", (.76, .64, .02), (-3.02, 7.06, F + .905), mat("hob", "#0c0d0e", rough=.2), .004, 1))
    for x in (-3.20, -2.84):
        for y in (6.93, 7.20):
            b = lathe("burner", [(.05, 0), (.085, 0), (.085, .012), (.05, .012)], iron, 20, 30)
            add(Z, 1, move(b, (x, y, F + .915)))
    pot = mat("enamel", "#8b2e2e", rough=.22, coat=.5)
    add(Z, 1.6, move_all([lathe("pot", [(0, 0), (.115, 0), (.125, .012), (.125, .115), (.128, .118), (.118, .135),
                                        (.06, .152), (0, .156)], pot, 36, 40),
                          cyl("knob", .016, .022, (0, 0, .155), brass, 16, .004)], loc=(-3.20, 6.95, F + .927)))
    for s in (1, -1):
        add(Z, 1, tube("lug", [(-3.20 + s * .12, 6.92, F + 1.03), (-3.20 + s * .165, 6.92, F + 1.035),
                               (-3.20 + s * .165, 6.98, F + 1.035), (-3.20 + s * .12, 6.98, F + 1.03)],
                       .008, pot, 8, smooth=3))
    pan = mat("cast_iron", "#17181a", .3, .6)
    add(Z, 1.4, move_all([lathe("pan", [(0, 0), (.12, 0), (.142, .045), (.139, .045), (.117, .006), (0, .006)],
                                pan, 32, 40),
                          box("ph", (.17, .026, .012), (.215, 0, .036), pan, .005, 2)],
                         loc=(-2.84, 6.95, F + .927), rot=(0, 0, -62)))
    hood = [[(x, y, z) for x, y in rrect(w, d, .01, 1, -3.02, 7.39 - d / 2)]
            for z, w, d in ((F + 1.62, .80, .46), (F + 1.70, .80, .46), (F + 2.02, .32, .28), (F + 2.55, .32, .28))]
    add(Z, .8, loft("hood", hood, cabd, angle=20))
    shelf = wood("shelf", "#9a6c44", "#764c2c", "x", 5, .5)
    for z in (F + 1.45, F + 1.85):
        add(Z, 1, box("shelf", (1.05, .24, .03), (-4.18, 7.27, z), shelf, .004, 1))
    for i, c in enumerate(("#d9cfba", "#8ea08c", "#d9cfba", "#b57b4a", "#d9cfba", "#48605a")):
        b = lathe("bowl", [(0, 0), (.03, 0), (.062, .05), (.059, .05), (.028, .006), (0, .006)],
                  mat("sb" + c, c, rough=.35), 20, 50)
        add(Z, 1, move(b, (-4.60 + (i % 3) * .19, 7.27, F + 1.466 + (i // 3) * .40)))
    add(Z, 1, mug(-4.0, 7.27, F + 1.466, "#8b2e2e", 20), mug(-3.86, 7.27, F + 1.466, "#d4a84b", -30),
        bottle(-3.95, 7.28, F + 1.866, "#3c5a2c", "#1b1c1e", .24, .032))
    add(Z, 1, box("sink", (.56, .42, .01), (-1.72, 7.05, F + .902), mat("steel_set", "#8f9494", .6, .4), .004, 1),
        box("basin", (.50, .36, .006), (-1.72, 7.05, F + .906), mat("basin", "#3a3e40", .4, .4)))
    add(Z, 1, tube("tap", [(-1.72, 7.30, F + .90), (-1.72, 7.30, F + 1.17), (-1.72, 7.24, F + 1.24),
                           (-1.72, 7.12, F + 1.22), (-1.72, 7.10, F + 1.15)], .011, brass, 10, smooth=4))
    # The pump kit makes more sense with a water jug nearby.
    jug = [lathe("jug", [(0, 0), (.125, 0), (.133, .012), (.133, .10), (.127, .11), (.133, .12), (.133, .21),
                         (.127, .22), (.133, .23), (.133, .30), (.10, .355), (.032, .385), (.030, .425), (0, .425)],
                 mat("jug", "#4f86a8", rough=.15, coat=.4), 28, 30),
           cyl("jc", .034, .03, (0, 0, .42), mat("jugcap", "#dfe3e4", rough=.5), 20, .004)]
    add(Z, 1.2, move_all(jug, loc=(-1.02, 6.96, F + .90)))
    # Interest: hot sauce and hot peppers.
    add(Z, 2.4, box("board", (.30, .20, .018), (-2.22, 4.92, L.ISLAND + .009),
                    wood("board", "#8c5a33", "#6a4022", "x", 7, .5), .006, 2, rot=(0, 0, 8)))
    for x, y, c, t, s in ((-2.31, 4.90, "#c4201a", 12, 1.1), (-2.27, 4.96, "#c4201a", 60, 1),
                          (-2.22, 4.88, "#e0801a", -20, 1), (-2.17, 4.95, "#3f7a2c", 150, 1.1),
                          (-2.28, 4.87, "#e0801a", 200, .9)):
        add(Z, 2.4, chili(x, y, L.ISLAND + .018, c, t, s))
    add(Z, 2.4, bottle(-2.12, 4.97, L.ISLAND + .018, "#9c1f14", "#1a5c34", .165, .020),
        bottle(-2.06, 4.90, L.ISLAND, "#c2571a", "#161616", .150, .022, "#e8dcae"))
    for x in (-3.15, -2.35):
        p = lathe("pend", [(.012, .16), (.02, .15), (.075, .07), (.125, 0), (.120, 0), (.07, .066), (.012, .14)],
                  mat("pendant", "#26382e", rough=.4), 28, 60)
        add(Z, 1, move(p, (x, 5.30, F + 1.78)))
        add(Z, .6, tube("cord", [(x, 5.30, F + 1.93), (x, 5.30, F + 2.5)], .004, mat("wire_dark", "#0d0f0c"), 5),
            cyl("bulb", .03, .03, (x, 5.30, F + 1.81), glow("bulb_big", "#ffd9a0", 12), 14, .01))
        light("SPOT", (x, 5.30, F + 1.80), 46, LAMP, .07, (0, 0, 0), spot_size=2.5, spot_blend=.7)
        light("POINT", (x, 5.30, F + 1.74), 6, LAMP, .06)
    light("AREA", (-3.02, 7.06, F + 1.60), 5, LAMP, (.6, .3))
    light("POINT", (-4.2, 6.9, F + 2.2), 9, WARM, .2)


def coffee(Z):
    cab, cabd, brass = cabinet_mats()
    add(Z, 3.0, box("ctop", (.62, 1.90, .04), (-4.69, 2.05, L.COFFEE - .02),
                    wood("coffee_top", "#a8764a", "#84552f", "y", 5, .42), .005, 2))
    add(Z, .8, box("cbase", (.56, 1.84, .86), (-4.72, 2.05, F + .43), cab))
    for i in range(3):
        add(Z, .8, box("cd", (.02, .56, .70), (-4.43, 1.44 + i * .61, F + .46), cabd, .004, 1),
            box("cp", (.02, .12, .012), (-4.41, 1.44 + i * .61, F + .74), brass, .004, 1))
    add(Z, 1, box("cshelf", (.20, 1.5, .03), (-4.90, 2.05, F + 1.58),
                  wood("shelf_y", "#9a6c44", "#764c2c", "y", 5, .5), .004, 1))
    for i, c in enumerate(("#d9cfba", "#8b2e2e", "#48605a", "#d4a84b", "#d9cfba")):
        add(Z, 1, mug(-4.90, 1.46 + i * .14, F + 1.595, c, rnd.uniform(-40, 40)))
    add(Z, 1, cyl("tin", .045, .13, (-4.90, 2.34, F + 1.595), mat("tin_green", "#2f5d4a", .2, .4), 24, .004),
        cyl("tin", .045, .10, (-4.90, 2.50, F + 1.595), mat("tin_cream", "#d8c79c", .2, .4), 24, .004))
    blk, knob = mat("kettle_black", "#17191b", .3, .38), wood("knobw", "#8a5a36", "#6d4429", "z")
    ket = [lathe("ket", [(0, 0), (.078, 0), (.082, .006), (.062, .112), (.058, .118), (.02, .128), (0, .130)],
                 blk, 32, 40),
           cyl("kk", .010, .022, (0, 0, .128), knob, 14, .003),
           tube("spout", [(.066, 0, .028), (.105, 0, .035), (.108, 0, .090), (.125, 0, .128), (.152, 0, .134)],
                [.009, .008, .0065, .0055, .005], blk, 10),
           tube("kh", [(-.060, 0, .108), (-.115, 0, .125), (-.130, 0, .085), (-.122, 0, .030)], .0085, blk, 8,
                smooth=4)]
    move_all(ket, rot=(0, 0, -40))
    add(Z, 2, move_all(ket, loc=(-4.70, 2.72, L.COFFEE)))
    gr = [cyl("g1", .050, .10, (0, 0, 0), blk, 28, .006),
          cyl("g2", .043, .09, (0, 0, .10), mat("grinder", "#b7babb", .7, .35), 28, .004),
          cyl("g3", .046, .010, (0, 0, .19), blk, 28, .003),
          box("arm", (.15, .016, .006), (.06, 0, .206), blk, .002, 1),
          cyl("gk", .012, .04, (.128, 0, .206), knob, 12, .004)]
    add(Z, 2, move_all(gr, loc=(-4.74, 1.36, L.COFFEE), rot=(0, 0, 30)))
    light("AREA", (-4.80, 2.05, F + 1.54), 9, LAMP, (.12, 1.3))
    light("POINT", (-4.45, 2.05, F + 2.15), 10, LAMP, .12)


def tea(Z):
    add(Z, 1.0, box("rug", (2.35, 1.95, .012), (-2.60, 1.70, F + .006),
                    rug("rug_tea", "#8b2e2e", "#d8c7a0", "#23352c"), .003, 1))
    tw = wood("tea_table", "#7d5536", "#5f3d25", "x", 6, .4)
    add(Z, 3.2, box("ttop", (1.20, .84, .035), (-2.60, 1.74, L.TEA - .0175), tw, .008, 2))
    for sx in (1, -1):
        for sy in (1, -1):
            add(Z, .8, box("tleg", (.06, .06, .30), (-2.60 + sx * .52, 1.74 + sy * .34, F + .155), tw, .006, 1))
    for x, y, t, c in ((-3.58, 1.72, 4, "#48605a"), (-1.62, 1.78, -6, "#b5813a"), (-2.58, .86, 0, "#8b2e2e")):
        add(Z, 1, cushion("zabuton", .56, .56, .10, mottled("cush" + c, c, c, 30, .95), (x, y, F + .062), (0, 0, t)))
    # Interests: gongfu tea ware, and loose-leaf tea.
    clay = mat("yixing", "#6e3524", rough=.5)
    pot = [lathe("tp", [(0, 0), (.026, 0), (.040, .014), (.044, .030), (.036, .048), (.020, .056), (.022, .058),
                        (.008, .064), (0, .065)], clay, 32, 60),
           cyl("tk", .006, .009, (0, 0, .064), clay, 12, .003),
           tube("ts", [(.038, 0, .024), (.056, 0, .032), (.068, 0, .052)], [.009, .0065, .0045], clay, 10),
           tube("thd", [(-.038, 0, .044), (-.066, 0, .046), (-.066, 0, .018), (-.040, 0, .016)], .0045, clay, 8,
                smooth=4)]
    move_all(pot, rot=(0, 0, 30))
    add(Z, 3, box("ttray", (.24, .16, .016), (-3.00, 1.50, L.TEA + .008),
                  wood("bamboo", "#c29a5c", "#a67d42", "x", 9, .5), .004, 1, rot=(0, 0, 22)))
    add(Z, 3, move_all(pot, loc=(-3.02, 1.50, L.TEA + .016)))
    cake = lathe("cake", [(0, 0), (.052, 0), (.060, .010), (.050, .020), (0, .022)],
                 mottled("cakewrap", "#d9cdaf", "#c4b48d", 22, .9), 28, 50)
    add(Z, 3, cyl("caddy", .034, .085, (-2.20, 1.98, L.TEA), mat("caddy", "#24463a", .1, .35), 28, .004),
        cyl("caddylid", .035, .022, (-2.20, 1.98, L.TEA + .086), mat("caddy_gold", "#b08d45", .8, .35), 28, .004),
        move(cake, (-2.24, 1.84, L.TEA)))
    # A paper floor lamp lights the tea table.
    add(Z, 1, box("andon", (.20, .20, .42), (-3.72, 2.62, F + .25), glow("andon", "#ffd08a", 2.2), .006, 1))
    for sx in (1, -1):
        for sy in (1, -1):
            add(Z, .6, box("af", (.014, .014, .50), (-3.72 + sx * .105, 2.62 + sy * .105, F + .25), tw))
    light("POINT", (-3.40, 2.25, F + .62), 9, LAMP, .12)
    light("POINT", (-2.55, 2.25, F + 1.85), 17, LAMP, .14)


def bath(Z):
    brass = cabinet_mats()[2]
    add(Z, .9, box("btile", (2.1, 3.1, .012), (.40, 5.82, F + .006),
                   tiles("bath_floor", "#8fa39a", "#7d9288", "xy", .10, .10, "#c9c6b8", .4, 0)),
        box("bwall", (2.1, .012, 1.25), (.40, 7.392, F + .625),
            tiles("bath_wall", "#cfd6c9", "#bec8bb", "xz", .075, .15, "#e6e2d4", .3, 0)))
    wd = wood("vanity", "#7c5233", "#5c3a22", "x", 5, .5)
    add(Z, .9, box("van", (1.50, .50, .56), (.40, 7.13, F + .54), wd))
    add(Z, 3.4, box("vtop", (1.56, .56, .04), (.40, 7.10, L.VANITY - .02),
                    mottled("marble", "#b3afa4", "#99968d", 3.5, .3, 8), .005, 2))
    for x in (.02, .78):
        add(Z, .8, box("vd", (.70, .02, .46), (x, 6.87, F + .54), wd, .004, 1),
            box("vp", (.12, .02, .012), (x, 6.85, F + .70), brass, .003, 1))
    vessel = lathe("vessel", [(0, .004), (.09, .004), (.155, .07), (.175, .105), (.168, .105), (.148, .072),
                              (.085, .014), (0, .014)], mat("basin_white", "#e6e2d6", rough=.2, coat=.5), 36, 60)
    add(Z, 2, move(vessel, (.88, 7.10, L.VANITY)))
    add(Z, 1, tube("vtap", [(.88, 7.33, L.VANITY), (.88, 7.33, L.VANITY + .20), (.88, 7.28, L.VANITY + .24),
                            (.88, 7.21, L.VANITY + .22)], .009, brass, 10, smooth=4))
    mirror = [lathe("mir", [(0, 0), (.33, 0), (.33, .012), (0, .012)],
                    mottled("mirror", "#59707c", "#8da0a6", 1.3, .2), 48, 30),
              lathe("mirf", [(.325, 0), (.350, 0), (.350, .022), (.325, .022)], brass, 48, 30)]
    move_all(mirror, rot=(90, 0, 0))
    add(Z, 1.2, move_all(mirror, loc=(.40, 7.385, F + 1.62)))
    for x in (-.22, 1.02):
        add(Z, 1, cyl("sc", .045, .17, (x, 7.31, F + 1.55), glow("sconce", "#ffe0b0", 4), 20, .01))
        light("POINT", (x, 7.14, F + 1.64), 5.5, LAMP, .06)
    add(Z, 1, box("towel", (.34, .03, .42), (-.63, 6.30, F + .86), mottled("towel", "#d8c9a4", "#cbb98f", 40, 1),
                  .01, 1, rot=(0, 0, 90)))
    light("POINT", (.4, 6.0, F + 2.0), 9, LAMP, .15)


def study(Z):
    wd, blk = wood("desk", "#8b5f3b", "#6b4527", "x", 5, .45), mat("monitor", "#131416", rough=.45)
    add(Z, 3.2, box("desk", (1.62, .66, .035), (2.74, 7.05, L.DESK - .0175), wd, .005, 2))
    for x in (1.98, 3.50):
        add(Z, .7, box("dl", (.05, .58, .70), (x, 7.05, F + .35), wd, .006, 1))

    def ui(d, w, h):
        """A generic smart-home dashboard with no real names or data."""
        d.rectangle((0, 0, w, h), fill=(16, 28, 24, 255))
        for i in range(4):
            for j in range(2):
                x, y = 24 + i * 120, 70 + j * 110
                on = (i + j) % 3 == 0
                d.rounded_rectangle((x, y, x + 106, y + 96), 12, fill=(58, 74, 60, 255) if on else (34, 50, 42, 255))
                d.ellipse((x + 12, y + 12, x + 40, y + 40), fill=(222, 178, 84, 255) if on else (112, 134, 120, 255))
        d.rounded_rectangle((24, 22, 250, 48), 12, fill=(60, 84, 70, 255))

    scr = mat("screen", rough=.3, image=label("screen", (512, 300), ui))
    img = next(n for n in scr.node_tree.nodes if n.type == "TEX_IMAGE")
    scr.node_tree.links.new(img.outputs["Color"], principled(scr).inputs["Emission Color"])
    principled(scr).inputs["Emission Strength"].default_value = 1.5
    add(Z, 1.2, box("mon", (.62, .025, .365), (2.50, 7.24, L.DESK + .33), blk, .006, 2),
        box("neck", (.05, .03, .18), (2.50, 7.27, L.DESK + .10), blk),
        box("foot", (.24, .17, .010), (2.50, 7.25, L.DESK + .005), blk, .004, 1))
    add(Z, 2.2, quad("scr", .596, .340, scr, (2.50, 7.2268, L.DESK + .33), (90, 0, 0)))
    add(Z, 2.4, box("kb", (.36, .125, .014), (2.44, 6.90, L.DESK + .007), mat("kb", "#2a2c2f", rough=.6), .004, 1))
    keys = mat("keys", "#d8d0bb", rough=.6)
    for r in range(4):
        for c in range(13):
            add(Z, 1.6, box("k", (.0215, .0215, .006), (2.288 + c * .0253, 6.858 + r * .027, L.DESK + .017), keys))
    # Interest: a small single-board computer and a sensor.
    pcb, sil = mat("pcb", "#1f6b3c", rough=.5), mat("pi_metal", "#a9adb0", .7, .4)
    board = [box("p", (.085, .056, .002), (0, 0, .006), pcb),
             box("u1", (.017, .0135, .016), (.036, -.016, .015), sil),
             box("u2", (.017, .0135, .016), (.036, .002, .015), sil),
             box("eth", (.021, .016, .0135), (.034, .020, .0138), sil),
             box("soc", (.015, .015, .003), (-.008, .002, .0085), sil),
             box("gpio", (.051, .005, .008), (-.012, .0245, .011), blk)]
    add(Z, 2.8, move_all(board, loc=(3.28, 7.14, L.DESK), rot=(0, 0, 14)))
    add(Z, 2.4, cyl("sensor", .030, .026, (3.40, 7.02, L.DESK), mat("sensor", "#e4e0d4", rough=.5), 28, .006),
        cyl("sled", .004, .001, (3.40, 7.02, L.DESK + .026), glow("sled", "#7fe0a0", 4), 10))
    add(Z, 1.4, mug(3.30, 6.86, L.DESK, "#48605a", 130))
    light("AREA", (2.5, 7.18, L.DESK + .33), 1.3, "#cfe8d8", (.55, .3), (90, 0, 0))
    light("POINT", (3.0, 6.75, F + 1.75), 15, LAMP, .10)
    bookshelf(Z)
    ch = mottled("chair", "#48605a", "#3d534e", 30, .95)
    add(Z, .8, cushion("seat", .48, .46, .08, ch, (2.35, 6.22, F + .46)),
        box("stem", (.06, .06, .38), (2.35, 6.22, F + .22), blk))
    for a in range(5):
        leg = move(box("cl", (.28, .04, .03), (.14, 0, 0), blk, .006, 1), rot=(0, 0, 72 * a))
        add(Z, .5, move(leg, (2.35, 6.22, F + .05)))


def bookshelf(Z):
    side = wood("bookcase", "#7a5030", "#5a3820", "z", 5, .5)
    flat = wood("bookcase_x", "#7a5030", "#5a3820", "x", 5, .5)
    x0, x1, y0 = 3.74, 4.86, 7.24
    for x in (x0, x1):
        add(Z, .9, box("bs", (.035, .30, 2.06), (x, y0, F + 1.03), side, .003, 1))
    for z in (.08, .50, .90, 1.32, 1.72, 2.06):
        add(Z, 1.4, box("bsh", (x1 - x0, .29, .028), ((x0 + x1) / 2, y0, F + z), flat, .003, 1))
    cols = ["#5c2b26", "#2b4739", "#b08a45", "#39485c", "#8a6b4c", "#d1c3a0", "#6f3d2b", "#51685c"]
    for z in (.094, .514, .914, 1.734):
        x = x0 + .05
        while x < x1 - .10:
            w, h = rnd.uniform(.022, .046), rnd.uniform(.20, .30)
            add(Z, .9, book(x + w / 2, y0 - .03, F + z, w, rnd.uniform(.15, .20), h, rnd.choice(cols)))
            x += w + .0015
            if rnd.random() < .06:
                x += .10
    # Interest: the four classics named in interests.json, with headphones for audiobooks.
    x = x0 + .19
    for t, c, w, h in (("TAO TE CHING", "#24463a", .034, .232), ("THE ART OF WAR", "#8b2e2e", .032, .226),
                       ("THE ANALECTS", "#1f3350", .038, .238), ("I CHING", "#b5813a", .050, .246)):
        add(Z, 3.4, book(x + w / 2, y0 - .05, F + 1.334, w, .17, h, c, t, "#2a1608" if t == "I CHING" else "#e2bf6a"))
        x += w + .003
    add(Z, 2, box("bookend", (.012, .13, .16), (x + .010, y0 - .05, F + 1.414), mat("iron", "#1b1c1e"), .003, 1))
    for xx in (x0 + .05, x0 + .09, x0 + .13):
        add(Z, 1.4, book(xx, y0 - .04, F + 1.334, .034, .17, rnd.uniform(.20, .25), rnd.choice(cols)))
    hp, pad = mat("hp", "#1c1e21", rough=.45), mat("hp_pad", "#3b302a", rough=.8)
    cx, cz, y = 4.62, F + 1.334, y0 - .05
    band = [(-.075, .05), (-.078, .12), (-.045, .178), (0, .192), (.045, .178), (.078, .12), (.075, .05)]
    add(Z, 2.4, tube("band", [(cx + a, y, cz + b) for a, b in band], .008, hp, 10, smooth=4))
    for s in (1, -1):
        add(Z, 2.4, cyl("cup", .042, .024, (cx + s * .068, y, cz + .046), hp, 24, .006, rot=(0, s * 90, 0)),
            cyl("pad", .040, .018, (cx + s * .066, y, cz + .046), pad, 24, .007, rot=(0, -s * 90, 0)))
    light("AREA", (4.30, 6.80, F + 2.34), 24, LAMP, (.8, .10), (30, 0, 0))


def living(Z):
    add(Z, 1.0, box("rug", (3.3, 2.5, .014), (3.0, 2.0, F + .007),
                    rug("rug_home", "#24463a", "#cfb98a", "#7a2a28", .42), .003, 1))
    sofa = mottled("sofa", "#5b6446", "#4f583c", 28, .95)
    sx, sy = 2.55, 3.66
    add(Z, .9, box("sb", (1.96, .86, .20), (sx, sy, F + .22), sofa, .05, 2),
        box("sback", (1.96, .22, .52), (sx, sy + .34, F + .56), sofa, .08, 3))
    for s in (1, -1):
        add(Z, .9, box("sarm", (.20, .86, .36), (sx + s * .98, sy, F + .46), sofa, .08, 3),
            cushion("sc", .86, .64, .16, sofa, (sx + s * .44, sy - .10, F + .40)))
    for x, c, t in ((1.86, "#b5813a", 16), (3.22, "#8b2e2e", -14)):
        add(Z, 1.1, cushion("pillow", .42, .42, .13, mottled("pil" + c, c, c, 30, .95), (x, sy + .13, F + .68),
                            (68, 0, t)))
    lw = wood("armwood", "#9c6b40", "#7a4e2b", "x", 5, .5)
    linen = mottled("linen", "#cdbf9f", "#bdae8c", 34, .95)
    arm = [cushion("as", .60, .60, .15, linen, (0, 0, .40)), cushion("ab", .60, .58, .14, linen, (0, .30, .70), (74, 0, 0))]
    for s in (1, -1):
        arm += [box("ar", (.055, .70, .035), (s * .35, .02, .62), lw, .012, 2),
                box("al", (.045, .045, .60), (s * .35, -.28, .31), lw, .01, 1),
                box("al2", (.045, .045, .74), (s * .35, .32, .37), lw, .01, 1, rot=(8, 0, 0))]
    move_all(arm, rot=(0, 0, -62))
    add(Z, 1, move_all(arm, loc=(4.25, 2.15, F)))
    add(Z, 2.4, cyl("stab", .24, .025, (3.45, 2.25, F + .47), wood("sidetable", "#7c5233", "#5c3a22", "x", 6, .45),
                    40, .006))
    for a in (30, 150, 270):
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        add(Z, .6, tube("stl", [(3.45 + .06 * c, 2.25 + .06 * s, F + .47), (3.45 + .20 * c, 2.25 + .20 * s, F)],
                        .013, lw, 8))
    flat_book = move_all(book(0, 0, 0, .030, .15, .22, "#1f3350"), rot=(0, 90, 0))
    add(Z, 2, move_all(flat_book, loc=(3.30, 2.22, F + .511), rot=(0, 0, 20)),
        mug(3.56, 2.17, F + .496, "#d9cfba", 40))
    # The Shade Mini lights this corner.
    light("POINT", (3.45, 2.25, 1.80), 42, "#ffcf8f", .07)
    light("AREA", (3.45, 2.25, 2.12), 10, "#ffcf8f", .14, (180, 0, 0))
    tree(.30, 3.02, F)
    # The first gift holds the gift card, so it has no bow.
    for i, (p, r, x, y, w, d, h, t) in enumerate((
            ("#8b2e2e", "#d4a84b", .95, 2.30, .34, .25, .165, 26), ("#24463a", "#f0e6cf", .42, 2.05, .40, .30, .22, -12),
            ("#cdbb8f", "#8b2e2e", -.18, 2.28, .30, .30, .26, 18), ("#31506b", "#d4a84b", -.42, 2.78, .26, .20, .14, 48),
            ("#cdbb8f", "#24463a", .98, 2.92, .24, .34, .12, -30))):
        add(Z, 1.2 if i else 2.2, gift(x, y, F, w, d, h, p, r, t))
        if i:
            add(Z, 1.2, bow(x, y, F + h, r, t))
    light("POINT", (.72, 2.0, F + 1.5), 9, LAMP, .15)


def tree(x, y, z):
    """A Christmas tree made of needle sprays, with warm lights and glass ornaments."""
    P = "plants"
    add(P, 1, cyl("trunk", .05, 1.0, (x, y, z + .02), mat("trunk", "#4a3322", rough=.95), 10, r2=.02),
        cyl("stand", .20, .06, (x, y, z), mat("iron", "#1b1c1e"), 20, .01))
    for m in (mat("needle1", "#24492f", rough=.9, double=True), mat("needle2", "#37633b", rough=.9, double=True)):
        v, f = [], []
        for _ in range(2600):
            t = rnd.random() ** .75
            rr = .80 * (1 - t) ** .92 + .03
            a, d = rnd.uniform(0, 6.283), rr * rnd.uniform(.45, 1.0) ** .5
            c = Vector((d * math.cos(a), d * math.sin(a), .26 + t * 1.78 - d * .20))
            out = Vector((math.cos(a), math.sin(a), -.28 + rnd.uniform(-.25, .25))).normalized()
            side = out.cross(Vector((0, 0, 1))).normalized()
            s, w = rnd.uniform(.045, .085) * (1.1 - t * .4), rnd.uniform(.005, .010)
            up = Vector((0, 0, rnd.uniform(-.014, .014)))
            n = len(v)
            v += [c - side * w, c + side * w, c + out * s + up, c - out * s * .3 - up]
            f += [(n, n + 1, n + 2), (n + 1, n, n + 3)]
        add(P, 1, move(mesh_obj("needles", v, f, m, smooth=False), (x, y, z)))
    bark = mat("trunk", "#4a3322", rough=.95)
    for k in range(64):
        t = (k + .5) / 64
        a, rr = k * 2.4 + .4, (.80 * (1 - t) ** .92 + .03) * .92
        z0 = z + .30 + t * 1.76
        add(P, 1, tube("branch", [(x, y, z0), (x + rr * math.cos(a), y + rr * math.sin(a), z0 - rr * .22)],
                       [.008, .003], bark, 4))
    bulb = glow("bulb#ffce85", "#ffce85", 9)
    for k in range(80):
        t = (k + .5) / 80
        a, rr = k * 2.4, .80 * (1 - t) ** .92 + .035
        o = lathe("tb", [(0, -.014), (.009, 0), (0, .014)], bulb, 6, 80)
        add(P, 1, move(o, (x + rr * math.cos(a), y + rr * math.sin(a), z + .22 + t * 1.80 - rr * .20)))
    for k in range(26):
        t = (k + .5) / 28
        a, rr = k * 2.02 + 1, .80 * (1 - t) ** .92 + .02
        c = ("#8b2e2e", "#d4a84b", "#d9d2bf")[k % 3]
        prof = [(0, -.030)] + [(.030 * math.cos(q), .030 * math.sin(q)) for q in (-1.0, -.5, 0, .5, 1.0)] + [(0, .030)]
        o = lathe("orn", prof, mat("orn" + c, c, .4, .25), 12, 80)
        add(P, 1, move(o, (x + rr * math.cos(a), y + rr * math.sin(a), z + .20 + t * 1.80 - rr * .20)))
    star = []
    for i in range(10):
        r = .095 if i % 2 == 0 else .040
        star.append((r * math.sin(i * math.pi / 5), r * math.cos(i * math.pi / 5)))
    s = move(extrude("star", star[::-1], .022, glow("star", "#ffd88c", 5), .004), rot=(90, 0, 18))
    add(P, 1, move(s, (x, y, z + 2.16)))
    light("POINT", (x, y - .55, z + 1.0), 8, WARM, .5)
    light("POINT", (x + .55, y - .2, z + .7), 6, WARM, .4)


# ---------------------------------------------------------------- workshop and carport

def workshop():
    Z, f = "work", .12
    wall = planks("shed_x", "#7d6a55", "#695743", "z", "xz", .18, 4, "#2c241b", .85)
    wall_y = planks("shed_y", "#7d6a55", "#695743", "z", "yz", .18, 4, "#2c241b", .85)
    cap, post = mat("cut_cap", "#d9c9a6"), wood("post", "#6f4a2d", "#523420", "z", 4, .7)
    add(Z, .8, box("slab", (5.9, 3.75, f), (-2.70, 12.25, f / 2), mottled("concrete", "#77756f", "#8d8a82", 3, .9, 8)))
    add(Z, .9, box("wb", (5.9, .12, 2.4), (-2.70, 14.06, f + 1.2), wall),
        box("wc", (5.9, .13, .02), (-2.70, 14.06, f + 2.41), cap))
    add(Z, .7, box("wl", (.12, 3.75, 2.4), (-5.66, 12.25, f + 1.2), wall_y),
        box("wlc", (.13, 3.75, .02), (-5.66, 12.25, f + 2.41), cap))
    for x, y in ((.20, 10.42), (.20, 14.06), (-5.66, 10.42)):
        add(Z, .5, box("p", (.13, .13, 2.4), (x, y, f + 1.2), post, .008, 1))
    top = wood("bench", "#ad8050", "#8a5f36", "x", 5, .6)
    leg = wood("bench_leg", "#8a6238", "#6c4826", "z", 5, .7)
    add(Z, 3.2, box("bt", (4.95, .78, .055), (-2.92, 13.60, L.BENCH - .0275), top, .005, 2))
    add(Z, .6, box("bshelf", (4.7, .60, .03), (-2.92, 13.62, f + .25), top))
    for x in (-5.25, -2.92, -.59):
        for y in (13.30, 13.90):
            add(Z, .5, box("bl", (.09, .09, .865), (x, y, f + .4325), leg, .005, 1))
    for x, c, w in ((-4.6, "#2f4d40", .5), (-3.9, "#8b2e2e", .42), (-2.2, "#3c4850", .55), (-1.3, "#2f4d40", .45)):
        add(Z, .7, box("bin", (w, .40, .26), (x, 13.60, f + .395), mat("bin" + c, c, rough=.6), .015, 2))
    pegboard(Z)
    printer(Z)
    iron = mat("tool_steel", "#8a8f92", .8, .4)
    for x in (-4.1, -1.9):
        add(Z, .7, box("shop", (1.25, .09, .05), (x, 13.42, f + 2.22), mat("fixture", "#cfcabd", rough=.5), .006, 1),
            box("tube", (1.18, .05, .012), (x, 13.42, f + 2.19), glow("shoplight", "#ffe9c8", 7)))
        for s in (1, -1):
            add(Z, .3, tube("ch", [(x + s * .5, 13.42, f + 2.24), (x + s * .5, 14.0, f + 2.40)], .004, iron, 5))
        light("AREA", (x, 13.42, f + 2.17), 34, "#ffe2b8", (1.15, .06))
    light("POINT", (-2.8, 11.9, f + 2.1), 18, LAMP, .2)


def pegboard(Z):
    add(Z, 1.2, box("peg", (2.5, .02, .86), (-1.75, 13.98, 1.82), mottled("pegboard", "#a98c62", "#9c8058", 9, .85)))
    v, fa = [], []
    for i in range(48):
        for j in range(16):
            cx, cz, b = -2.95 + i * .0508, 1.44 + j * .0508, len(v)
            v += [(cx + .004 * math.cos(q), 13.9690, cz + .004 * math.sin(q)) for q in (0, 1.57, 3.14, 4.71)]
            fa.append((b, b + 1, b + 2, b + 3))
    add(Z, .5, mesh_obj("holes", v, fa, mat("peghole", "#3a2c1c", rough=1), smooth=False))
    iron = mat("tool_steel", "#8a8f92", .8, .4)
    hickory, red = wood("hickory", "#c19a62", "#a37d49", "z", 8, .5), mat("tool_red", "#a5302a", rough=.45)
    hammer = [tube("hh", [(0, 0, -.30), (0, 0, -.1), (0, 0, 0)], [.014, .011, .012], hickory, 10),
              cyl("hd", .016, .10, (-.045, 0, 0), iron, 18, .003, rot=(0, 90, 0)),
              box("claw", (.06, .018, .016), (-.065, 0, .004), iron, .004, 1, rot=(0, 18, 0))]
    add(Z, 1.2, move_all(hammer, loc=(-2.65, 13.94, 2.10)))
    for i in range(4):
        x, length = -2.30 + i * .12, .20 - i * .022
        add(Z, 1.2, tube("sd", [(x, 13.94, 2.12), (x, 13.94, 2.12 - length)], .0035, iron, 8),
            cyl("sdh", .013, .09, (x, 13.94, 2.10), red, 10, .004))
    for x, m in ((-1.70, red), (-1.48, mat("tool_gold", "#c8922e", rough=.5))):
        for s in (1, -1):
            add(Z, 1.2, tube("pl", [(x + s * .006, 13.94, 2.16), (x + s * .010, 13.94, 2.09),
                                    (x + s * .030, 13.94, 2.00), (x + s * .024, 13.94, 1.90)],
                             [.007, .009, .008, .008], m, 8))
    square = extrude("square", [(0, 0), (.30, 0), (.30, .035), (.035, .035), (.035, .22), (0, .22)], .003, iron, .0004)
    add(Z, 1.2, move(move(square, rot=(90, 0, 0)), (-1.22, 13.955, 1.92)))
    # Interest: knives. A plain folding knife next to a sharpening stone, with no brand.
    handle = [(-.055, -.010), (.050, -.011), (.056, 0), (.050, .011), (-.055, .010), (-.060, 0)]
    blade = [(.052, -.008), (.125, -.006), (.140, .004), (.120, .0105), (.052, .0105)]
    kn = [extrude("kh", handle, .011, mat("knife_h", "#2f4a3d", rough=.45), .003),
          move(extrude("kb", blade, .0026, mat("knife_b", "#c2c6c8", .9, .25), .0005), (0, 0, .004))]
    kn += [cyl("kp", .0035, .0005, (px, 0, .011), mat("brass_set", "#b08d45"), 12) for px in (-.035, .042)]
    add(Z, 3, box("hone", (.20, .075, .022), (-1.02, 13.50, L.BENCH + .011),
                  mottled("hone", "#8a7a63", "#7a6b55", 20, .9), .003, 1, rot=(0, 0, 8)))
    add(Z, 3.2, move_all(kn, loc=(-1.06, 13.385, L.BENCH), rot=(0, 0, 14)))


def printer(Z):
    """A plain enclosed 3D printer and filament. He already owns a printer, so it is scenery only."""
    dk, lt = mat("prn", "#202326", rough=.5), mat("prn_l", "#34383c", rough=.5)
    px, py, pz = -4.93, 13.70, L.BENCH
    for sx in (1, -1):
        for sy in (1, -1):
            add(Z, .9, box("pp", (.035, .035, .44), (px + sx * .178, py + sy * .178, pz + .22), dk, .008, 1))
    add(Z, .9, box("pb", (.39, .39, .05), (px, py, pz + .025), dk, .01, 2),
        box("ptop", (.39, .39, .035), (px, py, pz + .4425), dk, .01, 2),
        box("pback", (.34, .01, .38), (px, py + .185, pz + .23), lt),
        box("pside", (.01, .34, .38), (px - .185, py, pz + .23), lt),
        box("bed", (.27, .27, .012), (px, py, pz + .13), mottled("bedtex", "#4a443c", "#3d3832", 40, .7), .003, 1),
        box("gantry", (.33, .025, .025), (px, py, pz + .36), mat("rail", "#9ba0a3", .7, .4)),
        box("hot", (.06, .06, .08), (px + .03, py - .02, pz + .335), dk, .008, 1))
    vase = [(0, 0), (.030, 0)]
    vase += [(.030 + .018 * math.sin(i / 24 * 3.0) + (.0007 if i % 2 else 0), i * .0038) for i in range(1, 26)]
    vase.append((.024, .095))
    a = lathe("print", vase, mat("pla", "#d4762a", rough=.45), 28, 20)
    b = lathe("print2", vase, mat("pla2", "#3f8f86", rough=.45), 28, 20)
    add(Z, 2, move(a, (px + .02, py - .02, pz + .136)))
    add(Z, 2.6, move(b, (-4.55, 13.50, L.BENCH)))
    light("AREA", (px, py, pz + .42), 2.2, "#e8f1ff", .22)
    add(Z, 1, box("rail", (1.55, .03, .03), (-4.20, 13.88, 1.70), wood("hickory_x", "#c19a62", "#a37d49", "x", 8, .5)))
    for i, c in enumerate(("#d4762a", "#3f8f86", "#d8d2c2", "#8b2e2e", "#d4a84b", "#2b2d30")):
        add(Z, 1.5, spool(-4.80 + i * .240, 13.88, 1.70, c))


def carport():
    Z = "car"
    post, beam = wood("post", "#6f4a2d", "#523420", "z", 4, .7), wood("beam_y", "#6f4a2d", "#523420", "y", 4, .7)
    add(Z, .7, box("pad", (4.8, 6.9, .08), (3.4, 13.15, .04), mottled("pad", "#7c7a74", "#918e85", 2.4, .9, 8)))
    cross = wood("beam", "#6f4a2d", "#523420", "x", 4, .7)
    for x in (1.2, 5.6):
        add(Z, .4, box("cb", (.14, 6.7, .20), (x, 13.15, 2.82), beam, .01, 1))
    for y in (9.95, 13.15, 16.35):
        add(Z, .4, box("cp", (.16, .16, 2.75), (1.2, y, 1.375), post, .01, 1),
            box("cx", (4.4, .12, .16), (3.4, y, 2.80), cross, .01, 1),
            box("brace", (.10, .10, 1.15), (1.58, y, 2.38), post, .008, 1, rot=(0, 46, 0)))
    add(Z, .4, box("cp", (.16, .16, 2.75), (5.6, 16.35, 1.375), post, .01, 1))
    add(Z, 1.5, move_all(truck.build(), loc=(3.4, 10.2, .08)))
    for x, y in ((1.28, 11.1), (5.52, 11.1), (1.28, 14.6)):
        light("POINT", (x, y, 2.46), 34, LAMP, .10)
        dome = lathe("dome", [(.016, .150), (.030, .145), (.060, .105), (.120, .030), (.135, 0), (.129, 0),
                              (.113, .030), (.055, .098), (.016, .120)], mat("barn_lamp", "#24372c", rough=.45), 28, 60)
        add("plants", 1, move(dome, (x, y, 2.50)), cyl("neck", .012, .10, (x, y, 2.64), mat("iron", "#1b1c1e"), 10),
            lathe("cbulb", [(0, -.020), (.022, -.012), (.030, .012), (.020, .040), (0, .048)],
                  glow("bulb_big", "#ffd9a0", 12), 14, 60))
        move(ZONES["plants"][-1][0], (x, y, 2.53))
    light("AREA", (3.4, 8.9, 3.6), 70, "#ffd7a6", 1.6, (38, 0, 0))
    bulbs([(1.12, 9.9, 2.96), (3.4, 9.9, 2.96), (5.68, 9.9, 2.96)], sag=.18, step=.20)


# ---------------------------------------------------------------- shore and dock

def shore():
    Z = "shore"
    canvas, alu = mottled("campcanvas", "#3f5a4c", "#374f43", 40, .95), mat("chair_tube", "#8e9396", .7, .4)
    brass = cabinet_mats()[2]

    def chair(x, y, t):
        o = [cushion("cs", .54, .48, .035, canvas, (0, 0, .44), (-6, 0, 0)),
             cushion("cb", .54, .56, .030, canvas, (0, .30, .74), (76, 0, 0))]
        for s in (1, -1):
            o += [tube("l1", [(s * .29, -.26, 0), (s * .29, .26, .46), (s * .29, .40, 1.00)], .011, alu, 8),
                  tube("l2", [(s * .29, .30, 0), (s * .29, -.26, .62)], .011, alu, 8),
                  box("arm", (.06, .46, .025), (s * .29, -.04, .63), wood("armwood", "#9c6b40", "#7a4e2b", "x"),
                      .008, 1)]
        return move_all(o, loc=(x, y, 0), rot=(0, 0, t))

    add(Z, 1.2, chair(-4.75, -1.95, 28), chair(-2.75, -1.85, -24))
    tank = mat("propane", "#d5d6d2", .1, .4)
    add(Z, 1.4, move_all([
        lathe("tank", [(0, .02), (.10, .02), (.152, .075), (.155, .10), (.155, .29), (.150, .32), (.10, .375),
                       (0, .385)], tank, 36, 40),
        lathe("foot", [(.105, 0), (.112, 0), (.112, .05), (.105, .05)], tank, 28),
        lathe("collar", [(.095, .36), (.100, .36), (.100, .47), (.095, .47)], tank, 28, arc=270, start=135),
        cyl("valve", .018, .075, (0, 0, .38), brass, 14, .003),
        cyl("vh", .030, .016, (0, 0, .455), mat("blackknob", "#141516", rough=.6), 14, .004),
    ], loc=(-4.50, -2.80, 0)))
    # The Happy Caveman Campfire lights the shore.
    light("POINT", (-3.70, -3.10, .62), 55, "#ff5a26", .05)
    light("POINT", (-3.70, -3.35, .40), 16, "#ff6a30", .06)
    light("POINT", (-3.70, -3.10, .95), 22, "#ff5a26", .05)
    dock(Z)
    boat(Z)


def dock(Z):
    deck = planks("dock", "#8d7a62", "#75644f", "x", "xy", .14, 1.7, "#1c1711", .85)
    side = wood("dock_side", "#75644f", "#5c4d3b", "y", 5, .9)
    pile = wood("pile", "#5f4f3d", "#483b2c", "z", 5, .95)
    add(Z, 1.9, box("deck", (1.65, 5.6, .05), (2.45, -7.55, .215), deck))
    for s in (1, -1):
        add(Z, .6, box("rail", (.06, 5.6, .15), (2.45 + s * .80, -7.55, .125), side))
        for y in (-5.3, -7.0, -8.7, -10.3):
            add(Z, .6, cyl("pile", .085, 1.9, (2.45 + s * .88, y, -1.2), pile, 14, .01),
                cyl("pcap", .088, .02, (2.45 + s * .88, y, .70), mat("pilecap", "#b9ad92", rough=.8), 14, .004))
    # Interest: Arizona bass fishing. Unbranded tackle, a baitcaster on a rod, and a cooler.
    tb, tl = mat("tackle", "#2f4d40", rough=.5), mat("tackle_l", "#d4a84b", rough=.5)
    metal = mat("tool_steel", "#8a8f92", .8, .4)
    tk = [box("t", (.42, .22, .17), (0, 0, .085), tb, .015, 2),
          box("tr1", (.40, .12, .035), (0, -.030, .208), tl, .005, 1),
          box("tr2", (.40, .12, .035), (0, .052, .264), tl, .005, 1),
          box("tlid", (.42, .03, .23), (0, .155, .285), tb, .012, 2, rot=(-18, 0, 0)),
          box("latch", (.070, .012, .052), (0, -.114, .140), metal, .003, 1),
          tube("handle", [(-.070, .196, .392), (-.066, .205, .424), (0, .208, .432), (.066, .205, .424), (.070, .196, .392)],
               .0065, metal, 8, smooth=4)]
    for s in (1, -1):  # folding arms carry the trays from the box up to the lid
        for dy in (0, .034):
            arm = [(-.060 + dy, .150), (-.046 + dy, .208), (.036 + dy, .264), (.118 + dy * .6, .300)]
            tk.append(tube("arm", [(s * .2145, y, z) for y, z in arm], .0042, metal, 6))
            tk += [cyl("pivot", .0078, .008, (s * .2110, y, z), metal, 12, .001, rot=(0, 90 * s, 0)) for y, z in arm]
    for i in range(7):
        c = ("#c4201a", "#e0a01a", "#3f8f86", "#e4e0cf", "#7a3f86")[i % 5]
        lure = tube("lure", [(-.034, 0, 0), (-.012, 0, .004), (.014, 0, .003), (.034, 0, 0)],
                    [.003, .0085, .0075, .0025], mat("lure" + c, c, rough=.25, coat=.5), 10)
        tk.append(move(lure, (-.15 + i * .05, -.030 + (i % 2) * .082, .235 + (i % 2) * .056), (0, 0, 70)))
    add(Z, 2.4, move_all(tk, loc=(2.12, -9.25, .24), rot=(0, 0, 18)))
    rod, cork = mat("rod", "#1d2a2a", .3, .3), mottled("cork", "#b98d5c", "#a37848", 60, .9)
    reel, iron = mat("reel", "#2b2e33", .6, .35), mat("tool_steel", "#8a8f92", .8, .4)
    a, b = Vector((2.78, -8.95, .24)), Vector((3.25, -10.05, 2.05))

    def at(t, drop=0.0):
        return tuple(a.lerp(b, t) + Vector((0, 0, -drop)))

    add(Z, 2, tube("rod", [at(.16), at(.45), at(.75, .015), at(1.0, .06)], [.0065, .0050, .0032, .0014], rod, 8),
        tube("grip", [at(0), at(.10), at(.17)], [.0150, .0125, .0110], cork, 12),
        tube("seat", [at(.17), at(.23)], .0100, reel, 12))
    c = Vector(at(.20)) + Vector((-.028, -.006, .030))
    add(Z, 2.4, move(cyl("reel", .026, .050, (0, 0, -.025), reel, 24, .005), tuple(c), (0, 90, -24)),
        tube("crank", [tuple(c + Vector(q)) for q in ((.030, -.010, 0), (.052, -.020, .004), (.060, -.020, .042))],
             .0035, iron, 8),
        cyl("cknob", .0085, .020, tuple(c + Vector((.060, -.020, .040))), cork, 12, .003))
    for t in (.36, .52, .68, .84, .99):
        q = Vector(at(t, .06 * max(0, t - .5) * 2))
        ring = [tuple(q + Vector((-.010 * math.cos(w) - .006, 0, .012 + .010 * math.sin(w))))
                for w in (k * math.pi / 4 for k in range(8))]
        add(Z, 1.5, tube("guide", ring, .0011, iron, 5, closed=True))
    add(Z, 1.4, cyl("holder", .020, .30, (2.78, -8.95, .24), mat("iron", "#1b1c1e"), 14, .003))
    add(Z, 1.5, box("cooler", (.50, .32, .30), (1.98, -8.45, .39), mat("cooler", "#d5cfbc", rough=.5), .03, 3,
                    rot=(0, 0, -8)),
        box("clid", (.53, .35, .07), (1.98, -8.45, .575), mat("coolerlid", "#33503f", rough=.5), .02, 2,
            rot=(0, 0, -8)))
    black = mat("iron", "#1b1c1e")
    for x, y in ((3.05, -10.1), (1.75, -6.3)):
        add("plants", 1, cyl("lb", .07, .03, (x, y, .24), black, 16, .004),
            cyl("lg", .052, .13, (x, y, .27), glow("lantern_glass", "#ffcb7d", 6), 16, .01),
            cyl("lt", .07, .05, (x, y, .40), black, 16, r2=.02))
        light("POINT", (x, y, .52), 13, WARM, .05)


def boat(Z):
    hull, inside = mat("hull", "#51665c", .35, .45), mottled("boat_in", "#6f7a6c", "#626d5f", 14, .8)
    # Stations along the boat: (distance from the stern, half width, floor height, rim height)
    st = [(0, .64, .05, .52), (.6, .70, .02, .52), (2.0, .74, 0, .53), (3.2, .70, .02, .56), (3.9, .54, .10, .61),
          (4.35, .30, .24, .66)]
    out = [[(-w, y, t), (-w * .86, y, b), (0, y, b - .02), (w * .86, y, b), (w, y, t)] for y, w, b, t in st]
    inn = [[(-w + .03, y, t), (-w * .84, y, b + .04), (0, y, b + .03), (w * .84, y, b + .04), (w - .03, y, t)]
           for y, w, b, t in st]
    parts = [loft("hull", [r[::-1] for r in out], hull, cap=False, closed=False, angle=40),
             loft("hull_in", inn, inside, cap=False, closed=False, angle=40)]
    tr = [(-.64, 0, .52), (.64, 0, .52), (.55, 0, .05), (0, 0, .03), (-.55, 0, .05)]
    faces = [(4, 3, 2, 1, 0), (5, 6, 7, 8, 9)] + [(i, (i + 1) % 5, 5 + (i + 1) % 5, 5 + i) for i in range(5)]
    parts.append(mesh_obj("transom", tr + [(x, y + .04, z) for x, y, z in tr], faces, hull, smooth=False))
    rim = mat("gunwale", "#b4b9b2", .6, .4)
    for s in (1, -1):
        parts.append(tube("gun", [(s * w, y, t) for y, w, _, t in st], .020, rim, 8))
    seat = wood("boatseat", "#9a7348", "#7d5a35", "x", 5, .7)
    for y in (1.0, 2.5):
        parts.append(box("bench", (1.28, .30, .035), (0, y, .34), seat, .008, 1))
    cowl = mat("cowl", "#191b1e", rough=.35)
    parts += [box("bowdeck", (.95, .62, .03), (0, 3.62, .52), inside, .008, 1),
              box("cowl", (.26, .34, .34), (0, -.14, .78), cowl, .06, 3),
              box("leg", (.10, .16, .80), (0, -.12, .25), mat("mleg", "#2a2d31", .3, .5), .03, 2),
              box("till", (.04, .42, .04), (.02, .20, .74), cowl, .012, 1)]
    move_all(parts, rot=(0, 0, 180))
    add(Z, 1, move_all(parts, loc=(4.55, -5.75, -.30), rot=(0, 0, 3)))
    add(Z, .8, tube("rope", [(3.33, -8.70, .50), (3.55, -8.6, .18), (3.80, -8.5, .14), (4.02, -8.45, .25)], .010,
                    mat("rope", "#c2ab80", rough=.95), 6, smooth=5))


# ---------------------------------------------------------------- desert

def wave(a, b, s):
    return math.sin(a * s + 1.3 * math.sin(b * s * .7)) * math.cos(b * s * .9 + .8 * math.sin(a * s * .5))


def shoreline(x):
    y = -5.15 + .55 * math.sin(x * .33 + .6) + .25 * math.sin(x * .9) - .012 * (x - 1) ** 2
    return y + (abs(x) - 12) * .16 if abs(x) > 12 else y


def height(x, y):
    """Ground height. The property is flat, the lake bed falls away and a red mesa rises behind."""
    d = y - shoreline(x)
    if d < 0:
        z = max(-2.4, -.10 + d * .30)
    else:
        z = min(0, -.10 + d * .10)
    pad = max(0, abs(x) - 8.2, y - 17.4)
    if d > 1:
        z += min(1, pad / 7) * (.55 + .50 * wave(x, y, .21) + .25 * wave(x, y, .63))
    if d > .6 and not (abs(x) < 5.2 and 0 < y < 7.6):
        z += .012 * wave(x, y, 3.1)
    back = y - (25 + 3.2 * math.sin(x * .13 + .5) + 1.4 * math.sin(x * .37))
    if back > -6:
        z += (back + 6) * .24
    steps = ((0, 3.8, 1.3), (4.6 + .9 * math.sin(x * .5), 4.4, 1.2), (9.5 + 1.3 * math.sin(x * .28), 5.4, 1.6))
    for k, (off, rise, w) in enumerate(steps):
        t = max(0, min(1, (back - off + .5 * wave(x, y, 1.3)) / w))
        z += rise * t * t * (3 - 2 * t) * (.82 + .30 * math.sin(x * .19 + k * 1.7))
    return z


def land():
    """Terrain grid. It is finer near the property, so the baked texture is too."""
    def axis(stops):
        out = []
        for a, b, n in stops:
            out += list(np.linspace(a, b, n, endpoint=False))
        return out + [stops[-1][1]]

    xs = axis([(-62, -22, 22), (-22, -9, 26), (-9, 9, 84), (9, 22, 26), (22, 62, 22)])
    ys = axis([(-22, -9, 10), (-9, -2, 40), (-2, 17, 70), (17, 24, 24), (24, 44, 70), (44, 60, 8)])
    nx, ny = len(xs), len(ys)
    v = [(float(x), float(y), height(x, y)) for y in ys for x in xs]
    f = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            f.append((a, a + 1, a + nx + 1, a + nx))
    o = mesh_obj("land", v, f, terrain(), angle=89)
    layer = o.data.uv_layers.new(name="Bake")
    for lp in o.data.loops:
        k = lp.vertex_index
        layer.data[lp.index].uv = (.002 + .996 * (k % nx) / (nx - 1), .002 + .996 * (k // nx) / (ny - 1))
    ZONES["land"] = [(o, 1)]


def stone(x, y, s, m, squash, seed):
    r = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2 if s > .4 else 1, radius=s)
    ph = [r.uniform(0, 6) for _ in range(3)]
    for q in bm.verts:
        k = (1 + .16 * math.sin(q.co.x / s * 2.3 + ph[0]) + .14 * math.sin(q.co.y / s * 2.9 + ph[1])
             + .10 * math.sin(q.co.z / s * 3.7 + ph[2]))
        q.co *= k
        q.co.z *= squash
    me = bpy.data.meshes.new("rock")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(m)
    o = shade(link(bpy.data.objects.new("rock", me)), 38)
    return move(o, (x, y, height(x, y) + s * squash * .28), (0, 0, r.uniform(0, 360)))


def saguaro(x, y, h, arms, seed):
    r = random.Random(seed)
    m = mat("saguaro", "#4d6a42", rough=.85)
    z0 = height(x, y) - .05

    def ribbed(path, rad):
        n, rings = 22, []
        for k, p in enumerate(path):
            p = Vector(p)
            d = (Vector(path[min(k + 1, len(path) - 1)]) - Vector(path[max(k - 1, 0)])).normalized()
            u = d.cross(Vector((0, 1, 0)) if abs(d.y) < .9 else Vector((1, 0, 0))).normalized()
            w = d.cross(u)
            t = k / (len(path) - 1)
            q = rad * (1 if t < .82 else math.sqrt(max(.02, 1 - ((t - .82) / .19) ** 2))) * (.86 + .14 * min(1, t * 4))
            ring = []
            for i in range(n):
                a = 2 * math.pi * i / n
                ring.append(tuple(p + (u * math.cos(a) + w * math.sin(a)) * q * (1.085 if i % 2 else .945)))
            rings.append(ring)
        return loft("sag", rings, m, angle=80)

    out = [ribbed([(x, y, z0 + h * t) for t in (0, .12, .3, .5, .68, .8, .88, .94, .98, 1)], .17 * (h / 4) ** .5)]
    for _ in range(arms):
        a, zz = r.uniform(0, 6.28), h * r.uniform(.38, .58)
        reach, up = r.uniform(.36, .52), h * r.uniform(.22, .36)
        c, s = math.cos(a) * reach, math.sin(a) * reach
        pts = [(x, y, z0 + zz), (x + c * .6, y + s * .6, z0 + zz + .02), (x + c, y + s, z0 + zz + .20),
               (x + c * 1.04, y + s * 1.04, z0 + zz + .20 + up)]
        out.append(ribbed(smooth_path(pts, 4), .115 * (h / 4) ** .5))
    add("plants", 1, out)


def agave(x, y, s, seed):
    r, v, f = random.Random(seed), [], []
    for k in range(22):
        a, e = k * 2.4, .35 + .95 * (k / 22)
        d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e)))
        sd, reach, w, n = Vector((-math.sin(a), math.cos(a), 0)), s * r.uniform(.8, 1), s * .11, len(v)
        v += [sd * -w * .6, sd * w * .6, d * reach * .45 + sd * w, d * reach * .45 - sd * w, d * reach,
              d * reach * .45 - Vector((0, 0, w * .5))]
        f += [(n, n + 1, n + 5), (n + 1, n + 2, n + 5), (n, n + 5, n + 3), (n + 5, n + 2, n + 4), (n + 3, n + 5, n + 4)]
    o = mesh_obj("agave", v, f, mat("agave", "#6f8a7a", rough=.7, double=True), smooth=False)
    add("plants", 1, move(o, (x, y, height(x, y))))


def grass(x, y, s, seed):
    r, v, f = random.Random(seed), [], []
    for _ in range(46):
        a, reach = r.uniform(0, 6.28), s * r.uniform(.6, 1.1)
        d = Vector((math.cos(a) * r.uniform(.1, .55), math.sin(a) * r.uniform(.1, .55), 1)).normalized()
        sd = Vector((-math.sin(a), math.cos(a), 0)) * .006
        b, n = Vector((r.uniform(-.05, .05), r.uniform(-.05, .05), 0)), len(v)
        v += [b - sd, b + sd, b + d * reach * .6 + sd * .8, b + d * reach + Vector((d.x, d.y, -.1)) * reach * .25]
        f += [(n, n + 1, n + 2), (n, n + 2, n + 3)]
    o = mesh_obj("grass", v, f, mat("drygrass", "#b89a5e", rough=.95, double=True), smooth=False)
    add("plants", 1, move(o, (x, y, height(x, y))))


def creosote(x, y, s, seed):
    r, v, f = random.Random(seed), [], []
    rand = lambda: Vector([r.uniform(-1, 1) for _ in range(3)])
    for _ in range(230):
        a, e, q = r.uniform(0, 6.28), r.uniform(.15, 1.45), r.uniform(.45, 1) ** .5 * s
        c = Vector((math.cos(a) * math.cos(e) * q, math.sin(a) * math.cos(e) * q, math.sin(e) * q * .9 + .05))
        t1 = rand().normalized() * s * .10
        t2 = t1.cross(rand()).normalized() * s * .045
        n = len(v)
        v += [c - t1, c + t2, c + t1, c - t2]
        f.append((n, n + 1, n + 2, n + 3))
    for _ in range(9):
        a, e, n = r.uniform(0, 6.28), r.uniform(.5, 1.3), len(v)
        d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))) * s * .8
        sd = Vector((-math.sin(a), math.cos(a), 0)) * .008
        v += [-sd, sd, d]
        f.append((n, n + 1, n + 2))
    o = mesh_obj("creosote", v, f, mat("creosote", "#5c6b3c", rough=.95, double=True), smooth=False)
    add("plants", 1, move(o, (x, y, height(x, y))))


def barrel(x, y, s):
    n, rings = 28, []
    for k in range(9):
        t = -1.15 + k * (2.70 / 8)
        ring = []
        for i in range(n):
            a, q = 2 * math.pi * i / n, 1.06 if i % 2 else .96
            ring.append((s * math.cos(t) * math.cos(a) * q, s * math.cos(t) * math.sin(a) * q,
                         s * (1.05 * math.sin(t) + .9)))
        rings.append(ring)
    o = loft("barrel", rings, mat("barrel", "#5d7a45", rough=.85), angle=80)
    add("plants", 1, move(o, (x, y, height(x, y))))


def desert():
    rock = mottled("boulder", "#7d6653", "#94795f", 3, .95)
    red = mottled("redrock", "#86523a", "#a0684a", 2, .95)
    for i in range(30):
        a = random.Random(i)
        x = a.uniform(-12, 12)
        if not 1.2 < x < 5.8:
            add("plants", 1, stone(x, shoreline(x) + a.uniform(-.5, .5), a.uniform(.10, .34), rock, .6, i))
    for i in range(34):
        a = random.Random(100 + i)
        x, y = a.choice((-1, 1)) * a.uniform(8.4, 26), a.uniform(-2, 27)
        add("plants", 1, stone(x, y, a.uniform(.2, .9), red if y > 14 else rock, .7, 100 + i))
    for i in range(22):
        a = random.Random(300 + i)
        add("plants", 1, stone(a.uniform(-24, 24), a.uniform(19, 25), a.uniform(.3, 1.3), red, .75, 300 + i))
    for i, (x, y, s) in enumerate(((-4.15, -3.72, .12), (-3.35, -3.82, .10), (-3.02, -3.42, .11), (-4.42, -3.36, .10))):
        add("plants", 1, stone(x, y, s, rock, .7, 500 + i))
    slate = mottled("slab", "#80776a", "#988d7d", 4, .95)
    for x, y in ((.85, -1.35), (.98, -2.0), (1.18, -2.65), (1.42, -3.3), (1.75, -3.95), (2.15, -4.55), (.10, -2.6),
                 (-.75, -2.85), (-1.6, -3.0), (-2.4, -3.1), (5.65, 1.5), (5.75, 2.6), (5.70, 3.7), (5.78, 4.8),
                 (5.65, 5.9), (5.5, 7.0), (4.9, 8.0), (3.9, 8.7), (2.6, 9.1), (1.2, 9.3), (-.2, 9.75), (-1.5, 9.9)):
        pts = []
        for k in range(8):
            q, t = rnd.uniform(.26, .34), k * math.pi / 4
            pts.append((q * math.cos(t), q * math.sin(t) * .78))
        slab = extrude("slab", pts, .045, slate, .010)
        add("plants", 1, move(slab, (x, y, height(x, y) - .012), (0, 0, rnd.uniform(0, 360))))
    saguaro(-7.6, 1.6, 4.3, 3, 7)
    for i, (x, y, h, a) in enumerate((
            (7.9, 9.4, 3.8, 2), (-9.5, 11, 5.0, 4), (10.8, 15.0, 5.4, 3), (-13, 18, 4.6, 2), (8.6, -1.6, 2.9, 1),
            (-11.6, 4.5, 3.4, 1), (14.5, 7.5, 4.8, 3), (-18, 10, 5.0, 3), (19.5, 18, 4.9, 2), (-7.2, 19.6, 4.2, 2),
            (3.6, 20.4, 4.8, 3), (12, 22, 4.4, 2), (-22, 22, 4.6, 3), (-3.0, 22.2, 3.4, 1))):
        saguaro(x, y, h, a, 40 + i)
    for i in range(62):
        a = random.Random(700 + i)
        x, y = a.uniform(-24, 24), a.uniform(-3.2, 24)
        if not (-7.2 < x < 7.2 and -4 < y < 17.6):
            creosote(x, y, a.uniform(.45, 1.0), i)
    for i, (x, y, s) in enumerate(((-6.5, -1.2, .42), (6.6, -.6, .46), (-6.6, 6.2, .40), (6.9, 7.2, .44),
                                   (-7.4, 14.4, .5), (7.0, 16.2, .42), (-5.6, -.5, .34), (-1.4, 8.6, .36))):
        agave(x, y, s, 900 + i)
    for i in range(46):
        a = random.Random(1000 + i)
        x = a.uniform(-9, 9)
        y = a.choice((a.uniform(-4.9, -4.1), a.uniform(-4.0, -.6), a.uniform(8.2, 9.2), a.uniform(17, 20)))
        if not (-5.6 < x < 4.0 and -4.1 < y < 0) and height(x, y) > -.08:
            grass(x, y, a.uniform(.28, .52), i)
    for x, y, s in ((-6.2, -2.5, .22), (7.1, 1.7, .26), (6.7, 12.3, .24), (-6.7, 9.0, .25), (6.4, -2.1, .18),
                    (-5.9, 7.7, .20)):
        barrel(x, y, s)
    for x, y in L.LANTERNS:
        add("plants", 1, lantern(x, y, height(x, y)))
    # Lights wound around the saguaro nearest the cabin.
    z0, pts = height(-7.6, 1.6) + .35, []
    for k in range(56):
        a = k * .62
        pts.append((-7.6 + .235 * math.cos(a), 1.6 + .235 * math.sin(a), z0 + k / 55 * 3.45))
    bulbs(pts, step=.16, r=.014)
    light("POINT", (-7.1, 1.1, 1.8), 9, WARM, .6)
    light("POINT", (-7.2, 1.2, 3.3), 7, WARM, .6)


# ---------------------------------------------------------------- sky, products and camera

def sky():
    sc = bpy.context.scene
    w = bpy.data.worlds.new("dusk")
    sc.world = w
    if w.node_tree is None:
        w.use_nodes = True
    nt = w.node_tree
    bg = next(n for n in nt.nodes if n.type == "BACKGROUND")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    r = nt.nodes.new("ShaderNodeValToRGB")
    e = r.color_ramp.elements
    while len(e) < 5:
        e.new(.5)
    stops = ((0, "#16263a"), (.04, "#c07a5a"), (.14, "#7d7fa3"), (.38, "#3f62a0"), (1, "#22417e"))
    for el, (p, c) in zip(e, stops):
        el.position, el.color = p, (*lin(c), 1)
    nt.links.new(sep.outputs["Z"], r.inputs["Fac"])
    nt.links.new(r.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 1.55
    sun = light("SUN", (0, 0, 20), 1.15, "#8fb0f2", rot=(38, -34, 0))
    sun.data.angle = math.radians(14)


def products():
    """Put every built product in position, so they cast shadows and show up in reflections."""
    out = {}
    for slug, (x, y, z, turn, _) in L.ITEMS.items():
        path = os.path.join(WORK, "products", slug + ".blend")
        if not os.path.exists(path):
            continue
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = [n for n in src.objects if n == slug]
        for o in dst.objects:
            out[slug] = move(link(o), (x, y, z), (0, 0, turn))
    front, kit = truck.sunshade()
    move_all(front + kit, loc=(3.4, 10.2, .08))
    out["weathertech-sunshade"] = join(front, "weathertech-sunshade")
    for k in kit:
        k.hide_render = True
        k["kit"] = 1
    return out


def water():
    o = box("water", (130, 60, .01), (0, -34.5, -.125), mat("lake", "#0b2230", 0, .06))
    o["scenery"] = 1
    return o


def camera(target, az, el, dist, fov, w, h):
    """az turns from straight-on (0) toward +X. fov is the vertical angle."""
    sc = bpy.context.scene
    cam = bpy.data.cameras.new("cam")
    cam.sensor_fit = "VERTICAL"
    cam.angle_y = math.radians(fov)
    cam.clip_start, cam.clip_end = .05, 400
    o = link(bpy.data.objects.new("cam", cam))
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    o.location = Vector(target) + d * dist
    o.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.camera = o
    sc.render.resolution_x, sc.render.resolution_y = w, h
    sc.render.resolution_percentage = 100
    return o


def build(with_products=True):
    reset()
    ZONES.clear()
    LIGHTS.clear()
    rnd.seed(26)
    sky()
    land()
    cabin()
    workshop()
    carport()
    shore()
    desert()
    water()
    for o in LIGHTS:
        if o.data.type != "SUN":
            o.data.energy *= 1.35
    return products() if with_products else {}


def main(shots):
    import time
    t = time.time()
    placed = build()
    n = {z: tris([apply(o) for o, _ in objs]) for z, objs in ZONES.items()}
    print("BUILT", n, sum(n.values()), "tris,", len(LIGHTS), "lights,", len(placed), "products,",
          round(time.time() - t, 1), "s", flush=True)
    sc = use_gpu(int(os.environ.get("SPP", "40")))
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = float(os.environ.get("EXPOSURE", "0.95"))
    sc.render.image_settings.file_format = "PNG"
    out = os.path.join(WORK, "shots")
    os.makedirs(out, exist_ok=True)
    for shot in shots:
        t = time.time()
        if shot == "wide":
            camera((.3, 3.0, .4), 33, 31, 35, 28, 1200, 750)
        elif shot == "tall":
            camera((0, 4.2, .6), 14, 35, 34, 47, 520, 1100)
        else:
            _, _, target, az, el, width = L.PLACES[shot]
            camera(target, az, el, width / 2 / math.tan(math.radians(19)), 30, 640, 480)
        sc.render.filepath = os.path.join(out, shot + ".png")
        bpy.ops.render.render(write_still=True)
        print("SHOT", shot, round(time.time() - t, 1), "s", flush=True)


if __name__ == "__main__":
    import sys
    main(sys.argv[1:])
