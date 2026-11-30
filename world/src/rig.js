// Camera: flights between views, plus touch, mouse and wheel input.
import { MathUtils, Vector3 } from 'three';

const { clamp, lerp, degToRad } = MathUtils;
const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

export class Rig {
  // hooks: onChange(), onTap(x, y), onZoomOut(), onFirstMove()
  constructor(camera, surface, hooks) {
    Object.assign(this, { camera, surface, hooks });
    this.view = { target: new Vector3(), az: 0, el: 30, dist: 30, fov: 30, ox: 0, oy: 0 };
    this.home = null;
    this.flight = null;
    this.velocity = { az: 0, el: 0 };
    this.pointers = new Map();
    this.size = { w: 1, h: 1 };
    this.bind();
  }

  get moving() {
    return !!this.flight || this.pointers.size > 0 || Math.abs(this.velocity.az) + Math.abs(this.velocity.el) > 0.01;
  }

  resize(w, h) {
    this.size = { w, h };
    this.apply();
  }

  // pose: { target, az, el, dist, fov, ox, oy, mode, limits }
  go(pose, { instant = false } = {}) {
    this.velocity.az = this.velocity.el = 0;
    this.home = pose;
    this.zoomedOut = false;
    if (instant) {
      this.flight = null;
      this.copy(pose);
      this.apply();
      return;
    }
    const from = { ...this.view, target: this.view.target.clone() };
    const travel = from.target.distanceTo(pose.target);
    const span = Math.abs(Math.log(from.dist / pose.dist));
    this.flight = {
      from,
      to: pose,
      start: performance.now(),
      ms: clamp(650 + travel * 45 + span * 260, 700, 1700),
      // Moving between two close views lifts the camera so it clears the walls.
      hop: clamp(travel / Math.max(from.dist, pose.dist) / 2, 0, 1) * (from.dist < 12 && pose.dist < 12 ? 1 : 0),
    };
    this.hooks.onChange();
  }

  copy(pose) {
    this.view.target.copy(pose.target);
    for (const key of ['az', 'el', 'dist', 'fov', 'ox', 'oy']) this.view[key] = pose[key];
  }

  // Move the frame without changing what the visitor has turned or zoomed.
  reframe(pose) {
    if (this.flight) {
      this.flight.to = pose;
      this.home = pose;
      return;
    }
    const zoom = this.home ? this.view.dist / this.home.dist : 1;
    this.home = pose;
    if (pose.mode !== 'map') this.view.target.copy(pose.target);
    this.view.dist = pose.dist * zoom;
    for (const key of ['fov', 'ox', 'oy']) this.view[key] = pose[key];
    this.apply();
  }

  update(now, dt) {
    if (this.flight) {
      const { from, to, start, ms, hop } = this.flight;
      const raw = Math.min(1, (now - start) / ms);
      const t = ease(raw);
      const arc = Math.sin(Math.PI * t) * hop;
      const v = this.view;
      v.target.lerpVectors(from.target, to.target, t);
      for (const key of ['az', 'fov', 'ox', 'oy']) v[key] = lerp(from[key], to[key], t);
      v.el = lerp(from.el, to.el, t) + arc * 22;
      v.dist = Math.exp(lerp(Math.log(from.dist), Math.log(to.dist), t) + arc * 0.9);
      if (raw >= 1) this.flight = null;
      this.apply();
      return true;
    }
    const spin = this.velocity;
    if (!this.pointers.size && Math.abs(spin.az) + Math.abs(spin.el) > 0.01) {
      this.turn(spin.az * dt, spin.el * dt);
      const drag = Math.exp(-dt * 6);
      spin.az *= drag;
      spin.el *= drag;
      return true;
    }
    return false;
  }

  turn(az, el) {
    const { limits } = this.home;
    this.view.az = clamp(this.view.az + az, this.home.az - limits.az, this.home.az + limits.az);
    this.view.el = clamp(this.view.el + el, limits.elMin, limits.elMax);
    this.apply();
  }

  pan(dx, dy) {
    const v = this.view;
    const perPx = (2 * v.dist * Math.tan(degToRad(v.fov / 2))) / this.size.h;
    const a = degToRad(v.az);
    const right = -dx * perPx;
    const forward = (dy * perPx) / Math.max(0.35, Math.sin(degToRad(v.el)));
    const { box } = this.home.limits;
    v.target.x = clamp(v.target.x + right * Math.cos(a) - forward * Math.sin(a), box[0], box[1]);
    v.target.z = clamp(v.target.z - right * Math.sin(a) - forward * Math.cos(a), box[2], box[3]);
    this.apply();
  }

  zoom(factor) {
    const { limits, dist } = this.home;
    const next = this.view.dist * factor;
    if (next > dist * limits.zoomOut * 1.18 && factor > 1 && !this.zoomedOut) {
      this.zoomedOut = true;
      this.hooks.onZoomOut();
      return;
    }
    this.view.dist = clamp(next, dist * limits.zoomIn, dist * limits.zoomOut * 1.2);
    this.apply();
  }

  apply() {
    const { view: v, camera, size } = this;
    const a = degToRad(v.az);
    const e = degToRad(v.el);
    camera.position.set(
      v.target.x + v.dist * Math.sin(a) * Math.cos(e),
      Math.max(0.12, v.target.y + v.dist * Math.sin(e)),
      v.target.z + v.dist * Math.cos(a) * Math.cos(e),
    );
    camera.lookAt(v.target);
    camera.fov = v.fov;
    camera.aspect = size.w / size.h;
    camera.near = Math.max(0.02, v.dist * 0.04);
    camera.far = Math.max(60, v.dist + 110);
    // Shift the picture so the subject sits in the part of the screen the panels leave free.
    if (v.ox || v.oy) camera.setViewOffset(size.w, size.h, -v.ox, -v.oy, size.w, size.h);
    else camera.clearViewOffset();
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
    this.hooks.onChange();
  }

  bind() {
    const el = this.surface;
    const points = this.pointers;
    let travel = 0;
    let pinch = 0;
    let downAt = 0;
    let multi = false;
    let lastMove = 0;

    const spread = () => {
      const [a, b] = [...points.values()];
      return Math.hypot(a.x - b.x, a.y - b.y);
    };
    const middle = () => {
      const list = [...points.values()];
      return { x: list.reduce((s, p) => s + p.x, 0) / list.length, y: list.reduce((s, p) => s + p.y, 0) / list.length };
    };
    let last = { x: 0, y: 0 };

    el.addEventListener('pointerdown', (event) => {
      if (event.pointerType === 'mouse' && event.button !== 0) return;
      el.setPointerCapture(event.pointerId);
      points.set(event.pointerId, { x: event.clientX, y: event.clientY });
      this.velocity.az = this.velocity.el = 0;
      if (points.size === 1) {
        travel = 0;
        multi = false;
        downAt = performance.now();
      } else {
        multi = true;
        pinch = spread();
      }
      last = middle();
    });

    el.addEventListener('pointermove', (event) => {
      if (!points.has(event.pointerId)) return;
      points.set(event.pointerId, { x: event.clientX, y: event.clientY });
      const now = middle();
      const dx = now.x - last.x;
      const dy = now.y - last.y;
      last = now;
      travel += Math.abs(dx) + Math.abs(dy);
      if (this.flight || !this.home) return;
      if (points.size >= 2) {
        const next = spread();
        if (pinch > 0 && next > 0) this.zoom(pinch / next);
        pinch = next;
        if (this.home.mode === 'map') this.pan(dx, dy);
        this.hooks.onFirstMove();
        return;
      }
      if (travel < 7) return;
      this.hooks.onFirstMove();
      if (this.home.mode === 'map') {
        this.pan(dx, dy);
        return;
      }
      const speed = 150 / Math.min(this.size.w, 700);
      const dt = Math.max(0.008, (event.timeStamp - lastMove) / 1000);
      lastMove = event.timeStamp;
      this.turn(-dx * speed, dy * speed);
      if (dt < 0.1) {
        this.velocity.az = lerp(this.velocity.az, (-dx * speed) / dt, 0.4);
        this.velocity.el = lerp(this.velocity.el, (dy * speed) / dt, 0.4);
      }
    });

    const end = (event) => {
      if (!points.delete(event.pointerId)) return;
      if (points.size) {
        last = middle();
        if (points.size >= 2) pinch = spread();
        return;
      }
      if (event.timeStamp - lastMove > 70 || this.reducedMotion) this.velocity.az = this.velocity.el = 0;
      if (event.type === 'pointerup' && !multi && travel < 7 && performance.now() - downAt < 600) {
        this.hooks.onTap(event.clientX, event.clientY);
      }
      this.hooks.onChange();
    };
    el.addEventListener('pointerup', end);
    el.addEventListener('pointercancel', end);
    // iOS can take a touch away mid-drag, for example during a system gesture.
    el.addEventListener('lostpointercapture', end);

    el.addEventListener('wheel', (event) => {
      event.preventDefault();
      if (this.flight || !this.home) return;
      this.zoom(Math.exp(clamp(event.deltaY, -120, 120) * 0.0016));
      this.hooks.onFirstMove();
    }, { passive: false });
  }
}
