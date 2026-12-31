import { mkdir, readFile, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

const json = async (file) => JSON.parse(await readFile(file, 'utf8'));

/** Reads every content file. The JSON in content/ is the single source of truth for anatomical data. */
export async function readContent(root) {
  const dir = path.join(root, 'content');
  const files = (await readdir(path.join(dir, 'structures'))).filter((f) => f.endsWith('.json')).sort();
  const structures = [];
  for (const file of files) {
    const system = path.basename(file, '.json');
    for (const record of await json(path.join(dir, 'structures', file))) structures.push({ ...record, system });
  }
  const [systems, regions, references, corrections] = await Promise.all(
    ['systems', 'regions', 'references', 'model-corrections'].map((name) => json(path.join(dir, `${name}.json`))),
  );
  return { structures, systems, regions, references, corrections };
}

const TEXT_FIELDS = ['description', 'function', 'muscle', 'variation', 'clinical', 'modelNote', 'relations', 'sources', 'neighbours', 'anchor'];

/** Splits the records into a small index (names, tree) and the long texts, loaded after the first paint. */
export async function compileContent(root, outDir) {
  const { structures, systems, regions, references, corrections } = await readContent(root);
  const details = {};
  const split = (key) => (record) => {
    const entry = { ...record };
    const detail = {};
    for (const field of TEXT_FIELDS) {
      if (field in entry) detail[field] = entry[field];
      delete entry[field];
    }
    details[key(record)] = detail;
    return entry;
  };
  const index = structures.map(split((r) => r.id));
  const systemIndex = systems.map(split((r) => `system:${r.id}`));
  await mkdir(outDir, { recursive: true });
  await writeFile(path.join(outDir, 'index.json'), JSON.stringify({ systems: systemIndex, regions, structures: index }));
  await writeFile(path.join(outDir, 'details.json'), JSON.stringify({ details, references, corrections }));
  return { structures: structures.length };
}
