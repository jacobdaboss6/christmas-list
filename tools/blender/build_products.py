"""Build product models.

    python build_products.py [--preview] [name ...]

Saves one .blend per product in the work folder, plus a preview image with --preview.
"""
import importlib
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402
import lib  # noqa: E402

BUILD = {}
for mod in ("products_kitchen", "products_drinks", "products_tools", "products_more"):
    if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), mod + ".py")):
        BUILD.update(importlib.import_module(mod).BUILD)

VIEW = {
    "happy-caveman-campfire": dict(az=-70, el=14, zoom=1.35),
    "cocksedge-shade-mini": dict(el=-6, zoom=1.1),
    "samsung-p7-1tb": dict(az=-80, el=48, zoom=1.3),
    "amazon-gift-card": dict(az=-80, el=14, zoom=1.3),
    "neoruler": dict(az=-84, el=58, zoom=1.2),
    "neocaliper": dict(az=-84, el=52, zoom=1.2),
    "neosander": dict(el=38, zoom=1.3),
    "hozo": dict(el=46, zoom=1.35),
    "craighill-metrolog-ruler": dict(el=50, zoom=1.4),
    "magnetic-bit-sleeve": dict(el=35, zoom=1.4),
    "wen-6307": dict(az=-84, el=14, zoom=1.3),
    "fanttik-f2-pro": dict(az=-72, el=32, zoom=1.2),
    "klein-knect-essential": dict(az=-84, el=26, zoom=1.2),
    "apron": dict(az=-75, el=8),
    "jbprince-kunz": dict(el=42, zoom=1.25),
    "loeff-lee-kunz": dict(el=32, zoom=1.3),
    "plusroc": dict(el=48, zoom=1.2),
    "firecracker-double-barrel": dict(az=-82, el=8, zoom=1.2),
    "rosle-16024": dict(az=-84, el=26, zoom=1.25),
    "rsvp-punch5": dict(az=-84, el=22, zoom=1.2),
}


def main():
    args = sys.argv[1:]
    show = "--preview" in args
    names = [a for a in args if not a.startswith("--")] or list(BUILD)
    out = os.path.join(lib.WORK, "products")
    pv = os.path.join(lib.WORK, "preview")
    os.makedirs(out, exist_ok=True)
    os.makedirs(pv, exist_ok=True)
    failed = []
    for n in names:
        t = time.time()
        try:
            lib.reset()
            objs = [lib.apply(o) for o in BUILD[n]()]
            count = lib.tris(objs)
            o = lib.join(objs, n)
            d = o.dimensions
            bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, n + ".blend"), check_existing=False)
            print(f"OK {n}: {count} tris, {len(o.data.materials)} materials, "
                  f"{d.x * 1000:.0f} x {d.y * 1000:.0f} x {d.z * 1000:.0f} mm, {time.time() - t:.1f}s", flush=True)
            if show:
                lib.preview([o], os.path.join(pv, n + ".png"), **VIEW.get(n, {}))
                print(f"   preview {time.time() - t:.1f}s", flush=True)
        except Exception:
            failed.append(n)
            print(f"FAILED {n}", flush=True)
            traceback.print_exc()
    if failed:
        print("FAILED:", ", ".join(failed))
        sys.exit(1)


main()
