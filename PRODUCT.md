# Product

<!-- impeccable:product-schema 1 -->

Every fact here comes from Jacob's build prompt and the files in this repo. There was no separate
interview, because the prompt said to work independently.

## Platform

web

## Users

People buying Jacob a Christmas gift, mostly on an iPhone. They may not know his hobbies or what
these products are. They need to find something that fits, understand it and reach the right store.

## Product Purpose

A public gift list for Christmas 2026. It works when someone can find a real item, see its real
price and notes, and open its real store page.

## Positioning

A 3D world where each gift is shown as a realistic object in a natural setting, with the plain list
always one tap away.

## Operating Context

- Live site: GitHub Pages, static files, https://jacobdaboss6.github.io/christmas-list/
- Formal items are cards in `index.html`. Interests are in `data/interests.json`.
- `CONTRIBUTING.md` explains how both are updated.

## Capabilities and Constraints

- Must work well on iPhone Safari with touch, aiming for 60fps on a recent iPhone.
- No server, no backend, and no build step that GitHub Pages cannot handle.
- The 3D world comes first. The list, search, category chips and interests must keep working.
- If 3D cannot run, show the list with a short plain message.
- Nothing can depend on hover.
- Paired items stay visible as Nice option and Cheaper option.
- Fishing and Books have interests only. No products are invented to fill them.
- The Klein set says "See current price at Lowe's" until the repo has a real price.
- Changes reach `main` and the live site only when Jacob says yes.

## Brand Commitments

- Title: Jacob's Christmas List 2026.
- Forest green, cream and gold, with red store buttons.
- Iowan Old Style / Palatino headings. System font for controls.
- 22px cards with 60% corner smoothing. Search, chips, option switches and store buttons are pills.
- 2px gold focus rings with a 3px offset.

## Evidence on Hand

- 28 item cards with prices, notes and links in `index.html`.
- 27 product photos in `images/`. The Amazon gift card has none.
- 9 interests in `data/interests.json`.
- Do not invent items, prices, ratings, stock, reviews or links.

## Product Principles

1. Real facts come from one source and are never retyped.
2. Every gift is easy to reach by touch, by keyboard and in the list.
3. Objects look like things that could exist, at their real size.
4. The page stays private: no health, money, work, school or contact details, and nothing from
   Jacob's private lists.

## Accessibility & Inclusion

- Touch targets of at least 44px, visible keyboard focus and `prefers-reduced-motion` support.
- Usable at 390, 768 and 1440px wide, in portrait and landscape.
- Content stays available if a script fails.
