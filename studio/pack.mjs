// Squeezes raw models for the web: node studio/pack.mjs <from-dir> <to-dir> [name...]
// Phones get a second, simpler copy of each in <to-dir>/small.
import { mkdir, readdir, readFile, writeFile } from 'node:fs/promises';
import { NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression, KHRMeshQuantization } from '@gltf-transform/extensions';
import { meshopt, simplify } from '@gltf-transform/functions';
import { Logger } from '@gltf-transform/core';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';

const [from, to, ...only] = process.argv.slice(2);
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
await mkdir(`${to}/small`, { recursive: true });
const io = new NodeIO()
  .registerExtensions([EXTMeshoptCompression, KHRMeshQuantization])
  .registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });

const names = only.length ? only : (await readdir(from)).filter((f) => f.endsWith('.glb')).map((f) => f.slice(0, -4));
const quiet = new Logger(Logger.Verbosity.ERROR);
const squeeze = () => meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 13, quantizeNormal: 8, quantizeGeneric: 8, quantizeWeight: 8 });
const totals = { full: 0, small: 0 };
for (const name of names) {
  const document = (await io.readBinary(new Uint8Array(await readFile(`${from}/${name}.glb`)))).setLogger(quiet);
  const lighter = (await io.readBinary(new Uint8Array(await readFile(`${from}/small/${name}.glb`)))).setLogger(quiet);
  await document.transform(squeeze());
  // The error is a share of the model's size, small enough to keep every eye and whisker.
  await lighter.transform(simplify({ simplifier: MeshoptSimplifier, ratio: 0.4, error: 0.004 }), squeeze());
  const [full, small] = [await io.writeBinary(document), await io.writeBinary(lighter)];
  totals.full += full.length;
  totals.small += small.length;
  await Promise.all([writeFile(`${to}/${name}.glb`, full), writeFile(`${to}/small/${name}.glb`, small)]);
}
console.log(`${names.length} models, ${Math.round(totals.full / 1024)} KB, or ${Math.round(totals.small / 1024)} KB for phones`);
