import { render } from 'preact';
import { Atlas } from './data/atlas';
import type { DetailsFile, IndexFile, ManifestFile } from './data/types';
import { go } from './scene/navigate';
import { app } from './state/app';
import { startRouting } from './state/route';
import { App } from './ui/App';
import './ui/styles.css';

async function json<T>(url: string): Promise<T> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`${url}: ${response.status}`);
  return response.json() as Promise<T>;
}

render(<App />, document.getElementById('app')!);
try {
  const texts = json<DetailsFile>('./data/details.json');
  const [index, manifest] = await Promise.all([json<IndexFile>('./data/index.json'), json<ManifestFile>('./models/manifest.json')]);
  const atlas = new Atlas(index, manifest);
  // A link opens a panel at once, so it waits for the texts; the bare body does not.
  const linked = location.hash.length > 2;
  app.set({ atlas, details: linked ? await texts : null });
  startRouting();
  if (!linked) app.set({ details: await texts });
  // What stands in for a structure without geometry is only known now.
  const { selection } = app.get();
  if (selection && !atlas.partsOf(selection).length) go(selection);
} catch (error) {
  console.error(error);
  app.set({ failure: 'data' });
}
