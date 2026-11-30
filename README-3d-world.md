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
`localhost`.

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

- A new gift with no 3D model appears in its category's place as a printed photo.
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

The product models are hand-built approximations based on the photos. They are not official CAD.
