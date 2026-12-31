import type {
  Bilingual, IndexFile, Lang, LayerId, ManifestFile, PartRow, RegionRecord, Sex, Side, StructureRecord, SystemId, SystemRecord,
} from './types';
import { organOf } from './interior';

export interface Structure extends StructureRecord {
  children: Structure[];
  /** Geometry drawn for this record itself. */
  own: number[];
  /** Geometry of the record and everything below it. */
  parts: number[];
  /** The same for the geometry drawn while its organ is explored from within. */
  inner: number[];
  order: number;
  /** Whole organ whose inner parts replace it when it is opened. */
  opens: boolean;
}
export interface Part {
  index: number;
  structure: Structure;
  side: Side;
  layer: LayerId;
  peel: number;
  views: string;
  /** Set when the part is only drawn while its organ is opened, or explored from within. */
  inside: string | null;
}
export interface Region extends RegionRecord { parent: Region | null }
export type Category =
  | 'bones' | 'joints' | 'muscles' | 'fasciae' | 'cns' | 'nerves' | 'senses' | 'heart' | 'arteries' | 'veins' | 'lymph'
  | 'digestive' | 'respiratory' | 'urinary' | 'genital' | 'endocrine' | 'skin';
/** How many there are with each set of genital organs: the body has one at a time. */
export type Count = Record<Sex, number>;
export interface TreeNode {
  key: string;
  /** Selectable target: structure id, `region:id` or `system:id`. */
  target: string | null;
  name: Bilingual | null;
  category?: Category;
  /** Structures below this row. */
  count: Count;
  children: TreeNode[];
}
export interface Hit { structure: Structure; matched: string; score: number }

/** Organs stored both whole and divided; the divisions appear when the organ is opened. */
const OPENABLE = ['liver', 'spinal-cord'];
export const CATEGORIES: Category[] = [
  'bones', 'joints', 'muscles', 'fasciae', 'cns', 'nerves', 'senses', 'heart', 'arteries', 'veins', 'lymph',
  'digestive', 'respiratory', 'urinary', 'genital', 'endocrine', 'skin',
];

export const fold = (s: string) => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

/** Whether a structure goes with a set of genital organs. Most go with both. */
export const goesWith = (s: Structure, sex: Sex) => !s.sex || s.sex === sex;
export const countOf = (list: Structure[]): Count => ({ male: list.filter((s) => goesWith(s, 'male')).length, female: list.filter((s) => goesWith(s, 'female')).length });

/** Categories a system is split into; the others are a category of their own. */
export const SPLIT: Partial<Record<SystemId, Category[]>> = {
  muscular: ['muscles', 'fasciae'],
  nervous: ['cns', 'nerves'],
  cardiovascular: ['heart', 'arteries', 'veins'],
};

function categoryOf(s: Structure): Category {
  switch (s.system) {
    case 'skeletal': return 'bones';
    case 'joints': return 'joints';
    case 'muscular': return leafLayer(s) === 'fascia' ? 'fasciae' : 'muscles';
    case 'nervous': return leafLayer(s) === 'cns' ? 'cns' : 'nerves';
    case 'senses': return 'senses';
    case 'cardiovascular': {
      const l = leafLayer(s);
      return l === 'heart' ? 'heart' : l === 'vein' ? 'veins' : 'arteries';
    }
    case 'lymphoid': return 'lymph';
    case 'integument': return 'skin';
    default: return s.system;
  }
}
const leafLayer = (s: Structure): LayerId | undefined => s.layer ?? s.children.map(leafLayer).find(Boolean);

export class Atlas {
  readonly structures = new Map<string, Structure>();
  readonly systems: SystemRecord[];
  readonly regions = new Map<string, Region>();
  readonly regionTree: Region[] = [];
  readonly parts: Part[] = [];
  /** Shallowest and deepest step of each layer on the depth control. */
  readonly span = new Map<LayerId, [number, number]>();
  private readonly entries: { structure: Structure; terms: [string, number][] }[] = [];
  private readonly trees = new Map<string, TreeNode[]>();

  constructor(index: IndexFile, readonly manifest: ManifestFile) {
    this.systems = index.systems;
    index.structures.forEach((r, order) => this.structures.set(r.id, { ...r, children: [], own: [], parts: [], inner: [], order, opens: false }));
    for (const s of this.structures.values()) if (s.parent) this.structures.get(s.parent)!.children.push(s);
    manifest.parts.forEach((row: PartRow, i) => {
      const structure = this.structures.get(row[0])!;
      const layer = manifest.layers[row[2]].id;
      // Set for the layers drawn only while an organ is explored from within.
      const organ = organOf(layer);
      (organ ? structure.inner : structure.own).push(i);
      this.parts.push({ index: i, structure, side: row[1], layer, peel: row[9], views: row[10], inside: organ });
      const [top, bottom] = this.span.get(layer) ?? [Infinity, -Infinity];
      this.span.set(layer, [Math.min(top, row[9]), Math.max(bottom, row[9])]);
    });
    // Taken before the geometry of the lower levels is added to that of each structure.
    const spanning = [...this.structures.values()].filter((s) => s.spans).map((s) => ({ s, inner: s.spans!.flatMap((id) => this.structures.get(id)!.inner) }));
    const collect = (s: Structure): number[] => (s.parts = [...s.own, ...s.children.flatMap(collect)]);
    const collectInner = (s: Structure): number[] => (s.inner = [...s.inner, ...s.children.flatMap(collectInner)]);
    for (const s of this.structures.values()) {
      if (s.parent) continue;
      collect(s);
      collectInner(s);
    }
    for (const { s, inner } of spanning) Object.assign(s, { inner, parts: s.spans!.flatMap((id) => this.structures.get(id)!.own) });
    for (const id of OPENABLE) {
      const s = this.structures.get(id)!;
      s.opens = true;
      for (const p of s.parts) if (!s.own.includes(p)) this.parts[p].inside = id;
    }
    const addRegion = (r: RegionRecord, parent: Region | null): Region => {
      const region: Region = { ...r, parent };
      this.regions.set(r.id, region);
      r.parts?.forEach((p) => addRegion(p, region));
      return region;
    };
    this.regionTree = index.regions.map((r) => addRegion(r, null));
    for (const structure of this.structures.values()) {
      const terms: [string, number][] = [];
      const add = (list: (string | undefined)[], weight: number) => list.forEach((t) => t && terms.push([t, weight]));
      add([structure.name.pt, structure.name.en], 0);
      add([structure.latin], 1);
      add([...(structure.synonyms?.pt ?? []), ...(structure.synonyms?.en ?? []), ...(structure.synonyms?.la ?? [])], 2);
      add([...(structure.aliases?.pt ?? []), ...(structure.aliases?.en ?? [])], 2);
      this.entries.push({ structure, terms });
    }
  }

  /** From the outermost ancestor down to the record itself. */
  lineage(s: Structure): Structure[] {
    const out = [s];
    for (let p = s.parent; p; p = this.structures.get(p)!.parent) out.unshift(this.structures.get(p)!);
    return out;
  }

  /** The unit selected by a first click on the body: the outermost composite holding the structure. */
  unitOf(s: Structure): Structure {
    return this.lineage(s).find((a) => a.composite) ?? s;
  }

  /** Regions of a structure, main one first; a composite takes them from its parts. */
  regionsOf(s: Structure): string[] {
    return s.regions ?? [...new Set(s.parts.map((p) => this.parts[p].structure.regions?.[0]).filter((r) => r !== undefined))];
  }

  regionMembers(id: string): Structure[] {
    const wanted = new Set([id, ...(this.regions.get(id)?.parts ?? []).map((r) => r.id)]);
    // A structure modelled in parts lies wherever its parts do.
    const within = (s: Structure): boolean => (s.regions ? s.regions.some((r) => wanted.has(r)) : s.kind === 'structure' && s.children.some(within));
    return [...this.structures.values()].filter(within);
  }

  /** Geometry addressed by a selectable target. */
  partsOf(target: string): number[] {
    if (target.startsWith('region:')) return this.regionMembers(target.slice(7)).flatMap((s) => s.own);
    if (target.startsWith('system:')) return this.parts.filter((p) => p.structure.system === target.slice(7) && !organOf(p.layer)).map((p) => p.index);
    return this.structures.get(target)?.parts ?? [];
  }

  /** The same while an organ is explored from within; what is not part of it keeps the geometry of the body. */
  innerOf(target: string): number[] {
    const s = this.structures.get(target);
    return s?.inner.length ? s.inner : this.partsOf(target);
  }

  /** Whether the body has a piece with a set of genital organs. The model gives some that both sexes have only in their male form. */
  shows(part: number, sex: Sex): boolean {
    const { structure } = this.parts[part];
    return goesWith(structure, sex) && (sex === 'male' || !structure.flags?.includes('male-form'));
  }

  nameOf(target: string): Bilingual {
    if (target.startsWith('region:')) return this.regions.get(target.slice(7))!.name;
    if (target.startsWith('system:')) return this.systems.find((s) => s.id === target.slice(7))!.name;
    return this.structures.get(target)!.name;
  }

  exists(target: string): boolean {
    if (target.startsWith('region:')) return this.regions.has(target.slice(7));
    if (target.startsWith('system:')) return this.systems.some((s) => s.id === target.slice(7));
    return this.structures.has(target);
  }

  // ------------------------------------------------------------------ trees

  systemTree(): TreeNode[] {
    return this.cached('systems', () => {
      const node = (s: Structure): TreeNode => ({ key: `s/${s.id}`, target: s.id, name: s.name, count: countOf([]), children: s.children.map(node) });
      return this.systems.map((sys) => {
        const roots = [...this.structures.values()].filter((s) => s.system === sys.id && !s.parent).map(node);
        return { key: `s/${sys.id}`, target: `system:${sys.id}`, name: sys.name, count: this.tally(roots), children: roots };
      });
    });
  }

  regionTreeNodes(): TreeNode[] {
    return this.cached('regions', () => {
      const region = (r: Region): TreeNode => {
        const children = r.parts ? r.parts.map((p) => region(this.regions.get(p.id)!)) : this.regionCategories(r.id);
        return { key: `r/${r.id}`, target: `region:${r.id}`, name: r.name, count: countOf(this.regionMembers(r.id)), children };
      };
      return this.regionTree.map(region);
    });
  }

  private regionCategories(id: string): TreeNode[] {
    const groups = new Map<Category, Structure[]>();
    for (const s of this.regionMembers(id)) {
      const c = categoryOf(s);
      groups.set(c, [...(groups.get(c) ?? []), s]);
    }
    return CATEGORIES.filter((c) => groups.has(c)).map((c) => {
      const list = groups.get(c)!;
      return { key: `r/${id}/${c}`, target: null, name: null, category: c, count: countOf(list), children: this.forest(`r/${id}/${c}`, list) };
    });
  }

  /** Nests a flat list under the official groups that fit entirely inside it. */
  private forest(prefix: string, list: Structure[]): TreeNode[] {
    const members = new Set(list);
    const nodes = new Map<Structure, TreeNode>();
    const roots: TreeNode[] = [];
    const inside = (a: Structure) => {
      if (members.has(a)) return true;
      const l = this.leaves(a);
      return l.length > 1 && l.length < list.length && l.every((x) => members.has(x));
    };
    const place = (s: Structure): TreeNode => {
      const known = nodes.get(s);
      if (known) return known;
      const node: TreeNode = { key: `${prefix}/${s.id}`, target: s.id, name: s.name, count: countOf([]), children: [] };
      nodes.set(s, node);
      const holder = this.lineage(s).slice(0, -1).reverse().find(inside);
      (holder ? place(holder).children : roots).push(node);
      return node;
    };
    list.forEach(place);
    this.tally(roots);
    return roots;
  }

  /** Counts the structures of a list of rows and, on the way, those below each row. */
  private tally(nodes: TreeNode[]): Count {
    const sum = countOf([]);
    for (const node of nodes) {
      node.count = this.tally(node.children);
      const s = this.structures.get(node.target!)!;
      const own = countOf(s.kind === 'structure' ? [s] : []);
      sum.male += node.count.male + own.male;
      sum.female += node.count.female + own.female;
    }
    return sum;
  }

  private leaves(s: Structure): Structure[] {
    const below = s.children.flatMap((c) => this.leaves(c));
    return s.own.length || !s.children.length ? [s, ...below] : below;
  }

  private cached(key: string, make: () => TreeNode[]) {
    if (!this.trees.has(key)) this.trees.set(key, make());
    return this.trees.get(key)!;
  }

  // ----------------------------------------------------------------- search

  /** Narrows a search to a system (`system:id`) or category and to a region; empty means any. */
  within(kind: string, region: string): (s: Structure) => boolean {
    const members = region ? new Set(this.regionMembers(region)) : null;
    return (s) => (!members || members.has(s)) && (!kind || kind === `system:${s.system}` || kind === categoryOf(s));
  }

  /** Best matches first; without words, everything the filter lets through. */
  search(query: string, lang: Lang, keep: (s: Structure) => boolean): Hit[] {
    const words = fold(query).split(/\s+/).filter(Boolean);
    const phrase = words.join(' ');
    const hits: Hit[] = [];
    for (const { structure, terms } of this.entries) {
      if (!keep(structure)) continue;
      if (!words.length) {
        hits.push({ structure, matched: structure.name[lang], score: 0 });
        continue;
      }
      let best: Hit | null = null;
      for (const [term, weight] of terms) {
        const f = fold(term);
        if (!words.every((w) => f.includes(w))) continue;
        const tokens = f.split(/[^a-z0-9]+/);
        const starts = words.every((w) => tokens.some((t) => t.startsWith(w)));
        let score = weight * 6 + (f === phrase ? -40 : f.startsWith(phrase) ? -14 : starts ? 0 : 24) + f.length * 0.18;
        if (term !== structure.name[lang] && weight === 0) score += 3;
        if (structure.review === 'in-review') score += 3;
        if (structure.kind === 'group') score += 2;
        if (!best || score < best.score) best = { structure, matched: term, score };
      }
      if (best) hits.push(best);
    }
    return hits.sort((a, b) => a.score - b.score || a.structure.order - b.structure.order);
  }

  systemOf = (id: SystemId) => this.systems.find((s) => s.id === id)!;
}
