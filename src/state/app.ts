import { goesWith, type Atlas } from '../data/atlas';
import { cutBefore, cutDepth, cutOnEntry, cutThrough, innerOf, INTERIORS, isWithin, onlyWithin, overlayOf, type Overlay } from '../data/interior';
import type { DetailsFile, LayerId, Lang, Sex, Side } from '../data/types';
import { createStore } from './store';

export type LayerMode = 'on' | 'ghost' | 'off';
export type FocusMode = 'normal' | 'xray' | 'isolate';
export type Theme = 'dark' | 'light';
export type BrowseTab = 'lab' | 'regions' | 'systems' | 'layers' | 'recent';

export interface AppState {
  atlas: Atlas | null;
  details: DetailsFile | null;
  lang: Lang;
  theme: Theme;
  /** Structure id, `region:id` or `system:id`. */
  selection: string | null;
  side: Exclude<Side, 'M'> | null;
  /** Region through which the structure was reached, kept for the breadcrumb. */
  viaRegion: string | null;
  /** The selection is drawn even where its layer is off or removed, until that layer is changed by hand. */
  held: boolean;
  focus: FocusMode;
  layers: Record<LayerId, LayerMode>;
  peel: number;
  explode: number;
  /** Genital organs of the body; always those of what is selected. */
  sex: Sex;
  hidden: ReadonlySet<string>;
  /** Organs currently replaced by their inner parts. */
  opened: ReadonlySet<string>;
  /** Organ explored from within; the rest of the body is only hinted at. */
  inside: string | null;
  /** How far the plane has cut into it: 0 leaves it whole, 1 is the end of the scale. */
  cut: number;
  /** What is laid over the open organ; kept from one visit to the next. */
  overlays: ReadonlySet<Overlay>;
  /** The body as it was before, to be put back on the way out. */
  outside: Outside | null;
  tab: BrowseTab;
  /** Structures opened in this browser, latest first. */
  recent: string[];
  /** What was selected before, one step back in the browser history. */
  back: string | null;
  expanded: ReadonlySet<string>;
  labels: boolean;
  about: boolean;
  /** Mobile sheet. */
  sheet: 'browse' | 'detail' | null;
  /** Share of the screen height taken by the sheet. */
  sheetSize: number;
  panel: boolean;
  loading: Partial<Record<LayerId, number>>;
  failure: 'webgl' | 'data' | null;
  sceneReady: boolean;
}

const OUTSIDE = ['selection', 'side', 'viaRegion', 'held', 'focus', 'explode', 'hidden', 'opened', 'panel', 'sheet'] as const;
type Outside = Pick<AppState, (typeof OUTSIDE)[number]>;

export const LAYER_GROUPS: { id: string; layers: LayerId[] }[] = [
  { id: 'surface', layers: ['skin', 'fascia'] },
  { id: 'muscles', layers: ['muscle-s', 'muscle-d'] },
  { id: 'skeleton', layers: ['bone', 'joint'] },
  { id: 'nervous', layers: ['cns', 'nerve', 'sense'] },
  { id: 'circulatory', layers: ['heart', 'artery', 'vein', 'lymph'] },
  { id: 'organs', layers: ['digestive', 'respiratory', 'urinary', 'repro', 'endocrine'] },
];
export const ALL_LAYERS = LAYER_GROUPS.flatMap((g) => g.layers);

/** Depth stops of the strata control; `at` hides everything shallower. Must match STAGE in pipeline/final.py. */
export const STRATA: { id: string; at: number; color: string; layers: LayerId[] }[] = [
  { id: 'skin', at: 0, color: '#c79a80', layers: ['skin'] },
  { id: 'muscle-s', at: 0.18, color: '#a8443a', layers: ['fascia', 'muscle-s'] },
  { id: 'muscle-d', at: 0.36, color: '#7a2d28', layers: ['muscle-d'] },
  { id: 'vessels', at: 0.54, color: '#d9b548', layers: ['artery', 'vein', 'nerve', 'lymph'] },
  { id: 'organs', at: 0.7, color: '#c98a7a', layers: ['heart', 'digestive', 'respiratory', 'urinary', 'repro', 'endocrine', 'cns', 'sense'] },
  { id: 'bones', at: 0.98, color: '#e4d9bd', layers: ['joint', 'bone'] },
];

const everything = (mode: LayerMode) => Object.fromEntries(ALL_LAYERS.map((l) => [l, mode])) as Record<LayerId, LayerMode>;
export const DEFAULT_LAYERS: Record<LayerId, LayerMode> = { ...everything('on'), fascia: 'off', lymph: 'off' };
export const PRESETS: { id: string; layers: Record<LayerId, LayerMode>; peel: number }[] = [
  { id: 'all', layers: everything('on'), peel: 0 },
  { id: 'muscles', layers: { ...everything('off'), 'muscle-s': 'on', 'muscle-d': 'on', bone: 'on', joint: 'on', sense: 'on' }, peel: 0.18 },
  { id: 'skeleton', layers: { ...everything('off'), bone: 'on', joint: 'on' }, peel: 0.18 },
  { id: 'nerves', layers: { ...everything('off'), cns: 'on', nerve: 'on', sense: 'on', bone: 'ghost' }, peel: 0.18 },
  { id: 'vessels', layers: { ...everything('off'), heart: 'on', artery: 'on', vein: 'on', bone: 'ghost' }, peel: 0.18 },
  { id: 'lymph', layers: { ...everything('off'), lymph: 'on', bone: 'ghost' }, peel: 0.18 },
  { id: 'organs', layers: { ...everything('off'), heart: 'on', digestive: 'on', respiratory: 'on', urinary: 'on', repro: 'on', endocrine: 'on', bone: 'ghost' }, peel: 0.18 },
];

/** Coverings that would hide what lies beneath; shown on demand. */
const COVERINGS = ['pleura', 'spinal-dura', 'greater-omentum'];

export const INITIAL_PEEL = 0.18;
const INITIAL_OVERLAYS: ReadonlySet<Overlay> = new Set(Object.values(INTERIORS).flatMap((i) => i.shown));
const browserLang = (): Lang => (navigator.language.toLowerCase().startsWith('pt') ? 'pt' : 'en');
const recall = (key: string) => {
  try {
    return localStorage.getItem(key);
  } catch {
    return null;
  }
};
const saved = recall('atlas.lang');

export const app = createStore<AppState>({
  atlas: null,
  details: null,
  lang: saved === 'pt' || saved === 'en' ? saved : browserLang(),
  // Set by index.html before the first paint.
  theme: document.documentElement.dataset.theme === 'light' ? 'light' : 'dark',
  selection: null,
  side: null,
  viaRegion: null,
  held: true,
  focus: 'normal',
  layers: DEFAULT_LAYERS,
  peel: INITIAL_PEEL,
  explode: 0,
  sex: recall('atlas.sex') === 'female' ? 'female' : 'male',
  hidden: new Set(COVERINGS),
  opened: new Set(),
  inside: null,
  cut: 0,
  overlays: INITIAL_OVERLAYS,
  outside: null,
  tab: 'regions',
  recent: recall('atlas.recent')?.split(' ') ?? [],
  back: null,
  expanded: new Set(),
  labels: false,
  about: false,
  sheet: null,
  sheetSize: 0.5,
  panel: true,
  loading: {},
  failure: null,
  sceneReady: false,
});

const without = <T,>(set: ReadonlySet<T>, drop: Iterable<T>) => {
  const out = new Set(set);
  for (const x of drop) out.delete(x);
  return out;
};
const isStructure = (target: string | null): target is string => !!target && !target.includes(':');

function remember(key: string, value: string) {
  try {
    localStorage.setItem(key, value);
  } catch {
    /* private mode */
  }
}

export function setLang(lang: Lang) {
  app.set({ lang });
  remember('atlas.lang', lang);
}

export function setTheme(theme: Theme) {
  app.set({ theme });
  document.documentElement.dataset.theme = theme;
  document.querySelector<HTMLMetaElement>('meta[name="theme-color"]')!.content = theme === 'light' ? '#ffffff' : '#0e1113';
  remember('atlas.theme', theme);
}

/** Chooses the genital organs of the body. What goes only with the others is no longer selected. */
export function setSex(sex: Sex) {
  const { atlas, selection } = app.get();
  const chosen = atlas!.structures.get(selection ?? '');
  if (chosen && !goesWith(chosen, sex)) select(null);
  app.set({ sex });
  remember('atlas.sex', sex);
}

export interface SelectOptions {
  side?: AppState['side'];
  viaRegion?: string | null;
  /** Picked directly on the body: keep the current look and camera. */
  onBody?: boolean;
}

/** Whether something still drawn lies on top of a structure. */
function coveredBy(s: AppState, parts: number[]): boolean {
  const atlas = s.atlas!;
  // Enclosed by its own layer from every side, like a sinus in its bone or a nucleus in the brain.
  if (parts.every((p) => /^[01]+$/.test(atlas.parts[p].views))) return true;
  const own = Math.min(...parts.map((p) => atlas.parts[p].peel));
  const stop = [...STRATA].reverse().find((x) => own >= x.at)?.at ?? 0;
  const chosen = new Set(parts);
  return atlas.parts.some((p) => !chosen.has(p.index) && p.peel > s.peel && p.peel < stop && s.layers[p.layer] === 'on' && !s.hidden.has(p.structure.id) && !p.inside);
}

const goIn = (s: AppState, organ: string): Partial<AppState> => ({
  // From one organ straight into another, the body to go back to stays the same.
  outside: s.inside ? s.outside : (Object.fromEntries(OUTSIDE.map((k) => [k, s[k]])) as Outside),
  inside: organ, cut: cutOnEntry(s.atlas!, organ),
  selection: null, side: null, viaRegion: null, held: true, focus: 'normal', explode: 0, hidden: new Set(), opened: new Set(), panel: true, sheet: null, about: false,
});
/** Without a body to go back to, as when the page was opened from a link, the organ is left selected and in sight, as from its own link. */
const goOut = (s: AppState): Partial<AppState> => ({
  inside: null, outside: null, cut: 0,
  ...(s.outside ?? {
    selection: INTERIORS[s.inside!].whole, sheet: 'detail', side: null, viaRegion: null, held: true, explode: 0, hidden: new Set(COVERINGS), opened: new Set(),
    focus: coveredBy({ ...s, hidden: new Set(COVERINGS) }, s.atlas!.partsOf(INTERIORS[s.inside!].whole)) ? 'xray' : 'normal',
  }),
});

/** Opens the exploration of an organ from within; `target` is a part to start from. */
export function enter(organ: string, target: string | null = null) {
  const s = app.get();
  if (target && target !== organ) selectWithin(organ, target);
  else if (s.inside !== organ) app.set(goIn(s, organ));
}
/** Puts the body back as it was. */
export function leave() {
  const s = app.get();
  if (s.inside) app.set(goOut(s));
}

function selectWithin(organ: string, target: string, onBody = false) {
  const now = app.get();
  const entry = now.inside === organ ? {} : goIn(now, organ);
  const { axis } = INTERIORS[organ];
  const s = { ...now, ...entry };
  const atlas = s.atlas!;
  const structure = atlas.structures.get(target)!;
  // A nerve may have branches that are explored within another organ.
  const own = innerOf(atlas, organ, structure);
  const parts = (own.length ? own : atlas.innerOf(target)).map((p) => atlas.parts[p]);
  const overlay = overlayOf(atlas, organ, structure);
  const boxes = parts.map((p) => atlas.manifest.parts[p.index]);
  const plane = cutDepth(atlas, organ, s.cut) ?? Infinity;
  // Of a pair, one may have been cut away while the other is still whole.
  const kept = boxes.filter((b) => b[1] === 'M' || !b[11] || b[5][axis] < plane);
  const front = Math.max(...(kept.length ? kept : boxes).map((b) => b[6][axis]));
  const back = Math.min(...boxes.map((b) => b[5][axis]));
  const size = Math.hypot(...[0, 1, 2].map((k) => Math.max(...boxes.map((b) => b[6][k])) - Math.min(...boxes.map((b) => b[5][k]))));
  // A vessel of which the plane has taken more than half, or a wall it has taken whole, comes back when it is chosen.
  const removed = !onBody && boxes.some((b) => b[11]) && plane < (boxes.every((b) => b[11] === 1) ? (front + back) / 2 : back);
  // Cut across, the plane goes to where the part shows its section.
  const cut = axis === 1 && !onBody ? cutThrough(atlas, organ, s.cut, back, front) : removed ? cutBefore(atlas, organ, front + 0.1) : s.cut;
  const depth = cutDepth(atlas, organ, cut) ?? Infinity;
  // Enclosed by walls that the plane has not reached yet, or small enough to be lost among the rest.
  const covered = parts.every((p) => /^0+$/.test(p.views)) && (front < depth || size < 2);
  app.set({
    ...entry, cut, selection: target, side: null, viaRegion: null, held: true, about: false,
    hidden: without(s.hidden, parts.map((p) => p.structure.id)),
    overlays: overlay ? new Set([...s.overlays, overlay]) : s.overlays,
    focus: onBody || s.focus === 'isolate' ? s.focus : covered ? 'xray' : 'normal',
    sheet: 'detail', sheetSize: s.sheet === 'detail' ? s.sheetSize : 0.5,
  });
  visited(target);
}

export function select(target: string | null, options: SelectOptions = {}) {
  let s = app.get();
  const { atlas } = s;
  if (!atlas) return;
  if (target === null) {
    app.set({ selection: null, side: null, viaRegion: null, focus: 'normal', opened: new Set(), sheet: s.sheet === 'detail' ? null : s.sheet });
    return;
  }
  if (!atlas.exists(target)) return;
  const organ = s.inside && isWithin(atlas, s.inside, target) ? s.inside : onlyWithin(atlas, target);
  if (organ) {
    selectWithin(organ, target, options.onBody);
    return;
  }
  const exit = s.inside ? goOut(s) : {};
  s = { ...s, ...exit };
  let anchor = target;
  if (isStructure(target) && !atlas.structures.get(target)!.parts.length) anchor = s.details?.details[target]?.anchor ?? target;
  const sex = atlas.structures.get(target)?.sex ?? s.sex;
  const parts = atlas.partsOf(anchor).filter((p) => atlas.shows(p, sex));
  const inside = parts.every((p) => atlas.parts[p].inside) ? parts.map((p) => atlas.parts[p].inside)[0] : null;
  const opened = inside ? new Set([...s.opened, inside]) : s.opened;
  const lineage = isStructure(target) ? atlas.lineage(atlas.structures.get(target)!).map((a) => a.id) : [];
  const hidden = without(s.hidden, [...parts.map((p) => atlas.parts[p].structure.id), ...lineage]);
  const viaRegion = options.viaRegion !== undefined ? options.viaRegion : isStructure(target) ? keepRegion(s, target) : null;
  let focus: FocusMode = options.onBody ? s.focus : s.focus === 'isolate' && parts.length ? 'isolate' : 'normal';
  if (!options.onBody && isStructure(target) && focus === 'normal' && parts.length && coveredBy({ ...s, hidden }, parts)) focus = 'xray';
  app.set({
    ...exit, selection: target, side: options.side ?? null, viaRegion, held: true, hidden, opened, focus, sex, about: false, sheet: 'detail',
    sheetSize: s.sheet === 'detail' ? s.sheetSize : 0.5,
  });
  if (sex !== s.sex) remember('atlas.sex', sex);
  if (isStructure(target)) visited(target);
}

const visited = (target: string) => setRecent([target, ...app.get().recent.filter((id) => id !== target)].slice(0, 30));

export function setRecent(recent: string[]) {
  app.set({ recent });
  remember('atlas.recent', recent.join(' '));
}

function keepRegion(s: AppState, target: string): string | null {
  const regions = s.atlas!.structures.get(target)!.parts.flatMap((p) => s.atlas!.parts[p].structure.regions ?? []);
  return s.viaRegion && regions.includes(s.viaRegion) ? s.viaRegion : null;
}

export function toggleExpanded(key: string, open?: boolean) {
  const { expanded } = app.get();
  const next = new Set(expanded);
  if (open ?? !next.has(key)) next.add(key);
  else next.delete(key);
  app.set({ expanded: next });
}

/** What is seen of a layer: the depth control may have removed one that is switched on. */
export const layerMode = (s: AppState, layer: LayerId): LayerMode => (s.atlas!.span.get(layer)![1] <= s.peel ? 'off' : s.layers[layer]);

export function setLayer(layer: LayerId, mode: LayerMode) {
  const s = app.get();
  const patch: Partial<AppState> = { layers: { ...s.layers, [layer]: mode } };
  const [top, bottom] = s.atlas!.span.get(layer)!;
  // Turning on a layer that the depth control has removed brings the control back to just above it.
  if (mode !== 'off' && bottom <= s.peel) patch.peel = Math.min(STRATA.find((x) => x.layers.includes(layer))!.at, top - 0.002);
  if (isStructure(s.selection) && s.atlas!.partsOf(s.selection).some((p) => s.atlas!.parts[p].layer === layer)) patch.held = false;
  app.set(patch);
}

export function setHidden(ids: string[], hide: boolean) {
  const { hidden } = app.get();
  app.set({ hidden: hide ? new Set([...hidden, ...ids]) : without(hidden, ids) });
}

export function toggleOpened(id: string) {
  const { opened } = app.get();
  app.set({ opened: opened.has(id) ? without(opened, [id]) : new Set([...opened, id]) });
}

export function applyPreset(id: string) {
  const p = PRESETS.find((x) => x.id === id)!;
  app.set({ layers: p.layers, peel: p.peel, focus: 'normal', hidden: new Set(COVERINGS) });
}

export function toggleOverlay(id: Overlay) {
  const { overlays } = app.get();
  app.set({ overlays: overlays.has(id) ? without(overlays, [id]) : new Set([...overlays, id]) });
}

export function resetView() {
  const s = app.get();
  if (s.inside) {
    const { overlays, shown } = INTERIORS[s.inside];
    app.set({ ...goIn(s, s.inside), overlays: new Set([...without(s.overlays, overlays), ...shown]) });
    return;
  }
  app.set({
    selection: null, side: null, viaRegion: null, focus: 'normal', layers: DEFAULT_LAYERS, peel: INITIAL_PEEL, explode: 0,
    hidden: new Set(COVERINGS), opened: new Set(), sheet: null,
  });
}
export const hiddenByUser = (s: AppState) => [...s.hidden].filter((id) => !COVERINGS.includes(id));
