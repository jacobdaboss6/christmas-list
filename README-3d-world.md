# 3D world (Claude's version)

A 3D version of Jacob's Christmas list. It shows one imaginary Arizona lake cabin on Christmas Eve,
at blue hour, with the roof lifted off. Each gift sits where it would really be used, at its real
size. The list is always one tap away.

This is on the `3d-world-claude` branch. It is not live and has not been merged.

## Run it

From the repo folder:

```bash
python3 -m http.server 4177
```

Then open http://localhost:4177/ on the same computer. Nothing needs to be installed or built first.
Opening `index.html` by double-clicking it will not work, because browsers block 3D files loaded
that way.

To try it on an iPhone on the same Wi-Fi, use the computer's network name or IP address in place of
`localhost`. Add `?stats` to the end of the address to see the real frame rate while you drag.

Pictures of the old and new pages are in [`screenshots/`](screenshots/).

## Use it

- **Map:** tap a place. Drag to move and pinch to zoom.
- **Place:** tap a gift, or use the row of gifts at the bottom. Drag to look around.
- **Gift:** see the real photo, price, notes and store button.
- **Go back:** use the back button, the browser's back button, the iPhone edge swipe, Esc, or pinch
  out.
- **Switch views:** use **3D / List** at the top. Adding `#list` to the address opens the list, and
  addresses such as `#kitchen/apron` open one gift.

## Update it

Edit `index.html` and `data/interests.json` as `CONTRIBUTING.md` explains. The world reads both each
time it opens, so names, prices, notes and links match the list.

- A new gift with no 3D model stands in its category's place as a framed photo.
- A new interest appears in its category's place.
- If a gift is removed from the list, its card and label go away, but its baked shadow and stand-in
  stay until the scene is baked again.

## How it is made

| Part | Where |
| --- | --- |
| Browser code | `world/src/`, bundled into `world/world.js` |
| 3D files the site loads | `world/assets/` |
| Product models | `tools/blender/products_*.py` |
| Cabin, truck, desert and positions | `tools/blender/place.py`, `truck.py`, `layout.py` |
| Light baking | `tools/blender/bake.py` |
| Compression | `tools/pack.mjs` |

Only someone changing the 3D scene or its code needs the steps below. The site never runs them.

**Browser code:** run `npm install` and then `npm run build` in `tools/`.

**Models and lighting:** these use Blender 5.3 as a Python package, which needs Python 3.13.

```bash
uv venv --python 3.13 .world-work/env && uv pip install --python .world-work/env/bin/python bpy==5.3.0 pillow numpy
```

Then, from the repo folder, run `tools/blender/build_products.py`, and run `tools/blender/bake.py`
once for each stage listed at the top of that file. Finish with `npm run pack` in `tools/`.

After changing a model, run `tools/blender/check_faces.py` to find surfaces that would be missing in
a browser. To remake the loading images, run `node capture.mjs posters` in `tools/`. It uses the
Chrome already on the computer, with a temporary empty profile.

The product models are hand-built approximations based on the photos. They are not official CAD.

## Not done yet

- **It has not been tested in Safari on a real iPhone.** It held 60fps in desktop Chrome on a Mac at
  iPhone resolution, but that does not prove it will on a phone.
- VoiceOver has not been tested.
- Two models are over the 250 KB target: the Koi tea set (343 KB) and the Klein set (254 KB).
- The scenery is simpler than the gifts, especially the truck, cacti and rocks.

`NOTES-claude.md` has the decisions, test results and questions for Jacob. `DESIGN.md` is the design
guide for adding gifts, places and controls.
