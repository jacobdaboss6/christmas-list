// Take pictures of the real site, and measure its frame rate.
//   node capture.mjs posters        the still images shown while the 3D view loads
//   node capture.mjs shots [dir]    screenshots. [dir] is an older copy of the site for "before" pictures
//   node capture.mjs speed          frame rate while the camera moves
//
// Uses the Chrome already on this computer, hidden, with a temporary empty profile.
// It never opens your own Chrome profile. Set CHROME to use a different browser.
import { createServer } from 'node:http';
import { mkdir, readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import puppeteer from 'puppeteer-core';
import sharp from 'sharp';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const chrome = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const [mode, beforeDir] = process.argv.slice(2);

const TYPES = {
  '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
  '.webp': 'image/webp', '.jpg': 'image/jpeg', '.glb': 'model/gltf-binary',
};
const PHONE = { width: 390, height: 844, deviceScaleFactor: 2, isMobile: true, hasTouch: true };
const PHONE_WIDE = { ...PHONE, width: 844, height: 390, isLandscape: true };
const TABLET = { width: 768, height: 1024, deviceScaleFactor: 1 };
const DESKTOP = { width: 1440, height: 900, deviceScaleFactor: 1 };

// A read-only file server that only this computer can reach.
async function serve(folder) {
  const base = path.resolve(folder);
  const server = createServer(async (req, res) => {
    const name = decodeURIComponent(new URL(req.url, 'http://x').pathname);
    const file = path.resolve(base, `.${name === '/' ? '/index.html' : name}`);
    try {
      if (!file.startsWith(base + path.sep)) throw new Error('outside the site');
      const body = await readFile(file);
      res.writeHead(200, { 'Content-Type': TYPES[path.extname(file)] || 'application/octet-stream' }).end(body);
    } catch {
      res.writeHead(404).end();
    }
  });
  await new Promise((resolve) => server.listen(0, '127.0.0.1', resolve));
  return { url: `http://127.0.0.1:${server.address().port}/`, close: () => server.close() };
}

async function open(browser, url, viewport) {
  const page = await browser.newPage();
  page.on('pageerror', (error) => console.log('PAGE ERROR', error.message));
  await page.setViewport(viewport);
  await page.goto(url, { waitUntil: 'load' });
  return page;
}

const pause = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

// Wait until the 3D view is showing and every gift in the current place has loaded.
async function settle(page) {
  await page.waitForSelector('#world.is-ready', { timeout: 60000 });
  await page.waitForFunction(() => {
    const { world } = window;
    if (!world || world.rig.flight) return false;
    const { place } = world.route;
    return !place || world.entries(place).every((e) => e.kind !== 'item' || world.stage.models.has(e.id));
  }, { timeout: 60000 });
  await pause(1200);
}

async function posters(browser, site) {
  for (const [name, viewport] of [['tall', PHONE], ['wide', { ...DESKTOP, deviceScaleFactor: 1.5 }]]) {
    const page = await open(browser, `${site}?stats`, viewport);
    await settle(page);
    await page.addStyleTag({
      content: '#world > *:not(#world-canvas), .view-switch { display: none !important; }',
    });
    await pause(400);
    const file = path.join(root, 'world', 'assets', `poster-${name}.webp`);
    const { size } = await sharp(await page.screenshot()).webp({ quality: 66, effort: 6 }).toFile(file);
    console.log('poster', name, Math.round(size / 1024), 'KB');
    await page.close();
  }
}

async function shots(browser, site) {
  const out = path.join(root, 'screenshots');
  await mkdir(out, { recursive: true });
  const save = async (page, name) => {
    await sharp(await page.screenshot()).jpeg({ quality: 82, mozjpeg: true }).toFile(path.join(out, `${name}.jpg`));
    console.log('saved', name);
  };
  if (beforeDir) {
    const old = await serve(beforeDir);
    for (const [name, viewport] of [['before-desktop', DESKTOP], ['before-iphone', PHONE]]) {
      const page = await open(browser, old.url, viewport);
      await pause(1500);
      await save(page, name);
      await page.close();
    }
    old.close();
  }
  const views = [
    ['after-iphone-map', PHONE, ''], ['after-iphone-kitchen', PHONE, '#kitchen'],
    ['after-iphone-gift', PHONE, '#kitchen/rosle-16024'], ['after-iphone-fishing', PHONE, '#fishing'],
    ['after-iphone-sideways', PHONE_WIDE, '#grooming/braun-9677cc'], ['after-tablet-map', TABLET, ''],
    ['after-desktop-map', DESKTOP, ''], ['after-desktop-kitchen', DESKTOP, '#kitchen'],
    ['after-desktop-tools', DESKTOP, '#tools'], ['after-desktop-gift', DESKTOP, '#kitchen/firecracker-double-barrel'],
    ['after-desktop-car', DESKTOP, '#car'],
  ];
  for (const [name, viewport, hash] of views) {
    const page = await open(browser, `${site}?stats${hash}`, viewport);
    await settle(page);
    await page.addStyleTag({ content: '#world-stats { display: none !important; }' });
    await save(page, name);
    await page.close();
  }
  const list = await open(browser, `${site}#list`, PHONE);
  await pause(1500);
  await save(list, 'after-iphone-list');
  await list.close();
}

async function speed(browser, site) {
  for (const hash of ['', '#kitchen', '#tools', '#car', '#fishing']) {
    const page = await open(browser, `${site}?stats${hash}`, PHONE);
    await settle(page);
    const result = await page.evaluate(async () => {
      const { rig, stage } = window.world;
      const start = rig.view.az;
      const gaps = [];
      let last = performance.now();
      const begin = last;
      while (last - begin < 3000) {
        const now = await new Promise(requestAnimationFrame);
        gaps.push(now - last);
        last = now;
        rig.view.az = start + Math.sin((now - begin) / 400) * 8;
        rig.apply();
      }
      gaps.splice(0, 5);
      gaps.sort((a, b) => a - b);
      const mean = gaps.reduce((sum, gap) => sum + gap, 0) / gaps.length;
      return { fps: Math.round(1000 / mean), slowest5PercentMs: Math.round(gaps[Math.floor(gaps.length * 0.95)]), resolution: stage.ratio };
    });
    console.log('speed', hash || 'map', JSON.stringify(result));
    await page.close();
  }
}

const site = await serve(root);
const browser = await puppeteer.launch({
  executablePath: chrome,
  headless: true,
  args: ['--use-angle=metal', '--enable-gpu', '--ignore-gpu-blocklist', '--no-first-run'],
});
try {
  await { posters, shots, speed }[mode](browser, site.url);
} finally {
  await browser.close();
  site.close();
}
