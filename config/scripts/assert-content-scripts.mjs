import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const configDirectory = resolve(fileURLToPath(new URL('..', import.meta.url)));
const distDirectory = resolve(configDirectory, '..', 'dist');
const manifest = JSON.parse(await readFile(resolve(distDirectory, 'manifest.json'), 'utf8'));
const scriptPaths = [...new Set((manifest.content_scripts || []).flatMap((entry) => entry.js || []))];
if (scriptPaths.length === 0) throw new Error('No manifest content scripts were found in dist/manifest.json.');

for (const scriptPath of scriptPaths) {
  const filePath = resolve(distDirectory, scriptPath);
  const source = await readFile(filePath, 'utf8');
  if (!source.trim()) throw new Error(`Manifest content script is empty: ${scriptPath}`);
  if (/(?:^|[;\n])\s*(?:import(?:\s|\{|\*|'|")|export(?:\s|\{|\*))/m.test(source)) {
    throw new Error(`Manifest content script must be a standalone classic script with no top-level imports/exports: ${scriptPath}`);
  }
}

console.log(`Verified ${scriptPaths.length} manifest content script(s) are standalone classic scripts.`);
