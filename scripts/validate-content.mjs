import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { readContent } from './lib/content.mjs';

const ROOT = path.resolve(import.meta.dirname, '..');
const LANGS = ['pt', 'en'];
const RELATIONS = new Set([
  'innervated-by', 'supplied-by', 'drained-by', 'lymph-to', 'articulates-with', 'attached-to', 'branch-of', 'continues-as',
  'drains-to', 'receives', 'branches', 'continues-from', 'contains', 'passes-through', 'adjacent', 'anterior', 'posterior', 'medial', 'lateral', 'superior', 'inferior', 'formed-by',
]);
const POSITIONS = new Set(['anterior', 'posterior', 'medial', 'lateral', 'superior', 'inferior']);
const OPPOSITE = { anterior: 'posterior', medial: 'lateral', superior: 'inferior' };
const TEXTS = ['description', 'function', 'variation', 'clinical', 'modelNote'];
const NAMING_ONLY = new Set(['ta2', 'zanatomy', 'bodyparts3d', 'hra', 'reference-models']);

const errors = [];
const fail = (where, message) => errors.push(`${where}: ${message}`);
const json = async (file) => JSON.parse(await readFile(path.join(ROOT, file), 'utf8'));

const { structures, systems, regions, references, corrections } = await readContent(ROOT);
const manifest = await json('public/models/manifest.json');
const [pt, en] = [await json('src/i18n/pt.json'), await json('src/i18n/en.json')];

const byId = new Map();
for (const s of structures) {
  if (byId.has(s.id)) fail(s.id, 'duplicated id');
  byId.set(s.id, s);
}
const refIds = new Set(references.map((r) => r.id));
const systemIds = new Set(systems.map((s) => s.id));
const regionIds = new Set(regions.flatMap((r) => [r.id, ...(r.parts ?? []).map((p) => p.id)]));
const drawn = new Set(manifest.parts.map((row) => row[0]));

function bilingual(where, field, value) {
  for (const lang of LANGS) {
    if (typeof value?.[lang] !== 'string' || !value[lang].trim()) fail(where, `${field} without ${lang}`);
  }
}

function checkSources(where, record) {
  if (!record.sources?.length) fail(where, 'without sources');
  for (const source of record.sources ?? []) {
    if (!refIds.has(source.ref)) fail(where, `unknown reference ${source.ref}`);
    if (!source.loc) fail(where, `reference ${source.ref} without locator`);
  }
}

for (const s of structures) {
  if (!systemIds.has(s.system)) fail(s.id, `unknown system ${s.system}`);
  bilingual(s.id, 'name', s.name);
  if (!s.latin && !s.flags?.includes('atlas-group')) fail(s.id, 'without Latin name');
  if (!s.ta2 && s.kind === 'structure') fail(s.id, 'without Terminologia Anatomica number');
  for (const region of s.regions ?? []) if (!regionIds.has(region)) fail(s.id, `unknown region ${region}`);

  const seen = new Set([s.id]);
  for (let parent = s.parent; parent; parent = byId.get(parent)?.parent) {
    if (!byId.has(parent)) { fail(s.id, `unknown parent ${parent}`); break; }
    if (seen.has(parent)) { fail(s.id, 'cycle in the hierarchy'); break; }
    seen.add(parent);
  }

  if (s.system === 'genital' && !s.sex) fail(s.id, 'genital without sex');
  if (s.flags?.includes('moved-inside') && !s.modelNote) fail(s.id, 'moved without a note that tells from where and by which source');
  if (s.parent && byId.get(s.parent)?.sex && byId.get(s.parent).sex !== s.sex) fail(s.id, `sex other than that of ${s.parent}`);

  checkSources(s.id, s);
  for (const field of TEXTS) if (s[field]) bilingual(s.id, field, s[field]);
  for (const [field, value] of Object.entries(s.muscle ?? {})) bilingual(s.id, `muscle.${field}`, value);

  if (s.review === 'reviewed') {
    if (!s.description || !s.function) fail(s.id, 'reviewed without description or function');
    if (!s.sources.some((source) => !NAMING_ONLY.has(source.ref))) fail(s.id, 'reviewed without a source for the text');
  } else if (s.review === 'in-review') {
    for (const field of [...TEXTS, 'muscle', 'relations']) if (s[field]) fail(s.id, `in review but has ${field}`);
    if (s.textFrom && byId.get(s.textFrom)?.review !== 'reviewed') fail(s.id, `text from ${s.textFrom}, which is not reviewed`);
  } else fail(s.id, `unknown review status ${s.review}`);

  const targets = new Map();
  for (const { type, to } of s.relations ?? []) {
    if (!RELATIONS.has(type)) fail(s.id, `unknown relation ${type}`);
    if (!byId.has(to)) fail(s.id, `relation to unknown ${to}`);
    if (to === s.id) fail(s.id, 'relation to itself');
    targets.set(to, [...(targets.get(to) ?? []), type]);
  }
  for (const [to, types] of targets) {
    for (const [a, b] of Object.entries(OPPOSITE)) {
      if (types.includes(a) && types.includes(b)) fail(s.id, `${a} and ${b} to ${to}`);
      const back = (byId.get(to)?.relations ?? []).filter((r) => r.to === s.id).map((r) => r.type);
      for (const side of [a, b]) if (types.includes(side) && back.includes(side)) fail(s.id, `${side} to ${to} contradicts the other end`);
    }
    const back = (byId.get(to)?.relations ?? []).filter((r) => r.to === s.id).map((r) => r.type);
    if (types.includes('adjacent') && [...types, ...back].some((type) => POSITIONS.has(type))) fail(s.id, `adjacent to ${to} repeats a more precise relation`);
    for (const type of types) if (!POSITIONS.has(type) && type !== 'articulates-with' && back.includes(type)) fail(s.id, `${type} ${to} is recorded at both ends`);
  }

  for (const part of s.spans ?? []) if (!drawn.has(part)) fail(s.id, `made of ${part}, which is not in the 3D model`);
  const noGeometry = s.flags?.includes('no-geometry');
  if (s.layer && !s.spans && !drawn.has(s.id)) fail(s.id, 'missing from the 3D model');
  if (noGeometry && !drawn.has(s.anchor)) {
    const children = structures.some((c) => c.parent === s.anchor);
    if (!s.anchor || (!children && !drawn.has(s.anchor))) fail(s.id, 'without geometry and without anchor');
  }
}
for (const id of drawn) if (!byId.has(id)) fail(id, 'in the 3D model but not in the content');
for (const s of systems) { bilingual(s.id, 'name', s.name); checkSources(s.id, s); }
for (const r of references) { bilingual(r.id, 'detail', r.detail); bilingual(r.id, 'use', r.use); if (!r.license) fail(r.id, 'without license'); }
for (const c of corrections) bilingual(c.id, 'text', c.text);
for (const key of new Set([...Object.keys(pt), ...Object.keys(en)])) if (!pt[key] || !en[key]) fail(`i18n ${key}`, 'missing in one language');

const all = (test) => structures.filter(test).length;
const reviewed = (s) => s.review === 'reviewed';
const summary = {
  entries: structures.length,
  structures: all((s) => s.kind === 'structure'),
  groups: all((s) => s.kind === 'group'),
  'in the 3D model': drawn.size,
  'text only (no geometry)': all((s) => s.flags?.includes('no-geometry')),
  reviewed: all(reviewed),
  '  with clinical note': all((s) => reviewed(s) && s.clinical),
  '  with variation note': all((s) => reviewed(s) && s.variation),
  'text of the group': all((s) => s.textFrom),
  'in review, name only': all((s) => !reviewed(s) && !s.textFrom),
  relations: structures.reduce((n, s) => n + (s.relations?.length ?? 0), 0),
};
for (const [label, value] of Object.entries(summary)) console.log(`${label.padEnd(26)}${value}`);
console.log('\nreviewed / total by system');
for (const { id, name } of systems) {
  const own = structures.filter((s) => s.system === id);
  console.log(`  ${name.en.padEnd(36)}${own.filter(reviewed).length} / ${own.length}`);
}
if (errors.length) {
  console.error(`\n${errors.length} problems`);
  for (const error of errors.slice(0, 60)) console.error(`  ${error}`);
  process.exit(1);
}
console.log('\nNo problems found.');
