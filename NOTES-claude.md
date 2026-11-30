# Notes: 3D world (Claude's version)

Branch: `3d-world-claude`. Nothing here is live. Nothing has been merged or pushed to `main`.

## Run the preview

From the repo folder:

```bash
python3 -m http.server 4177
```

Then open http://localhost:4177/ on the same computer. The site is plain static files, so there is
no build step to run before previewing it.

**To check speed on an iPhone:** open the site on the phone with `?stats` at the end of the address,
then drag around. It shows the real frame rate, slowest frame, draw calls and triangles.

Before and after screenshots are in [`screenshots/`](screenshots/). `README-3d-world.md` is the short
guide.

## Status

- [x] Read `index.html`, `data/interests.json`, `CONTRIBUTING.md` and all 27 product photos
- [x] Pick a direction and write the plan
- [x] Product models: all 28 gifts
- [x] The place: cabin, workshop, truck, shore, dock and desert
- [x] Browser app, gift cards, list toggle and fallbacks
- [x] Phone, tablet, desktop, keyboard and reduced-motion checks in desktop Chrome
- [x] Impeccable review and fixes (details below)
- [x] Screenshots, README and a design guide (`DESIGN.md`)
- [ ] **Try it in Safari on a real iPhone.** This has not been done. See "Not done yet".

## The direction: Christmas Eve at the lake

One imaginary cabin on an Arizona bass lake, at blue hour on Christmas Eve, with the roof lifted
off. The property is the map. Every gift sits where it would really be used, at its real size.

| Category | Where it is |
| --- | --- |
| Kitchen | The island, with the apron hanging behind it |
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

The cabin is made up. It is not based on any real home, address or building plan. The truck has no
badge. The printer, knife, fishing gear, tea ware and books are scenery for the interests, not gifts.

### Why this and not floating islands

- **Scale.** A spoon, a lamp and a truck cannot share an island honestly. They can share a property.
- **Meaning.** "Where would Jacob use this?" is a better question for someone buying a gift than
  "which island is it on?"
- **The light comes from the subject.** The lamp and the campfire are both on the list, and both
  light their part of the scene. Paper-bag lanterns (luminarias, a Southwest Christmas tradition)
  mark the paths. There is no snow in the world, because it is the Sonoran Desert.
- It is still the first idea: a map, tap a part of it, the camera moves in, tap a real object.

### Moving around

1. **Map.** The whole property. Tap a place. Drag to move and pinch to zoom.
2. **Place.** The camera moves in. Tap an object, or use the row of gifts. Drag to look around.
3. **Gift.** A close view with the name, price, photo, notes and store button. A place with only one
   thing to show opens it straight away.

A back button shows in every place and gift view. The browser's back button, Esc and pinching out
also go back. Every view has its own address, such as `#kitchen/apron`, so the iPhone edge swipe
should work too.

### Look

- Scene: blue-hour lake and desert against warm lantern light.
- Interface: the site's forest green `#0f1a14` / `#1a2b22`, cream `#f4efe6`, gold `#d4a84b` and
  ribbon red `#8b2e2e`. Iowan / Palatino for names, system font for controls, 22px smoothed corners
  on cards, pills for controls, 2px gold focus rings.
- One bold thing: the lit property. The interface stays quiet around it.

## Where the facts come from

The world does not keep its own copy of names, prices, notes or links. It reads the cards in
`index.html` and the entries in `data/interests.json` each time it loads. If a price changes in the
list, it changes in the world. Models are matched to cards by photo file name.

- A new card with no model yet stands in its place as a framed photo. Each place has two or three
  spots for these (`PRINTS` in `tools/blender/layout.py`). Any extra gifts still get a button in the
  gift row and a card.
- A new interest appears in its category's place. It only gets a link if the file has one.
- The four product pairs have a Nice option / Cheaper option switch. The SunShade switch also changes
  which windows are covered. A new pair has to be added to `PAIRS` in `world/src/data.js`, and the
  app rebuilt, before it gets a switch. Its tags show either way.
- Removing a gift from the list removes its card, but its stand-in and shadow stay until the scene is
  baked again.

## Technology

| Part | Choice | Why |
| --- | --- | --- |
| Drawing | Three.js, with no framework | Small, and precise control over what a phone has to do |
| Scene light | Path traced in Blender and saved to textures | Realistic light with almost no work for the phone |
| Products | Live materials that reflect a picture of their own room | Steel, glass and china react as you look around |
| Files | GLB with meshopt, and WebP textures | Small, and works in Safari with no extra decoder download |
| Hosting | Plain static files | GitHub Pages can serve them as they are |

WebP was used instead of KTX2 because the KTX2 tools were not available here. WebP downloads are
small but use more graphics memory, so the app keeps gift models and sharp textures for only the last
two places you visited.

## Model pipeline

Products are **built by hand in code** with Blender's Python package (`bpy`), from the photos in
`images/` plus any size printed on the card. They are then compressed for the web.

- It runs on a local computer, with no account, uploads, credits or cost.
- Why not image-to-3D: these are mostly thin polished metal, perforated steel, clear plastic and
  crisp hard edges. Single-photo generators tend to melt those, bake the photo's highlights into the
  surface and invent the back.
- Some printing comes from the product photos: the Firecracker labels, SL.OW box, koi artwork, WEN
  badge, Braun front panel and apron cloth. Other printing and labels were redrawn. The gift card
  copies the artwork that the list page draws.
- Several photos show one side, or only part of the product. The unseen sides and any size not on the
  card are informed guesses. **These are approximations for a gift page, not official CAD.** Every
  gift that has a photo shows it on its card. The Amazon gift card has none.
- The Firecracker refill pouches are not modelled, because the photo does not show them. The NeoCaliper
  shows only its two jaws, because a ruler is not included.
- Every gift has a simple low-detail stand-in that shows until its full model loads.
- `tools/blender/check_faces.py` finds surfaces that face the wrong way. Blender shows them, but
  browsers hide them. Run it after changing any model.

## iPhone budget and results

Measured in desktop Chrome on an Apple M4 Mac, at iPhone resolution (780 x 1688). **These are not
iPhone results.**

| Thing | Target | Result |
| --- | --- | --- |
| First view, total download before the map is usable | 2.5 MB or less | 2.3 MB |
| JavaScript | 200 KB gzipped or less | 174 KB |
| One place's extra 3D files | 2 MB or less | About 1.7 MB for the kitchen, the largest |
| One product model | 250 KB or less | 26 of 28. **Missed by two:** Koi tea set 343 KB, Klein set 254 KB |
| Triangles on screen | 350k or fewer | 256k at most in the six views measured (see the note) |
| Draw calls | 120 or fewer | 74 at most in the six views measured (see the note) |
| Time to draw one frame | Under 16.7 ms | 1.8 to 3.0 ms typical (see the note) |
| Frame rate while moving | 60fps on a recent iPhone | 60fps in all five views tested. **Not measured on an iPhone** |
| Pixel ratio | Capped at 2, drops if frames run slow | Stayed at 2. The drop has not been tested |
| Live shadows, post-processing, transmission passes | None | None |

**Note:** triangles, draw calls and frame times were measured before the truck and tackle box were
rebuilt with more detail. The car scenery went from about 19k to 31k triangles and the shore from
about 7k to 9k, so those totals are a little higher now. The frame rate and download sizes were
measured after that change. Some small app changes came later.

- The two models over the target have a lot of small curved parts. Simplifying them further did not
  get them under it. Each loads only when its place is opened.
- A still image of the scene (58 KB on a phone) shows first. On that Mac, from a local server, the
  first 3D frame was ready 0.2 seconds after opening the page. A real connection will be slower. LCP,
  INP and CLS were not measured.
- Compiling materials and preparing sharp textures wait until the camera stops, so they do not
  interrupt a camera move.
- A still indoor view stopped drawing completely (0 frames in 1.5 seconds). Water and fire redraw at
  about 30 times a second, only in views that show them. Drawing also stops in list view and when the
  tab is hidden.

## Fallbacks

| Problem | What happens | Tested |
| --- | --- | --- |
| No JavaScript | The plain list, without category chips, search results, interests or option switches (the same as `main`) | By reading the code |
| No WebGL 2 | The list, with a short message | Yes, with WebGL turned off |
| The graphics crash | The list, with a short message | Yes, with a forced crash |
| The scene files do not load | The list, with a short message | Yes, with the files missing |
| One product model does not load | Its stand-in stays, and its card still works | Yes |
| Reduced motion | A short fade instead of a camera move, with still water and fire | Yes |

## What was tested

- **Facts:** all 28 gifts and 9 interests were compared with their source automatically, including
  names, prices, notes and links, with no differences. Store pages, live prices and stock were not
  checked.
- **Controls (26 checks):** simulated taps, drags, pinches and an interrupted touch, the back button,
  44px control sizes, keyboard-only use, reduced motion and list scrolling. Links inside a gift's
  notes were left out of the size check.
- **List updates (9 checks):** a new gift, a new interest, a missing model, idle drawing and memory.
- **New gift photos (all 13 places):** two test gifts were added to each place at 900 x 700, in memory
  only. Both photos stood at the right height on their spot, stayed in view and clear of other gifts,
  and did not push another gift past the sides of the screen. The pictures were also checked by eye,
  but not all of them were checked again after the last small changes. The third spots, where a place
  has one, were not tested.
- **Framing (88 checks):** every corner of every gift's bounding box was in view and clear of the top
  bar and gift row. This covers the five places with more than one gift, at 390 x 844, 844 x 390,
  768 x 1024 and 1440 x 900.
- **List view:** every chip and search. Opening the list directly does not download the 3D files.

## Changes to the list page

- **Fixed a bug that is on the live site:** the "3D printing" chip showed 0 gifts and now shows 3. Card
  tags are separated by commas, and the old code did not match a tag followed by a comma. Each other
  chip finds the same number of gifts as before.
- Category chips and the SunShade option buttons are now at least 44px tall.
- Photos load as you scroll, so the hidden list does not download them while the 3D view is open.
- Added the 3D / List switch, a browser tab icon and a toolbar colour. Snow pauses in the 3D view.

## Impeccable review

- **Skills used:** `frontend-design` and `impeccable`, with its audit and polish checklists, detector
  and independent finish reviewer.
- **Detector:** 10 findings, all judged false alarms by both Claude and the reviewer. Nine contrast
  warnings assumed a near-white page, but it is dark green. The colour pairs that were checked are
  at least 5.4:1 (4.5:1 is the minimum). The other was the existing gift card picture, which fills its
  box on purpose. These were left as they are.
- **Reviewer:** asked for eight changes:
  1. Make the SunShade fit the windshield, and make the truck and its lights more realistic. Done.
  2. Correct the brownish metal and overexposed vanity. Done.
  3. Explain the missing concept roll. Recorded below.
  4. Fit every kitchen gift on an iPhone. Done.
  5. Widen two narrow labels, and hide the hint until the labels are ready. Done.
  6. Help mouse users reach every gift in the row. Done.
  7. Show when a card has more to read, and fix the tight spacing under the text. Done.
  8. Make the tackle box look connected. Done.
- **First scoring:** seven resolved. The metal was partly fixed, and the kitchen change had made gifts
  about a third smaller on desktop.
- **Second scoring:** both of those resolved, so all eight are. It then found two bugs in how photos of
  new gifts were placed. They could float off a surface, and two in one place could land on the same
  spot. They could not affect the current gifts, because all 28 have models. **Its last verdict was
  "fix", because of those two bugs.**
- **After that:** both bugs were fixed, and Claude tested the fixes as described under "What was
  tested". **The reviewer has not scored those two fixes.** It had already done the two scoring rounds
  that Impeccable allows when nobody is there to approve more.
- **Documenter:** wrote `DESIGN.md` and `.impeccable/design.json` from the finished code. It also found
  small style problems. These were fixed and measured in desktop Chrome: a second focus ring on map
  labels, no press feedback on the interest or round buttons, the Buy button shrinking with reduced
  motion, and a focus ring that was hard to see on the list's selected SunShade option. Some repeated
  colour values are still written out instead of using shared variables. That does not change how
  anything looks.
- The reviewer worked from screenshots and code. It did not run the site.
- **Concept roll: skipped.** Impeccable can pick a visual direction with a seeded roll. That step was
  not run, so there is no seed key. The direction came from the build prompt, which said to pick one.
- **Interview: skipped.** The prompt said to work independently, so it was used as the answers.

## Other decisions

- **Starting point.** This is a fresh clone of GitHub `main` at `f9fff76`. Work that was never pushed
  to GitHub is not included.
- **ChatGPT's version.** Not looked at. When this work started, GitHub had only the `main` branch.
- **Changed along the way.** Reflections for indoor gifts are captured with a temporary ceiling and
  walls, then made more neutral. Without that, steel reflected the open blue sky, and then looked like
  brass under the cabin's warm lamps. The metal on the Firecracker grinders and Braun shaver also
  reflects two tall studio-style lights, to bring out bright highlights like those in their photos.

## Not done yet

- **Safari on a real iPhone has not been tested.** That covers frame rate, heat, memory, the edge
  swipe and how the layout fits around the notch. Nothing so far shows a problem, but desktop Chrome
  cannot prove it.
- VoiceOver has not been tested. Labels, focus order and announcements are in the code.
- The scenery is simpler than the gifts, especially the truck, cacti and rocks.

## Questions for Jacob

1. Does it stay smooth on your iPhone? Opening it with `?stats` shows the numbers.
2. If any gift does not look real enough, which one? It can be improved on its own. No paid tool is
   needed for that. Higgsfield is an option, but it would use your credits, so it needs your yes first.
