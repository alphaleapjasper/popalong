// Squeezes the cast of a film for the web: node studio/shots/pack.mjs <from-dir> <to-dir> <name...>
// Writes <to-dir>/full/<name>.glb, and a lighter one for phones in <to-dir>/small. The pictures are made by print.py.
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { Logger, NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression, EXTTextureWebP, KHRMeshQuantization } from '@gltf-transform/extensions';
import { meshopt, prune, simplifyPrimitive, weldPrimitive } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';

const [from, to, ...names] = process.argv.slice(2);
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions([EXTMeshoptCompression, EXTTextureWebP, KHRMeshQuantization]).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
/** Things that the app picks up and moves itself. Squeezing a shape moves it as well, so the two have to be kept apart. */
const HELD = ['helmet'];

for (const name of names) {
  for (const size of ['full', 'small']) {
    const document = (await io.readBinary(new Uint8Array(await readFile(`${from}/${name}.glb`)))).setLogger(new Logger(Logger.Verbosity.ERROR));
    const root = document.getRoot();
    for (const node of root.listNodes().filter((n) => HELD.includes(n.getName()) && n.getMesh())) {
      const shape = document.createNode(`${node.getName()}-shape`).setMesh(node.getMesh());
      node.setMesh(null).addChild(shape);
    }
    for (const texture of root.listTextures()) {
      const [wide] = texture.getSize();
      const isColour = !/normal|orm|Image_[12]/.test(texture.getName());
      const goal = size === 'full' ? wide : Math.max(512, wide / 2);
      texture.setImage(new Uint8Array(await sharp(texture.getImage()).resize(goal, goal, { kernel: 'lanczos3' }).webp({ quality: isColour ? 88 : 80, alphaQuality: 95, effort: 6 }).toBuffer()));
    }
    if (size === 'small') {
      for (const mesh of root.listMeshes()) {
        for (const part of mesh.listPrimitives()) {
          // Nobody's face gets simpler.
          if (part.listTargets().length || part.getIndices().getCount() < 15000) continue;
          weldPrimitive(part);
          simplifyPrimitive(part, { simplifier: MeshoptSimplifier, ratio: 0.45, error: 0.0015 });
        }
      }
    }
    await document.transform(prune({ keepAttributes: false }), meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12, quantizeGeneric: 8, quantizeWeight: 8 }));
    await mkdir(`${to}/${size}`, { recursive: true });
    const file = await io.writeBinary(document);
    await writeFile(`${to}/${size}/${name}.glb`, file);
    console.log(size, name, Math.round(file.length / 1024), 'KB', root.listMeshes().flatMap((m) => m.listPrimitives()).reduce((n, p) => n + p.getIndices().getCount() / 3, 0), 'triangles');
  }
}
