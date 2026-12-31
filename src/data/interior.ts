import type { Atlas, Part, Structure } from './atlas';
import type { LayerId, Side } from './types';

/** What can be switched on and off while an organ is explored from within. */
export type Overlay =
  | 'coronary' | 'conduction' | 'nerves' | 'pericardium'
  | 'ventricles' | 'diencephalon' | 'nuclei' | 'white' | 'limbic' | 'hindbrain'
  | 'leg-anterior' | 'leg-lateral' | 'leg-superficial' | 'leg-deep' | 'leg-nerves' | 'leg-arteries' | 'leg-partitions' | 'leg-bones'
  | 'thigh-anterior' | 'thigh-medial' | 'thigh-posterior' | 'thigh-nerves' | 'thigh-arteries' | 'thigh-partitions' | 'thigh-bones'
  | 'femur-covers' | 'femur-compact' | 'femur-spongy' | 'femur-medullary';

/** An organ, or a region, that can be explored from within. */
export interface Interior {
  /** What stands for it in the body and is left selected on the way out. */
  whole: string;
  /** Layer of its geometry, drawn only then. */
  layer: LayerId;
  /** Region that leads to it in the path. */
  region: string;
  /** Coordinate along which the plane cuts: 2 from front to back, 0 from left to right, 1 from top to bottom. */
  axis: 0 | 1 | 2;
  /** Azimuth from which the section is seen and, if not level with it, the angle from above. */
  facing: number;
  tilt?: number;
  /** Position of the cut on entry, or the coordinate at which it stands. */
  entry: { cut: number } | { at: number };
  /** Structure whose geometry is the reach of the cut. */
  walls: string;
  overlays: Overlay[];
  /** Those that are on the first time. */
  shown: Overlay[];
  /** Entries whose structures, with all that lies below them, form an overlay. */
  roots: Record<string, Overlay>;
  /** Whether the groups above its parts are shown inside it too, or only what the panel lists. */
  groups: boolean;
  /** How much is seen of a part of the body around it, to show how it is placed. */
  around(part: Part): number;
  /** Layer of the body that stands in for it, with what is laid over it, until its own arrives. */
  body?: LayerId;
  /** Which of the two it is, when the body has a pair. */
  side?: Side;
  /** Other layers of the body it needs, with those overlays on. */
  needs(on: ReadonlySet<Overlay>): LayerId[];
  /** Uncut, whether a solid turns to glass so that what is inside it shows. */
  glass(overlay: Overlay | null, on: ReadonlySet<Overlay>): boolean;
  /** The list of the panel. */
  chapters: { id: string; overlay?: Overlay; members: string[] }[];
  /** Colour of a group in the section, shown next to its name. */
  tint?: Partial<Record<Overlay, string>>;
}

/** The bones, as a hint of where an organ lies. */
const bones = (p: Part) => (p.layer === 'bone' ? 0.07 : 0);

const HEART_VESSELS = new Set([
  'ascending-aorta', 'aortic-arch', 'pulmonary-trunk', 'bifurcation-of-pulmonary-trunk', 'right-pulmonary-artery', 'left-pulmonary-artery',
  'superior-vena-cava', 'inferior-vena-cava', 'right-superior-pulmonary-vein', 'right-inferior-pulmonary-vein', 'left-superior-pulmonary-vein', 'left-inferior-pulmonary-vein',
]);

const HEART: Interior = {
  whole: 'heart',
  layer: 'heart-in',
  region: 'mediast',
  axis: 2,
  facing: 0,
  entry: { cut: 0.38 },
  walls: 'myocardium',
  overlays: ['coronary', 'conduction', 'nerves', 'pericardium'],
  shown: ['coronary'],
  roots: {
    'arteries-of-heart': 'coronary',
    'cardiac-veins': 'coronary',
    'conducting-system-of-heart': 'conduction',
    'cardiac-plexus': 'nerves',
    'vagus-nerve': 'nerves',
    'sympathetic-trunk': 'nerves',
    'ganglia-of-sympathetic-trunk': 'nerves',
    pericardium: 'pericardium',
  },
  groups: true,
  around: (p) => (HEART_VESSELS.has(p.structure.id) ? 0.22 : bones(p)),
  body: 'heart',
  needs: (on) => ['artery', 'vein', 'bone', ...(on.has('nerves') ? (['nerve'] as const) : [])],
  glass: (overlay, on) => overlay === 'pericardium' || on.has('conduction'),
  // In the order in which blood and impulse go through the heart.
  chapters: [
    { id: 'chambers', members: ['right-atrium', 'right-ventricle', 'left-atrium', 'left-ventricle'] },
    { id: 'valves', members: ['right-atrioventricular-valve', 'pulmonary-valve', 'left-atrioventricular-valve', 'aortic-valve'] },
    { id: 'septa', members: ['interatrial-septum', 'interventricular-septum'] },
    {
      id: 'papillary',
      members: [
        'anterior-papillary-muscle-of-right-ventricle', 'inferior-papillary-muscle-of-right-ventricle', 'septal-papillary-muscle-of-right-ventricle',
        'superior-papillary-muscle-of-left-ventricle', 'inferior-papillary-muscle-of-left-ventricle',
      ],
    },
    { id: 'chordae', members: ['chordae-tendineae-of-right-atrioventricular-valve', 'chordae-tendineae-of-left-atrioventricular-valve'] },
    { id: 'wall', members: ['myocardium', 'pericardium'] },
    {
      id: 'coronary', overlay: 'coronary',
      members: [
        'right-coronary-artery', 'right-marginal-branch-of-right-coronary-artery', 'inferior-interventricular-artery', 'left-coronary-artery',
        'anterior-interventricular-artery', 'circumflex-artery-of-heart', 'coronary-sinus', 'great-cardiac-vein', 'middle-cardiac-vein',
      ],
    },
    {
      id: 'conduction', overlay: 'conduction',
      members: ['sinu-atrial-node', 'atrioventricular-node', 'atrioventricular-bundle', 'right-bundle-branch', 'left-bundle-branch', 'subendocardial-branches'],
    },
    { id: 'nerves', overlay: 'nerves', members: ['cardiac-plexus', 'vagus-nerve', 'sympathetic-trunk'] },
  ],
};

const GROUPS: [Overlay, string[]][] = [
  ['ventricles', ['lateral-ventricle', 'third-ventricle', 'aqueduct-of-midbrain', 'fourth-ventricle', 'choroid-plexus']],
  ['diencephalon', ['thalamus', 'hypothalamus', 'pineal-gland', 'subthalamic-nucleus']],
  ['nuclei', ['caudate-nucleus', 'putamen', 'globus-pallidus', 'claustrum', 'amygdaloid-body']],
  ['white', ['corpus-callosum', 'fornix', 'internal-capsule', 'anterior-commissure', 'external-capsule', 'extreme-capsule']],
  ['limbic', ['hippocampus', 'dentate-gyrus', 'cingulate-gyrus', 'parahippocampal-gyrus']],
  ['hindbrain', ['vermis-of-cerebellum', 'dentate-nucleus', 'middle-cerebellar-peduncle', 'red-nucleus']],
];
const BRAIN: Interior = {
  whole: 'brain',
  layer: 'brain-in',
  region: 'head',
  axis: 0,
  facing: Math.PI / 2,
  entry: { at: 0 },
  walls: 'brain',
  overlays: GROUPS.map(([id]) => id),
  shown: GROUPS.map(([id]) => id),
  roots: Object.fromEntries(GROUPS.flatMap(([id, members]) => members.map((m) => [m, id]))),
  groups: false,
  around: bones,
  body: 'cns',
  needs: () => ['bone'],
  glass: (overlay, on) => !overlay && GROUPS.some(([id]) => on.has(id)),
  chapters: GROUPS.map(([id, members]) => ({ id, overlay: id, members })),
};

const COMPARTMENTS: [Overlay, string[]][] = [
  ['leg-anterior', ['tibialis-anterior-muscle', 'extensor-digitorum-longus', 'extensor-hallucis-longus', 'fibularis-tertius-muscle']],
  ['leg-lateral', ['fibularis-longus-muscle', 'fibularis-brevis-muscle']],
  ['leg-superficial', ['gastrocnemius-muscle', 'soleus-muscle', 'plantaris-muscle']],
  ['leg-deep', ['popliteus-muscle', 'tibialis-posterior-muscle', 'flexor-digitorum-longus', 'flexor-hallucis-longus']],
  ['leg-nerves', ['tibial-nerve', 'deep-fibular-nerve', 'superficial-fibular-nerve']],
  ['leg-arteries', ['anterior-tibial-artery', 'posterior-tibial-artery', 'fibular-artery']],
  ['leg-partitions', ['interosseous-membrane-of-leg', 'anterior-intermuscular-septum-of-leg', 'posterior-intermuscular-septum-of-leg', 'transverse-intermuscular-septum-of-leg']],
  ['leg-bones', ['tibia', 'fibula']],
];
/** The right leg, cut across and seen from above with its front at the top of the screen, as one sees one's own. */
const LEG: Interior = {
  whole: 'region:leg',
  layer: 'leg-in',
  region: 'lower-limb',
  axis: 1,
  facing: Math.PI,
  tilt: 1.2,
  // Halfway down the tibia, in the middle third of the leg, where the plane meets the four compartments.
  entry: { at: 25.4 },
  walls: 'tibia',
  overlays: COMPARTMENTS.map(([id]) => id),
  shown: COMPARTMENTS.map(([id]) => id),
  roots: {
    ...Object.fromEntries(COMPARTMENTS.flatMap(([id, members]) => members.map((m) => [m, id]))),
    'lateral-head-of-gastrocnemius': 'leg-superficial',
    'medial-head-of-gastrocnemius': 'leg-superficial',
  },
  groups: false,
  around: (p) => (p.side === 'R' && p.layer === 'bone' && p.structure.regions?.[0] === 'foot' ? 0.22 : 0),
  side: 'R',
  needs: () => ['bone'],
  glass: () => false,
  chapters: COMPARTMENTS.map(([id, members]) => ({ id, overlay: id, members })),
  tint: {
    'leg-anterior': '#52865a', 'leg-lateral': '#4f99c6', 'leg-superficial': '#8c4470', 'leg-deep': '#deaa5a',
    'leg-nerves': '#e6c04c', 'leg-arteries': '#cf4238', 'leg-partitions': '#dcd6ca', 'leg-bones': '#e8e4d4',
  },
};

const THIGH_GROUPS: [Overlay, string[]][] = [
  ['thigh-anterior', ['sartorius-muscle', 'rectus-femoris-muscle', 'vastus-lateralis-muscle', 'vastus-intermedius-muscle', 'vastus-medialis-muscle']],
  ['thigh-medial', ['pectineus-muscle', 'adductor-longus', 'adductor-brevis', 'adductor-magnus', 'adductor-minimus', 'gracilis-muscle', 'obturator-externus']],
  ['thigh-posterior', ['biceps-femoris-muscle', 'semitendinosus-muscle', 'semimembranosus-muscle']],
  ['thigh-nerves', ['femoral-nerve', 'saphenous-nerve', 'obturator-nerve', 'sciatic-nerve']],
  ['thigh-arteries', ['femoral-artery', 'deep-femoral-artery', 'perforating-femoral-arteries']],
  ['thigh-partitions', ['fascia-lata', 'lateral-femoral-intermuscular-septum', 'medial-femoral-intermuscular-septum']],
  ['thigh-bones', ['femur']],
];
/** Bones below the right thigh, as a hint of where it ends. */
const BELOW_THIGH = new Set(['patella', 'tibia', 'fibula']);
/** The right thigh, seen as the leg is. */
const THIGH: Interior = {
  whole: 'region:thigh',
  layer: 'thigh-in',
  region: 'lower-limb',
  axis: 1,
  facing: Math.PI,
  tilt: 1.2,
  // In the middle third of the femur, where a perforating artery goes through the adductor magnus.
  entry: { at: 67.6 },
  walls: 'femur',
  overlays: THIGH_GROUPS.map(([id]) => id),
  shown: THIGH_GROUPS.map(([id]) => id),
  roots: {
    ...Object.fromEntries(THIGH_GROUPS.flatMap(([id, members]) => members.map((m) => [m, id]))),
    'long-head-of-biceps-femoris': 'thigh-posterior',
    'short-head-of-biceps-femoris': 'thigh-posterior',
    'anterior-branch-of-obturator-nerve': 'thigh-nerves',
    'posterior-branch-of-obturator-nerve': 'thigh-nerves',
  },
  groups: false,
  around: (p) => (p.side === 'R' && BELOW_THIGH.has(p.structure.id) ? 0.22 : 0),
  side: 'R',
  needs: () => ['bone'],
  // The fascia lata wraps the whole thigh: uncut, the muscles show through it.
  glass: (overlay) => overlay === 'thigh-partitions',
  chapters: THIGH_GROUPS.map(([id, members]) => ({ id, overlay: id, members })),
  tint: {
    'thigh-anterior': '#52865a', 'thigh-medial': '#4f99c6', 'thigh-posterior': '#8c4470',
    'thigh-nerves': '#e6c04c', 'thigh-arteries': '#cf4238', 'thigh-partitions': '#dcd6ca', 'thigh-bones': '#e8e4d4',
  },
};

const LAYERS: [Overlay, string[]][] = [
  ['femur-covers', ['periosteum', 'articular-cartilage']],
  ['femur-compact', ['compact-bone']],
  ['femur-spongy', ['spongy-bone', 'epiphysial-line']],
  ['femur-medullary', ['endosteum', 'medullary-cavity', 'yellow-bone-marrow']],
];
const AROUND_FEMUR = new Set(['hip-bone', 'patella', 'tibia']);
/** The right femur, layer by layer. */
const FEMUR: Interior = {
  whole: 'femur',
  layer: 'femur-in',
  region: 'thigh',
  axis: 2,
  facing: 0,
  // The bone is arched forwards: further back, the plane would miss the cavity halfway down.
  entry: { at: -0.55 },
  walls: 'femur',
  overlays: LAYERS.map(([id]) => id),
  shown: LAYERS.map(([id]) => id),
  roots: Object.fromEntries(LAYERS.flatMap(([id, members]) => members.map((m) => [m, id]))),
  groups: false,
  around: (p) => (p.side === 'R' && AROUND_FEMUR.has(p.structure.id) ? 0.1 : 0),
  side: 'R',
  needs: () => ['bone'],
  // The periosteum wraps the whole bone: uncut, the compact bone shows through it.
  glass: (overlay) => overlay === 'femur-covers',
  chapters: LAYERS.map(([id, members]) => ({ id, overlay: id, members })),
  tint: { 'femur-covers': '#c27896', 'femur-compact': '#e4d9bd', 'femur-spongy': '#c98a68', 'femur-medullary': '#e6bc4a' },
};

/** Register of what can be explored from within. The Anatomy Lab and the way in from the panels are drawn from it. */
export const INTERIORS: Record<string, Interior> = { heart: HEART, brain: BRAIN, leg: LEG, thigh: THIGH, femur: FEMUR };
export const ORGANS = Object.keys(INTERIORS);
/** How many parts the exploration of an organ lists. */
export const partCount = (organ: string) => INTERIORS[organ].chapters.reduce((n, c) => n + c.members.length, 0);
/** Organ whose interior a layer holds. */
export const organOf = (layer: LayerId): string | null => ORGANS.find((id) => INTERIORS[id].layer === layer) ?? null;

export const overlayOf = (atlas: Atlas, organ: string, s: Structure): Overlay | null => atlas.lineage(s).map((a) => INTERIORS[organ].roots[a.id]).find(Boolean) ?? null;

/** Geometry of a structure inside an organ. */
export const innerOf = (atlas: Atlas, organ: string, s: Structure): number[] => s.inner.filter((p) => atlas.parts[p].inside === organ);

/** Whether the target is shown while the organ is explored from within. */
export function isWithin(atlas: Atlas, organ: string, target: string): boolean {
  const s = atlas.structures.get(target);
  if (!INTERIORS[organ].groups) return target === organ || target in INTERIORS[organ].roots;
  return !!s && (innerOf(atlas, organ, s).length > 0 || overlayOf(atlas, organ, s) !== null);
}
/** Organ inside which a structure can be seen from its panel: its own, or else the first that holds it. */
export const doorOf = (atlas: Atlas, s: Structure): string | null => ORGANS.find((id) => INTERIORS[id].whole === s.id) ?? ORGANS.find((id) => innerOf(atlas, id, s).length && isWithin(atlas, id, s.id)) ?? null;
/** Organ inside which alone it is shown. */
export function onlyWithin(atlas: Atlas, target: string): string | null {
  const s = atlas.structures.get(target);
  return s?.inner.length && !atlas.partsOf(target).length ? atlas.parts[s.inner[0]].inside : null;
}

/** Share of the depth of the organ that the control goes through: its last tenth always stays. */
const REACH = 0.9;
/** Position of the plane for one of the control; none at 0. */
export function cutDepth(atlas: Atlas, organ: string, cut: number): number | null {
  const [front, back] = wallsOf(atlas, organ);
  return cut > 0 ? front - cut * REACH * (front - back) : null;
}
/** Position of the control that leaves everything behind a depth. */
export function cutBefore(atlas: Atlas, organ: string, depth: number): number {
  const [front, back] = wallsOf(atlas, organ);
  return Math.max(0, (front - depth) / (REACH * (front - back)));
}
export function cutOnEntry(atlas: Atlas, organ: string): number {
  const { entry } = INTERIORS[organ];
  return 'cut' in entry ? entry.cut : cutBefore(atlas, organ, entry.at);
}
/** Position of the control at which the section goes through a part: the present one if it does, or else the middle of what the plane can reach of it. */
export function cutThrough(atlas: Atlas, organ: string, cut: number, low: number, high: number): number {
  const plane = cutDepth(atlas, organ, cut);
  if (plane === null || (plane > low && plane < high)) return cut;
  const [front] = wallsOf(atlas, organ);
  return cutBefore(atlas, organ, (Math.max(low, cutDepth(atlas, organ, 1)!) + Math.min(high, front)) / 2);
}
/** Where the plane waits while nothing is cut: in front of all it could meet. */
export function restOf(atlas: Atlas, organ: string): number {
  const { axis } = INTERIORS[organ];
  const own = atlas.parts.flatMap((p, i) => (p.inside === organ ? [atlas.manifest.parts[i][6][axis]] : []));
  return Math.max(wallsOf(atlas, organ)[0] + 0.5, Math.max(...own) + 0.1);
}
/** Front and back ends of the walls of the organ, along the way of the plane. */
export function wallsOf(atlas: Atlas, organ: string): [number, number] {
  const { walls: id, axis } = INTERIORS[organ];
  const walls = innerOf(atlas, organ, atlas.structures.get(id)!).map((p) => atlas.manifest.parts[p]);
  return [Math.max(...walls.map((w) => w[6][axis])), Math.min(...walls.map((w) => w[5][axis]))];
}

/** Whether the atlas drew the structure as a scheme, whole or in part, because the source model lacks it; some are completed, or moved to their place, only for the exploration from within. */
export function schemeOf(s: Structure, within = true): 'schematic' | 'partly-schematic' | undefined {
  if (s.flags?.includes('schematic')) return 'schematic';
  return s.flags?.some((f) => f === 'partly-schematic' || (within && (f === 'completed-inside' || f === 'moved-inside'))) ? 'partly-schematic' : undefined;
}
