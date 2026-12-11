import { readFile, writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { join } from 'node:path';

const [emulator, output, ...entries] = process.argv.slice(2);
if (!emulator || !output || !entries.length) {
  throw new Error('usage: wp5_fat16.mjs EMULATOR OUTPUT GUEST_PATH=LOCAL_FILE ...');
}
const { createBlankImage, findByPath, readFileBytes, writeFileAtPath } = await import(
  pathToFileURL(join(emulator, 'frontend/src/lib/fat16.ts')).href
);
const image = createBlankImage(32 * 1024 * 1024);
const written = new Set();
for (const entry of entries) {
  const match = /^([A-Za-z0-9_./-]+)=(.+)$/.exec(entry);
  if (!match || match[1].split('/').some(part => !part || part === '.' || part === '..')) {
    throw new Error(`Invalid card entry: ${entry}`);
  }
  const [, guestPath, localFile] = match;
  const key = guestPath.toUpperCase();
  if (written.has(key)) throw new Error(`Duplicate card entry: ${guestPath}`);
  written.add(key);
  const bytes = await readFile(localFile);
  const result = writeFileAtPath(image, guestPath, bytes, { mtimeMs: Date.UTC(2025, 0, 1, 12) });
  if (!result.ok || result.replaced) {
    throw new Error(`Cannot add ${guestPath}: ${result.reason ?? 'name collision'}`);
  }
  const record = findByPath(image, guestPath);
  if (!record || !Buffer.from(readFileBytes(image, record)).equals(bytes)) {
    throw new Error(`Host round trip failed for ${guestPath}`);
  }
}
await writeFile(output, image, { flag: 'wx' });
