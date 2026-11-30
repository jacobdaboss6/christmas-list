// Compress Blender's output into world/assets for the website.
//   WORLD_WORK=/path/to/work node pack.mjs [map|zones|env|items|thumbs]
import { mkdir, readdir, readFile, stat, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, flatten, join, mergeDocuments, meshopt, prune, simplify, textureCompress, unpartition, weld } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const work = process.env.WORLD_WORK || path.join(root, '.world-work');
const src = path.join(work, 'bake');
const out = path.join(root, 'world', 'assets');
const only = process.argv.slice(2);
const want = (stage) => !only.length || only.includes(stage);
const kb = async (file) => Math.round((await stat(file)).size / 1024);

await MeshoptEncoder.ready;
await MeshoptDecoder.ready;
await MeshoptSimplifier.ready;
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'meshopt.encoder': MeshoptEncoder,
  'meshopt.decoder': MeshoptDecoder,
});
for (const dir of ['', 'zones', 'env', 'items', 'thumbs']) await mkdir(path.join(out, dir), { recursive: true });
const files = await readdir(src);

async function packMap() {
  const parts = files.filter((f) => /^zone-.*\.glb$/.test(f) || f === 'plants.glb' || f === 'proxies.glb');
  const doc = await io.read(path.join(src, parts[0]));
  for (const f of parts.slice(1)) mergeDocuments(doc, await io.read(path.join(src, f)));
  const scenes = doc.getRoot().listScenes();
  for (const scene of scenes.slice(1)) {
    for (const node of scene.listChildren()) scenes[0].addChild(node);
    scene.dispose();
  }
  doc.getRoot().setDefaultScene(scenes[0]);
  await doc.transform(
    weld(),
    unpartition(),
    meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 16, quantizeTexcoord: 14, quantizeNormal: 8 }),
  );
  const file = path.join(out, 'map.glb');
  await io.write(file, doc);
  console.log('map.glb', await kb(file), 'KB from', parts.length, 'files');
}

async function packZones() {
  for (const f of files.filter((n) => /^(land|kitchen|home|work|car|shore)\.png$/.test(n))) {
    const name = path.basename(f, '.png');
    const image = path.join(src, f);
    const { width } = await sharp(image).metadata();
    const hi = path.join(out, 'zones', `${name}.webp`);
    const lo = path.join(out, 'zones', `${name}-map.webp`);
    await sharp(image).webp({ quality: 84, effort: 6, smartSubsample: true }).toFile(hi);
    await sharp(image).resize(name === 'land' ? width : Math.min(1024, width))
      .webp({ quality: name === 'land' ? 72 : 78, effort: 6, smartSubsample: true }).toFile(lo);
    console.log('zone', name, `${width}px`, await kb(hi), 'KB, map version', await kb(lo), 'KB');
  }
}

async function packEnv() {
  let total = 0;
  for (const f of files.filter((n) => /^env-.*\.png$/.test(n))) {
    const file = path.join(out, 'env', f.replace('env-', '').replace('.png', '.webp'));
    await sharp(path.join(src, f)).webp({ quality: 92, effort: 6, smartSubsample: true }).toFile(file);
    total += await kb(file);
  }
  console.log('env total', total, 'KB');
}

async function packItems() {
  for (const f of files.filter((n) => /^item-.*\.glb$/.test(n))) {
    const slug = f.slice(5, -4);
    let size = await packItem(f, slug, 1);
    // Very small shape changes that cannot be seen at normal viewing distance.
    for (const ratio of [0.7, 0.5]) if (size > 250) size = await packItem(f, slug, ratio);
    console.log(size > 250 ? 'OVER BUDGET' : 'item', slug, size, 'KB');
  }
}

async function packItem(f, slug, ratio) {
  {
    const doc = await io.read(path.join(src, f));
    const ao = path.join(src, `ao-${slug}.png`);
    if (existsSync(ao)) {
      // Blender writes UVMap first and Bake second, so shading uses the last UV set.
      const texture = doc.createTexture('ao').setMimeType('image/png').setImage(await readFile(ao));
      for (const mesh of doc.getRoot().listMeshes()) {
        for (const prim of mesh.listPrimitives()) {
          const sets = prim.listSemantics().filter((s) => s.startsWith('TEXCOORD_')).length;
          const material = prim.getMaterial();
          if (!sets || !material || material.getAlphaMode() === 'BLEND') continue;
          material.setOcclusionTexture(texture);
          material.getOcclusionTextureInfo().setTexCoord(sets - 1);
        }
      }
    }
    await doc.transform(
      dedup(),
      flatten(),
      join({ keepNamed: true }),
      weld(),
      ...(ratio < 1 ? [simplify({ simplifier: MeshoptSimplifier, ratio, error: 0.0006 })] : []),
      prune(),
      textureCompress({ encoder: sharp, targetFormat: 'webp', resize: [1024, 1024], quality: 84 }),
      unpartition(),
      meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 16, quantizeTexcoord: 14, quantizeNormal: 10 }),
    );
    const file = path.join(out, 'items', `${slug}.glb`);
    await io.write(file, doc);
    return kb(file);
  }
}

async function packThumbs() {
  let total = 0;
  for (const f of (await readdir(path.join(root, 'images'))).filter((n) => n.endsWith('.jpg'))) {
    const name = path.basename(f, '.jpg');
    const image = sharp(path.join(root, 'images', f)).rotate();
    const small = path.join(out, 'thumbs', `${name}.webp`);
    const large = path.join(out, 'thumbs', `${name}-large.webp`);
    await image.clone().resize(144, 144, { fit: 'cover' }).webp({ quality: 78 }).toFile(small);
    await image.clone().resize(720, 720, { fit: 'inside', withoutEnlargement: true }).webp({ quality: 80 }).toFile(large);
    total += await kb(small);
  }
  console.log('small thumbs total', total, 'KB');
}

if (want('map')) await packMap();
if (want('zones')) await packZones();
if (want('env')) await packEnv();
if (want('items')) await packItems();
if (want('thumbs')) await packThumbs();
if (existsSync(path.join(src, 'layout.json'))) {
  const layout = JSON.parse(await readFile(path.join(src, 'layout.json'), 'utf8'));
  await writeFile(path.join(out, 'layout.json'), JSON.stringify(layout));
}
