import type { Atlas } from '../data/atlas';
import { cutDepth, innerOf, INTERIORS, isWithin, organOf, overlayOf, restOf, type Overlay } from '../data/interior';
import type { DetailFile, LayerId } from '../data/types';
import { app, STRATA, type AppState, type Theme } from '../state/app';
import type { Pose } from '../viewer/camera';
import { clamp, normalize, sub } from '../viewer/math';
import { nextFrame, Viewer, type Appearance, type PartGeometry, type ViewerTheme } from '../viewer/viewer';
import { measureInsets } from './insets';

export interface HoverInfo { part: number; x: number; y: number }
export interface SceneEvents {
  onHover(hover: HoverInfo | null): void;
  onPick(part: number | null): void;
  onFrame(viewer: Viewer): void;
  /** The browser dropped the graphics context: the view has to be rebuilt. */
  onContextLost(): void;
}

/** Drawing order, from the inside out. */
const ORDER: LayerId[] = [
  'bone', 'joint', 'cns', 'brain-in', 'sense', 'heart', 'heart-in', 'leg-in', 'thigh-in', 'femur-in', 'respiratory', 'digestive', 'urinary', 'repro', 'endocrine', 'lymph',
  'artery', 'vein', 'nerve', 'muscle-d', 'muscle-s', 'fascia', 'skin',
];
const THIN: LayerId[] = ['nerve', 'artery', 'vein', 'lymph'];
/** Transparent in life: drawn as glass so the iris and the pupil show, yet still clickable. */
const CLEAR = new Set(['cornea', 'anterior-chamber-of-eyeball', 'lens', 'vitreous-body']);
/** What has a finer geometry, fetched when it is first seen from close: height in view and distance from its centre, in cm. */
const CLOSE_UP = { file: 'head', region: 'region:head', height: 70, reach: 25 };
/** On this side the model has only a speck of these fibres, in the middle of the pupil: drawn when chosen. */
const STRAY = { id: 'zonular-fibres', side: 'L' };
type Corner = [number, number, number];
const middle = (a: Corner, b: Corner) => a.map((v, k) => (v + b[k]) / 2) as Corner;
/** Where the shader draws the fibres of the iris, the edge of the cornea and the dark of the eyeball. */
const EYE: Record<string, (min: Corner, max: Corner) => [number, number, number, number]> = {
  iris: (min, max) => [...middle(min, max), (max[0] - min[0]) / 2],
  cornea: (min, max) => [...middle(min, max), (max[0] - min[0]) / 2],
  retina: (min, max) => [...middle(min, max), -1],
};
export const WHOLE_BODY = { target: [0, 87, 0] as [number, number, number], yaw: 0, pitch: 0.02 };
const BODY_RADIUS = 89;
/** Least half width, in cm, shown around a part of an open organ, so that its place can still be told. */
const CLOSEST = 3.8;
/** Angle from which an organ is seen level, and the one from which a section cut across starts to be seen from above. */
const LEVEL = 0.08;
const ABOVE = 0.5;
const THEMES: Record<Theme, ViewerTheme> = {
  dark: { accent: '#46d6cf', inner: '#161c22', outer: '#0e1113', line: '#ffffff', fine: 0.045, main: 0.07, paper: false },
  light: { accent: '#14a8c0', inner: '#ffffff', outer: '#dde3e8', line: '#0f1720', fine: 0.06, main: 0.1, paper: true },
};

/** Smaller geometry for phones and machines with little memory. */
const lightweight = () => {
  const memory = (navigator as { deviceMemory?: number }).deviceMemory ?? 8;
  return memory <= 4 || (matchMedia('(pointer: coarse)').matches && Math.min(screen.width, screen.height) < 700);
};

/** Keeps the 3D view in step with the application state. */
export class Scene {
  readonly viewer: Viewer;
  private readonly unsubscribe: () => void;
  private prefetch = 0;
  private highlighted: string | null = null;
  /** Overlay of each part inside each organ, and of the nerves that reach it. */
  private readonly overlays: Record<string, (Overlay | null)[]>;
  /** Where the camera was before the organ was entered. */
  private before: Pose | null = null;
  /** The eye came down from above because what is cut across was put together again; it goes back up with the next cut. */
  private lowered = false;
  private asked = false;
  readonly light = lightweight();

  constructor(canvas: HTMLCanvasElement, private readonly atlas: Atlas, events: SceneEvents) {
    const { manifest } = atlas;
    const lod = this.light ? 4 : 3;
    const parts: PartGeometry[] = manifest.parts.map((row, i) => ({
      layer: manifest.layers[row[2]].id,
      range: row[lod],
      min: row[5],
      max: row[6],
      offset: row[7],
      axis: row[8],
      eye: EYE[row[0]]?.(row[5], row[6]),
      // Vessels and nerves, also those that show a section of their own.
      thin: THIN.includes(manifest.layers[row[2]].id) || row[11] === 1 || (row[11] === 2 && THIN.includes(atlas.parts[i].structure.layer!)),
      cut: row[11] ?? 0,
      level: row[12] ?? 0,
      inner: organOf(manifest.layers[row[2]].id) !== null,
    }));
    this.overlays = Object.fromEntries(Object.keys(INTERIORS).map((organ) => [organ, atlas.parts.map((p) => overlayOf(atlas, organ, p.structure))]));
    this.viewer = new Viewer(canvas, parts, ORDER, new URL('./assets/decoder.js', document.baseURI).href, {
      onHover: (part, x, y) => events.onHover(part === null ? null : { part, x, y }),
      onPick: (part) => events.onPick(part),
      onLayer: (id, state, loaded) => this.onLayer(id as LayerId, state, loaded),
      onFrame: (viewer) => {
        events.onFrame(viewer);
        this.approach();
      },
      onContextLost: events.onContextLost,
    });
    this.viewer.reducedMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (this.light) this.viewer.setQuality('balanced');
    const s = app.get();
    this.viewer.setTheme(THEMES[s.theme]);
    this.separate(s);
    this.section(s);
    this.apply(s, true);
    this.unsubscribe = app.subscribe((next, previous) => this.update(next, previous));
  }

  dispose() {
    this.unsubscribe();
    clearTimeout(this.prefetch);
    this.viewer.dispose();
  }

  // ----------------------------------------------------------------- camera

  /** Moves the camera once the panels have taken their new size, so the target lands in the free area. */
  private afterLayout(move: () => void) {
    nextFrame(() => {
      this.viewer.setInsets(measureInsets());
      move();
    });
  }

  home(duration = 900) {
    const { inside, cut } = app.get();
    if (inside) {
      const { axis, facing, tilt = LEVEL } = INTERIORS[inside];
      // Whole, what is cut across is seen from the front like the body.
      if (axis === 1 && !cut) this.look(this.assembly(), 0, LEVEL, 4, duration);
      else this.look(this.assembly(), facing, tilt, 4, duration);
      return;
    }
    const move = () => {
      const { explode, labels } = app.get();
      const radius = BODY_RADIUS * (1 + explode * 0.75);
      // Names need room on both sides of the body.
      const slender = labels ? 0.86 : 0.45;
      this.viewer.moveTo({ ...WHOLE_BODY, distance: this.viewer.camera.fitDistance(radius, 1.04, radius * (slender + (1 - slender) * explode)) }, duration);
    };
    if (duration) this.afterLayout(move);
    else move();
  }

  /** Turns to an absolute azimuth, keeping what is framed. */
  face(yaw: number) {
    const { inside } = app.get();
    this.lowered = false;
    // Framed from above, what is cut across would be out of the picture once seen level.
    if (inside && INTERIORS[inside].axis === 1) this.look(this.assembly(), yaw, LEVEL, 4, 800);
    else this.viewer.moveTo({ yaw, pitch: 0.02 }, 800);
  }

  /** Frames a selection from the side where most of it can be seen. */
  frame(target: string, duration = 950) {
    const s = app.get();
    if (s.inside) {
      this.frameWithin(target, s, duration);
      return;
    }
    let parts = this.sided(this.atlas.partsOf(target), s);
    if (!parts.length) {
      const anchor = s.details?.details[target]?.anchor;
      if (anchor) parts = this.atlas.partsOf(anchor);
    }
    parts = parts.filter((p) => this.sexVisible(p, s));
    if (!parts.length) return;
    // A small paired structure would be two specks far apart: the right one is enough to show it.
    const right = parts.filter((p) => this.atlas.parts[p].side !== 'L');
    if (!s.side && right.length && right.length < parts.length && this.viewer.boundsOf(right)!.radius < 0.35 * this.viewer.boundsOf(parts)!.radius) parts = right;
    // Names need room on both sides.
    const move = () => this.viewer.frame(parts, { yaw: this.bestYaw(parts), pitch: 0.06, minRadius: 2.2, reserve: s.labels ? 0.2 : 0, duration });
    if (duration) this.afterLayout(move);
    else move();
  }

  /** Keeps the whole open organ in view while its parts move apart or something is laid over it. */
  spread() {
    const { yaw, pitch } = this.viewer.camera.pose;
    this.look(this.assembly(), yaw, pitch, 4, 260);
  }

  /** What is drawn of the open organ and of what is laid over it. */
  private assembly(): number[] {
    const { inside, overlays } = app.get();
    return this.atlas.parts.flatMap((p, i) => {
      const overlay = this.overlays[inside!][i];
      return p.inside === inside && (!overlay || overlays.has(overlay)) ? [i] : [];
    });
  }

  /** Turns to a part of the open organ: to its side of the surface, or to the section for what the plane uncovers. */
  private frameWithin(target: string, s: AppState, duration: number) {
    const parts = (this.atlas.structures.get(target)?.inner ?? []).filter((p) => this.atlas.parts[p].inside === s.inside);
    if (target === s.inside || !parts.length) {
      this.home(duration);
      return;
    }
    const { axis, facing, tilt = LEVEL, walls } = INTERIORS[s.inside!];
    const across = axis === 1;
    const { yaw, pitch } = this.viewer.camera.pose;
    const enclosed = parts.every((p) => /^0+$/.test(this.atlas.parts[p].views)) || (s.cut > 0 && parts.some((p) => this.viewer.parts[p].cut === 2));
    if (across ? s.cut > 0 : enclosed) {
      const astray = across ? pitch < ABOVE : Math.cos(yaw - facing) < 0.4 || Math.abs(pitch) > 0.6;
      this.look(parts, astray ? facing : yaw, astray ? tilt : pitch, CLOSEST, duration);
      return;
    }
    const center = (ids: number[]) => this.viewer.boundsOf(ids)!.center;
    const [x, y, z] = normalize(sub(center(parts), center(innerOf(this.atlas, s.inside!, this.atlas.structures.get(walls)!))));
    this.look(parts, Math.atan2(x, z), across ? LEVEL : clamp(Math.asin(y), -0.9, 0.6), CLOSEST, duration);
  }

  /** Brings parts of the open organ close, filling the free area with their outline. */
  private look(parts: number[], yaw: number, pitch: number, least: number, duration: number) {
    const organ = app.get().inside!;
    const above = INTERIORS[organ].axis === 1 && pitch > ABOVE;
    const move = () => {
      const bounds = this.viewer.boundsOf(parts);
      // Every group may be switched off.
      if (!bounds) return;
      const { center, half } = bounds;
      const plane = above ? cutDepth(this.atlas, organ, app.get().cut) : null;
      // From above, the section is all there is to see of what is cut across.
      if (plane !== null) [center[1], half[1]] = [plane, 0];
      const across = Math.abs(Math.cos(yaw)) * half[0] + Math.abs(Math.sin(yaw)) * half[2];
      const radius = Math.max(across, half[1] * Math.cos(pitch) + half[2] * Math.abs(Math.sin(pitch)), least);
      this.viewer.moveTo({ target: center, yaw, pitch, distance: this.viewer.camera.fitDistance(radius, 1.24, Math.max(across, least), app.get().labels ? 0.2 : 0) }, duration);
    };
    if (duration) this.afterLayout(move);
    else move();
  }

  private bestYaw(parts: number[]): number {
    const sum = new Array<number>(8).fill(0);
    for (const p of parts) {
      const g = this.viewer.parts[p];
      const size = Math.hypot(g.max[0] - g.min[0], g.max[1] - g.min[1], g.max[2] - g.min[2]) ** 1.5;
      for (let k = 0; k < 8; k++) sum[k] += Number(this.atlas.parts[p].views[k]) * size;
    }
    // Anatomical views read better than oblique ones when both show about the same.
    const bias = [1.25, 0.95, 1, 0.95, 1.15, 0.95, 1, 0.95];
    let best = 0;
    for (let k = 1; k < 8; k++) if (sum[k] * bias[k] > sum[best] * bias[best]) best = k;
    if (sum[best] === 0) return 0;
    const angle = (best * Math.PI) / 4;
    return angle > Math.PI ? angle - 2 * Math.PI : angle;
  }

  // ------------------------------------------------------------------ state

  highlight(target: string | null) {
    if (target === this.highlighted) return;
    this.highlighted = target;
    this.viewer.setHighlight(target ? new Set(this.partsOf(target)) : null);
  }
  highlightPart(part: number | null) {
    this.highlighted = null;
    if (part === null) {
      this.viewer.setHighlight(null);
      return;
    }
    const p = this.atlas.parts[part];
    const unit = this.pickUnit(part);
    this.viewer.setHighlight(new Set(this.partsOf(unit).filter((i) => this.atlas.parts[i].side === p.side || p.side === 'M' || this.atlas.parts[i].side === 'M')));
  }

  /** Geometry of a target as it is drawn now. */
  private partsOf(target: string) {
    return app.get().inside ? this.atlas.innerOf(target) : this.atlas.partsOf(target);
  }

  /** Clicking selects the whole documented structure first; a second click goes down to its part. */
  pickUnit(part: number): string {
    const { structure } = this.atlas.parts[part];
    const { selection, inside } = app.get();
    const unit = this.atlas.unitOf(structure);
    // The whole may reach beyond what is explored from within, as the quadriceps does: choosing it would lead out.
    if (inside && !isWithin(this.atlas, inside, unit.id)) return structure.id;
    if (!selection || unit === structure) return unit.id;
    const line = this.atlas.lineage(structure);
    const at = line.findIndex((a) => a.id === selection);
    if (at < 0 || at < line.indexOf(unit)) return unit.id;
    const next = line.slice(at + 1).find((a) => a.composite || a.own.length);
    return (next ?? structure).id;
  }

  private update(s: AppState, prev: AppState) {
    if (s.theme !== prev.theme) this.viewer.setTheme(THEMES[s.theme]);
    if (s.explode !== prev.explode || s.inside !== prev.inside) this.separate(s);
    if (s.cut !== prev.cut || s.inside !== prev.inside) this.section(s);
    const keys: (keyof AppState)[] = ['selection', 'side', 'held', 'focus', 'layers', 'peel', 'hidden', 'opened', 'sex', 'details', 'inside', 'overlays'];
    if (keys.some((k) => s[k] !== prev[k]) || s.cut > 0 !== prev.cut > 0) this.apply(s, false);
    if (s.inside === prev.inside) {
      if (s.inside && INTERIORS[s.inside].axis === 1 && !s.cut !== !prev.cut && s.selection === prev.selection) this.follow(s.cut);
      return;
    }
    this.lowered = false;
    if (s.inside) {
      if (!prev.inside) this.before = { ...this.viewer.camera.pose };
      this.home(1300);
      return;
    }
    const { before } = this;
    this.before = null;
    if (before && s.selection === prev.outside?.selection) this.afterLayout(() => this.viewer.moveTo(before, 1000));
    else if (s.selection) this.frame(s.selection);
    else this.home();
  }

  /** Whole, what is cut across is seen level and at full length; the section, from above. */
  private follow(cut: number) {
    if (cut ? !this.lowered : this.viewer.camera.pose.pitch < ABOVE) return;
    this.lowered = !cut;
    this.home();
  }

  /** The control that moves the parts away acts on the body or, inside it, on the open organ alone. */
  private separate(s: AppState) {
    this.viewer.setExplode(s.inside ? 0 : s.explode, s.inside ? s.explode : 0);
  }

  /** Keeps the plane where its control is; at 0 it waits in front of the organ. */
  private section(s: AppState) {
    if (!s.inside) {
      this.viewer.setCut(null);
      return;
    }
    const clear = restOf(this.atlas, s.inside);
    this.viewer.setCut(cutDepth(this.atlas, s.inside, s.cut) ?? clear, clear, INTERIORS[s.inside]);
  }

  private sexVisible(p: number, s: AppState) {
    return this.atlas.shows(p, s.sex);
  }
  private sided(parts: number[], s: AppState) {
    if (!s.side) return parts;
    const kept = parts.filter((p) => this.atlas.parts[p].side === s.side || this.atlas.parts[p].side === 'M');
    return kept.length ? kept : parts;
  }

  /** Looks of the open organ: its parts solid, what surrounds it faint and the bones as a hint of where it lies. */
  private applyWithin(s: AppState, immediate: boolean) {
    const { atlas, viewer } = this;
    const organ = s.inside!;
    const { around, body, glass, layer, needs, side } = INTERIORS[organ];
    const chosen = new Set(s.selection && s.selection !== s.inside ? atlas.innerOf(s.selection) : []);
    const whole = s.cut === 0;
    // Until the open organ arrives, the one of the body stands in for it.
    const ready = viewer.isReady(layer);
    viewer.setAppearance((i, out: Appearance) => {
      const p = atlas.parts[i];
      const overlay = this.overlays[organ][i];
      if (p.inside !== organ && overlay !== 'nerves') {
        if (s.focus === 'isolate' || !this.sexVisible(i, s) || p.inside) return;
        if (!ready && (p.layer === body || overlay) && (!side || p.side === side)) out.opacity = 1;
        else out.opacity = around(p);
        return;
      }
      if (s.hidden.has(p.structure.id) || (overlay && !s.overlays.has(overlay))) return;
      const base = whole && viewer.parts[i].cut === 2 && glass(overlay, s.overlays) ? 0.45 : 1;
      if (chosen.has(i)) {
        out.opacity = 1;
        out.selected = 1;
      } else if (!chosen.size) out.opacity = base;
      else if (s.focus === 'isolate') out.opacity = 0;
      else if (s.focus === 'xray') {
        out.opacity = 0.24;
        out.dim = 0.5;
      } else {
        out.opacity = base;
        out.dim = 0.42;
      }
    }, immediate);
    this.request([layer, ...needs(s.overlays)]);
  }

  private apply(s: AppState, immediate: boolean) {
    this.viewer.within = !!s.inside;
    // With the female organs the skin is open where the model has only the male form.
    this.viewer.shell = s.sex === 'female' ? 'skin' : null;
    if (s.inside) {
      this.applyWithin(s, immediate);
      return;
    }
    const { atlas } = this;
    const target = s.selection;
    const area = target?.includes(':') ?? false;
    const chosen = new Set(target ? (area ? atlas.partsOf(target) : this.sided(atlas.partsOf(target), s)) : []);
    const twin = target && !area && s.side ? new Set(atlas.partsOf(target)) : chosen;
    // A structure the model lacks is located by a documented one nearby.
    const anchor = target && !area && !twin.size ? s.details?.details[target]?.anchor : undefined;
    const standIn = new Set(anchor ? atlas.partsOf(anchor) : []);
    const needed = new Map<LayerId, number>();
    const stage = STRATA.filter((x) => s.peel >= x.at).length;
    this.viewer.setAppearance((i, out: Appearance) => {
      const p = atlas.parts[i];
      const picked = chosen.has(i);
      if (!this.sexVisible(i, s)) return;
      const opened = p.inside ? s.opened.has(p.inside) : p.structure.opens && s.opened.has(p.structure.id);
      if (p.inside ? !opened : opened) return;
      const mode = s.layers[p.layer];
      const stray = p.structure.id === STRAY.id && p.side === STRAY.side;
      const base = stray || mode === 'off' || p.peel <= s.peel || s.hidden.has(p.structure.id) ? 0 : mode === 'ghost' ? 0.16 : CLEAR.has(p.structure.id) ? 0.43 : 1;
      const boneLike = p.layer === 'bone' || p.layer === 'joint';
      if (area) {
        if (picked) out.opacity = base;
        else out.opacity = s.focus === 'isolate' ? 0 : Math.min(base, boneLike ? 0.1 : 0.045);
      } else if (picked) {
        out.opacity = s.hidden.has(p.structure.id) ? 0 : s.held ? 1 : base;
        out.selected = 1;
      } else if (standIn.has(i)) out.opacity = 1;
      else if (!target) out.opacity = base;
      else if (s.focus === 'isolate') out.opacity = 0;
      else if (s.focus === 'xray') {
        const own = twin.has(i);
        out.opacity = own ? Math.max(base, 0.3) : base === 0 && boneLike && s.layers[p.layer] !== 'off' ? 0.14 : Math.min(base, boneLike ? 0.2 : 0.06);
        out.dim = 0.5;
      } else {
        out.opacity = base;
        out.dim = twin.has(i) ? 0 : 0.42;
      }
      if (out.opacity > 0.01) needed.set(p.layer, Math.max(needed.get(p.layer) ?? 0, picked ? 10 : out.opacity * (1 + Number(stage > 0))));
    }, immediate);
    this.request([...needed].sort((a, b) => b[1] - a[1]).map(([l]) => l));
  }

  // ---------------------------------------------------------------- loading

  private request(layers: LayerId[]) {
    const waiting = layers.filter((l) => !this.viewer.isReady(l));
    // Visible from outside first, so the body appears whole as early as possible.
    if (!app.get().inside) waiting.sort((a, b) => ORDER.indexOf(b) - ORDER.indexOf(a));
    for (const l of waiting) this.fetchLayer(l);
    clearTimeout(this.prefetch);
    if (!waiting.length && !this.light) this.prefetch = window.setTimeout(() => this.prefetchNext(), 1200);
  }
  private prefetchNext() {
    const next = ORDER.find((l) => !this.viewer.isReady(l));
    if (next) this.fetchLayer(next).then(() => (this.prefetch = window.setTimeout(() => this.prefetchNext(), 150)));
  }
  private fetchLayer(id: LayerId) {
    const { manifest } = this.atlas;
    const layer = manifest.layers.find((l) => l.id === id)!;
    const file = this.light ? layer.lo : layer.hi;
    return this.viewer.load({ id, url: `./models/${id}${this.light ? '.lo' : ''}.bin`, step: manifest.step, ...file }).catch(() => undefined);
  }
  /** Brings the finer geometry of what is seen from close. Without it, that of the layers stays. */
  private async approach() {
    const { inside, sceneReady, loading } = app.get();
    if (this.asked || this.light || inside || !sceneReady || Object.keys(loading).length) return;
    const { camera } = this.viewer;
    if (camera.unitsPerPixel * camera.height > CLOSE_UP.height) return;
    const { center } = this.viewer.boundsOf(this.atlas.partsOf(CLOSE_UP.region))!;
    if (Math.hypot(...sub(center, camera.pose.target)) > CLOSE_UP.reach) return;
    this.asked = true;
    try {
      const response = await fetch(`./models/${CLOSE_UP.file}.json`);
      if (!response.ok) return;
      const { parts, ...file } = (await response.json()) as DetailFile;
      const at = new Map(this.atlas.parts.map((p) => [`${p.structure.id}/${p.side}/${p.layer}`, p.index]));
      const ranges = new Map(parts.map(([id, side, layer, range]) => [at.get(`${id}/${side}/${layer}`)!, range]));
      await this.viewer.refine({ ...file, id: CLOSE_UP.file, url: `./models/${CLOSE_UP.file}.bin` }, ranges);
    } catch {
      // Only finer geometry is missing.
    }
  }
  private onLayer(id: LayerId, state: 'loading' | 'ready' | 'error', loaded: number) {
    const { loading, sceneReady } = app.get();
    const next = { ...loading };
    if (state === 'loading') next[id] = loaded;
    else delete next[id];
    app.set({ loading: next, sceneReady: sceneReady || (state === 'ready' && (id === 'bone' || organOf(id) !== null)) });
    if (state === 'ready' && organOf(id) !== null && organOf(id) === app.get().inside) this.apply(app.get(), false);
    if (state === 'ready' && !Object.keys(next).length && !this.light) {
      clearTimeout(this.prefetch);
      this.prefetch = window.setTimeout(() => this.prefetchNext(), 800);
    }
  }
}
