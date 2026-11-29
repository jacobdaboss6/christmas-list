# Updating Jacob’s Christmas list

Public site: https://jacobdaboss6.github.io/christmas-list/

Work in `~/christmas-list` on Jacob’s MacBook. Pull first, then commit and push to `jacobdaboss6/christmas-list` on `main`. GitHub Pages updates the live site.

## Add something he’s into (not a formal wishlist item)

This is the usual path for “he’s been interested in this.” Gift-givers can find it with the search bar and category chips, in a section labeled **Things Jacob’s into (not on the list)**.

1. Open `data/interests.json`.
2. Add one object to the `interests` array:

```json
{
  "id": "short-kebab-id",
  "name": "Name gift-givers will see",
  "category": "Tea",
  "tags": ["tea", "other search words"],
  "note": "One or two short sentences about why it fits.",
  "link": "https://example.com/real-shop-or-product",
  "image": "images/interests/optional-photo.jpg"
}
```

3. `id`, `name`, `category`, and `note` are required. `tags` help search. Add `link` only when you have a real shop or product URL — never invent one. A link-less interest is fine. Add `image` only if you saved a real photo in `images/interests/` (don’t hotlink).
4. Reload the page and search for it. Then commit and push.

`category` should usually be one of: Kitchen, Tea, Coffee, Tools, 3D printing, Grooming, Outdoors, Fishing, Car, Tech, Home, Books. A new category is fine; it will show up as a filter chip.

## Add a formal wishlist item

Only when Jacob asks to put it on the public list. Follow the existing cards in `index.html` (photo in `images/`, price, buy link). If two items do the same job, pair them as “Nice option” / “Cheaper option.”

## Privacy (this is a public page)

Do not add health info, allergies, diet labels, medical stuff, money or accounts, work or school, addresses, phone, email, or anything from the private personal / new-house list. Keep every note gift-appropriate.
