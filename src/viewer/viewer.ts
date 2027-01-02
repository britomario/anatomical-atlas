import { OrbitCamera, type Insets, type Pose } from './camera';
import type { DecodeMessage, DecodeRequest } from './decoder.worker';
import { createFramebuffer, createProgram, createTexture, type Program } from './gl';
import { Input } from './input';
import { CUT_FACE, hexToLinear, PALETTE_A, PALETTE_B } from './materials';
import { add, clamp, normalize, scale, smoothstep, sub, type Mat4, type Vec3 } from './math';
import { section, type Axis, type Solid } from './section';
import * as S from './shaders';

export interface LayerGeometry {
  id: string;
  url: string;
  bytes: number;
  verts: number;
  indices: number;
  origin: Vec3;
  step: number;
}
export interface PartGeometry {
  layer: string;
  /** vertex offset, vertex count, index offset, index count */
  range: [number, number, number, number];
  min: Vec3;
  max: Vec3;
  /** Displacement at full explosion. */
  offset: Vec3;
  /** Main axis, used to orient muscle fibres. */
  axis: Vec3;
  /** Iris, cornea and retina: centre and radius, negative for the retina. Takes the place of the main axis. */
  eye?: [number, number, number, number];
  /** Thin structures (nerves, vessels) get a wider hit area. */
  thin: boolean;
  /** What the cutting plane does: 0 nothing, 1 cuts it open, 2 cuts it and shows the solid section. */
  cut: 0 | 1 | 2;
  /** Place of its section among those it runs into: the highest covers the others. */
  level: number;
  /** Belongs to an organ explored from within, which comes apart on its own. */
  inner: boolean;
}
export interface Appearance {
  opacity: number;
  hover: number;
  selected: number;
  dim: number;
}
export interface ViewerEvents {
  onHover(part: number | null, x: number, y: number): void;
  onPick(part: number | null, additive: boolean): void;
  onLayer(id: string, state: 'loading' | 'ready' | 'error', loaded: number): void;
  onFrame(viewer: Viewer): void;
  onContextLost(): void;
}
/** What the plane cuts: the layer whose solids get a section, and the coordinate along which it moves. */
export interface Cutter { layer: string; axis: Axis }
export type Quality = 'high' | 'balanced' | 'low';
export interface ViewerTheme {
  accent: string;
  /** Background behind the body and at the edges. */
  inner: string;
  outer: string;
  /** Colour of the ruled lines, with the strength of the fine and of the main ones. */
  line: string;
  fine: number;
  main: number;
  /** Light background: shapes get a contour instead of a rim of light. */
  paper: boolean;
}

/** Runs of indices to draw: of the layer itself and of its parts that have a finer geometry. */
interface Runs { own: number[]; fine: number[] }
type Look = 'opaque' | 'ghost' | 'mask';
interface LoadedLayer extends LayerGeometry {
  vao: WebGLVertexArrayObject;
  buffers: WebGLBuffer[];
  parts: number[];
  /** Start and count of the indices of each part. */
  ranges: Map<number, [number, number]>;
  inner: boolean;
  runs: Record<Look, Runs>;
}
/** Finer geometry of some parts of the body, whatever their layer, drawn instead of the one they have there. */
interface Detail extends LayerGeometry {
  vao: WebGLVertexArrayObject;
  ranges: Map<number, [number, number]>;
}
type PartPrograms = Record<'surface' | 'depth' | 'pick' | 'mask', Program>;

/** Runs before the next frame, or soon in a tab that is hidden and gets no frames. Returns how to call it off. */
export function nextFrame(run: (now: number) => void): () => void {
  if (document.hidden) {
    const id = setTimeout(() => run(performance.now()), 30);
    return () => clearTimeout(id);
  }
  const id = requestAnimationFrame(run);
  return () => cancelAnimationFrame(id);
}

const noRuns = (): Record<Look, Runs> => ({ opaque: { own: [], fine: [] }, ghost: { own: [], fine: [] }, mask: { own: [], fine: [] } });
const drawn = (l: LoadedLayer, look: Look) => l.runs[look].own.length + l.runs[look].fine.length > 0;

const TEX_W = 64;
const PICK_SIZE = 25;
const MSAA = 4;
/** Time constant, in ms, with which looks and positions follow what is asked. */
const EASE = 90;
/** Name of the layer made on the fly with the faces of the section. */
const SECTION = 'section';
/** Steps of the depth buffer by which the faces of a section seen from above stand before the walls below them, which then are almost in line with the eye. */
const LIFT = 700;

export class Viewer {
  readonly camera = new OrbitCamera();
  private gl: WebGL2RenderingContext;
  private input: Input;
  private worker: Worker;
  private layers = new Map<string, LoadedLayer>();
  private pending = new Map<string, Promise<void>>();
  private jobs = new Map<number, { layer: LayerGeometry; detail?: Detail['ranges']; resolve(): void; reject(e: Error): void }>();
  private jobId = 0;
  private detail: Detail | null = null;

  private programs: PartPrograms & Record<'ao' | 'aoApply' | 'composite', Program>;
  /** The programs that draw structures, with the cutting plane; made the first time it is used. */
  private cutters: PartPrograms | null = null;
  private texState: WebGLTexture;
  private texOffset: WebGLTexture;
  private texAxis: WebGLTexture;
  private pickFbo: WebGLFramebuffer;
  private surveyTarget: { fbo: WebGLFramebuffer; w: number; h: number; textures: WebGLTexture[] } | null = null;
  private emptyVao: WebGLVertexArrayObject;
  private targets: {
    msaa: WebGLFramebuffer; color: WebGLFramebuffer; depth: WebGLFramebuffer; mask: WebGLFramebuffer; ao: WebGLFramebuffer;
    texColor: WebGLTexture; texDepth: WebGLTexture; texMask: WebGLTexture; texAo: WebGLTexture; buffers: WebGLRenderbuffer[]; aoW: number; aoH: number;
  } | null = null;

  private target: Float32Array;
  private current: Float32Array;
  private stateBytes: Uint8Array;
  private dirtyState = true;
  private explodeTarget = 0;
  private explodeNow = 0;
  private innerTarget = 0;
  private innerNow = 0;
  /** Position of the cutting plane, null when nothing is cut. */
  private cut: { now: number; target: number; pace: number } | null = null;
  private cutter: Cutter = { layer: '', axis: 2 };
  /** The same depth between two steps of the layer it cuts, so that it touches no vertex. */
  private plane = 0;
  /** Solids of each layer that the plane may open, kept to draw their section. */
  private solids = new Map<string, { layer: LayerGeometry; vertices: ArrayBuffer; indices: Uint32Array; parts: Solid[]; drawn: number | null }>();
  /** An organ is being explored from within: a click reaches what is solid behind glass, and a selection is marked only where it is seen. */
  within = false;
  /** A layer drawn only from outside, so that an opening in it does not show the far side of it. */
  shell: string | null = null;
  private pixelWidth = 0;
  private pixelHeight = 0;
  private dpr = 1;
  private needsRender = true;
  /** Calls off the frame that was asked for. */
  private cancel: (() => void) | null = null;
  private last = 0;
  private slow = 0;
  private hoverPoint: { x: number; y: number } | null = null;
  private hovered: number | null = null;
  private quality: Quality = 'high';
  private readonly observer: ResizeObserver;
  private accent: Vec3 = [0.1, 0.8, 0.8];
  private accentDisplay: Vec3 = [0.4, 0.9, 0.9];
  private bgInner: Vec3 = [0.1, 0.1, 0.12];
  private bgOuter: Vec3 = [0.03, 0.03, 0.04];
  private line: Vec3 = [1, 1, 1];
  private rules: [number, number] = [0, 0];
  private paper = false;
  reducedMotion = false;

  constructor(private canvas: HTMLCanvasElement, readonly parts: PartGeometry[], private order: string[], workerUrl: string, private events: ViewerEvents) {
    const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, depth: false, powerPreference: 'high-performance' });
    if (!gl) throw new Error('webgl2');
    this.gl = gl;
    const n = parts.length;
    const h = Math.ceil(n / TEX_W);
    this.target = new Float32Array(n * 4);
    this.current = new Float32Array(n * 4);
    this.stateBytes = new Uint8Array(TEX_W * h * 4);
    this.texState = createTexture(gl, gl.RGBA8, TEX_W, h, gl.NEAREST);
    this.texOffset = this.vectorTexture(parts.map((p) => [...p.offset, p.cut + p.level / 64]), h);
    this.texAxis = this.vectorTexture(parts.map((p) => p.eye ?? p.axis), h);
    this.programs = {
      ...this.partPrograms((source) => source),
      ao: createProgram(gl, S.FULLSCREEN_VS, S.AO_FS),
      aoApply: createProgram(gl, S.FULLSCREEN_VS, S.AO_APPLY_FS),
      composite: createProgram(gl, S.FULLSCREEN_VS, S.COMPOSITE_FS),
    };
    this.pickFbo = createFramebuffer(gl, createTexture(gl, gl.RGBA8, PICK_SIZE, PICK_SIZE, gl.NEAREST), createTexture(gl, gl.DEPTH_COMPONENT24, PICK_SIZE, PICK_SIZE, gl.NEAREST));
    this.emptyVao = gl.createVertexArray()!;
    this.worker = new Worker(workerUrl, { type: 'module' });
    this.worker.onmessage = (e: MessageEvent<DecodeMessage>) => this.onDecoded(e.data);
    this.input = new Input(canvas, this.camera, {
      onChange: () => this.invalidate(),
      onHover: (x, y) => {
        this.hoverPoint = { x, y };
        this.invalidate(false);
      },
      onLeave: () => {
        this.hoverPoint = null;
        this.setHovered(null, 0, 0);
      },
      onTap: (x, y, touch, additive) => this.events.onPick(this.pick(x, y, touch), additive),
    });
    canvas.addEventListener('webglcontextlost', this.contextLost);
    document.addEventListener('visibilitychange', this.reschedule);
    this.observer = new ResizeObserver(() => this.resize());
    this.observer.observe(canvas);
    this.resize();
  }

  // ---------------------------------------------------------------- public API

  setTheme({ accent, inner, outer, line, fine, main, paper }: ViewerTheme) {
    const display = (hex: string) => hexToLinear(hex).map((c) => c ** (1 / 2.2)) as Vec3;
    this.accent = hexToLinear(accent);
    this.accentDisplay = display(accent);
    this.bgInner = display(inner);
    this.bgOuter = display(outer);
    this.line = display(line);
    this.rules = [fine, main];
    this.paper = paper;
    this.invalidate();
  }

  setQuality(q: Quality) {
    this.quality = q;
    this.pixelWidth = 0;
    this.resize();
  }

  /** Computes the target look of every structure; changes are eased over a few frames. */
  setAppearance(resolve: (part: number, out: Appearance) => void, immediate = false) {
    const a: Appearance = { opacity: 0, hover: 0, selected: 0, dim: 0 };
    for (let i = 0; i < this.parts.length; i++) {
      a.opacity = a.selected = a.dim = 0;
      resolve(i, a);
      this.target[i * 4] = a.opacity;
      this.target[i * 4 + 2] = a.selected;
      this.target[i * 4 + 3] = a.dim;
    }
    if (immediate || this.reducedMotion) this.current.set(this.target);
    this.dirtyState = true;
    this.invalidate();
  }

  setHighlight(parts: ReadonlySet<number> | null) {
    for (let i = 0; i < this.parts.length; i++) this.target[i * 4 + 1] = parts?.has(i) ? 1 : 0;
    this.dirtyState = true;
    this.invalidate();
  }

  /** Moves the parts away from each other: those of the body and those of an organ explored from within. */
  setExplode(body: number, inner = 0) {
    this.explodeTarget = body;
    this.innerTarget = inner;
    if (this.reducedMotion) [this.explodeNow, this.innerNow] = [body, inner];
    this.invalidate();
  }

  /** Places the plane that cuts what is marked for it. When it was not there it comes slowly from `from`. */
  setCut(target: number | null, from = target, cutter = this.cutter) {
    if (cutter.layer !== this.cutter.layer) {
      this.cut = null;
      this.drawSection();
      this.cutter = cutter;
    }
    if (target !== null && this.cut) this.camera.lift((target - this.cut.target) * this.share());
    if (target === null) this.cut = null;
    else this.cut = { now: this.reducedMotion ? target : (this.cut?.now ?? from!), target, pace: this.cut ? EASE : 420 };
    if (this.cut) this.cutters ??= this.partPrograms(S.withCut);
    this.keepUp();
    this.drawSection();
    this.invalidate();
  }

  /** How much the eye goes with a plane that moves up and down: all the way when it looks from above, so that the section keeps its size and place. */
  private share = () => (this.cutter.axis === 1 ? smoothstep(0.35, 0.9, this.camera.pose.pitch) : 0);
  private keepUp() {
    this.camera.lag = this.cut ? (this.cut.now - this.cut.target) * this.share() : 0;
  }

  setInsets(i: Insets, animate = true) {
    this.camera.setInsets(i, animate && !this.reducedMotion);
    this.invalidate();
  }

  moveTo(pose: Partial<Pose>, duration = 900) {
    this.camera.moveTo(pose, this.reducedMotion ? 0 : duration);
    this.invalidate();
  }

  zoomBy(factor: number) {
    const { distance } = this.camera.pose;
    this.moveTo({ distance: distance * factor }, 260);
  }

  boundsOf(ids: Iterable<number>): { center: Vec3; half: Vec3; radius: number } | null {
    let min: Vec3 = [Infinity, Infinity, Infinity];
    let max: Vec3 = [-Infinity, -Infinity, -Infinity];
    for (const id of ids) {
      const p = this.parts[id];
      const o = scale(p.offset, p.inner ? this.innerTarget : this.explodeTarget);
      min = min.map((v, k) => Math.min(v, p.min[k] + o[k])) as Vec3;
      max = max.map((v, k) => Math.max(v, p.max[k] + o[k])) as Vec3;
    }
    if (min[0] === Infinity) return null;
    const half = scale(sub(max, min), 0.5);
    return { center: scale(add(min, max), 0.5), half, radius: Math.max(1, Math.hypot(...half)) };
  }

  frame(ids: Iterable<number>, options: { yaw?: number; pitch?: number; minRadius?: number; reserve?: number; duration?: number } = {}) {
    const b = this.boundsOf(ids);
    if (!b) return;
    const yaw = options.yaw ?? this.camera.pose.yaw;
    const c = Math.abs(Math.cos(yaw));
    const s = Math.abs(Math.sin(yaw));
    const least = options.minRadius ?? 4;
    // What is closer to the eye looks larger, hence the share of the depth.
    const halfWidth = Math.max(b.half[0] * c + b.half[2] * s + 0.2 * (b.half[0] * s + b.half[2] * c), least);
    this.moveTo(
      {
        target: b.center,
        distance: this.camera.fitDistance(Math.max(b.radius, least), undefined, halfWidth, options.reserve),
        yaw,
        pitch: options.pitch ?? this.camera.pose.pitch,
      },
      options.duration,
    );
  }

  /** Screen position (CSS pixels) of a structure's centre. */
  project(id: number): { x: number; y: number } {
    const p = this.parts[id];
    const c = add(scale(add(p.min, p.max), 0.5), scale(p.offset, p.inner ? this.innerNow : this.explodeNow));
    const m = this.camera.viewProjection();
    const w = m[3] * c[0] + m[7] * c[1] + m[11] * c[2] + m[15];
    const x = (m[0] * c[0] + m[4] * c[1] + m[8] * c[2] + m[12]) / w;
    const y = (m[1] * c[0] + m[5] * c[1] + m[9] * c[2] + m[13]) / w;
    return { x: (x * 0.5 + 0.5) * this.camera.width, y: (0.5 - y * 0.5) * this.camera.height };
  }

  load(layer: LayerGeometry): Promise<void> {
    const known = this.pending.get(layer.id);
    if (known) return known;
    const id = ++this.jobId;
    const ranges: number[] = [];
    this.parts.forEach((p, i) => p.layer === layer.id && ranges.push(p.range[0], p.range[1], i));
    this.events.onLayer(layer.id, 'loading', 0);
    const job = new Promise<void>((resolve, reject) => this.jobs.set(id, { layer, resolve, reject }));
    this.pending.set(layer.id, job);
    this.decode(id, layer, ranges);
    return job;
  }

  /** Brings the finer geometry of some parts, which keep their place, their look and their layer. */
  refine(layer: LayerGeometry, parts: Map<number, PartGeometry['range']>): Promise<void> {
    const id = ++this.jobId;
    const detail = new Map([...parts].map(([part, r]): [number, [number, number]] => [part, [r[2], r[3]]]));
    const job = new Promise<void>((resolve, reject) => this.jobs.set(id, { layer, detail, resolve, reject }));
    this.decode(id, layer, [...parts].flatMap(([part, r]) => [r[0], r[1], part]));
    return job;
  }

  private decode(id: number, layer: LayerGeometry, ranges: number[]) {
    const request: DecodeRequest = { id, url: new URL(layer.url, document.baseURI).href, bytes: layer.bytes, ranges: new Uint32Array(ranges) };
    this.worker.postMessage(request, [request.ranges.buffer]);
  }

  isReady = (layer: string) => this.layers.has(layer);

  private contextLost = (e: Event) => {
    e.preventDefault();
    this.cancel?.();
    this.events.onContextLost();
  };

  dispose() {
    this.canvas.removeEventListener('webglcontextlost', this.contextLost);
    document.removeEventListener('visibilitychange', this.reschedule);
    this.cancel?.();
    this.observer.disconnect();
    this.input.dispose();
    this.worker.terminate();
    this.gl.getExtension('WEBGL_lose_context')?.loseContext();
  }

  invalidate(draw = true) {
    if (draw) this.needsRender = true;
    this.cancel ??= nextFrame(this.tick);
  }

  /** A frame asked for while visible never comes once the tab is hidden, and the other way round. */
  private reschedule = () => {
    if (!this.cancel) return;
    this.cancel();
    this.cancel = nextFrame(this.tick);
  };

  // ---------------------------------------------------------------- internals

  private partPrograms(variant: (source: string) => string): PartPrograms {
    const make = (vs: string, fs: string) => createProgram(this.gl, variant(vs), variant(fs));
    return {
      surface: make(S.SURFACE_VS, S.SURFACE_FS),
      depth: make(S.SURFACE_VS, S.DEPTH_FS),
      pick: make(S.PICK_VS, S.PICK_FS),
      mask: make(S.MASK_VS, S.MASK_FS),
    };
  }

  private vectorTexture(vectors: number[][], h: number) {
    const gl = this.gl;
    const data = new Float32Array(TEX_W * h * 4);
    vectors.forEach((v, i) => data.set(v, i * 4));
    const t = createTexture(gl, gl.RGBA32F, TEX_W, h, gl.NEAREST);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, TEX_W, h, gl.RGBA, gl.FLOAT, data);
    return t;
  }

  private onDecoded(m: DecodeMessage) {
    const job = this.jobs.get(m.id);
    if (!job) return;
    const { layer, detail } = job;
    if (detail) {
      if (m.type === 'progress') return;
      this.jobs.delete(m.id);
      if (m.type === 'error') {
        job.reject(new Error(m.message));
        return;
      }
      this.detail = { ...layer, vao: this.upload(m.vertices, m.indices).vao, ranges: detail };
      this.dirtyState = true;
      job.resolve();
      this.invalidate();
      return;
    }
    if (m.type === 'progress') {
      this.events.onLayer(layer.id, 'loading', m.loaded);
      return;
    }
    this.jobs.delete(m.id);
    if (m.type === 'error') {
      this.pending.delete(layer.id);
      this.events.onLayer(layer.id, 'error', 0);
      job.reject(new Error(m.message));
      return;
    }
    const parts = this.parts.flatMap((p, i) => (p.layer === layer.id ? [i] : [])).sort((a, b) => this.parts[a].range[2] - this.parts[b].range[2]);
    const ranges = new Map(parts.map((id): [number, [number, number]] => [id, [this.parts[id].range[2], this.parts[id].range[3]]]));
    this.layers.set(layer.id, { ...layer, ...this.upload(m.vertices, m.indices), parts, ranges, inner: this.parts[parts[0]].inner, runs: noRuns() });
    const solid = parts.filter((id) => this.parts[id].cut === 2);
    if (solid.length) {
      // The higher faces go last: from afar the depth buffer takes them for level with those they cover.
      const order = solid.map((id) => this.solid(id, m)).sort((a, b) => a.level - b.level);
      this.solids.set(layer.id, { layer, vertices: m.vertices, indices: m.indices, parts: order, drawn: null });
      this.drawSection();
    }
    // Fade the new layer in instead of popping.
    if (!this.reducedMotion) for (const i of parts) this.current[i * 4] = 0;
    this.dirtyState = true;
    this.events.onLayer(layer.id, 'ready', layer.bytes);
    job.resolve();
    this.invalidate();
  }

  private upload(vertices: ArrayBuffer, indices: Uint32Array<ArrayBuffer>) {
    const gl = this.gl;
    const vao = gl.createVertexArray()!;
    const buffers = [gl.createBuffer()!, gl.createBuffer()!];
    gl.bindVertexArray(vao);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffers[0]);
    gl.bufferData(gl.ARRAY_BUFFER, vertices, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, buffers[1]);
    gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, indices, gl.STATIC_DRAW);
    for (let i = 0; i < 4; i++) gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(0, 3, gl.UNSIGNED_SHORT, false, 12, 0);
    gl.vertexAttribIPointer(1, 1, gl.UNSIGNED_SHORT, 12, 6);
    gl.vertexAttribPointer(2, 2, gl.BYTE, true, 12, 8);
    gl.vertexAttribIPointer(3, 2, gl.UNSIGNED_BYTE, 12, 10);
    gl.bindVertexArray(null);
    return { vao, buffers };
  }

  private solid(id: number, { vertices, indices }: { vertices: ArrayBuffer; indices: Uint32Array }): Solid {
    const [, , start, count] = this.parts[id].range;
    return { id, start, count, level: this.parts[id].level, material: CUT_FACE[new Uint8Array(vertices)[indices[start] * 12 + 10]] };
  }

  /** Closes the solids opened by the cutting plane with the faces of their section. */
  private drawSection() {
    const { axis } = this.cutter;
    const solids = this.solids.get(this.cutter.layer);
    if (!solids) return;
    const { layer } = solids;
    const plane = this.cut && Math.floor((this.cut.now - layer.origin[axis]) / layer.step) + 0.5;
    if (plane === solids.drawn) return;
    solids.drawn = plane;
    this.plane = layer.origin[axis] + (plane ?? 0) * layer.step;
    const old = this.layers.get(SECTION);
    if (old) {
      this.gl.deleteVertexArray(old.vao);
      for (const b of old.buffers) this.gl.deleteBuffer(b);
      this.layers.delete(SECTION);
    }
    if (plane === null) return;
    const s = section(solids.vertices, solids.indices, solids.parts, plane, axis);
    this.layers.set(SECTION, {
      ...layer, id: SECTION, indices: s.indices.length, ...this.upload(s.vertices, s.indices), parts: [...s.ranges.keys()], ranges: s.ranges, inner: true,
      runs: noRuns(),
    });
    this.dirtyState = true;
  }

  private resize() {
    const w = this.canvas.clientWidth;
    const h = this.canvas.clientHeight;
    if (!w || !h) return;
    const cap = this.quality === 'high' ? 2 : this.quality === 'balanced' ? 1.5 : 1;
    this.dpr = Math.min(window.devicePixelRatio || 1, cap);
    const pw = Math.round(w * this.dpr);
    const ph = Math.round(h * this.dpr);
    this.camera.width = w;
    this.camera.height = h;
    if (pw === this.pixelWidth && ph === this.pixelHeight) return;
    this.pixelWidth = this.canvas.width = pw;
    this.pixelHeight = this.canvas.height = ph;
    this.createTargets(pw, ph);
    this.needsRender = true;
    // Draw synchronously: resizing clears the canvas and would otherwise flash.
    this.render();
    this.invalidate();
  }

  private createTargets(w: number, h: number) {
    const gl = this.gl;
    if (this.targets) {
      const t = this.targets;
      for (const f of [t.msaa, t.color, t.depth, t.mask, t.ao]) gl.deleteFramebuffer(f);
      for (const x of [t.texColor, t.texDepth, t.texMask, t.texAo]) gl.deleteTexture(x);
      for (const b of t.buffers) gl.deleteRenderbuffer(b);
    }
    const samples = this.quality === 'low' ? 2 : Math.min(MSAA, gl.getParameter(gl.MAX_SAMPLES) as number);
    const msaa = gl.createFramebuffer()!;
    gl.bindFramebuffer(gl.FRAMEBUFFER, msaa);
    const buffers = ([[gl.RGBA8, gl.COLOR_ATTACHMENT0], [gl.DEPTH_COMPONENT24, gl.DEPTH_ATTACHMENT]] as const).map(([format, slot]) => {
      const b = gl.createRenderbuffer()!;
      gl.bindRenderbuffer(gl.RENDERBUFFER, b);
      gl.renderbufferStorageMultisample(gl.RENDERBUFFER, samples, format, w, h);
      gl.framebufferRenderbuffer(gl.FRAMEBUFFER, slot, gl.RENDERBUFFER, b);
      return b;
    });
    const texColor = createTexture(gl, gl.RGBA8, w, h, gl.LINEAR);
    const texDepth = createTexture(gl, gl.DEPTH_COMPONENT24, w, h, gl.NEAREST);
    const texMask = createTexture(gl, gl.RG8, w, h, gl.LINEAR);
    const aoW = Math.max(1, w >> 1);
    const aoH = Math.max(1, h >> 1);
    const texAo = createTexture(gl, gl.RGBA8, aoW, aoH, gl.LINEAR);
    this.targets = {
      msaa, buffers, texColor, texDepth, texMask, texAo, aoW, aoH,
      color: createFramebuffer(gl, texColor, null),
      depth: createFramebuffer(gl, null, texDepth),
      mask: createFramebuffer(gl, texMask, texDepth),
      ao: createFramebuffer(gl, texAo, null),
    };
  }

  private tick = (now: number) => {
    this.cancel = null;
    // Real time, however few frames the browser grants, so that a movement always ends when it should.
    const dt = Math.min(1000, now - (this.last || now - 16));
    this.last = now;
    let active = this.camera.update(dt, this.input.dragging);
    const k = 1 - Math.exp(-dt / EASE);
    const follow = (now: number, target: number, share = k) => {
      if (Math.abs(target - now) < 1e-3) return target;
      active = true;
      return now + (target - now) * share;
    };
    this.explodeNow = follow(this.explodeNow, this.explodeTarget);
    this.innerNow = follow(this.innerNow, this.innerTarget);
    if (this.cut) {
      this.cut.now = follow(this.cut.now, this.cut.target, 1 - Math.exp(-dt / this.cut.pace));
      this.keepUp();
      this.drawSection();
    }
    if (this.dirtyState) active = this.advanceState(k) || active;
    if (active || this.needsRender) {
      this.render();
      this.adapt(dt, active);
      this.events.onFrame(this);
    }
    if (this.hoverPoint && !this.input.dragging) {
      const { x, y } = this.hoverPoint;
      this.hoverPoint = null;
      this.setHovered(this.pick(x, y, false), x, y);
    }
    if (active || this.dirtyState) this.invalidate();
    else if (!this.cancel) this.last = 0;
  };

  /** Drops the resolution on devices that cannot keep up; a window in the background is slow for another reason. */
  private adapt(dt: number, active: boolean) {
    if (!active || !document.hasFocus()) return;
    this.slow = dt > 34 ? this.slow + 1 : Math.max(0, this.slow - 0.5);
    if (this.slow > 40 && this.quality !== 'low') {
      this.slow = 0;
      this.setQuality(this.quality === 'high' ? 'balanced' : 'low');
    }
  }

  private setHovered(part: number | null, x: number, y: number) {
    if (part === null && this.hovered === null) return;
    this.hovered = part;
    this.events.onHover(part, x, y);
  }

  private advanceState(k: number): boolean {
    const { target, current, stateBytes } = this;
    let moving = false;
    for (let i = 0; i < current.length; i++) {
      const d = target[i] - current[i];
      if (d !== 0) {
        if (Math.abs(d) < 0.006) current[i] = target[i];
        else {
          current[i] += d * k;
          moving = true;
        }
      }
      stateBytes[i] = Math.round(clamp(current[i], 0, 1) * 255);
    }
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.texState);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, 0, 0, TEX_W, stateBytes.length / 4 / TEX_W, gl.RGBA, gl.UNSIGNED_BYTE, stateBytes);
    for (const layer of this.layers.values()) {
      layer.runs.opaque = this.runs(layer, (p) => stateBytes[p] >= 254);
      layer.runs.ghost = this.runs(layer, (p) => stateBytes[p] > 1 && stateBytes[p] < 254);
      layer.runs.mask = this.runs(layer, (p) => stateBytes[p + 2] > 12 && stateBytes[p] > 1);
    }
    this.dirtyState = moving;
    return true;
  }

  private runs(layer: LoadedLayer, test: (offset: number) => boolean): Runs {
    // An organ explored from within is shown as it always was, among the geometry of the layers.
    const fine = this.within || layer.id === SECTION ? undefined : this.detail?.ranges;
    return { own: this.merge(layer.parts, layer.ranges, test, fine), fine: fine ? this.merge(layer.parts.filter((id) => fine.has(id)), fine, test) : [] };
  }

  /** Merges consecutive matching structures into [start, count] index runs, leaving out those drawn elsewhere. */
  private merge(parts: number[], ranges: Map<number, [number, number]>, test: (offset: number) => boolean, elsewhere?: Map<number, unknown>): number[] {
    const collect = (bridge: boolean) => {
      const out: number[] = [];
      let end = -1;
      for (const id of parts) {
        if (elsewhere?.has(id)) {
          end = -1;
          continue;
        }
        if (!test(id * 4)) continue;
        const [start, count] = ranges.get(id)!;
        if (end >= 0 && (bridge || start === end)) out[out.length - 1] = start + count - out[out.length - 2];
        else out.push(start, count);
        end = start + count;
      }
      return out;
    };
    const out = collect(false);
    // Past this many draw calls it is cheaper to draw what lies between them too and cull it in the vertex shader.
    return out.length > 96 ? collect(true) : out;
  }

  private bindPart(p: Program, viewProj: Mat4) {
    const gl = this.gl;
    gl.useProgram(p.handle);
    gl.uniformMatrix4fv(p.u.uViewProj, false, viewProj);
    if (this.cut) {
      gl.uniform3f(p.u.uAcross, Number(this.cutter.axis === 0), Number(this.cutter.axis === 1), Number(this.cutter.axis === 2));
    }
    gl.uniform1i(p.u.uState, 0);
    gl.uniform1i(p.u.uOffset, 1);
    this.texture(0, this.texState);
    this.texture(1, this.texOffset);
  }

  private texture(unit: number, t: WebGLTexture) {
    this.gl.activeTexture(this.gl.TEXTURE0 + unit);
    this.gl.bindTexture(this.gl.TEXTURE_2D, t);
  }

  private drawLayer(p: Program, layer: LoadedLayer, runs: Runs) {
    const gl = this.gl;
    if (this.detail && runs.fine.length) this.drawRuns(p, this.detail, this.explodeNow, runs.fine);
    if (!runs.own.length) return;
    // The faces of the section stand at the plane or a hair before it: they are not cut themselves.
    if (this.cut) gl.uniform1f(p.u.uCut, this.plane + Number(layer.id === SECTION));
    if (layer.id === this.shell) gl.enable(gl.CULL_FACE);
    const lift = layer.id === SECTION && this.cutter.axis === 1;
    if (lift) {
      gl.enable(gl.POLYGON_OFFSET_FILL);
      gl.polygonOffset(0, -LIFT);
    }
    this.drawRuns(p, layer, layer.inner ? this.innerNow : this.explodeNow, runs.own);
    gl.disable(gl.CULL_FACE);
    if (lift) gl.disable(gl.POLYGON_OFFSET_FILL);
  }

  private drawRuns(p: Program, { origin, step, vao }: LoadedLayer | Detail, explode: number, runs: number[]) {
    const gl = this.gl;
    gl.uniform3fv(p.u.uOrigin, origin);
    gl.uniform1f(p.u.uStep, step);
    gl.uniform1f(p.u.uExplode, explode);
    gl.bindVertexArray(vao);
    for (let i = 0; i < runs.length; i += 2) gl.drawElements(gl.TRIANGLES, runs[i + 1], gl.UNSIGNED_INT, runs[i] * 4);
  }

  private quad() {
    this.gl.bindVertexArray(this.emptyVao);
    this.gl.drawArrays(this.gl.TRIANGLES, 0, 3);
  }

  private render() {
    const t = this.targets;
    if (!t) return;
    this.needsRender = false;
    const gl = this.gl;
    const w = this.pixelWidth;
    const h = this.pixelHeight;
    const vp = this.camera.viewProjection();
    const layers = [...this.order, SECTION].flatMap((id) => this.layers.get(id) ?? []);
    const { surface, depth, mask } = this.cut ? this.cutters! : this.programs;

    gl.bindFramebuffer(gl.FRAMEBUFFER, t.msaa);
    gl.viewport(0, 0, w, h);
    gl.colorMask(true, true, true, true);
    gl.depthMask(true);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.disable(gl.BLEND);
    gl.disable(gl.CULL_FACE);

    const setupSurface = () => {
      this.bindPart(surface, vp);
      const { right, up, forward } = this.camera.basis();
      const dir = (r: number, u: number, f: number) => normalize(add(add(scale(right, r), scale(up, u)), scale(forward, f)));
      gl.uniform3fv(surface.u.uEye, this.camera.eye);
      gl.uniform3fv(surface.u.uKey, dir(-0.52, 0.62, -0.72));
      gl.uniform3fv(surface.u.uFill, dir(0.85, -0.1, -0.35));
      gl.uniform4fv(surface.u.uPalA, PALETTE_A);
      gl.uniform2fv(surface.u.uPalB, PALETTE_B);
      gl.uniform3fv(surface.u.uAccent, this.accent);
      gl.uniform1f(surface.u.uDetail, this.camera.unitsPerPixel / this.dpr);
      gl.uniform1f(surface.u.uPaper, Number(this.paper));
      gl.uniform1i(surface.u.uAxis, 2);
      this.texture(2, this.texAxis);
    };
    setupSurface();
    gl.uniform1i(surface.u.uPass, 0);
    for (let i = layers.length - 1; i >= 0; i--) this.drawLayer(surface, layers[i], layers[i].runs.opaque);

    const hasMask = layers.some((l) => drawn(l, 'mask'));
    const useAo = this.quality !== 'low';
    if (useAo || hasMask) {
      gl.bindFramebuffer(gl.READ_FRAMEBUFFER, t.msaa);
      gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, t.depth);
      gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.DEPTH_BUFFER_BIT, gl.NEAREST);
    }
    if (useAo) this.ambientOcclusion(t);

    if (layers.some((l) => drawn(l, 'ghost'))) {
      gl.enable(gl.DEPTH_TEST);
      // What is explored goes first: the body around it, once drawn, would hide it.
      for (const l of [...layers.filter((x) => x.inner), ...layers.filter((x) => !x.inner)]) {
        if (!drawn(l, 'ghost')) continue;
        // Depth first, then colour: only the nearest translucent surface of each layer blends.
        this.bindPart(depth, vp);
        gl.uniform1i(depth.u.uPass, 1);
        gl.colorMask(false, false, false, false);
        gl.depthMask(true);
        this.drawLayer(depth, l, l.runs.ghost);
        setupSurface();
        gl.uniform1i(surface.u.uPass, 1);
        gl.colorMask(true, true, true, true);
        gl.depthMask(false);
        gl.enable(gl.BLEND);
        gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
        this.drawLayer(surface, l, l.runs.ghost);
        gl.disable(gl.BLEND);
      }
      gl.depthMask(true);
    }

    gl.bindFramebuffer(gl.READ_FRAMEBUFFER, t.msaa);
    gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER, t.color);
    gl.blitFramebuffer(0, 0, w, h, 0, 0, w, h, gl.COLOR_BUFFER_BIT, gl.NEAREST);

    gl.bindFramebuffer(gl.FRAMEBUFFER, t.mask);
    gl.clear(gl.COLOR_BUFFER_BIT);
    if (hasMask && this.cut && this.cutter.axis === 1) {
      // Seen from above, the walls are too steep to be told from what covers them by their depth alone: everything is drawn again.
      this.bindPart(mask, vp);
      gl.enable(gl.DEPTH_TEST);
      gl.clear(gl.DEPTH_BUFFER_BIT);
      gl.uniform1f(mask.u.uLeast, 0);
      gl.uniform4f(mask.u.uChannel, 1, 1, 0, 0);
      for (const l of layers) {
        this.drawLayer(mask, l, l.runs.opaque);
        this.drawLayer(mask, l, l.runs.mask);
      }
    } else if (hasMask) {
      this.bindPart(mask, vp);
      gl.uniform1f(mask.u.uLeast, 0.05);
      gl.depthMask(false);
      for (const visible of [false, true]) {
        if (visible) {
          gl.enable(gl.DEPTH_TEST);
          gl.enable(gl.POLYGON_OFFSET_FILL);
          gl.polygonOffset(-3, -24);
        } else gl.disable(gl.DEPTH_TEST);
        gl.colorMask(!visible, visible, false, false);
        gl.uniform4f(mask.u.uChannel, visible ? 0 : 1, visible ? 1 : 0, 0, 0);
        for (const l of layers) if (drawn(l, 'mask')) this.drawLayer(mask, l, l.runs.mask);
      }
      gl.disable(gl.POLYGON_OFFSET_FILL);
      gl.colorMask(true, true, true, true);
      gl.depthMask(true);
    }

    gl.bindFramebuffer(gl.FRAMEBUFFER, null);
    gl.viewport(0, 0, w, h);
    gl.disable(gl.DEPTH_TEST);
    const c = this.programs.composite;
    gl.useProgram(c.handle);
    this.texture(0, t.texColor);
    this.texture(1, t.texMask);
    gl.uniform1i(c.u.uColor, 0);
    gl.uniform1i(c.u.uMask, 1);
    gl.uniform2f(c.u.uTexel, 1 / w, 1 / h);
    gl.uniform1f(c.u.uOutline, 1.35 * this.dpr);
    gl.uniform3fv(c.u.uAccentDisplay, this.accentDisplay);
    gl.uniform3fv(c.u.uBgInner, this.bgInner);
    gl.uniform3fv(c.u.uBgOuter, this.bgOuter);
    gl.uniform1f(c.u.uAspect, w / h);
    gl.uniform4f(c.u.uGrid, 28 * this.dpr, this.dpr, ...this.rules);
    gl.uniform3fv(c.u.uGridColor, this.line);
    gl.uniform1f(c.u.uPaper, Number(this.paper));
    gl.uniform1f(c.u.uThrough, Number(!this.within));
    this.quad();
  }

  private ambientOcclusion(t: NonNullable<Viewer['targets']>) {
    const gl = this.gl;
    const cam = this.camera;
    const tan = Math.tan(cam.fov / 2);
    gl.disable(gl.DEPTH_TEST);
    gl.bindFramebuffer(gl.FRAMEBUFFER, t.ao);
    gl.viewport(0, 0, t.aoW, t.aoH);
    const ao = this.programs.ao;
    gl.useProgram(ao.handle);
    this.texture(0, t.texDepth);
    gl.uniform1i(ao.u.uDepth, 0);
    gl.uniform4f(ao.u.uProj, cam.near, cam.far, (tan * cam.width) / cam.height, tan);
    gl.uniform1f(ao.u.uRadius, clamp(cam.pose.distance * 0.0125, 0.35, 4.5));
    gl.uniform2f(ao.u.uTexel, 1 / t.aoW, 1 / t.aoH);
    this.quad();
    gl.bindFramebuffer(gl.FRAMEBUFFER, t.msaa);
    gl.viewport(0, 0, this.pixelWidth, this.pixelHeight);
    const apply = this.programs.aoApply;
    gl.useProgram(apply.handle);
    this.texture(0, t.texAo);
    gl.uniform1i(apply.u.uAo, 0);
    gl.uniform2f(apply.u.uTexel, 1 / t.aoW, 1 / t.aoH);
    gl.uniform1f(apply.u.uSharp, cam.far * 0.5);
    gl.enable(gl.BLEND);
    gl.blendFuncSeparate(gl.ZERO, gl.SRC_COLOR, gl.ZERO, gl.ONE);
    this.quad();
    gl.disable(gl.BLEND);
  }

  /** Visible extent of every opaque structure on a coarse grid, with a point (CSS pixels) lying on each one. */
  survey(columns = 240): Map<number, { count: number; x: number; y: number }> {
    const gl = this.gl;
    const { width, height } = this.camera;
    const w = columns;
    const h = Math.max(1, Math.round((columns * height) / width));
    if (this.surveyTarget?.w !== w || this.surveyTarget.h !== h) {
      if (this.surveyTarget) {
        gl.deleteFramebuffer(this.surveyTarget.fbo);
        this.surveyTarget.textures.forEach((t) => gl.deleteTexture(t));
      }
      const textures = [createTexture(gl, gl.RGBA8, w, h, gl.NEAREST), createTexture(gl, gl.DEPTH_COMPONENT24, w, h, gl.NEAREST)];
      this.surveyTarget = { fbo: createFramebuffer(gl, textures[0], textures[1]), w, h, textures };
    }
    this.drawIds(this.surveyTarget.fbo, w, h, this.camera.viewProjection());
    const px = new Uint8Array(w * h * 4);
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
    const found = new Map<number, { count: number; x: number; y: number }>();
    const each = (visit: (id: number, x: number, y: number) => void) => {
      for (let i = 0; i < w * h; i++) {
        const id = px[i * 4] + px[i * 4 + 1] * 256 - 1;
        if (id >= 0) visit(id, i % w, (i / w) | 0);
      }
    };
    each((id, x, y) => {
      const f = found.get(id);
      if (f) {
        f.count++;
        f.x += x;
        f.y += y;
      } else found.set(id, { count: 1, x, y });
    });
    // The centroid may fall outside a curved structure: use its closest visible sample instead.
    const nearest = new Map<number, { d: number; x: number; y: number }>();
    each((id, x, y) => {
      const f = found.get(id)!;
      const d = (x - f.x / f.count) ** 2 + (y - f.y / f.count) ** 2;
      const n = nearest.get(id);
      if (!n || d < n.d) nearest.set(id, { d, x, y });
    });
    for (const [id, f] of found) {
      const n = nearest.get(id)!;
      f.x = ((n.x + 0.5) / w) * width;
      f.y = (1 - (n.y + 0.5) / h) * height;
    }
    return found;
  }

  private drawIds(fbo: WebGLFramebuffer, w: number, h: number, viewProj: Mat4) {
    const gl = this.gl;
    if (this.dirtyState) this.advanceState(0);
    gl.bindFramebuffer(gl.FRAMEBUFFER, fbo);
    gl.viewport(0, 0, w, h);
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
    gl.enable(gl.DEPTH_TEST);
    gl.depthFunc(gl.LEQUAL);
    gl.disable(gl.BLEND);
    const p = (this.cut ? this.cutters! : this.programs).pick;
    this.bindPart(p, viewProj);
    gl.uniform1f(p.u.uPickMin, 0.42);
    for (const l of this.layers.values()) {
      if (drawn(l, 'ghost')) this.drawLayer(p, l, { own: [0, l.indices], fine: [] });
      else if (drawn(l, 'opaque')) this.drawLayer(p, l, l.runs.opaque);
    }
    if (!this.within) return;
    gl.clear(gl.DEPTH_BUFFER_BIT);
    gl.uniform1f(p.u.uPickMin, 0.995);
    for (const l of this.layers.values()) if (drawn(l, 'opaque')) this.drawLayer(p, l, l.runs.opaque);
  }

  /** Reads the structure under a point, widening the search for touch and thin structures. */
  pick(x: number, y: number, touch: boolean): number | null {
    const gl = this.gl;
    const { width, height } = this.camera;
    const px = (x / width) * 2 - 1;
    const py = 1 - (y / height) * 2;
    const span = touch ? 1.6 : 1;
    const sx = width / (PICK_SIZE * span);
    const sy = height / (PICK_SIZE * span);
    const m = this.camera.viewProjection();
    for (let c = 0; c < 4; c++) {
      const wRow = m[c * 4 + 3];
      m[c * 4] = (m[c * 4] - px * wRow) * sx;
      m[c * 4 + 1] = (m[c * 4 + 1] - py * wRow) * sy;
    }
    this.drawIds(this.pickFbo, PICK_SIZE, PICK_SIZE, m);
    const px4 = new Uint8Array(PICK_SIZE * PICK_SIZE * 4);
    gl.readPixels(0, 0, PICK_SIZE, PICK_SIZE, gl.RGBA, gl.UNSIGNED_BYTE, px4);
    const mid = PICK_SIZE >> 1;
    const reach = touch ? 11 : 4;
    let best: number | null = null;
    let score = Infinity;
    for (let j = 0; j < PICK_SIZE; j++) {
      for (let i = 0; i < PICK_SIZE; i++) {
        const o = (j * PICK_SIZE + i) * 4;
        const id = px4[o] + px4[o + 1] * 256 - 1;
        if (id < 0) continue;
        const d = Math.hypot(i - mid, j - mid);
        if (d > reach) continue;
        const s = d - (this.parts[id].thin ? (touch ? 5 : 2.2) : 0);
        if (s < score) {
          score = s;
          best = id;
        }
      }
    }
    return best;
  }
}
