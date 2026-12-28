// Squeezes the cast of a film for the web: node studio/shots/pack.mjs <from-dir> <to-dir> <name...>
// Writes <to-dir>/full/<name>.glb, and a lighter one for phones in <to-dir>/small. The pictures are made by print.py.
import { mkdir, readFile, writeFile } from 'node:fs/promises';
import { Logger, NodeIO } from '@gltf-transform/core';
import { EXTMeshoptCompression, EXTTextureWebP, KHRMeshQuantization } from '@gltf-transform/extensions';
import { joinPrimitives, meshopt, prune, simplifyPrimitive, transformPrimitive, weldPrimitive } from '@gltf-transform/functions';
import { MeshoptDecoder, MeshoptEncoder, MeshoptSimplifier } from 'meshoptimizer';
import sharp from 'sharp';

const [from, to, ...names] = process.argv.slice(2);
await Promise.all([MeshoptDecoder.ready, MeshoptEncoder.ready, MeshoptSimplifier.ready]);
const io = new NodeIO().registerExtensions([EXTMeshoptCompression, EXTTextureWebP, KHRMeshQuantization]).registerDependencies({ 'meshopt.decoder': MeshoptDecoder, 'meshopt.encoder': MeshoptEncoder });
/** Things that the app picks up and moves itself. Squeezing a shape moves it as well, so the two have to be kept apart. */
const HELD = ['helmet', 'visor'];
/** Whoever is one of many wears the same as somebody else, and hides behind a visor: only the shape is written down again, with fewer triangles. */
const LIKE = { crew: { of: 'firefighter', without: ['cap', 'wet', 'eye', 'lash', 'flesh', 'mouth'], moves: ['idle', 'wave'], share: { full: { skin: 0.12, turnout: 0.4, glove: 0.4, hood: 0.35, shell: 0.22, visor: 0.4 }, small: { skin: 0.08, turnout: 0.2, glove: 0.16, hood: 0.2, shell: 0.12, visor: 0.25 } } } };
/** Machines are made of many parts. Those that never move against each other can be drawn at once. */
const JOINED = ['engine', 'police', 'copter', 'biplane', 'basket'];
/** What is left of the triangles of some of her parts. The sizes of the errors make sure that nobody sees it. */
const SHARE = { full: { skin: 0.4, gear: 0.42, parts: 0.42, mouth: 0.4, suit: 0.36, cap: 0.6, shell: 0.8, turnout: 0.75, glove: 0.8 }, small: { skin: 0.24, gear: 0.22, parts: 0.25, mouth: 0.15, suit: 0.4, cap: 0.4, lash: 0.99, shell: 0.22, turnout: 0.34, glove: 0.3, hood: 0.4, visor: 0.5 } };

/** What has folds, seams and a picture of its slopes: where fewer triangles would pull the picture out of place, they stay. */
const FOLDED = ['turnout', 'glove'];
function fewer(part, share) {
  const [at, slope, uv] = ['POSITION', 'NORMAL', 'TEXCOORD_0'].map((k) => part.getAttribute(k));
  const n = at.getCount();
  const [places, more] = [new Float32Array(n * 3), new Float32Array(n * 5)];
  for (let i = 0; i < n; i++) { places.set(at.getElement(i, []), i * 3); more.set(slope.getElement(i, []), i * 5); more.set(uv.getElement(i, []), i * 5 + 3); }
  const index = new Uint32Array(part.getIndices().getArray());
  const [kept] = MeshoptSimplifier.simplifyWithAttributes(index, places, 3, more, 5, [0.35, 0.35, 0.35, 6, 6], null, Math.floor((index.length * share) / 3) * 3, 0.02, []);
  part.getIndices().setArray(n > 65535 ? new Uint32Array(kept) : new Uint16Array(kept));
}

for (const name of names) {
  for (const size of ['full', 'small']) {
    const document = (await io.readBinary(new Uint8Array(await readFile(`${from}/${LIKE[name]?.of ?? name}.glb`)))).setLogger(new Logger(Logger.Verbosity.ERROR));
    const root = document.getRoot();
    for (const node of root.listNodes().filter((n) => HELD.includes(n.getName()) && n.getMesh())) {
      const shape = document.createNode(`${node.getName()}-shape`).setMesh(node.getMesh());
      node.setMesh(null).addChild(shape);
    }
    const like = LIKE[name];
    if (like) {
      const own = (thing) => thing.getName().replace(/\.\d+$/, '');
      for (const mesh of root.listMeshes()) for (const part of mesh.listPrimitives()) if (like.without.includes(own(part.getMaterial()))) mesh.removePrimitive(part);
      for (const mesh of root.listMeshes()) if (!mesh.listPrimitives().length) mesh.dispose();
      for (const animation of root.listAnimations()) if (!like.moves.includes(animation.getName())) animation.dispose();
      for (const texture of root.listTextures()) texture.dispose();
    }
    // The picture on her hood is drawn by the app, so nobody here knows that its place is needed.
    const knitted = root.listMaterials().some((m) => m.getName().startsWith('hood'));
    for (const mesh of root.listMeshes()) for (const part of mesh.listPrimitives()) if (/^(hood|wet|eye|lash|mouth|visor)/.test(part.getMaterial()?.getName() ?? '')) part.setAttribute('TANGENT', null);
    // Folds that come and go need their slopes written down too. Those of a face do not show.
    for (const mesh of root.listMeshes()) for (const part of mesh.listPrimitives()) if (!part.getMaterial()?.getName().startsWith('hood')) for (const target of part.listTargets()) target.setAttribute('NORMAL', null);
    if (JOINED.includes(name)) for (const joint of root.listNodes()) {
      const parts = joint.listChildren().filter((n) => { const mesh = n.getMesh(); return mesh && !n.listChildren().length && mesh.listPrimitives().length === 1 && mesh.listPrimitives()[0].getMaterial()?.getName().startsWith('machine') && mesh.listParents().filter((p) => p.propertyType === 'Node').length === 1; });
      if (parts.length < 2) continue;
      for (const part of parts) transformPrimitive(part.getMesh().listPrimitives()[0], part.getMatrix());
      const one = joinPrimitives(parts.map((part) => part.getMesh().listPrimitives()[0]));
      const mesh = document.createMesh(`${joint.getName()}-all`).addPrimitive(one);
      joint.addChild(document.createNode(`${joint.getName()}-all`).setMesh(mesh));
      for (const part of parts) part.dispose();
    }
    for (const texture of root.listTextures()) {
      const [wide, high] = texture.getSize();
      const isColour = !/normal|orm|Image_[12]/.test(texture.getName());
      // The picture of a slope goes wrong in blocks long before one of a colour does.
      const isSlope = /normal/.test(texture.getName());
      const goal = size === 'full' ? wide : Math.max(512, wide / 2);
      texture.setImage(new Uint8Array(await sharp(texture.getImage()).resize(goal, Math.round((goal * high) / wide), { kernel: 'lanczos3' }).webp({ quality: isColour ? 88 : isSlope ? 86 : 78, alphaQuality: 95, effort: 6 }).toBuffer()));
    }
    for (const mesh of root.listMeshes()) {
      for (const part of mesh.listPrimitives()) {
        const share = (like?.share ?? SHARE)[size][part.getMaterial()?.getName().replace(/\.\d+$/, '')] ?? (size === 'small' && part.getIndices().getCount() > 15000 ? 0.45 : 1);
        if (share === 1) continue;
        weldPrimitive(part);
        if (FOLDED.includes(part.getMaterial()?.getName().replace(/\.\d+$/, ''))) { fewer(part, share); continue; }
        simplifyPrimitive(part, { simplifier: MeshoptSimplifier, ratio: share, error: size === 'small' ? 0.0015 : 0.0004 });
      }
    }
    // Her wet eyes keep something in the place where others say how a picture lies on them. Nothing may think that nobody needs it.
    const wet = root.listMaterials().filter((m) => m.getName().startsWith('wet'));
    for (const material of wet) if (!like) material.setBaseColorTexture(root.listTextures()[0]);
    await document.transform(prune({ keepAttributes: Boolean(like) || knitted }));
    for (const material of wet) material.setBaseColorTexture(null);
    await document.transform( meshopt({ encoder: MeshoptEncoder, level: 'high', quantizePosition: 14, quantizeNormal: 10, quantizeTexcoord: 12, quantizeGeneric: 8, quantizeWeight: 8 }));
    await mkdir(`${to}/${size}`, { recursive: true });
    const file = await io.writeBinary(document);
    await writeFile(`${to}/${size}/${name}.glb`, file);
    console.log(size, name, Math.round(file.length / 1024), 'KB', root.listMeshes().flatMap((m) => m.listPrimitives()).reduce((n, p) => n + p.getIndices().getCount() / 3, 0), 'triangles');
  }
}
