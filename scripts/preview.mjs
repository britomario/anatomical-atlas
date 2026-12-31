import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { serve } from './lib/serve.mjs';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const port = Number(process.env.PORT ?? 4173);
await serve(path.join(root, 'dist'), port, { cache: true });
console.log(`Atlas (production build): http://localhost:${port}`);
