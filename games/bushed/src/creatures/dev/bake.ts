// Dumps a procedurally built creature model for the Blender rebake (tools/blender/lowpoly/rebake.py): the skinned
// geometry in model space (+y up, +z forward, metres), the bones (names, parents, model-space joints) and the colour,
// sd and fur pages, freshly built (no cache, no baked glb).
//   window.__bake.dump(id) -> { verts, normals, uvs, skinIndex, skinWeight, index, bones, tex, sd, fur }
//   (pages as { W, H, b64 } RGBA); ids: bigfoot granny gumberoo dingbat squonk hidebehind agropelter snag teakettler wasset
import { BAKED } from '../cache';
import * as C from '../index';
import * as K from '../cryptids';

BAKED.off = true;
type M = { geo: import('three').BufferGeometry; tex: import('three').DataTexture; sd: import('three').DataTexture; fur?: import('three').DataTexture; bones: { name: string; parent: number; pos: number[] }[] };
const LOAD: Record<string, () => Promise<M>> = {
  bigfoot: () => C.bigfootModelAsync({ cache: false }) as Promise<M>, granny: () => C.grannyModelAsync({ cache: false }) as Promise<M>,
  gumberoo: () => C.gumberooModelAsync({ cache: false }) as Promise<M>, dingbat: () => C.dingbatModelAsync({ cache: false }) as Promise<M>,
  squonk: () => K.squonkModelAsync({ cache: false }) as Promise<M>, hidebehind: () => K.hidebehindModelAsync({ cache: false }) as Promise<M>,
  agropelter: () => K.agropelterModelAsync({ cache: false }) as Promise<M>, snag: () => K.snagModelAsync({ cache: false }) as Promise<M>,
  teakettler: () => K.teakettlerModelAsync({ cache: false }) as Promise<M>, wasset: () => K.wassetModelAsync({ cache: false }) as Promise<M>,
};
function b64(u8: Uint8Array): string { let s = ''; const n = 0x8000; for (let i = 0; i < u8.length; i += n) s += String.fromCharCode(...u8.subarray(i, i + n)); return btoa(s); }
const page = (t?: import('three').DataTexture) => { if (!t) return null; const im = t.image as { data: Uint8Array; width: number; height: number }; return { W: im.width, H: im.height, b64: b64(im.data) }; };
async function dump(id: string) {
  const m = await LOAD[id]();
  const g = m.geo, A = (n: string) => g.attributes[n] ? Array.from(g.attributes[n].array as ArrayLike<number>) : null;
  return { id, verts: A('position'), normals: A('normal'), uvs: A('uv'), skinIndex: A('skinIndex'), skinWeight: A('skinWeight'), index: g.index ? Array.from(g.index.array) : null, bones: m.bones, tex: page(m.tex), sd: page(m.sd), fur: page(m.fur) };
}
(window as unknown as { __bake: unknown }).__bake = { ready: true, dump, ids: Object.keys(LOAD) };
