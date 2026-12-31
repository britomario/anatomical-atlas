import type { DetailsFile, RelationType } from './types';

export type RelationLabel =
  | RelationType
  | 'innervates' | 'supplies' | 'drains' | 'receives-lymph' | 'attachment-of' | 'branches' | 'continues-from' | 'receives' | 'contained-in' | 'gives-passage' | 'contributes-to';

/** How a relation reads from the other structure. */
const INVERSE: Record<RelationType, RelationLabel> = {
  'innervated-by': 'innervates',
  'supplied-by': 'supplies',
  'drained-by': 'drains',
  'lymph-to': 'receives-lymph',
  'articulates-with': 'articulates-with',
  'attached-to': 'attachment-of',
  'branch-of': 'branches',
  'continues-as': 'continues-from',
  'drains-to': 'receives',
  contains: 'contained-in',
  receives: 'drains-to',
  branches: 'branch-of',
  'continues-from': 'continues-as',
  'passes-through': 'gives-passage',
  'formed-by': 'contributes-to',
  adjacent: 'adjacent',
  anterior: 'posterior',
  posterior: 'anterior',
  medial: 'lateral',
  lateral: 'medial',
  superior: 'inferior',
  inferior: 'superior',
};
export const RELATION_ORDER: RelationLabel[] = [
  'innervated-by', 'supplied-by', 'drained-by', 'lymph-to', 'formed-by', 'contributes-to', 'branch-of', 'continues-from', 'continues-as', 'branches', 'drains-to', 'receives',
  'innervates', 'supplies', 'drains', 'receives-lymph', 'articulates-with', 'attached-to', 'attachment-of', 'passes-through', 'gives-passage',
  'contained-in', 'contains', 'superior', 'inferior', 'anterior', 'posterior', 'medial', 'lateral', 'adjacent',
];

export type RelationMap = Map<RelationLabel, string[]>;
let cache: { from: DetailsFile; map: Map<string, RelationMap> } | null = null;

/** Every relation of a structure, including those recorded at the other end. */
export function relationsOf(file: DetailsFile, id: string): RelationMap {
  if (cache?.from !== file) {
    const map = new Map<string, RelationMap>();
    const add = (from: string, label: RelationLabel, to: string) => {
      const own = map.get(from) ?? new Map<RelationLabel, string[]>();
      map.set(from, own);
      const list = own.get(label) ?? [];
      own.set(label, list);
      if (!list.includes(to)) list.push(to);
    };
    for (const [from, d] of Object.entries(file.details)) for (const r of d.relations ?? []) add(from, r.type, r.to);
    for (const [from, d] of Object.entries(file.details)) for (const r of d.relations ?? []) add(r.to, INVERSE[r.type], from);
    cache = { from: file, map };
  }
  return cache.map.get(id) ?? new Map();
}
