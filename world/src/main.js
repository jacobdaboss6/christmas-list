// The 3D world's interface. index.html loads this file only when the 3D view is open.
import { Box3, MathUtils, Vector3 } from 'three';
import { readCard, readList } from './data.js';
import { Rig } from './rig.js';
import { Stage } from './stage.js';

const { clamp, degToRad } = MathUtils;
const $ = (selector) => document.querySelector(selector);

// Views that read better than the automatic framing.
const ITEM_VIEWS = {
  'weathertech-sunshade': { target: [3.45, 1.2, -12.35], az: 36, el: 14, width: 3.5, height: 1.9 },
  'cocksedge-shade-mini': { target: [3.45, 1.99, -2.25], az: 24, el: -3, width: 0.78, height: 0.6 },
  'happy-caveman-campfire': { target: [-3.7, 0.5, 3.1], az: 20, el: 12, width: 1.3, height: 1.15 },
  'mcdonalds-koi-tea-set': { az: 30, el: 30 },
  'amazon-gift-card': { az: 26, el: 16, width: 0.24, height: 0.15 },
  apron: { az: 14, el: 5 },
};

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === false) continue;
    if (key === 'class') node.className = value;
    else if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? '' : value);
  }
  node.append(...children.filter((child) => child !== null && child !== undefined && child !== false));
  return node;
}

function thumb(card, size) {
  const name = card.image.split('/').pop().replace(/\.\w+$/, '');
  const file = `world/assets/thumbs/${name}${size === 'large' ? '-large' : ''}.webp`;
  const img = el('img', { src: file, alt: size === 'large' ? card.imageAlt : '', decoding: 'async' });
  // A newly added photo may not have a small version yet.
  img.addEventListener('error', () => { img.src = card.image; }, { once: true });
  return img;
}

class World {
  constructor({ fail }) {
    this.fail = fail;
    this.motion = window.matchMedia('(prefers-reduced-motion: reduce)');
    this.ui = {
      root: $('#world'), canvas: $('#world-canvas'), surface: $('#world-surface'), labels: $('#world-labels'),
      back: $('#world-back'), title: $('#world-title'), hint: $('#world-hint'), tray: $('#world-tray'),
      panel: $('#world-panel'), card: $('#world-card'), status: $('#world-status'), bar: $('#world-progress'),
      fade: $('#world-fade'), top: $('#world-top'), dots: $('#world-dots'),
    };
    this.route = { place: null, item: null };
    this.dirty = true;
    this.frames = [];
  }

  async start() {
    const res = await fetch('world/assets/layout.json');
    if (!res.ok) throw new Error('The scene layout did not load');
    this.layout = await res.json();
    performance.mark('world: layout');
    Object.assign(this, await readList(this.layout));

    const { canvas, surface, bar } = this.ui;
    performance.mark('world: list read');
    this.stage = new Stage(canvas, this.layout, { reducedMotion: this.motion.matches });
    this.stage.onChange = () => { this.dirty = true; };
    this.rig = new Rig(this.stage.camera, surface, {
      onChange: () => { this.dirty = true; },
      onTap: (x, y) => this.tap(x, y),
      onZoomOut: () => this.route.place && this.back(),
      onFirstMove: () => this.ui.hint.classList.add('is-done'),
    });
    this.rig.reducedMotion = this.motion.matches;
    this.stage.onPrint = (item) => {
      if (item.place !== this.route.place) return;
      if (!this.route.item) this.makeDots(this.placeOf(item.place));
      this.rig.reframe(this.pose());
    };
    this.stage.calm = () => new Promise((resolve) => {
      const check = () => (this.rig.flight ? setTimeout(check, 50) : resolve());
      check();
    });
    this.motion.addEventListener?.('change', () => {
      this.stage.reducedMotion = this.rig.reducedMotion = this.motion.matches;
      this.dirty = true;
    });
    canvas.addEventListener('webglcontextlost', (event) => {
      event.preventDefault();
      this.lost = setTimeout(() => this.fail('The 3D view stopped working on this device, so here’s the list.'), 2500);
    });
    canvas.addEventListener('webglcontextrestored', () => {
      clearTimeout(this.lost);
      this.dirty = true;
    });

    performance.mark('world: renderer');
    if (new URLSearchParams(location.search).has('stats')) {
      this.stats = el('output', { id: 'world-stats' }, 'Move the camera to measure');
      this.ui.root.append(this.stats);
      this.samples = [];
      window.world = this; // For speed tests in the browser console.
    }
    this.makeLabels();
    this.ui.back.addEventListener('click', () => this.back());
    document.addEventListener('keydown', (event) => this.key(event));
    new ResizeObserver(() => this.resize()).observe(this.ui.root);
    this.resize();

    await this.stage.load((part) => { bar.style.transform = `scaleX(${0.08 + part * 0.92})`; });
    performance.mark('world: files loaded');
    this.ready = true;
    this.show(this.readRoute(), { instant: true });
    this.stage.render(0);
    performance.mark('world: first frame');
    this.placeMarkers(); // Labels need their positions before they fade in.
    requestAnimationFrame(() => this.ui.root.classList.add('is-ready'));
    this.loop = this.loop.bind(this);
    requestAnimationFrame(this.loop);
  }

  // ---------------------------------------------------------------- routes

  readRoute() {
    const [place, item] = decodeURIComponent(location.hash.replace(/^#\/?/, '')).split('/');
    const found = this.places.find((p) => p.id === place);
    if (!found) return { place: null, item: null };
    const entry = this.items.get(item);
    return { place: found.id, item: entry?.place === found.id ? entry.id : null };
  }

  url({ place, item }) {
    const base = location.pathname + location.search;
    if (!place) return base;
    return `${base}#${place}${item ? `/${item}` : ''}`;
  }

  go(route, { replace = false } = {}) {
    const depth = history.state?.depth || 0;
    if (replace) history.replaceState({ depth }, '', this.url(route));
    else history.pushState({ depth: depth + 1 }, '', this.url(route));
    this.show(route);
  }

  back() {
    if (!this.route.place) return;
    if ((history.state?.depth || 0) > 0) history.back();
    else this.go(this.parent(), { replace: true });
  }

  parent() {
    const { place, item } = this.route;
    return item && this.entries(place).length > 1 ? { place, item: null } : { place: null, item: null };
  }

  entries(placeId) {
    const place = this.places.find((p) => p.id === placeId);
    return place ? [...place.gifts, ...place.interests] : [];
  }

  // Called for every route change, including the browser's back button.
  sync() {
    if (this.ready) this.show(this.readRoute());
  }

  show(route, { instant = false } = {}) {
    const before = this.route;
    // A place with only one thing in it opens that thing straight away.
    const entries = this.entries(route.place);
    const item = route.item || (entries.length + (this.placeOf(route.place)?.elsewhere.length || 0) === 1 ? entries[0]?.id : null);
    this.route = { place: route.place, item };
    const place = this.placeOf(route.place);
    const entry = item ? this.items.get(item) : null;

    const { root, title, back, labels, hint } = this.ui;
    root.dataset.mode = entry ? 'item' : place ? 'place' : 'map';
    title.textContent = place ? place.label : 'Jacob’s Christmas List';
    back.hidden = !place;
    const parent = this.parent();
    back.setAttribute('aria-label', parent.place ? `Back to ${this.placeOf(parent.place).label}` : 'Back to the map');
    labels.hidden = !!place;
    hint.hidden = !!place;
    this.fillTray(entry ? null : place);
    this.fillCard(entry, place);
    this.makeDots(entry ? null : place);

    if (!place) this.stage.leave();
    else if (this.stage.active !== place.id) this.stage.enter(place.id, this.orderFor(entry, place));

    const moved = before.place !== this.route.place || before.item !== this.route.item;
    this.fly({ instant: instant || !moved });
    if (moved && !instant) this.announce(before, place, entry);
  }

  placeOf(id) {
    return this.places.find((p) => p.id === id) || null;
  }

  // Load the gift being looked at first.
  orderFor(entry, place) {
    return entry ? [entry, ...place.gifts.filter((g) => g !== entry)] : [...place.gifts];
  }

  announce(before, place, entry) {
    const { status, title, card } = this.ui;
    if (entry) {
      status.textContent = '';
      card.querySelector('h2')?.focus({ preventScroll: true });
    } else if (place) {
      const n = place.gifts.length;
      status.textContent = `${place.label}. ${n} ${n === 1 ? 'gift' : 'gifts'} here.`;
      const last = before.item && this.ui.tray.querySelector(`[data-id="${CSS.escape(before.item)}"]`);
      (last || title).focus({ preventScroll: true });
      last?.scrollIntoView({ block: 'nearest', inline: 'center' });
    } else {
      status.textContent = 'Map. Choose a place.';
      const label = before.place && this.ui.labels.querySelector(`[data-id="${before.place}"]`);
      (label || title).focus({ preventScroll: true });
    }
  }

  // ---------------------------------------------------------------- camera

  get portrait() {
    return this.size.w < this.size.h;
  }

  insets() {
    const root = this.ui.root.getBoundingClientRect();
    const out = { top: this.ui.top.getBoundingClientRect().bottom - root.top, right: 0, bottom: 0, left: 0 };
    const { panel, tray } = this.ui;
    const cover = !panel.hidden ? panel : !tray.hidden ? tray : null;
    if (cover) {
      const box = cover.getBoundingClientRect();
      if (cover === panel && box.width < this.size.w * 0.7) {
        out.right = root.right - box.left;
        out.top *= 0.5;
      } else {
        out.bottom = root.bottom - box.top;
      }
    }
    return out;
  }

  mapPose() {
    const aspect = this.size.w / this.size.h;
    const limits = { az: 0, elMin: 20, elMax: 60, zoomIn: 0.34, zoomOut: 1.08, box: [-7, 7, -14, 9] };
    if (aspect < 1) {
      const dist = 34 * Math.max(0.5 / aspect, 0.9);
      return { target: new Vector3(0.1, 0.6, -3.5), az: 14, el: 35, fov: 47, dist, ox: 0, oy: 6, mode: 'map', limits };
    }
    const dist = 36 * Math.max(1, 1.5 / aspect);
    return { target: new Vector3(0.9, 0.4, -1.7), az: 33, el: 31, fov: 28, dist, ox: 0, oy: 8, mode: 'map', limits };
  }

  // Frame a box of the given size inside whatever the panels leave free.
  framePose(target, az, elevation, width, height, limits) {
    const { w, h } = this.size;
    const inset = this.insets();
    const freeW = Math.max(120, w - inset.left - inset.right);
    const freeH = Math.max(120, h - inset.top - inset.bottom);
    const fov = this.portrait ? 38 : 30;
    const k = h / (2 * Math.tan(degToRad(fov / 2)));
    const dist = Math.max((width * k) / (freeW * 0.9), (height * k) / (freeH * 0.88), 0.24);
    return {
      target: new Vector3(...target), az, el: elevation, fov, dist,
      ox: (inset.left - inset.right) / 2, oy: (inset.top - inset.bottom) / 2, mode: 'orbit',
      limits: { az: 34, elMin: 3, elMax: 68, zoomIn: 0.45, zoomOut: 1.5, ...limits },
    };
  }

  // Frame the gifts that are here. Measures where every corner of every gift appears from this
  // camera angle, so every gift fits without wasting much space.
  placePose(place) {
    const boxes = place.gifts.map((gift) => this.stage.boundsOf(gift)).filter(Boolean);
    if (!boxes.length) {
      return this.framePose(place.target, place.az, place.el, place.width * (this.portrait ? 0.86 : 1), place.width * 0.52);
    }
    const a = degToRad(place.az);
    const e = degToRad(place.el);
    const right = new Vector3(Math.cos(a), 0, -Math.sin(a));
    const up = new Vector3(-Math.sin(a) * Math.sin(e), Math.cos(e), -Math.cos(a) * Math.sin(e));
    const origin = boxes[0].getCenter(new Vector3());
    const corner = new Vector3();
    let [x0, x1, y0, y1] = [Infinity, -Infinity, Infinity, -Infinity];
    for (const { min, max } of boxes) {
      for (let i = 0; i < 8; i++) {
        corner.set(i & 1 ? max.x : min.x, i & 2 ? max.y : min.y, i & 4 ? max.z : min.z).sub(origin);
        x0 = Math.min(x0, corner.dot(right));
        x1 = Math.max(x1, corner.dot(right));
        y0 = Math.min(y0, corner.dot(up));
        y1 = Math.max(y1, corner.dot(up));
      }
    }
    const target = origin.addScaledVector(right, (x0 + x1) / 2).addScaledVector(up, (y0 + y1) / 2);
    // Closer parts look bigger than this flat measurement, so leave a margin, mostly at the sides. Small groups keep some room around them.
    const width = Math.max((x1 - x0) * 1.24, place.width * 0.5);
    return this.framePose(target.toArray(), place.az, place.el, width, Math.max((y1 - y0) * 1.14, width * 0.3));
  }

  pose() {
    const { place: placeId, item } = this.route;
    const place = this.placeOf(placeId);
    if (!place) return this.mapPose();
    const entry = item && this.items.get(item);
    const whole = () => this.placePose(place);
    if (!entry) return whole();
    if (entry.kind === 'interest') {
      if (!entry.spot) return whole();
      return this.framePose(entry.spot.target, place.az, Math.max(place.el, 14), entry.spot.width, entry.spot.width * 0.6);
    }
    const box = this.stage.boundsOf(entry);
    const custom = ITEM_VIEWS[entry.id] || {};
    if (!box && !custom.target) return whole();
    const size = box ? box.getSize(new Vector3()) : new Vector3();
    const center = box ? box.getCenter(new Vector3()).toArray() : custom.target;
    const az = custom.az ?? entry.spot?.turn ?? place.az;
    const flat = size.y / Math.max(size.x, size.z, 0.01);
    const tilt = custom.el ?? clamp(58 - flat * 52, 13, 52);
    const a = degToRad(az);
    const e = degToRad(tilt);
    const wide = Math.abs(size.x * Math.cos(a)) + Math.abs(size.z * Math.sin(a));
    const deep = Math.abs(size.x * Math.sin(a)) + Math.abs(size.z * Math.cos(a));
    const tall = size.y * Math.cos(e) + deep * Math.sin(e);
    return this.framePose(custom.target || center, az, tilt, custom.width ?? wide * 1.22, custom.height ?? tall * 1.22, {
      az: 48, elMin: Math.min(3, tilt - 4), zoomIn: 0.4,
    });
  }

  fly({ instant }) {
    const pose = this.pose();
    if (instant || !this.motion.matches) {
      this.rig.go(pose, { instant });
      return;
    }
    // Reduced motion: a short fade instead of a camera move.
    const { fade } = this.ui;
    fade.classList.add('is-on');
    clearTimeout(this.fading);
    this.fading = setTimeout(() => {
      this.rig.go(this.pose(), { instant: true });
      requestAnimationFrame(() => requestAnimationFrame(() => fade.classList.remove('is-on')));
    }, 160);
  }

  resize() {
    const { clientWidth: w, clientHeight: h } = this.ui.root;
    if (!w || !h) return;
    const turned = this.size && this.size.w < this.size.h !== w < h;
    this.size = { w, h };
    this.stage.resize(w, h);
    this.rig.resize(w, h);
    if (!this.ready) return;
    if (turned || !this.rig.home) this.rig.go(this.pose(), { instant: true });
    else this.rig.reframe(this.pose());
  }

  loop(now) {
    requestAnimationFrame(this.loop);
    const dt = Math.min(0.05, (now - (this.last || now)) / 1000);
    this.last = now;
    if (document.hidden || !this.size || !document.documentElement.classList.contains('in-world')) return;
    const moved = this.rig.update(now, dt);
    // Water and fire run at half speed, and only where you can see them.
    const alive = !this.motion.matches && ['map', 'fishing', 'outdoors'].includes(this.route.place || 'map');
    const tick = alive && now - (this.drawn || 0) > 31;
    if (moved || this.dirty || tick) {
      const cameraMoved = moved || this.dirty;
      this.dirty = false;
      this.stage.render(now / 1000);
      this.drawn = now;
      if (cameraMoved) this.placeMarkers();
    }
    const active = moved || this.rig.pointers.size > 0;
    if (moved && dt > 0) this.watchSpeed(dt);
    else this.frames.length = 0;
    if (this.stats) this.measure(active, dt);
  }

  // Add ?stats to the address to see real speeds on a phone. Only counts frames while the camera moves.
  measure(active, dt) {
    if (!active) {
      this.samples.length = 0;
      return;
    }
    this.samples.push(dt);
    if (this.samples.length < 45) return;
    const sorted = [...this.samples].sort((a, b) => a - b);
    const mean = sorted.reduce((sum, value) => sum + value, 0) / sorted.length;
    const { calls, triangles } = this.stage.renderer.info.render;
    this.stats.textContent = `${Math.round(1 / mean)} fps, slowest ${Math.round(sorted.at(-1) * 1000)} ms, ${calls} draws, `
      + `${Math.round(triangles / 1000)}k triangles, ${this.stage.ratio}x`;
    this.samples.length = 0;
  }

  // Lower the resolution if a moving camera keeps missing its frame rate.
  watchSpeed(dt) {
    this.frames.push(dt);
    if (this.frames.length < 24) return;
    const sorted = [...this.frames].sort((a, b) => a - b);
    this.frames.length = 0;
    if (sorted[12] > 0.0205 && this.stage.slowDown()) this.dirty = true;
  }

  // ---------------------------------------------------------------- map labels and gift dots

  makeLabels() {
    this.ui.labels.replaceChildren(...this.places.map((place) => {
      const n = place.gifts.length + place.elsewhere.length;
      const label = n ? `${place.label}, ${n} ${n === 1 ? 'gift' : 'gifts'}` : `${place.label}, things Jacob’s into`;
      return el('button', {
        type: 'button', class: 'world-label', 'data-id': place.id, 'aria-label': label,
        onclick: () => this.go({ place: place.id, item: null }),
      }, place.label);
    }));
    this.labelSizes = null;
  }

  makeDots(place) {
    this.dotItems = place ? place.gifts.filter((item) => this.stage.boundsOf(item)) : [];
    this.ui.dots.replaceChildren(...this.dotItems.map(() => el('span', { class: 'world-dot' })));
  }

  placeMarkers() {
    if (!this.route.place) this.placeLabels();
    else if (!this.route.item) this.placeDots();
  }

  placeDots() {
    const nodes = this.ui.dots.children;
    this.dotItems.forEach((item, i) => {
      const box = this.stage.boundsOf(item);
      const p = this.stage.project([(box.min.x + box.max.x) / 2, box.max.y + 0.035, (box.min.z + box.max.z) / 2]);
      nodes[i].style.transform = `translate(${p.x.toFixed(1)}px, ${p.y.toFixed(1)}px)`;
      nodes[i].hidden = !p.visible;
    });
  }

  placeLabels() {
    const nodes = [...this.ui.labels.children];
    if (!nodes.length || this.ui.labels.hidden) return;
    this.labelSizes ||= nodes.map((node) => ({ w: node.offsetWidth, h: node.offsetHeight }));
    const { w: W, h: H } = this.size;
    const top = this.ui.top.getBoundingClientRect().bottom + 2;
    const boxes = this.places.map((place, i) => {
      const p = this.stage.project(place.anchor);
      const { w, h } = this.labelSizes[i];
      return { i, w, h, x: p.x, y: p.y - h / 2, ax: p.x, ay: p.y, off: p.x < -30 || p.x > W + 30 || p.y < -30 || p.y > H + 30 };
    });
    // Nudge overlapping labels apart, whichever way is shorter.
    const live = boxes.filter((b) => !b.off);
    for (let pass = 0; pass < 40; pass++) {
      let hit = false;
      for (let a = 0; a < live.length; a++) {
        for (let b = a + 1; b < live.length; b++) {
          const p = live[a];
          const q = live[b];
          const overX = (p.w + q.w) / 2 + 5 - Math.abs(p.x - q.x);
          const overY = (p.h + q.h) / 2 + 3 - Math.abs(p.y - q.y);
          if (overX <= 0 || overY <= 0) continue;
          hit = true;
          if (overX < overY) {
            const s = (p.x <= q.x ? -1 : 1) * overX * 0.5;
            p.x += s;
            q.x -= s;
          } else {
            const s = (p.y <= q.y ? -1 : 1) * overY * 0.5;
            p.y += s;
            q.y -= s;
          }
        }
      }
      for (const b of live) {
        b.x = clamp(b.x, b.w / 2 + 6, W - b.w / 2 - 6);
        b.y = clamp(b.y, top + b.h / 2, H - b.h / 2 - 10);
      }
      if (!hit) break;
    }
    for (const b of boxes) {
      nodes[b.i].style.transform = `translate(${(b.x - b.w / 2).toFixed(1)}px, ${(b.y - b.h / 2).toFixed(1)}px)`;
      nodes[b.i].classList.toggle('is-off', b.off);
    }
  }

  // ---------------------------------------------------------------- taps and keys

  tap(clientX, clientY) {
    const root = this.ui.root.getBoundingClientRect();
    const x = clientX - root.left;
    const y = clientY - root.top;
    if (!this.route.place) {
      let best = null;
      for (const place of this.places) {
        const p = this.stage.project(place.anchor);
        const d = Math.hypot(p.x - x, p.y - y);
        if (p.visible && d < 70 && (!best || d < best.d)) best = { d, place };
      }
      if (best) this.go({ place: best.place.id, item: null });
      return;
    }
    const found = this.itemAt(x, y);
    if (found && found.id !== this.route.item) {
      this.go({ place: this.route.place, item: found.id }, { replace: !!this.route.item });
    }
  }

  // Small gifts get a generous touch area. When boxes overlap, the smaller gift wins.
  itemAt(x, y) {
    const place = this.placeOf(this.route.place);
    let best = null;
    for (const item of place.gifts) {
      const box = this.stage.boundsOf(item);
      if (!box) continue;
      let [x0, y0, x1, y1] = [Infinity, Infinity, -Infinity, -Infinity];
      for (let i = 0; i < 8; i++) {
        const p = this.stage.project([i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z]);
        x0 = Math.min(x0, p.x);
        x1 = Math.max(x1, p.x);
        y0 = Math.min(y0, p.y);
        y1 = Math.max(y1, p.y);
      }
      const gap = Math.hypot(Math.max(x0 - x, 0, x - x1), Math.max(y0 - y, 0, y - y1));
      const reach = Math.max(14, (48 - Math.min(x1 - x0, y1 - y0)) / 2);
      if (gap > reach) continue;
      const score = gap * 1000 + (x1 - x0) * (y1 - y0) * 0.001;
      if (!best || score < best.score) best = { score, item };
    }
    return best?.item || null;
  }

  key(event) {
    if (!document.documentElement.classList.contains('in-world') || event.defaultPrevented) return;
    if (event.metaKey || event.ctrlKey || event.altKey) return;
    if (event.key === 'Escape' && this.route.place) {
      event.preventDefault();
      this.back();
    } else if (this.route.item && (event.key === 'ArrowRight' || event.key === 'ArrowLeft')) {
      event.preventDefault();
      this.step(event.key === 'ArrowRight' ? 1 : -1);
    }
  }

  step(by) {
    const entries = this.entries(this.route.place);
    if (entries.length < 2) return;
    const at = entries.findIndex((entry) => entry.id === this.route.item);
    this.go({ place: this.route.place, item: entries[(at + by + entries.length) % entries.length].id }, { replace: true });
  }

  // ---------------------------------------------------------------- tray and card

  fillTray(place) {
    const { tray } = this.ui;
    tray.hidden = !place;
    if (!place) {
      tray.replaceChildren();
      return;
    }
    const gift = (item) => {
      const card = readCard(item.card);
      return el('li', {}, el('button', {
        type: 'button', class: 'tray-item', 'data-id': item.id, onclick: () => this.go({ place: item.place, item: item.id }),
      },
      card.image ? thumb(card, 'small') : null,
      el('span', { class: 'tray-text' },
        el('span', { class: 'tray-name' }, card.name),
        el('span', { class: 'tray-price' }, card.price),
        card.tag ? el('span', { class: 'tray-tag' }, card.tag) : null)));
    };
    const interest = (item) => el('li', {}, el('button', {
      type: 'button', class: 'tray-item is-interest', 'data-id': item.id,
      onclick: () => this.go({ place: item.place, item: item.id }),
    }, el('span', { class: 'tray-text' },
      el('span', { class: 'tray-name' }, item.entry.name),
      el('span', { class: 'tray-price' }, 'Not on the list'))));
    tray.replaceChildren(el('ul', { 'aria-label': `In ${place.label}` },
      ...place.gifts.map(gift), ...place.elsewhere.map(gift), ...place.interests.map(interest)));
    const row = tray.firstElementChild;
    row.scrollLeft = 0;
    row.addEventListener('wheel', (event) => {
      if (Math.abs(event.deltaY) <= Math.abs(event.deltaX) || row.scrollWidth <= row.clientWidth) return;
      event.preventDefault();
      row.scrollLeft += event.deltaY;
    }, { passive: false });
  }

  fillCard(entry, place) {
    const { panel, card } = this.ui;
    panel.hidden = !entry;
    if (!entry) {
      card.replaceChildren();
      this.cardFor = null;
      return;
    }
    const fresh = this.cardFor !== entry.id;
    this.cardFor = entry.id;
    const body = entry.kind === 'interest' ? this.interestCard(entry) : this.giftCard(entry);
    const entries = this.entries(place.id);
    const at = entries.indexOf(entry);
    const arrow = (path) => {
      const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
      svg.setAttribute('viewBox', '0 0 24 24');
      svg.setAttribute('aria-hidden', 'true');
      const line = document.createElementNS('http://www.w3.org/2000/svg', 'path');
      line.setAttribute('d', path);
      svg.append(line);
      return svg;
    };
    const nav = entries.length > 1 && el('div', { class: 'card-nav' },
      el('button', { type: 'button', class: 'round', 'aria-label': 'Previous', onclick: () => this.step(-1) }, arrow('M14.5 5.5 8 12l6.5 6.5')),
      el('span', { class: 'card-count' }, `${at + 1} of ${entries.length}`),
      el('button', { type: 'button', class: 'round', 'aria-label': 'Next', onclick: () => this.step(1) }, arrow('M9.5 5.5 16 12l-6.5 6.5')));
    const scroll = el('div', { class: 'card-scroll' }, ...body.main);
    const old = card.querySelector('.card-scroll')?.scrollTop || 0;
    card.replaceChildren(scroll, el('div', { class: 'card-foot' }, nav || null, body.action));
    if (!fresh) scroll.scrollTop = old;
    window.applySquircles?.();
    const more = () => {
      const overflows = scroll.scrollHeight - scroll.clientHeight > 4;
      scroll.classList.toggle('has-more', overflows && scroll.scrollTop + scroll.clientHeight < scroll.scrollHeight - 4);
      if (overflows) scroll.tabIndex = 0;
      else scroll.removeAttribute('tabindex');
    };
    scroll.addEventListener('scroll', more, { passive: true });
    this.cardWatch?.disconnect();
    this.cardWatch = new ResizeObserver(more);
    this.cardWatch.observe(scroll);
    for (const child of scroll.children) this.cardWatch.observe(child);
    more();
  }

  giftCard(item) {
    const data = readCard(item.card);
    const title = el('h2', { tabindex: '-1' }, data.name);
    const head = el('div', { class: 'card-head' },
      data.image ? el('div', { class: 'card-photo' }, thumb(data, 'large')) : null,
      el('div', { class: 'card-title' }, title,
        el('p', { class: 'card-brand' }, data.brand),
        el('p', { class: 'card-price' }, data.price),
        data.priceNote.length ? el('p', { class: 'card-price-note' }, ...data.priceNote) : null));
    let choices = null;
    if (item.pair) {
      choices = this.switcher('Compare options', item.pair.map((id) => {
        const other = readCard(this.items.get(id).card);
        return {
          label: other.tag, detail: other.price, on: id === item.id,
          choose: () => this.go({ place: item.place, item: id }, { replace: true }), focusCard: true,
        };
      }));
    } else if (data.options.length) {
      item.option = data.options.find((option) => option.on)?.id;
      this.stage.setOption(item.id, item.option);
      choices = this.switcher('Choose an option', data.options.map((option) => ({
        ...option,
        choose: () => {
          option.choose();
          this.fillCard(item, this.placeOf(item.place));
          this.ui.card.querySelector('.choices [aria-pressed="true"]')?.focus({ preventScroll: true });
          this.rig.reframe(this.pose());
        },
      })));
    } else if (data.tag) {
      choices = el('p', { class: 'card-tag' }, data.tag);
    }
    return {
      main: [head, choices, ...data.notes.map((nodes) => el('p', { class: 'card-note' }, ...nodes))].filter(Boolean),
      action: data.buy ? el('a', { class: 'buy', href: data.buy, target: '_blank', rel: 'noopener' }, data.buyLabel) : null,
    };
  }

  interestCard(item) {
    const { entry } = item;
    return {
      main: [
        el('div', { class: 'card-head' }, el('div', { class: 'card-title' },
          el('h2', { tabindex: '-1' }, entry.name),
          el('p', { class: 'card-brand' }, 'Something Jacob’s into, not on the list'))),
        el('p', { class: 'card-note' }, entry.note),
      ],
      action: entry.link ? el('a', { class: 'buy', href: entry.link, target: '_blank', rel: 'noopener' }, 'Take a look') : null,
    };
  }

  switcher(label, options) {
    return el('div', { class: 'choices', role: 'group', 'aria-label': label }, ...options.map((option) => el('button', {
      type: 'button', 'aria-pressed': String(!!option.on), onclick: () => !option.on && option.choose(),
    }, option.label, option.detail ? el('span', {}, option.detail) : null)));
  }
}

export async function start(options) {
  const world = new World(options);
  await world.start();
  return { sync: () => world.sync() };
}
