// Reads the gift list from the page. The world never keeps its own copy of a name, price, note or link.

// Two products that do the same job. Each pair still needs matching tags on the cards to be shown.
const PAIRS = [
  ['neosander', 'wen-6307'],
  ['braun-9677cc', 'laifen-t1-pro'],
  ['rosle-16024', 'rsvp-punch5'],
  ['jbprince-kunz', 'loeff-lee-kunz'],
];

const text = (el, selector) => el.querySelector(selector)?.textContent.trim().replace(/\s+/g, ' ') || '';

function slugFor(card) {
  if (card.id === 'amazon-gift-card') return card.id;
  const src = card.querySelector('img.shot')?.getAttribute('src') || '';
  return src.split('/').pop().replace(/\.\w+$/, '');
}

// Read a card every time it is shown, because the SunShade switch changes its card.
export function readCard(card) {
  const stars = card.querySelector('.stars');
  return {
    name: text(card, 'h2'),
    brand: text(card, '.brand'),
    tag: text(card, '.tag'),
    price: text(card, '.price'),
    priceNote: stars ? [...stars.childNodes].map((n) => n.cloneNode(true)) : [],
    notes: [...card.querySelectorAll('.meta')].map((p) => [...p.childNodes].map((n) => n.cloneNode(true))),
    buy: card.querySelector('a.buy')?.getAttribute('href') || '',
    buyLabel: text(card, 'a.buy') || 'Buy this gift',
    image: card.querySelector('img.shot')?.getAttribute('src') || '',
    imageAlt: card.querySelector('img.shot')?.alt || '',
    options: [...card.querySelectorAll('.opt-toggle button')].map((button) => ({
      id: button.dataset.opt,
      label: button.textContent.trim(),
      on: button.getAttribute('aria-pressed') === 'true',
      choose: () => button.click(),
    })),
  };
}

export async function readList(layout) {
  const placeFor = (category) =>
    Object.keys(layout.places).find((id) => layout.places[id].category === category) || 'tree';

  const items = new Map();
  for (const card of document.querySelectorAll('.wrap > .card-wrap > article.card')) {
    const slug = slugFor(card);
    if (!slug || items.has(slug)) continue;
    const spot = layout.items[slug];
    const category = card.dataset.category || 'Other';
    items.set(slug, { id: slug, kind: 'item', card, category, place: spot?.place || placeFor(category), spot });
  }
  // Gifts with no model stand as photos. Their spots are fixed here, so loading order cannot mix them up.
  const used = {};
  for (const item of items.values()) {
    if (item.spot) continue;
    item.printIndex = used[item.place] || 0;
    used[item.place] = item.printIndex + 1;
  }
  for (const pair of PAIRS) {
    if (pair.every((id) => items.has(id) && readCard(items.get(id).card).tag)) {
      for (const id of pair) items.get(id).pair = pair;
    }
  }

  let interests = [];
  try {
    const res = await fetch('data/interests.json');
    if (res.ok) interests = (await res.json()).interests || [];
  } catch {
    // Interests are extra. The gifts still work without them.
  }
  for (const entry of interests) {
    if (!entry.id || !entry.name || items.has(entry.id)) continue;
    const spot = layout.interests[entry.id];
    items.set(entry.id, {
      id: entry.id, kind: 'interest', entry, category: entry.category, place: spot?.place || placeFor(entry.category), spot,
    });
  }

  const places = Object.entries(layout.places).map(([id, place]) => {
    const here = [...items.values()].filter((item) => item.place === id);
    // The list files the print-finishing tools under Tools, so Tools points to them too.
    const elsewhere = [...items.values()].filter(
      (item) => item.kind === 'item' && item.place !== id && item.category === place.category && place.category !== 'Other',
    );
    return {
      id, ...place,
      gifts: here.filter((item) => item.kind === 'item'),
      interests: here.filter((item) => item.kind === 'interest'),
      elsewhere,
    };
  });
  return { items, places };
}
