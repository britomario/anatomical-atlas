import { add, clamp, cross, easeInOut, lerp, lookAt, multiply, normalize, perspective, scale, sub, type Mat4, type Vec3 } from './math';

export interface Pose {
  target: Vec3;
  distance: number;
  /** 0 = anterior view, π = posterior view. */
  yaw: number;
  pitch: number;
}
export interface Insets { left: number; right: number; top: number; bottom: number }

const FOV = (24 * Math.PI) / 180;
const TAU = Math.PI * 2;
/** Time constant, in ms, of the spin left after a turn. */
const DECAY = 160;
const MIN_DISTANCE = 6;
const MAX_DISTANCE = 1100;

/** Orbit camera with inertia, cursor-anchored zoom and eased transitions. */
export class OrbitCamera {
  pose: Pose = { target: [0, 88, 0], distance: 460, yaw: 0, pitch: 0.02 };
  readonly fov = FOV;
  near = 1;
  far = 2000;
  width = 1;
  height = 1;
  /** Passing height added to the target, while something that is followed is on its way. */
  lag = 0;
  private insets: Insets = { left: 0, right: 0, top: 0, bottom: 0 };
  private spin = { yaw: 0, pitch: 0 };
  private anim: { from: Pose; to: Pose; t: number; duration: number } | null = null;
  private insetAnim: { from: Insets; to: Insets; t: number } | null = null;

  private get focus(): Vec3 {
    const { target } = this.pose;
    return [target[0], target[1] + this.lag, target[2]];
  }

  get eye(): Vec3 {
    const { distance, yaw, pitch } = this.pose;
    const c = Math.cos(pitch);
    return add(this.focus, scale([Math.sin(yaw) * c, Math.sin(pitch), Math.cos(yaw) * c], distance));
  }

  /** World units covered by one CSS pixel at the target. */
  get unitsPerPixel() {
    return (2 * this.pose.distance * Math.tan(FOV / 2)) / this.height;
  }

  viewProjection(): Mat4 {
    const { distance } = this.pose;
    this.near = Math.max(0.5, distance - 260);
    this.far = distance + 320;
    const p = perspective(FOV, this.width / this.height, this.near, this.far);
    // Shift the optical centre so the body sits in the area left free by the panels.
    p[8] = -(this.insets.left - this.insets.right) / this.width;
    p[9] = -(this.insets.bottom - this.insets.top) / this.height;
    return multiply(p, lookAt(this.eye, this.focus, [0, 1, 0]));
  }

  basis() {
    const forward = normalize(sub(this.focus, this.eye));
    const right = normalize(cross(forward, [0, 1, 0]));
    return { forward, right, up: cross(right, forward) };
  }

  setInsets(to: Insets, animate = true) {
    if (!animate) {
      this.insets = to;
      this.insetAnim = null;
    } else this.insetAnim = { from: { ...this.insets }, to, t: 0 };
  }

  get freeSize() {
    const i = this.insetAnim?.to ?? this.insets;
    return {
      width: Math.max(120, this.width - i.left - i.right),
      height: Math.max(120, this.height - i.top - i.bottom),
    };
  }

  rotate(dx: number, dy: number, dt: number) {
    this.anim = null;
    const k = 0.0062;
    this.pose.yaw -= dx * k;
    this.pose.pitch = clamp(this.pose.pitch + dy * k, -1.5, 1.5);
    const s = 1 / Math.max(dt, 8);
    this.spin = { yaw: lerp(this.spin.yaw, -dx * k * s, 0.5), pitch: lerp(this.spin.pitch, dy * k * s, 0.5) };
  }

  /** Turns by a fixed angle and comes to rest; repeated calls, as when a key is held, keep a steady speed. */
  nudge(yaw: number, pitch: number) {
    this.anim = null;
    this.spin = { yaw: yaw / DECAY, pitch: pitch / DECAY };
  }

  /** Raises what is looked at, also where a movement on its way leads. */
  lift(by: number) {
    const raised = (p: Pose): Pose => ({ ...p, target: [p.target[0], p.target[1] + by, p.target[2]] });
    this.pose = raised(this.pose);
    if (this.anim) this.anim = { ...this.anim, from: raised(this.anim.from), to: raised(this.anim.to) };
  }

  stopInertia() {
    this.spin = { yaw: 0, pitch: 0 };
  }

  pan(dx: number, dy: number) {
    this.anim = null;
    const { right, up } = this.basis();
    const u = this.unitsPerPixel;
    const t = add(this.pose.target, add(scale(right, -dx * u), scale(up, dy * u)));
    this.pose.target = [clamp(t[0], -140, 140), clamp(t[1], -60, 240), clamp(t[2], -120, 120)];
  }

  /** Zooms by `factor`, keeping the point under (x, y) — CSS pixels from the canvas centre — fixed. */
  zoom(factor: number, x = 0, y = 0) {
    this.anim = null;
    const before = this.unitsPerPixel;
    this.pose.distance = clamp(this.pose.distance * factor, MIN_DISTANCE, MAX_DISTANCE);
    const d = before - this.unitsPerPixel;
    const { right, up } = this.basis();
    const cx = (this.insets.left - this.insets.right) / 2;
    const cy = (this.insets.top - this.insets.bottom) / 2;
    this.pose.target = add(this.pose.target, add(scale(right, (x - cx) * d), scale(up, -(y - cy) * d)));
  }

  moveTo(to: Partial<Pose>, duration = 900) {
    const from: Pose = { ...this.pose, target: [...this.pose.target] };
    const goal: Pose = { ...from, ...to };
    let dy = (goal.yaw - from.yaw) % TAU;
    if (dy > Math.PI) dy -= TAU;
    if (dy < -Math.PI) dy += TAU;
    goal.yaw = from.yaw + dy;
    goal.distance = clamp(goal.distance, MIN_DISTANCE, MAX_DISTANCE);
    this.stopInertia();
    if (duration <= 0) {
      this.pose = goal;
      this.anim = null;
    } else this.anim = { from, to: goal, t: 0, duration };
  }

  /** Distance that fits a sphere of `radius`, or something narrower standing inside it, in the area left free by the panels; `reserve` is the share of its width kept empty on each side. */
  fitDistance(radius: number, margin = 1.18, halfWidth = radius, reserve = 0) {
    const { width, height } = this.freeSize;
    const fit = (half: number, size: number) => (half * margin) / Math.sin(Math.atan((Math.tan(FOV / 2) * size) / this.height));
    return Math.max(fit(radius, height), fit(Math.min(halfWidth, radius), width * (1 - 2 * reserve)));
  }

  /** Advances animations. Returns true while the view is still moving. */
  update(dt: number, dragging: boolean): boolean {
    let moving = false;
    if (this.anim) {
      const a = this.anim;
      a.t = Math.min(1, a.t + dt / a.duration);
      const k = easeInOut(a.t);
      this.pose = {
        target: [0, 1, 2].map((i) => lerp(a.from.target[i], a.to.target[i], k)) as Vec3,
        distance: Math.exp(lerp(Math.log(a.from.distance), Math.log(a.to.distance), k)),
        yaw: lerp(a.from.yaw, a.to.yaw, k),
        pitch: lerp(a.from.pitch, a.to.pitch, k),
      };
      if (a.t >= 1) this.anim = null;
      moving = true;
    }
    if (this.insetAnim) {
      const a = this.insetAnim;
      a.t = Math.min(1, a.t + dt / 420);
      const k = easeInOut(a.t);
      for (const key of ['left', 'right', 'top', 'bottom'] as const) this.insets[key] = lerp(a.from[key], a.to[key], k);
      if (a.t >= 1) this.insetAnim = null;
      moving = true;
    }
    if (!dragging && (Math.abs(this.spin.yaw) > 2e-5 || Math.abs(this.spin.pitch) > 2e-5)) {
      const decay = Math.exp(-dt / DECAY);
      this.pose.yaw += this.spin.yaw * DECAY * (1 - decay);
      this.pose.pitch = clamp(this.pose.pitch + this.spin.pitch * DECAY * (1 - decay), -1.5, 1.5);
      this.spin.yaw *= decay;
      this.spin.pitch *= decay;
      moving = true;
    }
    return moving;
  }
}
