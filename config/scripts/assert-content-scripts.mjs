import { readFile } from 'node:fs/promises';
import { resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const configDirectory = resolve(fileURLToPath(new URL('..', import.meta.url)));
const distDirectory = resolve(configDirectory, '..', 'dist');
const manifest = JSON.parse(await readFile(resolve(distDirectory, 'manifest.json'), 'utf8'));
const scriptPaths = [...new Set((manifest.content_scripts || []).flatMap((entry) => entry.js || []))];
if (scriptPaths.length === 0) throw new Error('No manifest content scripts were found in dist/manifest.json.');
const hasModuleSyntax = (source) =>
  /(?:^|[;\n])\s*(?:import(?:\s|\{|\*|'|")|export(?:\s|\{|\*))/m.test(source) ||
  /\bimport\s*\(/.test(source);

for (const [syntax, source] of [
  ['static import', 'import "./module.js";'],
  ['dynamic import', 'const modulePromise = import("./module.js");'],
  ['export', 'export { value };'],
]) {
  if (!hasModuleSyntax(source)) throw new Error(`Content-script module syntax assertion missed its ${syntax} fixture.`);
}
if (hasModuleSyntax('(() => { const value = 1; })();')) {
  throw new Error('Content-script module syntax assertion rejected a classic-script fixture.');
}

for (const scriptPath of scriptPaths) {
  const filePath = resolve(distDirectory, scriptPath);
  const source = await readFile(filePath, 'utf8');
  if (!source.trim()) throw new Error(`Manifest content script is empty: ${scriptPath}`);
  if (hasModuleSyntax(source)) {
    throw new Error(`Manifest content script must be standalone classic JavaScript with no imports/exports: ${scriptPath}`);
  }
}

console.log(`Verified ${scriptPaths.length} manifest content script(s) are standalone classic scripts.`);
