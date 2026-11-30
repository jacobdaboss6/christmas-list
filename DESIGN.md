---
name: "Jacob’s Christmas List 2026"
description: "A 3D lake cabin at blue hour, with a plain gift list one tap away."
colors:
  bg: "#0f1a14"
  card: "#1a2b22"
  ink: "#f4efe6"
  muted: "#b7c4ba"
  gold: "#d4a84b"
  red: "#8b2e2e"
  line: "rgba(244, 239, 230, 0.12)"
  well: "#102018"
  pressed: "#2b4436"
  night: "#16202f"
  card-top: "#21362b"
  round-button: "#14251c"
  row-pressed: "#263d30"
  red-hover: "#9a3838"
  card-note: "#d3dcd4"
  gift-dot: "#f0c767"
typography:
  display:
    fontFamily: "\"Iowan Old Style\", \"Palatino Linotype\", Palatino, Georgia, serif"
    fontSize: "clamp(1.8rem, 5vw, 2.6rem)"
    fontWeight: 600
    lineHeight: 1.45
  world-title:
    fontFamily: "\"Iowan Old Style\", \"Palatino Linotype\", Palatino, Georgia, serif"
    fontSize: "clamp(1.2rem, 0.95rem + 1.1vw, 1.7rem)"
    fontWeight: 600
    lineHeight: 1.12
  card-title:
    fontFamily: "\"Iowan Old Style\", \"Palatino Linotype\", Palatino, Georgia, serif"
    fontSize: "1.22rem"
    lineHeight: 1.16
  row-name:
    fontFamily: "\"Iowan Old Style\", \"Palatino Linotype\", Palatino, Georgia, serif"
    fontSize: "0.98rem"
    fontWeight: 600
    lineHeight: 1.2
  map-label:
    fontFamily: "\"Iowan Old Style\", \"Palatino Linotype\", Palatino, Georgia, serif"
    fontSize: "0.9rem"
    fontWeight: 600
    lineHeight: 1
  body:
    fontFamily: "\"Iowan Old Style\", \"Palatino Linotype\", Palatino, Georgia, serif"
    fontSize: "1rem"
    lineHeight: 1.48
  control:
    fontFamily: "system-ui, -apple-system, sans-serif"
    fontSize: "0.94rem"
    fontWeight: 500
    lineHeight: 1
  option:
    fontFamily: "system-ui, -apple-system, sans-serif"
    fontSize: "0.86rem"
    fontWeight: 500
    lineHeight: 1.2
  row-detail:
    fontFamily: "system-ui, -apple-system, sans-serif"
    fontSize: "0.86rem"
    lineHeight: 1.25
  store-button:
    fontFamily: "system-ui, -apple-system, sans-serif"
    fontWeight: 600
    letterSpacing: "0.02em"
rounded:
  thumb: "10px"
  photo: "12px"
  row-item: "16px"
  card: "22px"
  pill: "999px"
  round: "50%"
spacing:
  switch-inset: "3px"
  chip-gap: "0.4rem"
  row-gap: "8px"
  card-gap: "1.5rem"
components:
  store-button:
    backgroundColor: "{colors.red}"
    textColor: "#ffffff"
    typography: "{typography.store-button}"
    rounded: "{rounded.pill}"
    padding: "0.85rem 1.25rem"
  store-button-hover:
    backgroundColor: "{colors.red-hover}"
  switch-option:
    textColor: "{colors.muted}"
    typography: "{typography.option}"
    rounded: "{rounded.pill}"
    padding: "5px 12px"
  switch-option-selected:
    backgroundColor: "{colors.gold}"
    textColor: "{colors.well}"
  view-switch-option:
    textColor: "{colors.muted}"
    typography: "{typography.control}"
    rounded: "{rounded.pill}"
    padding: "0 1rem"
  round-button:
    backgroundColor: "{colors.round-button}"
    textColor: "{colors.ink}"
    rounded: "{rounded.round}"
    size: "46px"
  map-label:
    textColor: "{colors.ink}"
    typography: "{typography.map-label}"
    rounded: "{rounded.pill}"
    padding: "0 11px"
  gift-row-item:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    typography: "{typography.row-detail}"
    rounded: "{rounded.row-item}"
    padding: "8px 16px 8px 8px"
  interest-row-item:
    backgroundColor: "{colors.well}"
    textColor: "{colors.ink}"
    rounded: "{rounded.row-item}"
    padding: "8px 16px"
  gift-card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.card}"
  search-field:
    backgroundColor: "{colors.well}"
    textColor: "{colors.ink}"
    rounded: "{rounded.pill}"
    padding: "0.9rem 1.15rem"
  category-chip:
    backgroundColor: "{colors.well}"
    textColor: "{colors.muted}"
    rounded: "{rounded.pill}"
    padding: "0.4rem 0.85rem"
  category-chip-selected:
    backgroundColor: "{colors.gold}"
    textColor: "{colors.well}"
---

# Design System: Jacob’s Christmas List 2026

## Overview

**Creative North Star: "Christmas Eve at the Lake"**

One imaginary Arizona lake cabin sits under a blue-hour sky with its roof lifted off. The property is the map. Warm lamps, string lights and luminarias stand out against blue desert and water. The 3D place leads, and the interface stays small, dark and quiet around it.

A visitor goes from map, to place, to gift. The camera keeps the gift clear of its card: above it on narrow screens and beside it on wide or short ones. The 3D view and the list share color, type, cards and controls. The list keeps its existing look and copy, including its own falling snow. The 3D world has no snow.

**Key Characteristics:**
- Blue night outside, warm light inside and along the paths.
- Gifts modeled in meters and placed in fitting spots. Sizes not given on a card are estimates.
- Forest green surfaces, cream text, gold selection and red store buttons.
- Serif names and reading text. Most controls use the system font.

## Colors

Cabin greens and cream frame a blue night. Gold and red each have a set job.

### Primary
- **Lamp Gold** (`gold`): selected options, focus rings and loading progress. It also colors the small lights in the list's snow.
- **Ribbon Red** (`red`): store buttons. Their text is white, and `red-hover` is an extra for devices with a pointer.

### Neutral
- **Forest Night** (`bg`): list page background and browser theme color.
- **Cabin Green** (`card`): gift rows and the lower end of the card gradient, which starts at `card-top`.
- **Deep Well** (`well`): search, chips, switch tracks, interest rows and text on gold.
- **Cream** (`ink`): main text. **Sage** (`muted`): secondary text and unselected options.
- **Soft Cream** (`card-note`): notes in the 3D gift card.
- **Blue Hour** (`night`): the page behind the 3D view and the reduced-motion fade. The renderer uses the same value for its clear color and fog.
- **Hairline** (`line`): control and gift-row borders. Smoothed cards draw their border at 14% cream instead.
- **Dot Gold** (`gift-dot`): the decorative dot above each gift.

### Named Rules
**The Gold Means Here Rule.** On controls, gold marks what is selected, focused or loading. Store buttons stay red.

**The Light Has a Source Rule.** Glows in the world match something that gives off light, such as a lamp, luminaria, campfire or string of bulbs. The soft studio reflections on the Firecracker grinders and Braun shaver are the exception, and only their bare metal uses them.

## Typography

**Display and Body Font:** Iowan Old Style (with Palatino Linotype, Palatino, Georgia, serif)
**Label Font:** system-ui (with -apple-system, sans-serif)

**Character:** A bookish serif names places and gifts. The system font keeps small controls clear. Iowan and Palatino are the owner's choice. No font file is loaded, so the typeface depends on the device.

### Hierarchy
- **Display** (`display`): the list title.
- **World title** (`world-title`): the site or place name in the top bar. It is 1.16rem at 430px wide or less.
- **Card title** (`card-title`, browser-default bold): 1.5rem at 820px wide and 700px tall or more. List card titles are 1.35rem.
- **Row name and map label** (`row-name`, `map-label`): row names stop at two lines. Map labels are 0.84rem at 430px wide or less, and 1rem at 820px wide and 700px tall or more.
- **Body** (`body`): 3D card notes, up to 62ch wide. List descriptions are 0.95rem with a 1.45 line height.
- **Controls** (`control`, `option`, `row-detail`, `store-button`): switches, row prices and store buttons. List chips and SunShade options are 0.85rem.

### Named Rules
**The Names Are Serif Rule.** Names, card prices, brands, notes and the map hint use the serif. So do map labels, because they are place names, and the list's search field. Switches, chips, store buttons, tags in the 3D view, row prices and gift counts use the system font.

## Layout

The 3D view fills the screen. Its top bar is at least 72px tall (62px in short landscape) and leaves room for the 3D / List switch. Edge spacing respects the device's safe areas, and `main.js` moves the camera's subject into the space that the panels leave free. Gift rows scroll sideways with `row-gap` between items.

- **Narrow:** the gift card sits 8px from the bottom and sides, or farther if the safe area needs it. Its height is limited to `min(50dvh, 440px)`.
- **820px or wider, or landscape up to 520px tall:** the card sits on the right, `min(392px, 44vw)` wide. At 820px wide and 700px tall or more, its photo moves above the text.
- **List:** one centered column up to 720px wide, with `card-gap` between cards. Padding is 2.5rem at the top, 1.25rem at the sides and 4rem at the bottom.
- **Map:** portrait and landscape have separate camera views. Labels move apart when they overlap.

Main controls are at least 44px tall. Links inside notes are the exception. Small gifts get a larger invisible touch area of about 48px.

**Adding to the world:**
1. **A gift:** add its list card first. With a matching category, it appears there as a framed photo. A category with no place goes under the tree. Each place has two or three fixed photo spots, and extra gifts still get a row item and card. The photos are for visibility and are not life-size.
2. **A gift model:** build it in meters in `products_*.py`. Match its ID to the photo file name, then add its position to `ITEMS` in `layout.py`. Run `check_faces.py`. Follow `README-3d-world.md` to bake and pack it, including its stand-in, the shadows around it and its place's reflections. Add an `ITEM_VIEWS` entry only if the automatic view does not work.
3. **A place:** build its scenery in `place.py`. Add it to `PLACES`, `ANCHORS` and `PRINTS` in `layout.py`, and to `ZONE_OF` in `stage.js`. If it is open to the sky, also add it to `OPEN_AIR` and to the open-air places in the `env()` step of `bake.py`. Add it to the `alive` list in `main.js` only if it shows moving water or fire. Check the map camera in portrait and landscape, then bake, pack and rebuild the app.
4. **A control:** start from one under Components. Keep it at least 44px tall with a visible focus ring, and make sure it works without hover.

## Elevation & Depth

Depth in the world comes from baked light, shadows, live reflections and soft glows. Interface surfaces use dark fills, thin borders and small shadows. Dark gradients sit behind the top bar and gift row.

### Shadow Vocabulary
- **Card** (`filter: drop-shadow(0 2px 3px rgba(10, 18, 14, 0.16)) drop-shadow(0 12px 24px rgba(10, 18, 14, 0.2))`): on the wrapper, so the card's mask cannot clip it. Before smoothing runs, the card has its own `box-shadow`.
- **Store button** (`box-shadow: 0 2px 8px rgba(70, 22, 22, 0.26)`).
- **Map label** (`box-shadow: 0 3px 10px rgba(5, 10, 14, 0.4)`).

## Shapes

Cards have 22px corners with 60% smoothing, made by a script with a mask and matching border. Without the script, they keep plain 22px corners. Very small cards get less smoothing. Switches, chips, search, map labels, tags and store buttons are pills. Back, Previous and Next are 46px circles.

Gift-row items have plain 16px corners, not smoothed ones. Their thumbnails use 10px, and card photos use 12px. Arrows are SVG lines with a 2px stroke and round ends and joins.

## Components

### Buttons
- **Store button:** a red pill with white text. It shrinks to 0.97 when pressed, except with reduced motion. Color changes take 160ms and the press takes 120ms, both with `cubic-bezier(0.23, 1, 0.32, 1)`. In 3D cards it is at least 46px tall, with `0.8rem 1rem` padding.
- **Round button:** a dark green circle with a 24px line icon and a thin border. It turns `pressed` when pressed.
- **Switch:** a `well` track with a 3px inset and a gold selected pill. The view switch is at least 44px tall, and 3D card options are at least 46px.

### Chips
Category chips are `well` pills at least 44px tall. The selected chip is gold with dark, semibold text.

### Cards / Containers
- **Gift card:** a vertical gradient from `card-top` to `card`. In the 3D view, the text scrolls while any arrows and store button stay in view. A 44px fade appears when there is more to read. The photo and store button are left out when there isn't one.
- **Gift row item:** a thumbnail, name, price and any option tag. It is at least 72px tall, or 58px in short landscape. It turns `row-pressed` when pressed, and so does an interest. Tools also lists gifts from 3D printing.
- **Interest:** a darker row item marked "Not on the list", with no photo, price or gift dot. Its card says it is not on the list and links out only if the source does.

### Inputs / Fields
The search field is a full-width `well` pill with serif text and a thin border.

### Navigation
- **Map label:** a slim pill inside a button at least 48px wide and 44px tall. The pill is 14px shorter than its button. It uses `rgba(15, 26, 20, 0.88)` with a 26% cream border and turns `pressed` when pressed.
- **Moving around:** the back button, browser back, Esc and pinching out all go back. A place with only one thing to show opens it directly. Left and Right arrow keys change gifts.
- **Motion:** camera moves last 700 to 1700ms and ease in and out. With reduced motion, a 150ms fade replaces the move, and water and flickering lights stay still.

### Focus
The usual ring is 2px gold with a 3px offset. Exceptions:
- Gift-row items use a 2px offset.
- The scrolling part of a card uses a ring inset by 4px (`outline-offset: -4px`), with 18px corners.
- When selected, chips, the view switch, 3D card options and the list's SunShade options use a cream ring, because gold would not show against gold.
- Map labels show one ring, around the visible pill rather than the larger button.

## Do's and Don'ts

### Do:
- **Do** put each gift on a real surface where it fits. The gift card goes under the tree.
- **Do** read names, prices, notes and links from `index.html` and `data/interests.json`.
- **Do** keep the gift clear of its card at every screen size.
- **Do** use shared color variables when they exist.
- **Do** keep the List switch available and show the list with a short message if 3D fails.

### Don't:
- **Don't** add snow to the 3D world or remove it from the list without asking.
- **Don't** reuse the list's badge, uppercase brand line or text star in new work. They stay only because the owner asked to preserve the list.
- **Don't** show an interest as a gift or make up a price or link.
- **Don't** let a control depend on hover.
