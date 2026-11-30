// Everything that is drawn: the baked place, live products, water, sky and glows.
import {
  AdditiveBlending, BackSide, Box3, BufferAttribute, BufferGeometry, Color, CustomBlending, CustomToneMapping,
  DataTexture, DataUtils, DoubleSide, EquirectangularReflectionMapping, Fog, Group, HalfFloatType, LinearFilter,
  LinearMipmapLinearFilter, LinearSRGBColorSpace, MathUtils, Mesh, MeshBasicMaterial, MeshStandardMaterial, OneFactor,
  OneMinusSrcAlphaFactor, PerspectiveCamera, PlaneGeometry, PMREMGenerator, Points, RGBAFormat, Scene, ShaderChunk,
  ShaderMaterial, SphereGeometry, SRGBColorSpace, TextureLoader, Vector3, WebGLRenderer,
} from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';

const ASSETS = 'world/assets/';
const ZONE_OF = {
  kitchen: 'kitchen', coffee: 'kitchen', tea: 'kitchen', grooming: 'home', tech: 'home', home: 'home', books: 'home',
  tree: 'home', tools: 'work', printing: 'work', car: 'car', outdoors: 'shore', fishing: 'shore',
};
const OPEN_AIR = new Set(['outdoors', 'fishing', 'car']);
// Glossy metal that was photographed under tall, narrow studio lights, which give it bright vertical
// highlights. Each entry is [degrees from the camera, half width in degrees, brightness].
const STUDIO = new Set(['firecracker-double-barrel', 'braun-9677cc']);
const STRIPS = [[-62, 9, 6.5], [74, 6, 3.6]];
const DUSK = 0x16202f;

// The baked textures use Blender's AgX look with extra contrast. Live products get a close match.
ShaderChunk.tonemapping_pars_fragment = ShaderChunk.tonemapping_pars_fragment.replace(
  /vec3 CustomToneMapping\( vec3 color \) \{ return color; \}/,
  `vec3 CustomToneMapping( vec3 color ) {
    color = AgXToneMapping( color );
    color = pow( max( color, 0.0 ), vec3( 1.22 ) );
    float luma = dot( color, vec3( 0.2126, 0.7152, 0.0722 ) );
    return clamp( mix( vec3( luma ), color, 1.16 ), 0.0, 1.0 );
  }`,
);

export class Stage {
  constructor(canvas, layout, { reducedMotion }) {
    this.layout = layout;
    this.reducedMotion = reducedMotion;
    this.renderer = new WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
    this.renderer.toneMapping = CustomToneMapping;
    this.renderer.toneMappingExposure = layout.exposure;
    this.renderer.setClearColor(DUSK);
    this.maxRatio = Math.min(window.devicePixelRatio || 1, 2);
    this.ratio = this.maxRatio;
    this.camera = new PerspectiveCamera(30, 1, 0.1, 160);
    this.scene = new Scene();
    this.scene.fog = new Fog(DUSK, 52, 98);
    this.textures = new TextureLoader();
    this.gltf = new GLTFLoader().setMeshoptDecoder(MeshoptDecoder);
    this.pmrem = new PMREMGenerator(this.renderer);
    this.zones = {};
    this.proxies = {};
    this.models = new Map();
    this.envs = new Map();
    this.bounds = new Map();
    this.recent = [];
    this.time = { value: 0 };
    this.onChange = () => {};
    this.onPrint = () => {}; // a photo print was added, so the view may need to widen
    this.calm = async () => {}; // main.js resolves this once the camera stops
  }

  resize(w, h) {
    this.size = { w, h };
    this.renderer.setPixelRatio(this.ratio);
    this.renderer.setSize(w, h, false);
  }

  // Drop resolution, never frame rate, when the phone cannot keep up.
  slowDown() {
    if (this.ratio <= 1) return false;
    this.ratio = Math.max(1, this.ratio - 0.25);
    this.renderer.setPixelRatio(this.ratio);
    this.renderer.setSize(this.size.w, this.size.h, false);
    return true;
  }

  async texture(url) {
    const map = await this.textures.loadAsync(url);
    map.flipY = false;
    map.colorSpace = SRGBColorSpace;
    map.generateMipmaps = true;
    map.minFilter = LinearMipmapLinearFilter;
    map.anisotropy = Math.min(4, this.renderer.capabilities.getMaxAnisotropy());
    return map;
  }

  async load(progress) {
    const names = ['land', 'kitchen', 'home', 'work', 'car', 'shore'];
    let done = 0;
    const step = (value) => {
      done += 1;
      progress(done / (names.length + 1));
      return value;
    };
    const [map, ...maps] = await Promise.all([
      this.gltf.loadAsync(`${ASSETS}map.glb`).then(step),
      ...names.map((name) => this.texture(`${ASSETS}zones/${name}-map.webp`).then(step)),
    ]);

    map.scene.updateMatrixWorld(true);
    const meshes = [];
    map.scene.traverse((node) => node.isMesh && meshes.push(node));
    const tinted = new MeshBasicMaterial({ vertexColors: true, toneMapped: false, side: DoubleSide });
    const proxyTint = new MeshBasicMaterial({ vertexColors: true, toneMapped: false, side: DoubleSide, fog: false });
    for (const mesh of meshes) {
      const label = this.labelOf(mesh);
      mesh.matrixAutoUpdate = false;
      if (label.startsWith('zone-')) {
        const name = label.slice(5);
        const zone = (this.zones[name] ||= { meshes: [], gloss: [], low: maps[names.indexOf(name)] });
        zone.material ||= new MeshBasicMaterial({ map: zone.low, toneMapped: false });
        if (mesh.material.name === 'gloss') zone.gloss.push(mesh);
        mesh.material = zone.material;
        zone.meshes.push(mesh);
      } else if (label.startsWith('proxy-')) {
        mesh.material = proxyTint;
        (this.proxies[label.slice(6)] ||= []).push(mesh);
      } else {
        mesh.material = tinted;
      }
    }
    for (const [slug, list] of Object.entries(this.proxies)) {
      const box = new Box3();
      for (const mesh of list) box.expandByObject(mesh);
      this.bounds.set(slug, box);
    }
    this.scene.add(map.scene, this.makeSky(), this.makeWater(), this.makeGlows());
  }

  // Exporters can nest or rename meshes, so look up the tree for the name we gave the object.
  labelOf(node) {
    for (let n = node; n; n = n.parent) {
      if (/^(zone-|proxy-|plants)/.test(n.name)) return n.name.replace(/_\d+$/, '');
    }
    return '';
  }

  makeSky() {
    const material = new ShaderMaterial({
      side: BackSide, depthWrite: false, fog: false, toneMapped: false,
      vertexShader: `varying vec3 vDir; void main() { vDir = position;
        gl_Position = projectionMatrix * viewMatrix * vec4(position + cameraPosition, 1.0); }`,
      fragmentShader: `varying vec3 vDir;
        float hash(vec3 p) { return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
        void main() {
          vec3 d = normalize(vDir);
          float h = max(d.y, 0.0);
          vec3 c = mix(vec3(0.52, 0.33, 0.29), vec3(0.33, 0.34, 0.45), smoothstep(0.0, 0.12, h));
          c = mix(c, vec3(0.16, 0.26, 0.42), smoothstep(0.08, 0.34, h));
          c = mix(c, vec3(0.07, 0.13, 0.27), smoothstep(0.28, 0.9, h));
          c = mix(vec3(0.086, 0.125, 0.184), c, smoothstep(-0.04, 0.05, d.y));
          vec3 cell = floor(d * 190.0);
          float star = step(0.9975, hash(cell)) * smoothstep(0.12, 0.5, h);
          star *= smoothstep(0.5, 0.1, length(fract(d * 190.0) - 0.5));
          gl_FragColor = vec4(c + star * 0.75, 1.0);
        }`,
    });
    const sky = new Mesh(new SphereGeometry(50, 24, 16), material);
    sky.renderOrder = -1;
    sky.frustumCulled = false;
    return sky;
  }

  makeWater() {
    // Positions and colours of the lights that glitter on the lake.
    const lights = [
      [3.05, 0.5, 10.1, 1.0], [1.75, 0.5, 6.3, 0.9], [-3.7, 0.7, 3.1, 1.6], [-3.2, 2.2, -0.6, 1.5],
      [0.6, 2.2, -0.6, 1.5], [4.2, 2.2, -0.6, 1.3], [0.6, 0.2, 3.6, 0.7], [-7.6, 2.4, -1.6, 0.8],
    ];
    const material = new ShaderMaterial({
      toneMapped: false, fog: false,
      uniforms: { uTime: this.time, uLights: { value: lights.map((l) => new Vector3(l[0], l[1], l[2])) }, uPower: { value: lights.map((l) => l[3]) } },
      vertexShader: `varying vec3 vPos; void main() { vec4 w = modelMatrix * vec4(position, 1.0); vPos = w.xyz;
        gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: `uniform float uTime; uniform vec3 uLights[8]; uniform float uPower[8]; varying vec3 vPos;
        vec2 ripple(vec2 p) {
          float t = uTime * 0.55;
          vec2 g = vec2(0.0);
          g += vec2(0.62, 0.78) * cos(dot(p, vec2(0.62, 0.78)) * 2.1 + t * 1.3);
          g += vec2(-0.81, 0.58) * cos(dot(p, vec2(-0.81, 0.58)) * 3.7 - t * 1.7) * 0.8;
          g += vec2(0.97, -0.24) * cos(dot(p, vec2(0.97, -0.24)) * 6.3 + t * 2.3 + sin(p.y * 1.3)) * 0.6;
          g += vec2(0.18, 0.98) * cos(dot(p, vec2(0.18, 0.98)) * 11.0 - t * 3.1 + sin(p.x * 2.1)) * 0.45;
          return g;
        }
        void main() {
          vec3 toEye = cameraPosition - vPos;
          float far = length(toEye);
          vec3 view = toEye / far;
          float calm = 1.0 / (1.0 + far * 0.035);
          vec3 n = normalize(vec3(ripple(vPos.xz) * 0.034 * (0.45 + calm), 1.0).xzy);
          float facing = max(dot(view, n), 0.0);
          float fresnel = 0.03 + 0.97 * pow(1.0 - facing, 5.0);
          vec3 r = reflect(-view, n);
          vec3 sky = mix(vec3(0.46, 0.36, 0.38), vec3(0.15, 0.26, 0.44), smoothstep(0.02, 0.42, r.y));
          vec3 deep = mix(vec3(0.030, 0.085, 0.130), vec3(0.055, 0.130, 0.175), smoothstep(16.0, 4.5, vPos.z));
          vec3 c = deep + sky * (fresnel * 0.9 + 0.10) + vec3(0.02, 0.035, 0.05) * dot(n.xz, vec2(6.0, 4.0));
          for (int i = 0; i < 8; i++) {
            vec3 toLight = uLights[i] - vPos;
            float d = length(toLight);
            float s = pow(max(dot(r, toLight / d), 0.0), 190.0);
            c += vec3(1.0, 0.62, 0.28) * s * uPower[i] * 1.5 / (1.0 + d * 0.10);
            c += vec3(1.0, 0.55, 0.24) * uPower[i] * 0.10 / (1.0 + d * d * 1.2);
          }
          c = mix(c, vec3(0.086, 0.125, 0.184), smoothstep(52.0, 98.0, far));
          gl_FragColor = vec4(c, 1.0);
        }`,
    });
    const water = new Mesh(new PlaneGeometry(130, 62).rotateX(-Math.PI / 2), material);
    water.position.set(0, -0.125, 34.5);
    return water;
  }

  // Soft halos stand in for a bloom pass, which would cost too much on a phone.
  makeGlows() {
    const spots = this.layout.glows || [];
    const position = new Float32Array(spots.length * 3);
    const look = new Float32Array(spots.length * 3);
    spots.forEach((s, i) => {
      position.set(s.slice(0, 3), i * 3);
      look.set([s[3], s[4], (i * 0.618) % 1], i * 3); // size in metres, redness, flicker offset
    });
    const geometry = new BufferGeometry();
    geometry.setAttribute('position', new BufferAttribute(position, 3));
    geometry.setAttribute('look', new BufferAttribute(look, 3));
    this.pixels = { value: 1 };
    const material = new ShaderMaterial({
      transparent: true, depthWrite: false, blending: AdditiveBlending, toneMapped: false, fog: false,
      uniforms: { uTime: this.time, uPixels: this.pixels },
      vertexShader: `attribute vec3 look; uniform float uTime; uniform float uPixels; varying float vRed; varying float vPower;
        void main() {
          vec4 p = modelViewMatrix * vec4(position, 1.0);
          gl_Position = projectionMatrix * p;
          gl_PointSize = min(look.x * uPixels / -p.z, 420.0);
          vRed = look.y;
          float f = sin(uTime * 5.3 + look.z * 40.0) * 0.5 + sin(uTime * 8.9 + look.z * 90.0) * 0.3;
          vPower = (0.30 + 0.035 * f) * smoothstep(0.9, 5.0, -p.z);
        }`,
      fragmentShader: `varying float vRed; varying float vPower;
        void main() {
          float d = length(gl_PointCoord - 0.5) * 2.0;
          float a = pow(max(1.0 - d, 0.0), 2.4);
          gl_FragColor = vec4(mix(vec3(1.0, 0.66, 0.33), vec3(1.0, 0.25, 0.10), vRed) * a * vPower, 1.0);
        }`,
    });
    const points = new Points(geometry, material);
    points.frustumCulled = false;
    return points;
  }

  // ---------------------------------------------------------------- places

  async enter(place, items) {
    this.active = place;
    this.recent = [place, ...this.recent.filter((id) => id !== place)].slice(0, 2);
    this.release();
    this.sharpen(ZONE_OF[place]);
    const env = await this.environment(place);
    if (this.active !== place) return;
    this.showGloss(ZONE_OF[place], env);
    // Three at a time keeps a phone connection and its memory calm.
    const queue = items.filter((item) => item.kind === 'item');
    const worker = async () => {
      for (let item = queue.shift(); item && this.active === place; item = queue.shift()) {
        await this.loadItem(item, env).catch((error) => console.warn(`Kept the stand-in for ${item.id}`, error));
      }
    };
    await Promise.all([worker(), worker(), worker()]);
  }

  leave() {
    this.active = null;
    this.showGloss(null);
  }

  // Keep the last two places ready and free the rest.
  release() {
    for (const [id, model] of this.models) {
      if (this.recent.includes(model.place)) continue;
      this.scene.remove(model.group);
      model.group.traverse((node) => {
        if (!node.isMesh) return;
        node.geometry.dispose();
        for (const material of [].concat(node.material)) {
          for (const value of Object.values(material)) if (value?.isTexture && value !== material.envMap) value.dispose();
          material.dispose();
        }
      });
      this.models.delete(id);
      for (const mesh of this.proxies[id] || []) mesh.visible = true;
    }
    for (const [place, env] of this.envs) {
      if (this.recent.includes(place)) continue;
      Promise.resolve(env).then((target) => target?.dispose());
      this.envs.delete(place);
    }
    const keep = new Set(this.recent.map((place) => ZONE_OF[place]));
    for (const [name, zone] of Object.entries(this.zones)) {
      if (keep.has(name) || !zone.high) continue;
      zone.material.map = zone.low;
      zone.high.dispose();
      zone.high = null;
    }
  }

  async sharpen(name) {
    const zone = this.zones[name];
    if (!zone || zone.high || zone.loading) return;
    zone.loading = true;
    try {
      const map = await this.texture(`${ASSETS}zones/${name}.webp`);
      await this.calm();
      this.renderer.initTexture(map);
      zone.high = map;
      zone.material.map = map;
      this.onChange();
    } catch {
      // The map version of the texture stays in place.
    }
    zone.loading = false;
  }

  environment(place) {
    if (!this.envs.has(place)) {
      this.envs.set(place, this.decodeEnvironment(place, OPEN_AIR.has(place) ? 0.7 : 0.14).catch(() => null));
    }
    return this.envs.get(place);
  }

  // The lamps are very warm, which would turn steel into brass. Like a camera's white balance, this
  // keeps only some of the colour (`tint`) and lifts the darkest reflections a little.
  async decodeEnvironment(place, tint) {
    const image = new Image();
    image.src = `${ASSETS}env/${place}.webp`;
    await image.decode();
    const { naturalWidth: w, naturalHeight: h } = image;
    const canvas = document.createElement('canvas');
    canvas.width = w;
    canvas.height = h;
    const context = canvas.getContext('2d', { willReadFrequently: true });
    context.drawImage(image, 0, 0);
    const bytes = context.getImageData(0, 0, w, h).data;
    // Undo the log encoding from bake.py.
    const top = Math.log2(1 + this.layout.envMax * 16);
    const table = new Float32Array(256);
    for (let i = 0; i < 256; i++) table[i] = (2 ** ((i / 255) * top) - 1) / 16;
    const one = DataUtils.toHalfFloat(1);
    let total = 0;
    const data = new Uint16Array(w * h * 4);
    // Blender centres the picture on -Z. Three.js expects +X, and stores rows from the bottom up.
    for (let y = 0; y < h; y++) {
      for (let x = 0; x < w; x++) {
        const from = (y * w + x) * 4;
        const to = ((h - 1 - y) * w + ((x - w / 4 + w) % w)) * 4;
        const luma = table[bytes[from]] * 0.2126 + table[bytes[from + 1]] * 0.7152 + table[bytes[from + 2]] * 0.0722;
        total += luma * 1.3 + 0.05;
        for (let c = 0; c < 3; c++) {
          data[to + c] = DataUtils.toHalfFloat((luma + (table[bytes[from + c]] - luma) * tint) * 1.3 + 0.05);
        }
        data[to + 3] = one;
      }
    }
    await this.calm();
    const target = this.filterEnvironment(data, w, h);
    if (Object.entries(this.layout.items).some(([id, spot]) => spot.place === place && STUDIO.has(id))) {
      target.studio = this.filterEnvironment(this.addStrips(data, w, h, this.layout.places[place].az), w, h);
      const free = target.dispose.bind(target);
      target.dispose = () => {
        target.studio.dispose();
        free();
      };
    }
    // Like a camera's exposure: brighten gifts in dim corners, and leave well-lit ones alone.
    target.boost = MathUtils.clamp((0.5 * w * h) / total, 1.1, 2.3);
    return target;
  }

  filterEnvironment(data, w, h) {
    const map = new DataTexture(data, w, h, RGBAFormat, HalfFloatType);
    map.mapping = EquirectangularReflectionMapping;
    map.colorSpace = LinearSRGBColorSpace;
    map.minFilter = map.magFilter = LinearFilter;
    map.needsUpdate = true;
    const target = this.pmrem.fromEquirectangular(map);
    map.dispose();
    return target;
  }

  // Add tall, soft lights on either side of the camera to a copy of the room's reflections.
  addStrips(data, w, h, cameraAz) {
    const lit = data.slice();
    for (let x = 0; x < w; x++) {
      const angle = ((x + 0.5) / w - 0.5) * 360;
      for (const [offset, half, power] of STRIPS) {
        const a = ((cameraAz + offset) * Math.PI) / 180;
        const at = (Math.atan2(Math.cos(a), Math.sin(a)) * 180) / Math.PI;
        const away = Math.abs(((angle - at + 540) % 360) - 180);
        const across = 1 - MathUtils.smoothstep(away, half * 0.6, half * 1.5);
        if (across <= 0) continue;
        for (let y = 0; y < h; y++) {
          const up = ((y + 0.5) / h - 0.5) * 180;
          const tall = MathUtils.smoothstep(up, -40, -24) * (1 - MathUtils.smoothstep(up, 48, 66));
          const add = power * across * tall;
          if (add <= 0) continue;
          const to = (y * w + x) * 4;
          for (let c = 0; c < 3; c++) lit[to + c] = DataUtils.toHalfFloat(DataUtils.fromHalfFloat(data[to + c]) + add);
        }
      }
    }
    return lit;
  }

  // Smooth scenery (stone, glaze, paint) gets a thin layer of live reflection over the baked light.
  showGloss(name, env) {
    if (this.glossLayer) {
      for (const mesh of this.glossLayer.meshes) mesh.removeFromParent();
      this.glossLayer.material.dispose();
      this.glossLayer = null;
    }
    const zone = this.zones[name];
    if (!zone?.gloss.length || !env) return;
    const material = new MeshStandardMaterial({
      color: 0x000000, roughness: 0.24, metalness: 0, envMap: env.texture, envMapIntensity: 0.9, fog: false,
      transparent: true, blending: AdditiveBlending, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -1,
      polygonOffsetUnits: -1,
    });
    const meshes = zone.gloss.map((source) => {
      const mesh = new Mesh(source.geometry, material);
      mesh.matrixAutoUpdate = false;
      mesh.matrix.copy(source.matrix);
      source.parent.add(mesh);
      mesh.updateMatrixWorld(true);
      return mesh;
    });
    this.glossLayer = { meshes, material };
    this.onChange();
  }

  // ---------------------------------------------------------------- products

  async loadItem(item, env) {
    if (this.models.has(item.id)) return;
    const group = new Group();
    if (item.spot) {
      const { scene } = await this.gltf.loadAsync(`${ASSETS}items/${item.id}.glb`);
      if (!this.recent.includes(item.place)) return;
      this.finish(scene, env, STUDIO.has(item.id) && env?.studio);
      group.add(scene);
      group.position.fromArray(item.spot.pos);
      group.rotation.y = (item.spot.turn * Math.PI) / 180;
    } else {
      group.add(await this.photoPrint(item));
    }
    // Downloading can overlap a camera flight. Compiling materials would make it stutter.
    await this.calm();
    group.updateMatrixWorld(true);
    await this.renderer.compileAsync(group, this.camera, this.scene);
    if (this.models.has(item.id) || !this.recent.includes(item.place)) return;
    this.models.set(item.id, { group, place: item.place, print: !item.spot });
    this.scene.add(group);
    if (item.option) this.setOption(item.id, item.option);
    for (const mesh of this.proxies[item.id] || []) mesh.visible = false;
    if (!item.spot) this.onPrint(item);
    this.onChange();
  }

  finish(scene, env, studio) {
    scene.traverse((node) => {
      if (!node.isMesh) return;
      const material = node.material;
      // Only bare metal gets the studio lights. They would wash out salt, printing and plastic.
      material.envMap = (studio && material.metalness > 0.5 ? studio : env)?.texture || null;
      material.envMapIntensity = env?.boost || 1;
      material.fog = false;
      if (material.emissiveIntensity > 1) material.emissiveIntensity *= 0.6;
      if (material.name === 'cave_glow') {
        // Tone mapping fades a strong red to beige, so show the glowing metal's own colours.
        material.color.set(0x000000);
        material.emissiveIntensity = 1;
        material.envMapIntensity = 0.15;
        material.toneMapped = false;
      }
      if (material.name === 'washi') {
        // Lit paper: less reflected light and a warmer glow from inside.
        material.color.set(0x8d7c60);
        material.emissive.set(0xffc27a);
        material.emissiveIntensity = 1.25;
      }
      if (material.alphaTest > 0) material.alphaToCoverage = true;
      for (const key of ['map', 'normalMap', 'aoMap', 'emissiveMap']) {
        if (material[key]) material[key].anisotropy = Math.min(4, this.renderer.capabilities.getMaxAnisotropy());
      }
      if (material.transparent && /glass|clear|shield|acrylic|lid|silicone|guard|cartridge|smoke/.test(material.name)) {
        this.makeGlass(material);
      }
      material.needsUpdate = true;
    });
  }

  // Ordinary transparency fades reflections along with the colour. Real clear plastic keeps them.
  makeGlass(material) {
    material.depthWrite = false;
    material.side = DoubleSide;
    material.forceSinglePass = true;
    material.blending = CustomBlending;
    material.blendSrc = OneFactor;
    material.blendDst = OneMinusSrcAlphaFactor;
    material.onBeforeCompile = (shader) => {
      shader.fragmentShader = shader.fragmentShader.replace(
        '#include <opaque_fragment>',
        `float shine = clamp(max(totalSpecular.r, max(totalSpecular.g, totalSpecular.b)), 0.0, 1.0);
         gl_FragColor = vec4(totalDiffuse * diffuseColor.a + totalSpecular, clamp(diffuseColor.a + shine * 0.6, 0.0, 1.0));`,
      );
    };
    material.customProgramCacheKey = () => 'clear-plastic';
  }

  // A gift that has no model yet stands in its place as a framed photo.
  async photoPrint(item) {
    const place = this.layout.places[item.place];
    const index = [...this.models.values()].filter((m) => m.print && m.place === item.place).length;
    const src = item.card.querySelector('img.shot')?.getAttribute('src');
    const h = place.width * 0.17;
    const print = new Group();
    const paper = new Mesh(new PlaneGeometry(h * 1.12, h * 1.12), new MeshBasicMaterial({ color: new Color(0xf4efe6), toneMapped: false, side: DoubleSide }));
    print.add(paper);
    if (src) {
      const map = await this.textures.loadAsync(src);
      map.colorSpace = SRGBColorSpace;
      const photo = new Mesh(new PlaneGeometry(h, h), new MeshBasicMaterial({ map, toneMapped: false }));
      photo.position.z = 0.002;
      print.add(photo);
    }
    // Stand it on the same surface as the other gifts, just past the one furthest to the right.
    const a = (place.az * Math.PI) / 180;
    const across = new Vector3(Math.cos(a), 0, -Math.sin(a));
    const others = new Box3();
    for (const [id, spot] of Object.entries(this.layout.items)) {
      if (spot.place === item.place && this.bounds.has(id)) others.union(this.bounds.get(id));
    }
    const middle = new Vector3(...place.target);
    let floor = middle.y - h * 0.6;
    let reach = 0;
    if (!others.isEmpty()) {
      others.getCenter(middle);
      const size = others.getSize(new Vector3());
      floor = others.min.y;
      reach = (size.x * Math.abs(across.x) + size.z * Math.abs(across.z)) / 2 + h * 0.62;
    }
    print.position.copy(middle).addScaledVector(across, reach + index * h * 1.25);
    print.position.y = floor + h * 0.56;
    print.rotation.set(-0.12, a, 0, 'YXZ'); // leans back slightly
    print.updateMatrixWorld(true);
    this.bounds.set(item.id, new Box3().setFromObject(print));
    return print;
  }

  // The SunShade's full kit also covers the side windows.
  setOption(id, option) {
    this.models.get(id)?.group.traverse((node) => {
      if (node.name === 'kit') node.visible = option === 'kit';
    });
    this.onChange();
  }

  boundsOf(item) {
    const box = this.bounds.get(item.id);
    return box && !box.isEmpty() ? box : null;
  }

  project(point, out = new Vector3()) {
    out.set(...point).project(this.camera);
    return { x: ((out.x + 1) / 2) * this.size.w, y: ((1 - out.y) / 2) * this.size.h, visible: out.z < 1 };
  }

  render(seconds) {
    this.time.value = this.reducedMotion ? 12 : seconds;
    const fov = (this.camera.fov * Math.PI) / 360;
    this.pixels.value = (this.size.h * this.ratio) / (2 * Math.tan(fov));
    this.renderer.render(this.scene, this.camera);
  }
}
