import { rm } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import esbuild from 'esbuild';
import { bundleOptions, writeStatic } from './lib/bundle.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const out = path.join(root, 'dist');

await rm(out, { recursive: true, force: true });
const structures = await writeStatic(root, out);
await esbuild.build(bundleOptions(root, out, false));
console.log(`dist/ ready: ${structures} records`);
