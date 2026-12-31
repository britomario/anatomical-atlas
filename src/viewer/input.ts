import type { OrbitCamera } from './camera';

export interface InputCallbacks {
  onChange(): void;
  onHover(x: number, y: number): void;
  onLeave(): void;
  onTap(x: number, y: number, touch: boolean, additive: boolean): void;
}

/** Pointer, wheel and pinch gestures for the orbit camera. */
export class Input {
  dragging = false;
  private pointers = new Map<number, { x: number; y: number }>();
  private moved = 0;
  private lastTime = 0;
  private pan = false;
  private readonly abort = new AbortController();

  constructor(private el: HTMLElement, private cam: OrbitCamera, private cb: InputCallbacks) {
    const o = { signal: this.abort.signal };
    el.addEventListener('pointerdown', this.down, o);
    el.addEventListener('pointermove', this.move, o);
    el.addEventListener('pointerup', this.up, o);
    el.addEventListener('pointercancel', this.up, o);
    el.addEventListener('pointerleave', () => !this.dragging && cb.onLeave(), o);
    el.addEventListener('wheel', this.wheel, { ...o, passive: false });
    el.addEventListener('contextmenu', (e) => e.preventDefault(), o);
  }

  dispose() {
    this.abort.abort();
  }

  private local(e: { clientX: number; clientY: number }) {
    const r = this.el.getBoundingClientRect();
    return { x: e.clientX - r.left, y: e.clientY - r.top };
  }

  private down = (e: PointerEvent) => {
    this.el.setPointerCapture(e.pointerId);
    this.pointers.set(e.pointerId, this.local(e));
    if (this.pointers.size === 1) this.moved = 0;
    this.pan = e.button === 2 || e.button === 1 || e.shiftKey;
    this.dragging = true;
    this.lastTime = e.timeStamp;
    this.cam.stopInertia();
  };

  private move = (e: PointerEvent) => {
    const p = this.local(e);
    const prev = this.pointers.get(e.pointerId);
    if (!prev) {
      if (e.pointerType !== 'touch') this.cb.onHover(p.x, p.y);
      return;
    }
    const dx = p.x - prev.x;
    const dy = p.y - prev.y;
    this.moved += Math.abs(dx) + Math.abs(dy);
    const threshold = e.pointerType === 'touch' ? 9 : 4;
    if (this.pointers.size === 1) {
      if (this.moved > threshold) {
        if (this.pan) this.cam.pan(dx, dy);
        else this.cam.rotate(dx, dy, e.timeStamp - this.lastTime);
        this.cb.onChange();
      }
    } else if (this.pointers.size === 2) {
      const other = [...this.pointers].find(([id]) => id !== e.pointerId)![1];
      const before = Math.hypot(prev.x - other.x, prev.y - other.y);
      const after = Math.hypot(p.x - other.x, p.y - other.y);
      this.cam.pan(dx / 2, dy / 2);
      this.cam.zoom(before / Math.max(after, 1), (p.x + other.x) / 2 - this.cam.width / 2, (p.y + other.y) / 2 - this.cam.height / 2);
      this.moved = 100;
      this.cb.onChange();
    }
    this.pointers.set(e.pointerId, p);
    this.lastTime = e.timeStamp;
  };

  private up = (e: PointerEvent) => {
    if (!this.pointers.delete(e.pointerId)) return;
    if (this.pointers.size > 0) return;
    this.dragging = false;
    const threshold = e.pointerType === 'touch' ? 9 : 4;
    if (e.type === 'pointerup' && this.moved <= threshold && e.button === 0) {
      const p = this.local(e);
      this.cb.onTap(p.x, p.y, e.pointerType === 'touch', e.metaKey || e.ctrlKey);
    } else if (e.timeStamp - this.lastTime > 60) this.cam.stopInertia();
    this.cb.onChange();
  };

  private wheel = (e: WheelEvent) => {
    e.preventDefault();
    const p = this.local(e);
    const unit = e.deltaMode === 1 ? 16 : 1;
    const d = Math.max(-90, Math.min(90, e.deltaY * unit));
    this.cam.zoom(Math.exp(d * (e.ctrlKey ? 0.011 : 0.0017)), p.x - this.cam.width / 2, p.y - this.cam.height / 2);
    this.cb.onChange();
  };
}
