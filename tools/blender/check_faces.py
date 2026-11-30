"""Find surfaces that face the wrong way.

    python check_faces.py products [slug ...]
    python check_faces.py place

Blender shows both sides of a surface, but browsers hide the back. This renders every visible
back in red and reports how much of each view it covers.
"""
import sys

import layout as L
import place
from surfaces import *  # noqa: F401,F403

OUT = os.path.join(WORK, "faces")
os.makedirs(OUT, exist_ok=True)


def paint():
    """Swap every material: green for fronts, red for hidden backs, blue for two-sided."""
    def make(name, two_sided):
        m = bpy.data.materials.new(name)
        if m.node_tree is None:
            m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        out, em = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeEmission")
        nt.links.new(em.outputs[0], out.inputs["Surface"])
        if two_sided:
            em.inputs["Color"].default_value = (0, 0, 1, 1)
            return m
        geo, mix = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value = (0, 1, 0, 1)
        mix.inputs[2].default_value = (1, 0, 0, 1)
        nt.links.new(geo.outputs["Backfacing"], mix.inputs["Fac"])
        nt.links.new(mix.outputs[0], em.inputs["Color"])
        return m

    one, two = make("check_one", False), make("check_two", True)
    for o in bpy.data.objects:
        if o.type == "MESH":
            for s in o.material_slots:
                if s.material:
                    clear = s.material.surface_render_method == "BLENDED"
                    s.material = two if clear or not s.material.use_backface_culling else one


def shoot(path):
    sc = bpy.context.scene
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    with Image.open(path) as im:
        a = np.asarray(im.convert("RGB")).astype(int)
    red = (a[..., 0] > 128) & (a[..., 1] < 100) & (a[..., 2] < 100)
    solid = a.sum(-1) > 60
    return red.sum() / max(1, solid.sum())


def setup(size):
    sc = use_gpu(1)
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 0
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    w = bpy.data.worlds.new("black")
    w.color = (0, 0, 0)
    if w.node_tree is None:
        w.use_nodes = True
    for n in w.node_tree.nodes:
        if n.type == "BACKGROUND":
            n.inputs[0].default_value = (0, 0, 0, 1)
    sc.world = w
    return size


def products(names):
    for slug in names or [s for s in L.ITEMS if s != "weathertech-sunshade"]:
        bpy.ops.wm.open_mainfile(filepath=os.path.join(WORK, "products", slug + ".blend"))
        o = bpy.data.objects[slug]
        paint()
        size = setup(320)
        c = sum((o.matrix_world @ Vector(b) for b in o.bound_box), Vector()) / 8
        worst = (0, "")
        for az, el in ((0, 12), (45, 35), (-45, 35), (0, 65), (90, 20), (-90, 20)):
            cam = place.camera(c, az, el, max(o.dimensions) * 2.6, 30, size, size)
            cam.data.clip_start = .001
            path = os.path.join(OUT, f"{slug}_{az}_{el}.png")
            worst = max(worst, (shoot(path), path))
            os.rename(path, path) if worst[1] == path else os.remove(path)
        print("FACES", slug, f"{100 * worst[0]:.1f}%", os.path.basename(worst[1]), flush=True)


def whole_place():
    place.build()
    paint()
    setup(0)
    views = [("wide", (.3, 3.0, .4), 33, 31, 35, 28, 800, 500), ("tall", (0, 4.2, .6), 14, 35, 34, 47, 400, 800)]
    for pid, (_, _, t, az, el, width) in L.PLACES.items():
        views.append((pid, t, az, el, width / 2 / math.tan(math.radians(19)), 30, 640, 480))
    for name, t, az, el, dist, fov, w, h in views:
        place.camera(t, az, el, dist, fov, w, h)
        path = os.path.join(OUT, f"place_{name}.png")
        print("FACES", name, f"{100 * shoot(path):.2f}%", flush=True)
    # The SunShade's full kit is normally hidden, so check it on its own, from both sides.
    for o in bpy.data.objects:
        if o.get("kit"):
            o.hide_render = False
    for name, az in (("kit_left", 60), ("kit_right", -60)):
        place.camera((3.4, 13.2, 1.4), az, 8, 6, 30, 640, 480)
        path = os.path.join(OUT, f"place_{name}.png")
        print("FACES", name, f"{100 * shoot(path):.2f}%", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "place":
        whole_place()
    else:
        products(sys.argv[2:])
