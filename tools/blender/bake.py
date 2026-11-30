"""Bake the place's light and export everything the browser needs.

    python bake.py zones [zone ...]   light for each zone, saved as finished-colour textures
    python bake.py plants             colours for plants, lanterns, bulbs and the tree
    python bake.py proxies            small stand-ins shown until each real product loads
    python bake.py env                reflections for each place
    python bake.py products [slug]    shading for each product, plus its model file
    python bake.py layout             positions and cameras as JSON

Results go to the work folder. tools/pack.mjs compresses them into world/assets.
"""
import json
import sys
import time

import layout as L
import place
import truck
from surfaces import *  # noqa: F401,F403

OUT = os.path.join(WORK, "bake")
os.makedirs(OUT, exist_ok=True)
EXPOSURE = 0.95
ZONE_SIZE = {"land": 2048, "kitchen": 2048, "home": 2048, "work": 2048, "car": 2048, "shore": 1024}
# Where to capture reflections when the usual spot would be inside something solid.
ENV_AT = {"car": (4.0, 10.6, 1.95), "books": (4.30, 6.55, 1.75)}
GLOSS = 0.38  # surfaces this smooth or smoother get live reflections in the browser


def say(*a):
    print("STAGE", *a, flush=True)


# ---------------------------------------------------------------- helpers

def flatten_metal(objs):
    """Metal has no diffuse colour to bake, so scenery metal is treated as paint."""
    for m in {s.material for o in objs for s in o.material_slots if s.material}:
        place.principled(m).inputs["Metallic"].default_value = 0


def join_zone(name):
    """Join one zone into a single mesh, keeping each part's texture weight on its faces."""
    objs = []
    for o, w in place.ZONES[name]:
        o = apply(o)
        a = o.data.attributes.new("weight", "FLOAT", "FACE")
        a.data.foreach_set("value", [w] * len(o.data.polygons))
        objs.append(o)
    return join(objs, "zone_" + name)


def view_dirs():
    """Directions the camera can look from. Faces that point away from all of them are never seen."""
    out = []
    for az in range(-40, 101, 10):
        for el in (4, 20, 40, 65):
            a, e = math.radians(az), math.radians(el)
            out.append((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    return np.array(out)


def visible_faces(o):
    n = np.empty(len(o.data.polygons) * 3)
    o.data.polygons.foreach_get("normal", n)
    vis = (n.reshape(-1, 3) @ view_dirs().T).max(1) > 0.02
    double = [s.material is not None and not s.material.use_backface_culling for s in o.material_slots]
    idx = np.empty(len(o.data.polygons), int)
    o.data.polygons.foreach_get("material_index", idx)
    return vis | np.array(double)[idx]


def unwrap(o, size, vis):
    """Give visible faces UV space in proportion to their area and weight."""
    me = o.data
    layer = me.uv_layers.get("Bake") or me.uv_layers.new(name="Bake")
    me.uv_layers.active = layer
    layer.active_render = True
    active(o)
    me.polygons.foreach_set("select", vis)
    me.update()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0, correct_aspect=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.average_islands_scale()
    bpy.ops.object.mode_set(mode="OBJECT")
    layer = me.uv_layers["Bake"]
    w = np.empty(len(me.polygons))
    me.attributes["weight"].data.foreach_get("value", w)
    total = np.empty(len(me.polygons), int)
    me.polygons.foreach_get("loop_total", total)
    uv = np.empty(len(me.loops) * 2)
    layer.uv.foreach_get("vector", uv)
    uv = uv.reshape(-1, 2) * np.repeat(w, total)[:, None]
    uv[~np.repeat(vis, total)] = 0
    layer.uv.foreach_set("vector", uv.ravel())
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin_method="FRACTION", margin=2.0 / size,
                            shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")


def target_image(objs, name, size):
    """Make a float image the active bake target in every material."""
    img = bpy.data.images.new(name, size, size, alpha=True, float_buffer=True, is_data=True)
    for m in {s.material for o in objs for s in o.material_slots if s.material}:
        nt = m.node_tree
        n = nt.nodes.get("BakeTarget") or nt.nodes.new("ShaderNodeTexImage")
        n.name = "BakeTarget"
        n.image = img
        for q in nt.nodes:
            q.select = False
        n.select = True
        nt.nodes.active = n
    return img


def pixels(img):
    a = np.empty(img.size[0] * img.size[1] * 4, "float32")
    img.pixels.foreach_get(a)
    return a.reshape(img.size[1], img.size[0], 4)


def bake(o, kind, spp, target="IMAGE_TEXTURES", margin=6, **kw):
    sc = use_gpu(spp)
    sc.cycles.max_bounces = 5
    sc.cycles.diffuse_bounces = 4
    sc.cycles.use_denoising = False
    sc.cycles.sample_clamp_indirect = 4
    active(o)
    bpy.ops.object.bake(type=kind, target=target, margin=margin, margin_type="EXTEND", use_clear=True, **kw)


def smooth_light(a, mask, sigma=.8):
    """Take out sampling noise without pulling in texels from outside the mesh."""
    m = mask.astype(float)
    den = blur_array(m, sigma) + 1e-6
    out = np.dstack([blur_array(a[..., c] * m, sigma) / den for c in range(3)])
    return np.where(mask[..., None], out, a[..., :3])


def develop(rgb, path):
    """Save linear light as a finished picture, using the same look as the test renders."""
    h, w = rgb.shape[:2]
    img = bpy.data.images.new("develop", w, h, alpha=False, float_buffer=True)
    img.colorspace_settings.name = "Linear Rec.709"
    img.pixels.foreach_set(np.dstack([rgb, np.ones((h, w))]).astype("float32").ravel())
    sc = bpy.context.scene
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = EXPOSURE
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    img.save_render(path, scene=sc)
    bpy.data.images.remove(img)


def developed_values(rgb):
    """The same look for a plain list of colours."""
    n = len(rgb)
    w = 512
    h = -(-n // w)
    buf = np.zeros((h * w, 3))
    buf[:n] = rgb
    p = os.path.join(OUT, "_strip.png")
    develop(buf.reshape(h, w, 3), p)
    with Image.open(p) as im:  # Blender stores rows bottom-up, PNG top-down.
        a = np.asarray(im.convert("RGB"))[::-1].reshape(-1, 3)[:n] / 255
    os.remove(p)
    return a


def export(objs, path, **kw):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    args = dict(filepath=path, export_format="GLB", use_selection=True, export_apply=False, export_animations=False,
                export_cameras=False, export_lights=False, export_yup=True, export_extras=False)
    args.update(kw)
    bpy.ops.export_scene.gltf(**args)


def plain(name):
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials.new(name)
    return m


# ---------------------------------------------------------------- stages

def zones(names):
    place.build()
    for name in names or ZONE_SIZE:
        t, size = time.time(), ZONE_SIZE[name]
        o = join_zone(name)
        flatten_metal([o])
        vis = visible_faces(o)
        if name == "land":
            o.data.uv_layers[0].name = "Bake"  # join() renames the first layer, and land has only one
        else:
            unwrap(o, size, vis)
        o.data.uv_layers.active = o.data.uv_layers["Bake"]
        o.data.uv_layers["Bake"].active_render = True
        # Material textures read the other UV layer by name, so baking does not disturb them.
        for m in {s.material for s in o.material_slots if s.material}:
            nt = m.node_tree
            for tx in [n for n in nt.nodes if n.type == "TEX_IMAGE" and not n.inputs["Vector"].is_linked]:
                u = nt.nodes.new("ShaderNodeUVMap")
                u.uv_map = "UVMap"
                nt.links.new(u.outputs["UV"], tx.inputs["Vector"])
        img = target_image([o], "bake_" + name, size)
        bake(o, "DIFFUSE", 8, pass_filter={"COLOR"})
        color = pixels(img).copy()
        bake(o, "EMIT", 1)
        emit = pixels(img)[..., :3].copy()
        say(name, "unwrapped, colour done", round(time.time() - t), "s")
        bake(o, "DIFFUSE", int(os.environ.get("SPP", "320")), margin=0, pass_filter={"DIRECT", "INDIRECT"})
        raw = pixels(img).copy()
        mask = raw[..., 3] > .5
        bake(o, "DIFFUSE", 4, margin=6, pass_filter={"DIRECT"})  # only used to find the padded area
        lit = smooth_light(raw, mask)
        lit = spread(lit, mask, 6)
        develop(lit * color[..., :3] + emit, os.path.join(OUT, f"{name}.png"))
        say(name, "baked", size, "px,", round(100 * mask.mean()), "% used,", round(time.time() - t), "s")
        export_zone(o, name, vis)
        bpy.data.images.remove(img)


def spread(a, mask, steps):
    """Grow colours past island edges so mipmaps do not show dark seams."""
    a, m = a.copy(), mask.copy()
    for _ in range(steps):
        acc, cnt = np.zeros_like(a), np.zeros(m.shape)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            q = np.roll(m, (dy, dx), (0, 1))
            acc += np.roll(a, (dy, dx), (0, 1)) * q[..., None]
            cnt += q
        new = ~m & (cnt > 0)
        a[new] = acc[new] / cnt[new][:, None]
        m |= new
    return a


def export_zone(o, name, vis):
    """Save a copy with unseen faces removed and only two materials: matte and gloss."""
    c = o.copy()
    c.data = o.data.copy()
    link(c)
    c.name = c.data.name = "zone-" + name
    gloss = []
    for s in o.material_slots:
        smooth = s.material and place.principled(s.material).inputs["Roughness"].default_value <= GLOSS
        gloss.append(int(bool(smooth)))
    idx = np.empty(len(c.data.polygons), int)
    c.data.polygons.foreach_get("material_index", idx)
    new = np.array(gloss)[idx]
    c.data.materials.clear()
    c.data.materials.append(plain("matte"))
    c.data.materials.append(plain("gloss"))
    c.data.polygons.foreach_set("material_index", new.astype("int32"))
    for layer in [u.name for u in c.data.uv_layers if u.name != "Bake"]:
        c.data.uv_layers.remove(c.data.uv_layers[layer])
    if name != "land":
        bm = bmesh.new()
        bm.from_mesh(c.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[bm.faces[i] for i in np.flatnonzero(~vis)], context="FACES")
        bm.to_mesh(c.data)
        bm.free()
    else:
        m = c.modifiers.new("thin", "DECIMATE")
        m.ratio = .34
        apply(c)
    export([c], os.path.join(OUT, f"zone-{name}.glb"), export_normals=True, export_materials="EXPORT")
    say(name, "exported", tris([c]), "tris")
    bpy.data.objects.remove(c, do_unlink=True)
    o.hide_set(False)


def vertex_bake(o, spp):
    """Bake colour, light and glow to vertices and return finished colours."""
    me = o.data
    for a in [a.name for a in me.color_attributes]:
        me.color_attributes.remove(me.color_attributes[a])
    at = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    me.color_attributes.active_color = at

    def run(kind, n, **kw):
        bake(o, kind, n, target="VERTEX_COLORS", **kw)
        buf = np.empty(len(me.vertices) * 4, "float32")
        me.color_attributes["Col"].data.foreach_get("color", buf)
        return buf.reshape(-1, 4)[:, :3].copy()

    color = run("DIFFUSE", 8, pass_filter={"COLOR"})
    emit = run("EMIT", 1)
    lit = run("DIFFUSE", spp, pass_filter={"DIRECT", "INDIRECT"})
    return color * lit + emit


def store_colors(o, rgb):
    """Vertex colours are read as linear, so convert the finished sRGB values."""
    lin_rgb = np.where(rgb <= .04045, rgb / 12.92, ((rgb + .055) / 1.055) ** 2.4)
    buf = np.ones((len(rgb), 4), "float32")
    buf[:, :3] = lin_rgb
    o.data.color_attributes["Col"].data.foreach_set("color", buf.ravel())
    o.data.update()


def plants():
    t = time.time()
    place.build()
    o = join_zone("plants")
    flatten_metal([o])
    rgb = vertex_bake(o, 256)
    store_colors(o, developed_values(rgb))
    o.data.materials.clear()
    o.data.materials.append(plain("plants"))
    for layer in [u.name for u in o.data.uv_layers]:
        o.data.uv_layers.remove(o.data.uv_layers[layer])
    o.name = o.data.name = "plants"
    export([o], os.path.join(OUT, "plants.glb"), export_normals=False, export_vertex_color="ACTIVE",
           export_materials="EXPORT")
    say("plants exported", tris([o]), "tris", round(time.time() - t), "s")


def drop_faces(o, test):
    """Delete the faces whose material passes `test`."""
    bad = {i for i, slot in enumerate(o.material_slots) if slot.material and test(slot.material)}
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in bad], context="FACES")
    bm.to_mesh(o.data)
    bm.free()
    return bool(bad)


def proxies():
    t = time.time()
    placed = place.build()
    out = []
    for slug, o in placed.items():
        bpy.context.view_layer.update()
        c = o.copy()
        c.data = o.data.copy()
        link(c)
        o.hide_render = True
        if slug == "rosle-16024":
            # Simplifying spends every triangle on the holes, so swap in a plain wall first.
            drop_faces(c, lambda m: m.name.startswith("steel_sheet"))
            x, y, z, turn, _ = L.ITEMS[slug]
            wall = move(lathe("wall", [(0.0844, 0.014), (0.0972, 0.050)], steel("polished"), 24), (x, y, z), (0, 0, turn))
            c = join([c, wall], slug + "-low")
        if slug == "weathertech-sunshade":
            # The dark edging hides the panel's outer corners, which would bake black.
            drop_faces(c, lambda m: m.name.startswith("shade_edge_band"))
        c.name = c.data.name = "proxy-" + slug
        apply(c)
        n = tris([c])
        if n > 640 and slug != "weathertech-sunshade":
            m = c.modifiers.new("thin", "DECIMATE")
            m.ratio = 640 / n
            apply(c)
        out.append(c)
    flatten_metal(out)
    # Bake every stand-in together, then hand each one its own colours back.
    copies = []
    for i, c in enumerate(out):
        d = c.copy()
        d.data = c.data.copy()
        link(d)
        pid = d.data.attributes.new("pid", "INT", "POINT")
        pid.data.foreach_set("value", [i] * len(d.data.vertices))
        c.hide_render = True
        copies.append(d)
    whole = join(copies, "proxy_bake")
    rgb = developed_values(vertex_bake(whole, 160))
    pid = np.empty(len(whole.data.vertices), "int32")
    whole.data.attributes["pid"].data.foreach_get("value", pid)
    for i, c in enumerate(out):
        for at in [at.name for at in c.data.color_attributes]:
            c.data.color_attributes.remove(c.data.color_attributes[at])
        at = c.data.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        c.data.color_attributes.active_color = at
        store_colors(c, rgb[pid == i])
        c.data.materials.clear()
        c.data.materials.append(plain("proxy"))
        for layer in [u.name for u in c.data.uv_layers]:
            c.data.uv_layers.remove(c.data.uv_layers[layer])
    export(out, os.path.join(OUT, "proxies.glb"), export_normals=False, export_vertex_color="ACTIVE",
           export_materials="EXPORT")
    say("proxies exported", len(out), "items,", tris(out), "tris", round(time.time() - t), "s")


def env():
    """Render what each place's products would reflect, with the products hidden."""
    placed = place.build()
    for o in placed.values():
        o.hide_render = True
    sc = use_gpu(192)
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 5
    sc.render.resolution_x, sc.render.resolution_y = 512, 256
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.image_settings.color_depth = "32"
    cam = bpy.data.cameras.new("pano")
    cam.type = "PANO"
    holder = cam if hasattr(cam, "panorama_type") else cam.cycles
    holder.panorama_type = "EQUIRECTANGULAR"
    cam.clip_start = .02
    co = link(bpy.data.objects.new("pano", cam))
    co.rotation_euler = (math.pi / 2, 0, 0)  # faces +Y, with Z up
    sc.camera = co
    # The roof is off so people can see in. Without a ceiling, steel would reflect the blue sky.
    # These ceilings and missing walls exist only for the indoor reflections.
    cream = mottled("env_ceiling", "#d8c8a6", "#cbb891", 2, .95)
    timber = mottled("env_wall", "#8b6443", "#744f33", 3, .9)
    room = [box("ceil", (10.4, 7.8, .05), (0, 3.7, 3.02), cream), box("front", (10.4, .05, 2.8), (0, -.12, 1.6), timber),
            box("right", (.05, 7.8, 2.8), (5.2, 3.7, 1.6), timber), box("ceil2", (6.1, 4.0, .05), (-2.7, 12.2, 2.62), cream),
            box("front2", (6.1, .05, 2.5), (-2.7, 10.2, 1.35), timber), box("right2", (.05, 4.0, 2.5), (.40, 12.2, 1.35), timber)]
    for pid, (_, _, (x, y, z), *_rest) in L.PLACES.items():
        for o in room:
            o.hide_render = pid in ("outdoors", "fishing", "car")
        co.location = ENV_AT.get(pid, (x, y, z + .22))
        path = os.path.join(OUT, f"env-{pid}.exr")
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        a = pixels(img)[::-1, :, :3]
        if a.mean() < .01:
            raise RuntimeError(f"Reflections for {pid} are black, so the camera is probably inside something")
        # Log-encode so an 8-bit file can hold lamps as well as dark corners.
        v = np.log2(1 + np.clip(a, 0, 60) * 16) / math.log2(1 + 60 * 16)
        Image.fromarray((v * 255 + .5).astype("uint8")).save(os.path.join(OUT, f"env-{pid}.png"))
        bpy.data.images.remove(img)
        say("env", pid, "mean", round(float(a.mean()), 3), "max", round(float(a.max()), 1))


def products(names):
    """Bake each product's own shading, then save it at the origin with its materials."""
    for slug in names or list(L.ITEMS):
        t = time.time()
        reset()
        groups = {}
        if slug == "weathertech-sunshade":
            front, kit = truck.sunshade()
            groups["main"] = join(front, slug)
            groups["kit"] = join(kit, "kit")
            groups["glass"] = join(truck.glass(), "glass")
        else:
            with bpy.data.libraries.load(os.path.join(WORK, "products", slug + ".blend")) as (src, dst):
                dst.objects = [n for n in src.objects if n == slug]
            groups["main"] = link(dst.objects[0])
        o = groups["main"]
        o.name = o.data.name = slug
        if slug != "weathertech-sunshade":
            bake_ao(o, slug)
        for m in bpy.data.materials:
            n = m.node_tree.nodes.get("BakeTarget") if m.node_tree else None
            if n:
                m.node_tree.nodes.remove(n)
        if slug == "hozo" or "UVMap" in o.data.uv_layers:
            o.data.uv_layers.active = o.data.uv_layers["UVMap"]
            o.data.uv_layers["UVMap"].active_render = True
        export(list(groups.values()), os.path.join(OUT, f"item-{slug}.glb"), export_normals=True,
               export_materials="EXPORT", export_image_format="AUTO", export_tangents=False)
        say("product", slug, tris(list(groups.values())), "tris", round(time.time() - t, 1), "s")


def bake_ao(o, slug, size=512):
    me = o.data
    vis = np.ones(len(me.polygons), bool)
    if "weight" not in me.attributes:
        a = me.attributes.new("weight", "FLOAT", "FACE")
        a.data.foreach_set("value", [1.0] * len(me.polygons))
    if "UVMap" not in me.uv_layers:
        me.uv_layers.new(name="UVMap")
    unwrap(o, size, vis)
    # Labels and clear plastic must not shade the surface behind them, so bake without them.
    solid = o.copy()
    solid.data = o.data.copy()
    link(solid)
    drop_faces(solid, lambda m: m.surface_render_method == "BLENDED")
    o.hide_render = True
    floor = box("ao_floor", (6, 6, .01), (0, 0, min(v.co.z for v in me.vertices) - .0052), mat("ao_floor"))
    sc = bpy.context.scene
    w = sc.world or bpy.data.worlds.new("ao")
    sc.world = w
    reach = getattr(w, "light_settings", None)
    if reach is not None:
        reach.distance = max(o.dimensions) * .35
    img = target_image([solid], "ao", size)
    bake(solid, "AO", 96, margin=4)
    a = pixels(img)
    mask = a[..., 3] > .5
    ao = smooth_light(a, mask, .7)
    ao = np.clip(.12 + .88 * ao, 0, 1)
    g = (ao[..., 0] * 255).astype("uint8")[::-1]
    Image.fromarray(g).save(os.path.join(OUT, f"ao-{slug}.png"))
    bpy.data.images.remove(img)
    bpy.data.objects.remove(floor, do_unlink=True)
    bpy.data.objects.remove(solid, do_unlink=True)
    o.hide_render = False
    me.attributes.remove(me.attributes["weight"])


def layout_json():
    """Positions for the browser. Three.js uses Y up, so (x, y, z) becomes (x, z, -y)."""
    three = lambda p: [round(p[0], 4), round(p[2], 4), round(-p[1], 4)]
    glows = [(x, y, place.height(x, y) + .14, .62, 0) for x, y in L.LANTERNS]
    glows += [(3.05, -10.1, .34, .9, 0), (1.75, -6.3, .34, .9, 0), (-3.72, 2.62, .60, 1.3, 0), (3.45, 2.25, 1.96, 1.3, 0)]
    glows += [(-3.7, -3.1, z, 1.1, 1) for z in (.42, .62, .82)]
    glows += [(x, 5.30, 2.10, .8, 0) for x in (-3.15, -2.35)] + [(x, 7.31, 1.93, .6, 0) for x in (-.22, 1.02)]
    glows += [(x, y, 2.52, .8, 0) for x, y in ((1.28, 11.1), (5.52, 11.1), (1.28, 14.6))]
    glows += [(.30, 3.02, 2.46, .9, 0)] + [(.30, 3.02, z, 1.5, 0) for z in (.9, 1.4)]
    glows += [(-7.6, 1.6, z, 1.3, 0) for z in (.9, 1.8, 2.7, 3.5)]
    data = {
        "glows": [[*three(g[:3]), g[3], g[4]] for g in glows],
        "exposure": round(2 ** EXPOSURE, 4),
        "envMax": 60,
        "places": {k: dict(label=v[0], category=v[1], target=three(v[2]), az=v[3], el=v[4], width=v[5],
                           anchor=three(L.ANCHORS[k])) for k, v in L.PLACES.items()},
        "items": {k: dict(pos=three(v[:3]), turn=v[3], place=v[4]) for k, v in L.ITEMS.items()},
        "prints": {k: dict(size=v[0], turn=v[1], spots=[three(p) for p in v[2]]) for k, v in L.PRINTS.items()},
        "interests": {k: dict(place=v[0], target=three(v[1]), width=v[2]) for k, v in L.INTERESTS.items()},
    }
    with open(os.path.join(OUT, "layout.json"), "w") as f:
        json.dump(data, f, indent=1)
    say("layout saved")


if __name__ == "__main__":
    stage, rest = sys.argv[1], sys.argv[2:]
    {"zones": lambda: zones(rest), "plants": plants, "proxies": proxies, "env": env,
     "products": lambda: products(rest), "layout": layout_json}[stage]()
