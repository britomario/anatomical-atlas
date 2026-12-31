import { watch } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import esbuild from 'esbuild';
import { bundleOptions, writeStatic } from './lib/bundle.mjs';
import { serve } from './lib/serve.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const out = path.join(root, '.dev');
const port = Number(process.env.PORT ?? 5173);

await writeStatic(root, out);
const ctx = await esbuild.context(bundleOptions(root, out, true));
await ctx.watch();

let timer;
for (const target of ['content', 'public', 'index.html']) {
  watch(path.join(root, target), { recursive: true }, () => {
    clearTimeout(timer);
    timer = setTimeout(() => writeStatic(root, out).catch((e) => console.error(String(e))), 150);
  });
}
await serve(out, port);
console.log(`Atlas: http://localhost:${port}`);
