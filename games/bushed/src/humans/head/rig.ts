// r7-faces: a real head for a person. The MakeHuman CC0 head (decimated to ~3k triangles), shaped per person from
// sparse shape deltas (sex, age, build, the look's face), skinned to GG's neck and head bones (so it keeps every
// walk, gesture and look-at), with morph targets for the face (jaw, blinks, smile, frown, brows, pucker, squint...),
// eyeballs that turn toward what the person looks at, eyebrow and eyelash cards, hair cards, beard and moustache
// shells, glasses and hats. One skinned mesh (skin, cards, beard, hair as material groups) + two eyes + extras.
//
//   const rig = attachHead(human, look);       // human: the GG Human built with { noHead: true }
//   human.faceRig = rig;                        // Human.updateFace drives rig.update() every frame
import * as THREE from 'three';
import type { Human } from '../gg/Human';
import type { Expr } from '../gg/types';
import type { HumanLook } from '../looks';
import { BONE_INDEX } from '../gg/body';
import { headData, headTex, type HeadData } from './data';
import { recipe, type HeadRecipe } from './params';
import { skinTexture, skinTone } from './skin';
import { buildGlasses, buildHat, hatLine } from './extras';
import { crunchTexture } from '../../gfx/crunch';
import { G } from '../../gfx/globals';

// morph targets the rig drives (MakeHuman expression units)
const MORPHS = ['jaw', 'blinkL', 'blinkR', 'smile', 'frown', 'browUp', 'browDown', 'browInner', 'pucker', 'squint', 'wideEyes', 'sneer', 'wide', 'part'] as const;
type Morph = typeof MORPHS[number];

const _v = new THREE.Vector3(), _v2 = new THREE.Vector3(), _m = new THREE.Matrix4(), _e = new THREE.Euler(), _q = new THREE.Quaternion();
const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
const smooth = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };

// ------------------------------------------------------------------------------------------------ shared pieces
let eyeGeo: THREE.BufferGeometry | null = null;
/** a unit eyeball looking down +z: a sphere with the cornea bulging in front, the iris mapped from the front */
function eyeGeometry(): THREE.BufferGeometry {
  if (eyeGeo) return eyeGeo;
  const g = new THREE.SphereGeometry(1, 22, 14);
  g.rotateX(Math.PI / 2);   // poles on z: the front pole is the pupil
  const p = g.attributes.position as THREE.BufferAttribute, uv = g.attributes.uv as THREE.BufferAttribute;
  const c0 = Math.cos(0.72);
  for (let i = 0; i < p.count; i++) {
    let x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    // the iris disc as seen from the front (0.49 of the radius) fills 0.25 of the texture's width around its centre
    uv.setXY(i, 0.5 + x * 0.505, 0.5 + y * 0.505);
    if (z > c0) { const k = 1 + 0.075 * Math.pow((z - c0) / (1 - c0), 1.6); x *= k; y *= k; z *= k; }
    p.setXYZ(i, x, y, z);
  }
  g.computeVertexNormals();
  eyeGeo = g;
  return g;
}
const eyeMats = new Map<string, THREE.MeshPhysicalMaterial>();
function eyeMaterial(k: string): THREE.MeshPhysicalMaterial {
  let m = eyeMats.get(k);
  if (!m) {
    const t = crunchTexture(headTex('eye_' + k + '.jpg'));
    m = new THREE.MeshPhysicalMaterial({ map: t, color: 0xe6e2de, roughness: 0.32, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.04, envMapIntensity: 1.2 });
    m.name = 'eye:' + k;
    eyeMats.set(k, m);
  }
  return m;
}
const cardTex = new Map<string, THREE.Texture>();
/** brows (left half) + lashes (right half) in one texture: one draw call for both */
function cardsTexture(brow: string, lash: string): THREE.Texture {
  const key = brow + '|' + lash;
  let t = cardTex.get(key);
  if (t) return t;
  const c = document.createElement('canvas'); c.width = 512; c.height = 256;
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  const load = (f: string) => new Promise<HTMLImageElement>((res, rej) => { const im = new Image(); im.onload = () => res(im); im.onerror = rej; im.src = 'assets/humans/' + f; });
  Promise.all([load('brow_' + brow + '.png'), load('lash_' + lash + '.png')]).then(([a, b]) => {
    const g = c.getContext('2d')!;
    g.drawImage(a, 0, 0, 256, 256); g.drawImage(b, 256, 0, 256, 256);
    tex.needsUpdate = true;
    crunchTexture(tex);
  }).catch(() => { /* no cards */ });
  cardTex.set(key, tex);
  return tex;
}

// ------------------------------------------------------------------------------------------------ the rig
export class HeadRig {
  readonly mesh: THREE.SkinnedMesh;
  readonly eyes: THREE.Mesh[] = [];
  readonly extras: THREE.Object3D[] = [];
  readonly R: HeadRecipe;
  private mi: number[];
  private cur = new Float32Array(MORPHS.length);
  private eyeAim = [0, 0];
  private eyeRest: THREE.Vector3[] = [];
  private lids = 0;
  private skinMat: THREE.MeshStandardMaterial;
  private mats: THREE.Material[] = [];
  private beardSoft: THREE.MeshStandardMaterial | null = null;
  private eyeLocal = new THREE.Vector3();
  private hair: THREE.Mesh | null = null;
  private cardsMat: THREE.Material | null = null;
  private lod = -1;
  private disposed = false;

  constructor(readonly human: Human, look: HumanLook, d: HeadData, recipeIn?: HeadRecipe) {
    const P = human.P, J = human.J, spec = human.spec;
    const R = this.R = recipeIn ?? recipe(look, spec.skin, d.man.skins || [], d.man.eyes || []);
    const c = d.man.counts, ND = c.head, NR = d.rows;
    // ---- shape: neutral + the person's deltas (metres, MakeHuman space)
    const rows = new Float32Array(d.arr('neutral') as Float32Array);
    for (const [k, w] of Object.entries(R.w)) {
      const dd = d.deltas.get(k);
      if (!dd) continue;
      for (let n = 0; n < dd.i.length; n++) { const r = dd.i[n] * 3, q = n * 3; rows[r] += dd.v[q] * w; rows[r + 1] += dd.v[q + 1] * w; rows[r + 2] += dd.v[q + 2] * w; }
    }
    // ---- fit to GG's proportions: crown-to-chin = the head height, chin on GG's chin, the skull centred on GG's
    const L = (n: string) => { const r = d.lm[n] * 3; return new THREE.Vector3(rows[r], rows[r + 1], rows[r + 2]); };
    const crown = L('crown'), chin = L('chin'), occ = L('occiput'), brow = L('browMid');
    const s = (P.crown - P.chin) * (R.kid ? 0.93 : 0.94) / (crown.y - chin.y);
    const czMH = (occ.z + brow.z) / 2;
    const ty = P.chin + 0.006 * P.hu / 0.24, tz = P.hcz + 0.01 * P.hu / 0.24;
    for (let i = 0; i < NR; i++) {
      const r = i * 3;
      rows[r] = rows[r] * s; rows[r + 1] = (rows[r + 1] - chin.y) * s + ty; rows[r + 2] = (rows[r + 2] - czMH) * s + tz;
    }
    const lm = (n: string, out = new THREE.Vector3()) => { const r = d.lm[n] * 3; return out.set(rows[r], rows[r + 1], rows[r + 2]); };
    // expression deltas, scaled
    const ex: Float32Array[] = MORPHS.map((k) => {
      const a = new Float32Array(NR * 3), dd = d.deltas.get(k);
      if (dd) for (let n = 0; n < dd.i.length; n++) { const r = dd.i[n] * 3, q = n * 3; a[r] = dd.v[q] * s; a[r + 1] = dd.v[q + 1] * s; a[r + 2] = dd.v[q + 2] * s; }
      return a;
    });
    // ---- head vertex normals (smooth across UV seams) for the base and every morph
    const tris = d.arr('head:tris') as Uint16Array;
    const rowNormals = (X: Float32Array) => {
      const N = new Float32Array(ND * 3);
      for (let t = 0; t < tris.length; t += 3) {
        const a = tris[t] * 3, b = tris[t + 1] * 3, cc = tris[t + 2] * 3;
        const e1x = X[b] - X[a], e1y = X[b + 1] - X[a + 1], e1z = X[b + 2] - X[a + 2];
        const e2x = X[cc] - X[a], e2y = X[cc + 1] - X[a + 1], e2z = X[cc + 2] - X[a + 2];
        const nx = e1y * e2z - e1z * e2y, ny = e1z * e2x - e1x * e2z, nz = e1x * e2y - e1y * e2x;
        for (const v of [a, b, cc]) { N[v] += nx; N[v + 1] += ny; N[v + 2] += nz; }
      }
      for (let i = 0; i < ND * 3; i += 3) { const l = Math.hypot(N[i], N[i + 1], N[i + 2]) || 1; N[i] /= l; N[i + 1] /= l; N[i + 2] /= l; }
      return N;
    };
    const N0 = rowNormals(rows);
    const NM = ex.map((a) => { const X = new Float32Array(rows); for (let i = 0; i < ND * 3; i++) X[i] += a[i]; return rowNormals(X); });

    // ---- the geometry, built group by group
    const pos: number[] = [], nrm: number[] = [], uv: number[] = [], col: number[] = [], skI: number[] = [], skW: number[] = [], idx: number[] = [];
    const mpos: number[][] = MORPHS.map(() => []), mnrm: number[][] = MORPHS.map(() => []);
    const groups: { start: number; count: number; mat: number }[] = [];
    const bHead = BONE_INDEX.head, bNeck = BONE_INDEX.neck, bChest = BONE_INDEX.chest;
    const yNeck = J.neck[1], yHead = J.head[1];
    const pushV = (x: number, y: number, z: number, nx: number, ny: number, nz: number, u: number, v: number, cr: number, cg: number, cb: number, ca: number, skin: boolean) => {
      pos.push(x, y, z); nrm.push(nx, ny, nz); uv.push(u, v); col.push(cr, cg, cb, ca);
      if (skin) {
        // the neck blends chest -> neck -> head; the jaw and the face ride the head (a plane tilted up toward the nape)
        const yy = y + (z - P.hcz) * 0.45;
        const h = smooth(yNeck + (yHead - yNeck) * 0.45, yHead - (yHead - yNeck) * 0.05, yy);
        const lo = smooth(yNeck + 0.01, yNeck - 0.035, y) * (1 - h);
        skI.push(bHead, bNeck, bChest, 0); skW.push(h, Math.max(0, 1 - h - lo), lo, 0);
      } else { skI.push(bHead, 0, 0, 0); skW.push(1, 0, 0, 0); }
      return pos.length / 3 - 1;
    };
    const group = (start: number, mat: number) => { groups.push({ start, count: idx.length - start, mat }); };

    // 0: skin (+ teeth and tongue in their patches)
    const vmap = d.arr('head:vmap') as Uint16Array, huv = d.arr('head:uv') as Float32Array, hidx = d.arr('head:index') as Uint16Array;
    const base = 0;
    for (let i = 0; i < vmap.length; i++) {
      const r = vmap[i], q = r * 3;
      const isHead = r < ND;
      const nx = isHead ? N0[q] : 0, ny = isHead ? N0[q + 1] : 0, nz = isHead ? N0[q + 2] : 1;
      pushV(rows[q], rows[q + 1], rows[q + 2], nx, ny, nz, huv[i * 2], 1 - huv[i * 2 + 1], 1, 1, 1, 1, true);   // stored v-down
      for (let k = 0; k < MORPHS.length; k++) {
        mpos[k].push(ex[k][q], ex[k][q + 1], ex[k][q + 2]);
        if (isHead) mnrm[k].push(NM[k][q] - nx, NM[k][q + 1] - ny, NM[k][q + 2] - nz); else mnrm[k].push(0, 0, 0);
      }
    }
    for (let t = 0; t < hidx.length; t++) idx.push(base + hidx[t]);
    group(0, 0);

    // bound attachments: p = A + u (B - A) + v (C - A) + h s n   (A, B, C: head rows)
    const evalBound = (bind: Float32Array, i: number, X: Float32Array, dx: Float32Array | null, out: THREE.Vector3, nOut?: THREE.Vector3) => {
      const t = bind[i * 4] | 0, u = bind[i * 4 + 1], v = bind[i * 4 + 2], h = bind[i * 4 + 3] * s;
      const a = tris[t * 3] * 3, b = tris[t * 3 + 1] * 3, cc = tris[t * 3 + 2] * 3;
      const g = (k: number) => X[k] + (dx ? dx[k] : 0);
      const ax = g(a), ay = g(a + 1), az = g(a + 2);
      const e1x = g(b) - ax, e1y = g(b + 1) - ay, e1z = g(b + 2) - az, e2x = g(cc) - ax, e2y = g(cc + 1) - ay, e2z = g(cc + 2) - az;
      let nx = e1y * e2z - e1z * e2y, ny = e1z * e2x - e1x * e2z, nz = e1x * e2y - e1y * e2x;
      const l = Math.hypot(nx, ny, nz) || 1; nx /= l; ny /= l; nz /= l;
      out.set(ax + u * e1x + v * e2x + h * nx, ay + u * e1y + v * e2y + h * ny, az + u * e1z + v * e2z + h * nz);
      if (nOut) {
        // smooth: the vertex normals of the triangle, interpolated
        const w0 = 1 - u - v;
        nOut.set(N0[a] * w0 + N0[b] * u + N0[cc] * v, N0[a + 1] * w0 + N0[b + 1] * u + N0[cc + 1] * v, N0[a + 2] * w0 + N0[b + 2] * u + N0[cc + 2] * v).normalize();
      }
      return out;
    };
    const attach = (name: string, matI: number, rgb: number[], uvMap: (u: number, v: number) => [number, number], morphs: boolean, keep?: (p: THREE.Vector3) => boolean, normalMix = 1) => {
      if (!d.has('a:' + name + ':bind')) return;
      const bind = d.arr('a:' + name + ':bind') as Float32Array, auv = d.arr('a:' + name + ':uv') as Float32Array, aidx = d.arr('a:' + name + ':index') as Uint16Array;
      const n = auv.length / 2, start = idx.length, first = pos.length / 3;
      const P0: THREE.Vector3[] = [];
      for (let i = 0; i < n; i++) {
        const p = evalBound(bind, i, rows, null, new THREE.Vector3(), _v2);
        P0.push(p);
        const [uu, vv] = uvMap(auv[i * 2], 1 - auv[i * 2 + 1]);   // stored v-down
        pushV(p.x, p.y, p.z, _v2.x, _v2.y, _v2.z, uu, vv, rgb[0], rgb[1], rgb[2], 1, false);
        for (let k = 0; k < MORPHS.length; k++) {
          if (morphs) { const q = evalBound(bind, i, rows, ex[k], _v); mpos[k].push(q.x - p.x, q.y - p.y, q.z - p.z); }
          else mpos[k].push(0, 0, 0);
          mnrm[k].push(0, 0, 0);
        }
      }
      // hair cards: their own geometric normals blended with the scalp's (volume, but lit like the head)
      if (normalMix < 1) {
        const gn = new Float32Array(n * 3);
        for (let t = 0; t < aidx.length; t += 3) {
          const a = P0[aidx[t]], b = P0[aidx[t + 1]], cc = P0[aidx[t + 2]];
          _v.subVectors(b, a).cross(_v2.subVectors(cc, a));
          for (const k of [aidx[t], aidx[t + 1], aidx[t + 2]]) { gn[k * 3] += _v.x; gn[k * 3 + 1] += _v.y; gn[k * 3 + 2] += _v.z; }
        }
        for (let i = 0; i < n; i++) {
          _v.set(gn[i * 3], gn[i * 3 + 1], gn[i * 3 + 2]).normalize();
          const o = (first + i) * 3;
          _v2.set(nrm[o], nrm[o + 1], nrm[o + 2]);
          if (_v.dot(_v2) < 0) _v.negate();
          _v.lerp(_v2, normalMix).normalize();
          nrm[o] = _v.x; nrm[o + 1] = _v.y; nrm[o + 2] = _v.z;
        }
      }
      for (let t = 0; t < aidx.length; t += 3) {
        if (keep && !(keep(P0[aidx[t]]) && keep(P0[aidx[t + 1]]) && keep(P0[aidx[t + 2]]))) continue;
        idx.push(first + aidx[t], first + aidx[t + 1], first + aidx[t + 2]);
      }
      if (idx.length > start) group(start, matI);
    };
    // 1: brows + lashes (one texture: brows left half, lashes right half)
    const bc = R.browCol.map((v) => v / 255);
    const brStart = idx.length;
    attach('brow_' + R.brow, 1, bc, (u, v) => [u * 0.5, v], true);
    attach('lash_' + R.lash, 1, [1, 1, 1], (u, v) => [0.5 + u * 0.5, v], true);
    if (groups.length && groups[groups.length - 1].mat === 1 && groups.length > 2 && groups[groups.length - 2].mat === 1) {
      // merge the two card groups into one draw
      const b2 = groups.pop()!, b1 = groups.pop()!; groups.push({ start: b1.start, count: b1.count + b2.count, mat: 1 });
    }
    void brStart;
    // 2: beard and moustache shells
    const hatKind = spec.hat?.kind || null;
    const hl = hatKind ? hatLine(lm('browMid').y, P.hu, hatKind) : Infinity;
    this.beard(d, rows, N0, ex, s, pushV, mpos, mnrm, idx, group);
    // hair cards: their own rigid mesh on the head bone (no morphs to carry); under a hat only what hangs below it
    let hairGeo: THREE.BufferGeometry | null = null;
    if (R.hair && R.hair !== 'receding' && d.has('a:hair_' + R.hair + ':bind')) {   // (a receding fringe is cards with the beard's)
      const name = 'hair_' + R.hair;
      // under a hat: what hangs below the band at the sides and the back (a fringe cut by the band would be a patch)
      const front = tz + 0.035 * P.hu / 0.24;
      const keep = hatKind ? (p: THREE.Vector3) => (p.y < hl - 0.004 && (p.z < front || Math.abs(p.x) > 0.062)) || (R.hair === 'ponytail' && p.z < P.hcz - P.hd * 0.7 && p.y < hl + 0.02) : null;
      const bind = d.arr('a:' + name + ':bind') as Float32Array, auv = d.arr('a:' + name + ':uv') as Float32Array, aidx = d.arr('a:' + name + ':index') as Uint16Array;
      const n = auv.length / 2;
      const hp = new Float32Array(n * 3), hn = new Float32Array(n * 3), hu = new Float32Array(n * 2), gn = new Float32Array(n * 3);
      const P0: THREE.Vector3[] = [];
      for (let i = 0; i < n; i++) {
        const p = evalBound(bind, i, rows, null, new THREE.Vector3(), _v2);
        P0.push(p);
        hp[i * 3] = p.x - J.head[0]; hp[i * 3 + 1] = p.y - J.head[1]; hp[i * 3 + 2] = p.z - J.head[2];
        hn[i * 3] = _v2.x; hn[i * 3 + 1] = _v2.y; hn[i * 3 + 2] = _v2.z;
        hu[i * 2] = auv[i * 2]; hu[i * 2 + 1] = 1 - auv[i * 2 + 1];
      }
      const hi: number[] = [];
      for (let t = 0; t < aidx.length; t += 3) {
        const a = P0[aidx[t]], b = P0[aidx[t + 1]], cc = P0[aidx[t + 2]];
        _v.subVectors(b, a).cross(_v2.subVectors(cc, a));
        for (const k of [aidx[t], aidx[t + 1], aidx[t + 2]]) { gn[k * 3] += _v.x; gn[k * 3 + 1] += _v.y; gn[k * 3 + 2] += _v.z; }
        if (!keep || (keep(a) && keep(b) && keep(cc))) hi.push(aidx[t], aidx[t + 1], aidx[t + 2]);
      }
      // the cards' own normals blended with the scalp's: volume, but lit like the head beneath
      for (let i = 0; i < n; i++) {
        _v.set(gn[i * 3], gn[i * 3 + 1], gn[i * 3 + 2]).normalize();
        _v2.set(hn[i * 3], hn[i * 3 + 1], hn[i * 3 + 2]);
        if (_v.dot(_v2) < 0) _v.negate();
        _v.lerp(_v2, 0.55).normalize();
        hn[i * 3] = _v.x; hn[i * 3 + 1] = _v.y; hn[i * 3 + 2] = _v.z;
      }
      if (hi.length) {
        hairGeo = new THREE.BufferGeometry();
        hairGeo.setAttribute('position', new THREE.BufferAttribute(hp, 3));
        hairGeo.setAttribute('normal', new THREE.BufferAttribute(hn, 3));
        hairGeo.setAttribute('uv', new THREE.BufferAttribute(hu, 2));
        hairGeo.setIndex(hi);
        hairGeo.computeBoundingSphere();
      }
    }

    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
    geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 4));
    geo.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(skI, 4));
    geo.setAttribute('skinWeight', new THREE.Float32BufferAttribute(skW, 4));
    geo.setIndex(idx);
    geo.morphAttributes.position = mpos.map((a) => new THREE.Float32BufferAttribute(a, 3));
    // (morph normals left out: half the memory; the lids and the jaw keep their rest shading, which reads fine)
    geo.morphTargetsRelative = true;
    for (const g of groups) geo.addGroup(g.start, g.count, g.mat);
    // r8-humans: the beard drawn twice: an opaque pass for the strand cores, then a blended pass for the soft edges
    const bg = groups.find((g) => g.mat === 2);
    if (bg) geo.addGroup(bg.start, bg.count, 4);
    geo.computeBoundingSphere();

    // ---- materials
    const sk = skinTexture(d, R, rows); // r8-humans: rows for the stubble zone
    const bald = look.hair.style === 'bald' || look.hair.style === 'receding' || look.hair.style === 'thin';
    const skinMat = this.skinMat = new THREE.MeshStandardMaterial({ map: sk.tex, roughness: bald ? 0.8 : 0.64, metalness: 0 });
    skinMat.name = 'head:skin';
    void sk.ready.then((t) => {
      if (!t || this.disposed) { t?.dispose(); return; }
      const old = skinMat.map; skinMat.map = t; old?.dispose();
      // the body's bare skin is the same photo: give it the same tone
      const tone = skinTone(R), br = human.bodyRig as unknown as { tint?(c: THREE.Color): void } | null;
      if (tone && br?.tint) br.tint(tone);
    });
    const cardsMat = new THREE.MeshStandardMaterial({ map: cardsTexture(R.brow, R.lash), vertexColors: true, transparent: true, depthWrite: false, roughness: 0.8, alphaTest: 0.02 });
    cardsMat.name = 'head:cards';
    const beardTex = headTex('beardstrands.png'); // r8-humans: thin strands (tools/blender/heads/make_beard_strands.py)
    const beardMat = new THREE.MeshStandardMaterial({ map: beardTex /* r8-humans: smooth strands, no crunch */, color: new THREE.Color().setRGB(...(R.beardCol.map((v) => Math.min(1, v / 255 * (v > 150 ? 1 : 1.4))) as [number, number, number]), THREE.SRGBColorSpace), vertexColors: true, alphaTest: 0.4, side: THREE.DoubleSide, roughness: 0.85, envMapIntensity: 0.18 });
    beardMat.name = 'head:beard';
    beardMat.alphaTest = 0.88;
    const beardSoft = this.beardSoft = new THREE.MeshStandardMaterial({ map: beardMat.map, color: beardMat.color, vertexColors: true, transparent: true, depthWrite: false, alphaTest: 0.03, side: THREE.DoubleSide, roughness: 0.85, envMapIntensity: 0.18 });
    beardSoft.name = 'head:beardSoft';
    const hairMat = new THREE.MeshStandardMaterial({ map: R.hairTex ? crunchTexture(headTex('hair_' + R.hairTex + '.png')) : null, color: new THREE.Color().setRGB(...(R.hairCol.map((v) => v / 255) as [number, number, number]), THREE.SRGBColorSpace), alphaTest: 0.42, side: THREE.DoubleSide, roughness: 0.75, envMapIntensity: 0.45 });
    hairMat.name = 'head:hair';
    wetHead(skinMat); wetHead(cardsMat); wetHead(beardMat, 'core'); wetHead(beardSoft, 'soft'); wetHead(hairMat, true);
    this.mats = [skinMat, cardsMat, beardMat, hairMat, beardSoft];
    this.cardsMat = cardsMat;
    const mesh = this.mesh = new THREE.SkinnedMesh(geo, this.mats);
    mesh.name = 'head';
    mesh.castShadow = true; mesh.receiveShadow = true;
    mesh.frustumCulled = false;
    human.root.add(mesh);
    mesh.bind(human.mesh.skeleton, human.mesh.bindMatrix);
    this.mi = MORPHS.map((_, i) => i);
    mesh.morphTargetInfluences = new Array(MORPHS.length).fill(0);

    // ---- eyes: children of the head bone, at the eye centres (rest pose: bones are axis-aligned)
    const er = d.man.eyeRadius * s * 0.97;
    for (const n of ['eyeL', 'eyeR']) {
      const e = new THREE.Mesh(eyeGeometry(), eyeMaterial(R.eye));
      const c0 = lm(n);
      e.position.set(c0.x - J.head[0], c0.y - J.head[1], c0.z - J.head[2]);
      e.scale.setScalar(er);
      e.name = n;
      e.castShadow = false; e.receiveShadow = true;
      human.b.head.add(e);
      this.eyes.push(e);
      this.eyeRest.push(e.position.clone());
    }
    this.eyeLocal.copy(this.eyeRest[0]).add(this.eyeRest[1]).multiplyScalar(0.5);
    if (hairGeo) {
      const hm = this.hair = new THREE.Mesh(hairGeo, hairMat);
      hm.name = 'hair'; hm.castShadow = false; hm.receiveShadow = true;
      human.b.head.add(hm);
    }
    // ---- glasses and a hat (rigid on the head bone)
    const headJ = new THREE.Vector3(J.head[0], J.head[1], J.head[2]);
    if (spec.glasses) { const gl = buildGlasses(spec.glasses, { eyeL: lm('eyeL'), eyeR: lm('eyeR'), earL: lm('earL'), earR: lm('earR'), noseTip: lm('noseTip'), browMid: lm('browMid'), occiput: lm('occiput'), eyeR0: er }, headJ); human.b.head.add(gl); this.extras.push(gl); }
    if (spec.hat) { const h = buildHat(spec.hat, { P, rows, ND, tris, browY: lm('browMid').y, zc: tz, earL: lm('earL'), earR: lm('earR'), hair: !!R.hair }, headJ); if (h) { human.b.head.add(h); this.extras.push(h); } }
  }

  /**
   * Beard and moustache as layered hair cards: clumps rooted on the jaw, chin and upper lip, growing out and down
   * (longer at the chin, drooping over the lip for a walrus), an inner layer of short dense clumps under an outer
   * layer of long ones, each a tapered strand texture with its own shade (salt and pepper with age).
   */
  private beard(d: HeadData, rows: Float32Array, N0: Float32Array, ex: Float32Array[], s: number,
    pushV: (x: number, y: number, z: number, nx: number, ny: number, nz: number, u: number, v: number, cr: number, cg: number, cb: number, ca: number, skin: boolean) => number,
    mpos: number[][], mnrm: number[][], idx: number[], group: (start: number, mat: number) => void): void {
    const R = this.R, P = this.human.P;
    const tris = d.arr('head:tris') as Uint16Array, mask = d.arr('head:mask') as Uint16Array;
    const mouth = new THREE.Vector3(rows[d.lm.mouth * 3], rows[d.lm.mouth * 3 + 1], rows[d.lm.mouth * 3 + 2]);
    const chin = new THREE.Vector3(rows[d.lm.chin * 3], rows[d.lm.chin * 3 + 1], rows[d.lm.chin * 3 + 2]);
    const start = idx.length;
    let seed = (this.human.spec.seed * 7919 + 13) >>> 0;
    const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
    const grey = clamp((R.age - 0.55) * 1.6, 0, 0.6) * (R.beardCol[0] > 150 ? 0 : 1);
    const layers: { m: number; inner: boolean; density: number; len: (y: number, under: number) => number; droop: number; width: number }[] = [];
    if (R.beardLen > 0) {
      const full = R.beardLen > 0.012;
      // (r8-humans: many thin strand cards, not a few broad shards; denser along the jaw)
      layers.push({ m: 2, inner: true, density: 38000, len: () => (full ? 0.012 : 0.007) * (0.8 + 0.4 * rnd()), droop: 0.5, width: 0.008 });
      layers.push({ m: 2, inner: false, density: 21000, len: (y, under) => (full ? 0.021 + 0.028 * under : 0.012 + 0.008 * under) * (0.75 + 0.5 * rnd()), droop: 0.75, width: 0.009 });
    }
    if (R.must !== 'none') {
      const walrus = R.must === 'walrus';
      layers.push({ m: 3, inner: true, density: walrus ? 90000 : 76000, len: () => (walrus ? 0.014 : 0.0055) * (0.85 + 0.3 * rnd()), droop: 0.9, width: walrus ? 0.01 : 0.008 });
      layers.push({ m: 3, inner: false, density: walrus ? 60000 : 44000, len: () => (walrus ? 0.02 : 0.0075) * (0.85 + 0.3 * rnd()), droop: walrus ? 1.0 : 0.85, width: walrus ? 0.011 : 0.009 });
    }
    // a fringe of short hair round the sides and back of a bald or thinning head (the scalp layer is the stubble)
    const fringe = R.hair === 'receding';
    const lightHair = R.beardCol[0] > 150;
    const lum = (c: number[]) => 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2];
    const fringeTint = lum(R.hairCol) / Math.max(1, lum(R.beardCol));
    if (fringe) {
      layers.push({ m: 1, inner: true, density: 20000, len: () => 0.012 * (0.8 + 0.4 * rnd()), droop: 0.35, width: 0.009 });
      layers.push({ m: 1, inner: false, density: 11000, len: () => 0.018 * (0.8 + 0.4 * rnd()), droop: 0.45, width: 0.01 });
    }
    if (!layers.length) return;
    const A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), p = new THREE.Vector3(), n = new THREE.Vector3(), dir = new THREE.Vector3(), w = new THREE.Vector3();
    const down = new THREE.Vector3(0, -1, 0);
    for (const Ly of layers) {
      const mk = (r: number) => mask[r * 5 + Ly.m] / 255;
      for (let t = 0; t < tris.length; t += 3) {
        const ia = tris[t], ib = tris[t + 1], ic = tris[t + 2];
        let ma = mk(ia), mb = mk(ib), mc = mk(ic);
        if (Ly.m === 3) {
          // the philtrum: the mask leaves the lip's middle bare, a moustache doesn't
          const ph = (r: number) => { const x = rows[r * 3], y = rows[r * 3 + 1], z = rows[r * 3 + 2]; return Math.abs(x) < 0.016 && y > mouth.y + 0.001 && y < mouth.y + 0.017 && z > mouth.z - 0.012 ? 0.9 : 0; };
          ma = Math.max(ma, ph(ia)); mb = Math.max(mb, ph(ib)); mc = Math.max(mc, ph(ic));
        }
        if (Math.max(ma, mb, mc) < 0.25) continue;
        A.set(rows[ia * 3], rows[ia * 3 + 1], rows[ia * 3 + 2]); B.set(rows[ib * 3], rows[ib * 3 + 1], rows[ib * 3 + 2]); C.set(rows[ic * 3], rows[ic * 3 + 1], rows[ic * 3 + 2]);
        const area = B.clone().sub(A).cross(C.clone().sub(A)).length() / 2;
        let cnt = area * Ly.density * ((ma + mb + mc) / 3);
        for (; cnt > 0; cnt--) {
          if (cnt < 1 && rnd() > cnt) break;
          let u = rnd(), v = rnd(); if (u + v > 1) { u = 1 - u; v = 1 - v; }
          const w0 = 1 - u - v;
          const m = ma * w0 + mb * u + mc * v;
          if (m < 0.3 + rnd() * 0.25) continue;   // a ragged, tapered edge
          p.set(0, 0, 0).addScaledVector(A, w0).addScaledVector(B, u).addScaledVector(C, v);
          n.set(N0[ia * 3] * w0 + N0[ib * 3] * u + N0[ic * 3] * v, N0[ia * 3 + 1] * w0 + N0[ib * 3 + 1] * u + N0[ic * 3 + 1] * v, N0[ia * 3 + 2] * w0 + N0[ib * 3 + 2] * u + N0[ic * 3 + 2] * v).normalize();
          // under the mouth and toward the chin the beard is longest
          const under = Ly.m === 2 ? clamp((mouth.y - 0.01 - p.y) / 0.05, 0, 1) * clamp(1 - Math.abs(p.x) / 0.06, 0.3, 1) : 0;
          // (r8-humans: shorter on the sides of the jaw, so the outline stays close to the face)
          const len = Ly.len(p.y, under) * (0.55 + 0.45 * m) * (Ly.m === 2 && !Ly.inner ? 0.62 + 0.38 * under + 0.25 * (rnd() - 0.5) : 1);
          // combed down along the face (gravity, a little standing off the skin); under the chin toward the point;
          // a moustache hangs over the lip as a curtain, only its ends sweep out
          if (Ly.m === 1) dir.set(0, -0.75, -0.6); else dir.copy(down);   // a fringe is combed down and back
          dir.addScaledVector(n, -dir.dot(n));                         // in the skin's tangent plane
          if (dir.lengthSq() < 1e-4) dir.copy(down);
          dir.normalize().addScaledVector(n, Ly.m === 1 ? 0.06 : Ly.m === 3 ? 0.22 : Ly.inner ? 0.12 : 0.2);
          if (Ly.m === 3 && Math.abs(p.x) > 0.022) dir.x += Math.sign(p.x) * 0.25;
          if (Ly.m === 2 && n.y < -0.3) dir.addScaledVector(chin.clone().sub(p).setY(0), 2);
          dir.normalize();
          // r8-humans: not combed flat: each clump leans its own way (a turn about the skin normal), bends as it
          // goes (the tip swings sideways), and a few beard clumps are stray wisps, thinner, longer, standing off
          const wisp = Ly.m === 2 && !Ly.inner && rnd() < 0.06;
          dir.applyAxisAngle(n, (rnd() - 0.5) * (Ly.m === 3 ? 0.35 : Ly.inner ? 0.45 : 0.7));
          w.crossVectors(dir, n);
          if (w.lengthSq() < 1e-6) w.set(1, 0, 0);
          w.normalize();
          const bend = (rnd() - 0.5) * (Ly.m === 3 ? 0.25 : 0.6);
          const L2 = wisp ? len * 1.35 : len;
          const side0 = w.clone();
          w.multiplyScalar(Ly.width * (wisp ? 0.5 : 0.8 + 0.4 * rnd()) / 2);
          // (r8-humans: a tight silhouette: rooted in the skin, lying close along the face)
          const root = p.clone().addScaledVector(n, Ly.inner ? 0.0006 : 0.0014);
          const mid = root.clone().addScaledVector(dir, L2 * 0.5).addScaledVector(n, L2 * (wisp ? 0.07 : Ly.inner ? 0.015 : 0.03)).addScaledVector(side0, bend * L2 * 0.15);
          const tip = mid.clone().addScaledVector(dir, L2 * 0.5).addScaledVector(down, L2 * 0.12 * Ly.droop).addScaledVector(n, wisp ? L2 * 0.03 : -L2 * 0.06).addScaledVector(side0, bend * L2 * 0.45);
          const col = Math.floor(rnd() * 4) * 0.25;
          const shade = (Ly.inner ? 0.64 : 0.92) * (0.86 + 0.28 * rnd());   // the under layer darker: depth in the beard
          // salt and pepper per card: white, mid grey and dark pepper strands in a grey beard (warm pepper), white
          // strands among the dark with age, and a little warm / cool drift card to card
          let g = 1, tr = 1, tg = 1, tb = 1;
          const pick = rnd();
          if (lightHair) { if (pick < 0.38) g = 1.12; else if (pick < 0.72) g = 0.86; else { g = 0.5; tr = 1.04; tg = 0.97; tb = 0.88; } }
          else if (pick < grey) g = 1.9;
          else if (pick > 0.92) g = 1.25;   // a sun-bleached strand
          const drift = (rnd() - 0.5) * 0.08;
          tr *= 1 + drift; tb *= 1 - drift;
          const sh = Math.min(1.6, shade * g) * (Ly.m === 1 ? fringeTint : 1);
          const rowsAt = [ia, ib, ic], wts = [w0, u, v];
          const ids: number[] = [];
          const taper = Ly.m === 3 ? [1, 0.95, 0.8] : [1, 0.92, 0.72];   // a moustache is a mat; a beard card ends in a frayed tuft, not a point (r8-humans)
          for (const [pt, vv, k] of [[root, 1, taper[0]], [mid, 0.5, taper[1]], [tip, 0.02, taper[2]]] as [THREE.Vector3, number, number][]) {
            for (const side of [-1, 1]) {
              const q = pt.clone().addScaledVector(w, side * k);
              const rootDark = vv > 0.9 ? (lightHair ? 0.8 : 0.72) : vv > 0.4 ? (lightHair ? 0.95 : 0.9) : 1;   // darker at the roots (gently: a strong ramp per card reads as scales)
              const sv = sh * rootDark;
              ids.push(pushV(q.x, q.y, q.z, n.x, n.y, n.z, col + (side < 0 ? 0.01 : 0.24), vv, sv * tr, sv * tg, sv * tb, 1, false));
              for (let mi = 0; mi < MORPHS.length; mi++) {
                let dx = 0, dy = 0, dz = 0;
                for (let j = 0; j < 3; j++) { const rq = rowsAt[j] * 3; dx += ex[mi][rq] * wts[j]; dy += ex[mi][rq + 1] * wts[j]; dz += ex[mi][rq + 2] * wts[j]; }
                mpos[mi].push(dx, dy, dz); mnrm[mi].push(0, 0, 0);
              }
            }
          }
          idx.push(ids[0], ids[1], ids[3], ids[0], ids[3], ids[2], ids[2], ids[3], ids[5], ids[2], ids[5], ids[4]);
        }
      }
    }
    void s; void P;
    if (idx.length > start) group(start, 2);
  }

  /**
   * Every frame (from Human.updateFace): the expression -> morph weights (eased), blinks, the eyes on what the
   * person looks at (or their glances and darts), the jaw with the syllables.
   */
  update(E: Expr, blink: number, eyeX: number, eyeY: number, dt: number, target: THREE.Vector3 | null): void {
    // level of detail from the camera's distance: eyes, brows and lashes, glasses go first; far away, no face work
    const hb = this.human.b.head;
    hb.getWorldPosition(_v2);
    const dist = _v2.distanceTo(G.uCamPos.value);
    const lod = dist < 9 ? 0 : dist < 20 ? 1 : dist < 40 ? 2 : 3;
    if (lod !== this.lod) {
      this.lod = lod;
      if (this.cardsMat) this.cardsMat.visible = lod <= 1;
      if (this.beardSoft) this.beardSoft.visible = lod <= 1;
      for (const e of this.eyes) e.visible = lod <= 1;
      for (const x of this.extras) if (x.name === 'glasses') x.visible = lod <= 1;
    }
    if (lod >= 3) return;
    const want = this.cur;
    const tgt = (k: Morph, v: number, rate: number) => {
      const i = MORPHS.indexOf(k);
      want[i] += (v - want[i]) * Math.min(1, dt * rate);
    };
    const open = Math.max(0, E.open);
    tgt('jaw', clamp(open * 0.11, 0, 0.55), 26);
    tgt('part', clamp(open * 0.35 + E.teeth * 0.2, 0, 0.8), 26);
    tgt('pucker', clamp(E.round * 0.55, 0, 0.7), 20);
    tgt('smile', clamp(E.corner * 0.33, 0, 0.85), 10);
    tgt('frown', clamp(-E.corner * 0.42, 0, 0.7), 10);
    tgt('squint', clamp(E.cheek * 0.38, 0, 0.6), 10);
    tgt('browUp', clamp(E.brow * 0.34, 0, 0.95), 10);
    tgt('browDown', clamp(-E.brow * 0.7 + E.furrow * 0.55 + Math.max(0, -E.inner) * 0.2, 0, 0.9), 10);
    tgt('browInner', clamp(E.inner * 0.33, 0, 0.8), 10);
    tgt('wideEyes', clamp((E.upper - 1) * 1.8, 0, 0.7), 12);
    tgt('sneer', clamp(E.sneer * 0.35, 0, 0.5), 10);
    tgt('wide', clamp((E.mouthW - 1) * 2.4, 0, 0.5), 14);
    // lids: the blink, a sleepy droop, and following the eyes down a little
    const droop = clamp((1 - E.upper) * 0.55, 0, 0.5) + clamp(-this.eyeAim[1] * 0.9, 0, 0.18);
    const lid = Math.max(blink, droop);
    this.lids += (lid - this.lids) * Math.min(1, dt * (blink > this.lids ? 60 : 30));
    want[MORPHS.indexOf('blinkL')] = this.lids; want[MORPHS.indexOf('blinkR')] = this.lids;
    const inf = this.mesh.morphTargetInfluences!;
    for (let i = 0; i < want.length; i++) inf[this.mi[i]] = want[i];
    // eyes
    let yaw = clamp(eyeX * 0.11, -0.5, 0.5), pitch = clamp(-eyeY * 0.08 + 0.02, -0.35, 0.3);
    if (target) {
      _m.copy(hb.matrixWorld).invert();
      _v.copy(target).applyMatrix4(_m).sub(this.eyeLocal);
      const yawT = Math.atan2(_v.x, _v.z), pitchT = Math.atan2(_v.y, Math.hypot(_v.x, _v.z));
      if (Math.abs(yawT) < 1.2) { yaw = clamp(yawT + eyeX * 0.012, -0.55, 0.55); pitch = clamp(pitchT, -0.4, 0.32); }
    }
    const k = Math.min(1, dt * 22);
    this.eyeAim[0] += (yaw - this.eyeAim[0]) * k; this.eyeAim[1] += (pitch - this.eyeAim[1]) * k;
    for (let i = 0; i < 2; i++) {
      // a touch of convergence when the target is close
      // r8-humans: each eye turns in by its own angle to the target (half the eye spacing over the distance), not twice
      // that (which read as cross-eyed in a close-up)
      const conv = target ? Math.atan(Math.abs(this.eyeRest[0].x - this.eyeRest[1].x) / 2 / Math.max(0.35, _v.length())) * (i === 0 ? -1 : 1) : 0;
      _e.set(-this.eyeAim[1], this.eyeAim[0] + conv, 0, 'YXZ');
      this.eyes[i].quaternion.setFromEuler(_e);
    }
    void _q;
  }

  /**
   * r8-humans: sew the neck onto the body. The head's own neck weights (chest -> neck -> head by height) are not the
   * body's (MakeHuman's, folded onto the same bones), so a turn of the head opened a gap where the two meet. The
   * head's lowest few centimetres take the weights of the body vertex they sit on, blending back to their own above.
   */
  stitch(body: THREE.SkinnedMesh): void {
    const hg = this.mesh.geometry, hp = hg.attributes.position as THREE.BufferAttribute;
    const hi = hg.attributes.skinIndex as THREE.BufferAttribute, hw = hg.attributes.skinWeight as THREE.BufferAttribute;
    const bg = body.geometry, bp = bg.attributes.position as THREE.BufferAttribute;
    const bi = bg.attributes.skinIndex as THREE.BufferAttribute, bw = bg.attributes.skinWeight as THREE.BufferAttribute;
    const idx = hg.index!, g0 = hg.groups[0], end = g0 ? g0.start + g0.count : idx.count;
    const used = new Set<number>();
    for (let i = 0; i < end; i++) used.add(idx.getX(i));
    let low = Infinity;
    for (const v of used) low = Math.min(low, hp.getY(v));
    const band = 0.035, top: number[] = [];
    for (let i = 0; i < bp.count; i++) if (bp.getY(i) > low - 0.03) top.push(i);
    if (!top.length) return;
    const P = new THREE.Vector3(), Q = new THREE.Vector3();
    const acc = new Map<number, number>();
    for (const v of used) {
      const y = hp.getY(v);
      if (y > low + band) continue;
      P.fromBufferAttribute(hp, v);
      let best = -1, bd = Infinity;
      for (const q of top) { const dd = Q.fromBufferAttribute(bp, q).distanceToSquared(P); if (dd < bd) { bd = dd; best = q; } }
      if (best < 0 || bd > 0.04 * 0.04) continue;
      const k = smooth(low + band, low + 0.004, y);
      acc.clear();
      for (let j = 0; j < 4; j++) {
        const a = hi.getComponent(v, j), wa = hw.getComponent(v, j) * (1 - k);
        if (wa > 0) acc.set(a, (acc.get(a) ?? 0) + wa);
        const b = bi.getComponent(best, j), wb = bw.getComponent(best, j) * k;
        if (wb > 0) acc.set(b, (acc.get(b) ?? 0) + wb);
      }
      const four = [...acc.entries()].sort((x, z) => z[1] - x[1]).slice(0, 4);
      const sum = four.reduce((t, e) => t + e[1], 0) || 1;
      for (let j = 0; j < 4; j++) { hi.setComponent(v, j, four[j]?.[0] ?? 0); hw.setComponent(v, j, (four[j]?.[1] ?? 0) / sum); }
    }
    hi.needsUpdate = true; hw.needsUpdate = true;
  }

  dispose(): void {
    this.disposed = true;
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
    for (const m of this.mats) m.dispose();
    this.skinMat.map?.dispose();
    for (const e of this.eyes) e.removeFromParent();
    if (this.hair) { this.hair.removeFromParent(); this.hair.geometry.dispose(); }
    for (const x of this.extras) { x.removeFromParent(); x.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) m.geometry.dispose(); }); }
  }
}

/** darker and glossier in the rain (G.uWet), like the body */
function wetHead<M extends THREE.MeshStandardMaterial>(m: M, cards: boolean | 'core' | 'soft' = false): M {
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uWet = G.uWet;
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uWet;')
      .replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb *= 1.0 - 0.3 * uWet;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.35, uWet * 0.6);');
    if (cards === 'core' || cards === 'soft') {
      // r8-humans: beard strands, lit like the hair cards; the core pass only the solid strand centres (a cut at 0.88), the soft pass all the
      // fringe under it (blended), so strand edges and tips fade instead of ending in a hard cut-out
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0'));
      if (cards === 'soft') sh.fragmentShader = sh.fragmentShader.replace('#include <alphatest_fragment>', '#include <alphatest_fragment>\nif (diffuseColor.a >= 0.88) discard;');
    } else if (cards) {
      // hair cards: lit with the skin's normal on both faces (a card seen from behind is not a dark paper back), and
      // a dithered alpha test (an ordered 4x4 threshold) so strand edges and thin mip levels fray instead of
      // turning into a solid cut-out
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace('gl_FrontFacing ? 1.0 : - 1.0', '1.0'))
        .replace('#include <alphatest_fragment>', `
          #ifdef USE_ALPHATEST
          { vec2 q = mod(floor(gl_FragCoord.xy), 4.0);
            float b = mod(q.x + 2.0 * q.y, 4.0) * 0.25 + (mod(q.x, 2.0) * 2.0 + mod(q.y, 2.0)) * 0.0625;
            if (diffuseColor.a < alphaTest * (0.35 + 1.3 * b)) discard; }
          #endif`);
    }
  };
  m.customProgramCacheKey = () => (cards === 'core' || cards === 'soft' ? 'bushedHeadBeard' + cards : cards ? 'bushedHeadCards' : 'bushedHead');
  return m;
}

/** build a person's head now if the library is loaded (null otherwise) */
export function attachHead(human: Human, look: HumanLook): HeadRig | null {
  const d = headData();
  if (!d) return null;
  return new HeadRig(human, look, d);
}
