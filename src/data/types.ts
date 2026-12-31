export type Lang = 'pt' | 'en';
export type Bilingual = Record<Lang, string>;
export type Side = 'L' | 'R' | 'M';
export type Sex = 'male' | 'female';
export type Review = 'reviewed' | 'in-review';
export type SystemId =
  | 'skeletal' | 'joints' | 'muscular' | 'nervous' | 'senses' | 'cardiovascular' | 'lymphoid'
  | 'digestive' | 'respiratory' | 'urinary' | 'genital' | 'endocrine' | 'integument';
export type LayerId =
  | 'skin' | 'fascia' | 'muscle-s' | 'muscle-d' | 'bone' | 'joint' | 'cns' | 'nerve' | 'sense' | 'artery' | 'vein'
  | 'heart' | 'lymph' | 'digestive' | 'respiratory' | 'urinary' | 'repro' | 'endocrine' | 'heart-in' | 'brain-in' | 'leg-in' | 'thigh-in' | 'femur-in';
export type Flag =
  | 'atlas-group' | 'derived-name' | 'inconstant' | 'approximate-geometry' | 'split-geometry' | 'placed-geometry' | 'partial-geometry' | 'no-geometry'
  | 'schematic' | 'partly-schematic' | 'completed-inside' | 'moved-inside' | 'male-form';
export type RelationType =
  | 'innervated-by' | 'supplied-by' | 'drained-by' | 'lymph-to' | 'articulates-with' | 'attached-to' | 'branch-of' | 'continues-as'
  | 'drains-to' | 'receives' | 'branches' | 'continues-from' | 'contains' | 'passes-through' | 'formed-by' | 'adjacent' | 'anterior' | 'posterior' | 'medial' | 'lateral' | 'superior' | 'inferior';

export interface SourceCitation {
  ref: string;
  /** Term number, section, page or article id inside the reference. */
  loc: string;
  part?: number;
  page?: number;
}

/** Light record: names, place in the hierarchy and review status. */
export interface StructureRecord {
  id: string;
  system: SystemId;
  kind: 'structure' | 'group';
  ta2?: number;
  number?: string;
  latin?: string;
  name: Bilingual;
  synonyms?: { la?: string[]; pt?: string[]; en?: string[] };
  /** Words it is looked up by that are not names of it: the search finds them, the panel does not show them. */
  aliases?: { pt?: string[]; en?: string[] };
  parent: string | null;
  /** Picked as one unit on the body before its parts. */
  composite?: boolean;
  layer?: LayerId;
  /** Structures that together make up this one, which has no geometry of its own. */
  spans?: string[];
  regions?: string[];
  /** Found in one sex only: shown, and counted, with the matching set of genital organs. */
  sex?: Sex;
  flags?: Flag[];
  review: Review;
  /** Group whose reviewed text also describes this record. */
  textFrom?: string;
}
export interface SystemRecord { id: SystemId; ta2: number; latin: string; name: Bilingual }
export interface RegionRecord { id: string; ta2?: number; latin?: string; name: Bilingual; parts?: RegionRecord[] }

/** Long texts and relations, loaded after the first paint. */
export interface StructureDetail {
  description?: Bilingual;
  function?: Bilingual;
  muscle?: Partial<Record<'origin' | 'insertion' | 'innervation' | 'action', Bilingual>>;
  variation?: Bilingual;
  clinical?: Bilingual;
  /** Confirmed difference between the 3D model and the sources. */
  modelNote?: Bilingual;
  relations?: { type: RelationType; to: string }[];
  neighbours?: string[];
  sources: SourceCitation[];
  /** Structure framed by the viewer when this one has no geometry. */
  anchor?: string;
}
export interface Reference {
  id: string;
  title: string;
  detail: Bilingual;
  license: string;
  url: string;
  use: Bilingual;
  /** How a locator is written, e.g. "p. {loc}". */
  locator?: Bilingual;
  /** Address of the exact passage, filled with the fields of the citation. */
  link?: string;
  documents?: Record<string, { title: string; slug?: string }>;
}
export interface ModelCorrection { id: string; text: Bilingual }

export interface IndexFile { systems: SystemRecord[]; regions: RegionRecord[]; structures: StructureRecord[] }
export interface DetailsFile { details: Record<string, StructureDetail>; references: Reference[]; corrections: ModelCorrection[] }

interface LodFile { origin: [number, number, number]; verts: number; indices: number; bytes: number }
type V3 = [number, number, number];
type Range = [number, number, number, number];
/**
 * [structure id, side, layer index, detailed range, light range, min, max, exploded offset, main axis, peel step, visibility by azimuth,
 * what the cutting plane does to it: 0 nothing, 1 cuts it open, 2 cuts it and shows the solid section,
 * place of its section among those it runs into: the highest covers the others]
 */
export type PartRow = [string, Side, number, Range, Range, V3, V3, V3, V3, number, string, (0 | 1 | 2)?, number?];
/** Finer geometry of some parts of the body: structure id, side, layer and range of each. */
export interface DetailFile extends LodFile { step: number; parts: [string, Side, LayerId, Range][] }
export interface ManifestFile { step: number; layers: { id: LayerId; hi: LodFile; lo: LodFile }[]; parts: PartRow[] }
