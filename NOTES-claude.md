# Notes: 3D world (Claude's version)

Branch: `3d-world-claude`. Nothing here is live. Nothing has been merged or pushed to `main`.

## Run the preview

From the repo folder:

```bash
python3 -m http.server 8080
```

Then open http://localhost:8080/ on the same computer. The site is plain static files, so there is
no build step to run before previewing it.

## Status

- [x] Read `index.html`, `data/interests.json`, `CONTRIBUTING.md` and all 27 product photos
- [x] Pick a direction and write this plan
- [ ] Product models
- [ ] The place (cabin, workshop, truck, shore, dock)
- [ ] Browser app, item cards, list toggle, fallbacks
- [ ] Phone, tablet, desktop and reduced-motion checks
- [ ] Impeccable review and fixes
- [ ] Screenshots and README

## The direction: Christmas Eve at the lake

One imaginary cabin on an Arizona bass lake, at blue hour on Christmas Eve, with the roof lifted
off. The property is the map. Every gift sits where it would really be used, at its real size.

| Category | Where it is |
| --- | --- |
| Kitchen | The island, with the apron on a hook |
| Coffee | The coffee counter |
| Tea | A low tea table |
| Grooming | The bathroom vanity |
| Tech | The study desk |
| Books | The study bookshelf (interest only) |
| Home | The reading corner, lit by the Shade Mini lamp |
| Other (gift card) | Under the tree |
| Tools | The workshop bench |
| 3D printing | The print-finishing end of the same bench |
| Car | A pickup in the carport, wearing its sunshade |
| Outdoors | The shore, around the Happy Caveman Campfire |
| Fishing | The dock (interest only) |

The cabin is made up. It is not based on any real home, address or building plan.

### Why this and not floating islands

- **Scale.** A spoon, a lamp and a truck cannot share an island honestly. They can share a property.
- **Meaning.** "Where would Jacob use this?" is a better question for someone buying a gift than
  "which island is it on?"
- **The light comes from the subject.** The lamp and the campfire are both on the list, and both
  light their part of the scene. Paper-bag lanterns (luminarias, a Southwest Christmas tradition)
  mark the paths. There is no snow in the world, because it is the Sonoran Desert.
- It is still the first idea: a map, tap a part of it, the camera moves in, tap a real object.

### Moving around

1. **Map.** The whole property. Tap a place, or use the row of place buttons.
2. **Place.** The camera moves in. Tap an object, or use the row of item buttons.
3. **Item.** A close view with the name, price, photo, notes and store button. Drag to look around.

Back is always on screen. The browser's own back button and the iPhone edge swipe work too.

### Look

- Scene: blue-hour lake and desert against warm lantern light.
- Interface: the site's forest green `#0f1a14` / `#1a2b22`, cream `#f4efe6`, gold `#d4a84b` and
  ribbon red `#8b2e2e`. Iowan / Palatino for names, system font for controls, 22px smoothed corners
  on cards, pills for controls, 2px gold focus rings.
- One bold thing: the lit property. The interface stays quiet around it.

## Where the facts come from

The world does not keep its own copy of names, prices, notes or links. It reads the cards in
`index.html` and the entries in `data/interests.json` when the page loads. If a price changes in the
list, it changes in the world. Models are matched to cards by photo file name.

- A new card with no model yet still appears, as a printed photo of the product.
- A new interest appears in its category's place. It only gets a link if the file has one.
- Pairs stay together, with a Nice option / Cheaper option switch. The SunShade switch also changes
  which windows are covered.

## Model pipeline

Products are **built by hand in code** with Blender's Python package (`bpy`), from the photos in
`images/` plus any size printed on the card. They are then compressed for the web.

- Runs on this computer. No account, no upload, no credits, no cost.
- Why not image-to-3D first: these are mostly thin polished metal, perforated steel, clear plastic
  and crisp hard edges. Single-photo generators tend to melt those, bake the photo's highlights into
  the surface and invent the back.
- Several photos show one side, or only part of the product. The unseen sides are informed guesses.
  **These are approximations for a gift page, not official CAD.** The real photo is on every card.
- Lighting on the place is path traced ahead of time and stored in textures, so the phone does not
  compute it. Products use real-time physically based materials.

## iPhone budget

These are targets. Measured results go in the next section, and anything missed is listed there.

| Thing | Target |
| --- | --- |
| First view, total download before the map is usable | 2.5 MB or less |
| JavaScript | 200 KB gzipped or less |
| One product model | 250 KB or less |
| One place's extra download | 2 MB or less |
| Triangles on screen | 350k or fewer |
| Draw calls | 120 or fewer |
| Pixel ratio | Capped at 2, drops if frames run slow |
| Live shadows, post-processing, transmission passes | None |
| Frame rate | 60fps on a recent iPhone while moving |

A still image of the scene shows first, so there is something to see before any 3D loads. Drawing
stops when nothing is moving, when the tab is hidden and in list view.

## Fallbacks

- **No JavaScript:** the list, exactly as today.
- **No WebGL, or it dies:** the list, with a short plain message.
- **Model fails to load:** a simple stand-in stays, and the card still works.
- **Reduced motion:** short fades instead of camera moves, with still water and fire.

## Decisions and things to know

- **Which computer.** This was built on the Mac mini. `~/christmas-list` is on the MacBook, so this
  is a fresh clone of GitHub `main` at `f9fff76`. Commits that exist only on the MacBook are not
  included.
- **ChatGPT's version.** Not looked at. When this work started, GitHub had only the `main` branch.
- **Impeccable interview.** The build prompt said to work independently and pick a direction, so the
  prompt was used as the answers.

## Questions for Jacob

None are blocking. No paid tool is needed so far.
