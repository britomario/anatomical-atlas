import { cp, mkdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { compileContent } from './content.mjs';

export const bundleOptions = (root, outDir, dev) => ({
  absWorkingDir: root,
  entryPoints: { app: 'src/main.tsx', decoder: 'src/viewer/decoder.worker.ts' },
  outdir: path.join(outDir, 'assets'),
  bundle: true,
  format: 'esm',
  target: ['es2022', 'chrome111', 'firefox113', 'safari16.4'],
  jsx: 'automatic',
  jsxImportSource: 'preact',
  minify: !dev,
  sourcemap: dev ? 'inline' : false,
  external: ['/fonts/*', '../fonts/*'],
  define: { 'process.env.NODE_ENV': dev ? '"development"' : '"production"' },
  legalComments: 'none',
  logLevel: 'info',
});

/** Copies the static files and compiles the anatomical data next to the bundle. */
export async function writeStatic(root, outDir) {
  await mkdir(outDir, { recursive: true });
  await cp(path.join(root, 'public'), outDir, { recursive: true });
  const { structures } = await compileContent(root, path.join(outDir, 'data'));
  const html = await readFile(path.join(root, 'index.html'), 'utf8');
  await writeFile(path.join(outDir, 'index.html'), html);
  return structures;
}
