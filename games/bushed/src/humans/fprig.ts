// The first-person arms on the Gacha Garage model (ported from GG's src/game/FPBody.js buildArms / armGeometry /
// handGeometry / handColor), shared by the viewmodel (src/player/arms.ts), the station hands (src/game/cooking/hands.ts)
// and the hands on the wheel (src/vehicles/driverhands.ts), so every first-person hand in the game is the same one.
//
// r9-fp (ART DIRECTION v4: pixel art again, GG people):
//   - the sleeves are the player's own arm triangles cut out of their painted GG human (src/humans/gg: the same atlas,
//     buffalo check, cuffs, wear and photo detail as the player stand-in and the NPCs), re-skinned to an arm rig with
//     clavicles and a forearm twist bone (GG FPBody.armGeometry)
//   - the hands are GG's articulated hands (GG FPBody.handGeometry's layout and proportions): a palm, three-bone
//     fingers and a three-bone thumb; v5 direction (rounded and real): each segment a smooth 14-sided superellipse
//     tube with domed ends and smooth normals, the palm side a little pinker, nails lighter, knuckles a shade darker
//     (soft per-vertex tints); their colour is the GG painter's skin (or the work gloves' leather) on a small
//     photo-sourced swatch (gg/photo.ts: the same skin / leather photo tiles the NPC painter uses) at the NPCs'
//     128 px/m, smooth filtered; matte (roughness 0.86 skin, 0.92 leather)
//   - work gloves are the same hand in the painted gloves' leather, with a gauntlet cuff over the wrist (setGloves)
//   - ?fphand=scan brings back the round-7 photo-scanned hand and lofted flannel sleeves (src/player/fp/handscan.ts)
//
//   const rig = new FPRig(makeLook('player'));
//   parent.add(rig.mesh);                       // body space: feet at y = 0, facing +z (rig.dims.eye = the eye)
//   rig.armIK('R', wrist, handQ);               // body-space wrist target + hand frame
//   applyFingers(rig.bones, 'R', fingers);      // src/player/fp/grip.ts
//   rig.socket('R').add(tool);                  // grip at the origin, handle +Y, edge +Z
//   rig.setGloves(true);                        // leather work gloves on (tools, logs, the forge)
import * as THREE from 'three';
import type { HumanLook } from './looks';
import { makeLook } from './looks';
import { lookToSpec } from './spec';
import { Human } from './gg/Human';
import { BONE_INDEX } from './gg/body';
import { photoK, photosReady, PHOTO_TILE, PHOTO_PPM } from './gg/photo';
import { shadeInto, mixc } from './gg/paintlib';
import type { RGB } from './gg/types';
import { FINGERS, FING, THUMB, FIST_C, tdir, fpDims, makeFPSkeleton, twoBone, setFrameRot, frameRot, framePos, twistAboutY } from './rig';
import type { Dims } from './rig';
import { wetMaterial } from './model';
import { sleeveGeometry } from '../player/fp/handmesh';
import { flannelMaterial, scanSkinMaterial, scanGloveMaterial } from '../player/fp/skin';
import { fitDims, scanGeometry, scanFist, scanThumbDir } from '../player/fp/handscan';
import { setThumbRest } from '../player/fp/grip';

/** r9-fp: which hand: GG's articulated low-poly hand (default) or the round-7 scan (?fphand=scan) */
const MODE: 'gg' | 'scan' = (() => { try { return new URLSearchParams(location.search).get('fphand') === 'scan' ? 'scan' : 'gg'; } catch { return 'gg'; } })();

// ---------------------------------------------------------------- shared per look: geometry and materials
interface Parts {
  human: Human; dims: Dims; sleeves: THREE.BufferGeometry; hands: THREE.BufferGeometry; gloves: THREE.BufferGeometry | null;
  skinMat: THREE.Material; gloveMat: THREE.Material | null; mat: THREE.Material;
  /** inside the closed fist (left hand, hand-bone space) */
  fist: THREE.Vector3;
}
const cache = new Map<string, Parts>();
const keyOf = (L: HumanLook) => L.name + ':' + L.seed + ':' + JSON.stringify(L).length;
const rgbC = (c: number[]) => new THREE.Color().setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace);

function partsFor(look: HumanLook): Parts {
  const key = keyOf(look);
  const hit = cache.get(key);
  if (hit) return hit;
  const parts = MODE === 'scan' ? partsScan(look) : partsGG(look);
  cache.set(key, parts);
  return parts;
}

/** r9-fp: GG FPBody's arms: the painted sleeves of the player's own GG human + GG's articulated hands */
function partsGG(look: HumanLook): Parts {
  const spec = lookToSpec(look);
  const gl = spec.gloves ?? null;
  // the sleeves come from the person with bare hands: the wrist below the shirt cuff is skin, and the work gloves bring
  // their own gauntlet (on the hand bone) when they go on, so the same sleeves serve both
  const human = new Human({ ...spec, gloves: null });
  human.faceOn = false;
  // the painted atlas fills in over the next frames (the shared GG paint pump); make sure it gets the photo detail
  // even when no other person is being updated
  photosReady.then(() => human.finishPaint());
  const dims = fpDims(human.P, human.J);
  const { bones, byName } = makeFPSkeleton(dims);
  const bi = (n: string) => bones.indexOf(byName[n]);
  const sleeves = cutArms(human, { armL: bi('uarmL'), foreL: bi('ftwL'), armR: bi('uarmR'), foreR: bi('ftwR') }, human.P.wristY);
  const mat = wetMaterial(human.mat);
  mat.name = 'fp_sleeves';
  // GG FPBody: a little fill light of their own so your arms always read (the dark sides stay warm, not grey)
  // r9-fp v5 (realistic light): only a whisper of it now, the scene's light and shade do the work
  Object.assign(mat, { emissive: new THREE.Color(0xffffff), emissiveMap: human.tex, emissiveIntensity: 0.04 });
  // the forearm is an open tube at the wrist now (its cap would show as a dark disc round a bent wrist): the inside
  // of the cuff shows instead
  mat.side = THREE.DoubleSide;
  // the skin as the GG painter paints the hands (skinPx(c, o, 0.94) at hand height): the player's own tone
  const skin = spec.skin as RGB;
  const skinSw = swatch('skin', skin, 0.91, 0.8);
  const hands = handGeometry(dims, byName, bones, { base: skin, palm: mixc(skin, [236, 170, 160], 0.18), nail: mixc(skin, [246, 214, 206], 0.45), knuckle: mixc(skin, [150, 70, 60], 0.12) }, null);
  const skinMat = handMat('fp_skin', skinSw, 0.86, 0.04); // r9-fp v5: matte (no shine), the fill a whisper
  let gloves: THREE.BufferGeometry | null = null, gloveMat: THREE.Material | null = null;
  if (gl) {
    // GG's glovePx: leather (or knit) on the photo of it, the palm side worn paler, a darker cuff
    const col = gl.col as RGB, cuff = (gl.cuff || mixc(col, [40, 34, 40], 0.25)) as RGB;
    const gsw = swatch(gl.kind === 'knit' ? 'knit' : 'leather', col, 0.84, 2.5); // r10-humans: a shade darker, more grain (was 0.9, 2.2: smooth tan; 3.0 read as cork)
    gloves = handGeometry(dims, byName, bones, { base: col, palm: mixc(col, [235, 210, 170], 0.15).map((v) => v * 1.04) as RGB, nail: col, knuckle: mixc(col, [40, 30, 24], 0.18) },
      { col: cuff, ...wristSize(sleeves, bi('ftwL'), dims.rest.handL, Math.max(0.012, human.P.H * 0.008) + 0.016) }, 1.05); // r10-humans: a real cuff's length, a fuller glove
    gloveMat = handMat('fp_glove', gsw, 0.92, 0.04);
  }
  return { human, dims, sleeves, hands, gloves, skinMat, gloveMat, mat, fist: new THREE.Vector3(FIST_C[0] * dims.hand, FIST_C[1] * dims.hand, FIST_C[2] * dims.hand) };
}

/** round 7: the photo-scanned hand and the lofted flannel sleeves (?fphand=scan) */
function partsScan(look: HumanLook): Parts {
  const human = new Human(lookToSpec(look), { lazy: false });
  human.faceOn = false;
  const dims = fpDims(human.P, human.J);
  // the photo-textured scanned hand: the rig's knuckles go where the scan's are (src/player/fp/handscan.ts)
  fitDims(dims);
  setThumbRest(scanThumbDir());
  const { bones, byName } = makeFPSkeleton(dims);
  const bi = (n: string) => bones.indexOf(byName[n]);
  const mirror = (b: number) => { const n = bones[b]?.name ?? ''; return /L$/.test(n) ? bi(n.replace(/L$/, 'R')) : b; };
  // the painted arm only sizes the new sleeves
  const ref = cutArms(human, { armL: bi('uarmL'), foreL: bi('ftwL'), armR: bi('uarmR'), foreR: bi('ftwR') });
  const mat = flannelMaterial(look.shirt.sett, look.shirt.color ? new THREE.Color(look.shirt.color) : rgbC(human.spec.top?.col ?? [120, 40, 30]));
  const sleeves = sleeveGeometry({ dims, bi, ref, repeat: (mat.userData.repeat as number) ?? 0.07, mirror });
  ref.dispose();
  const g = human.spec.gloves;
  const hands = scanGeometry(dims, bi);
  const gloves = g ? scanGeometry(dims, bi, 0.0017) : null;
  return {
    human, dims, sleeves, hands, gloves, mat, fist: scanFist(),
    skinMat: scanSkinMaterial(new THREE.Color(1.14, 1.05, 0.97)), gloveMat: g ? scanGloveMaterial(rgbC(g.col).multiplyScalar(0.5)) : null,
  };
}

/** The person's painted arm triangles (upper arm + forearm) in body space, re-skinned onto the FP rig's bones. */
function cutArms(h: Human, map: Record<string, number>, wristY = -1): THREE.BufferGeometry {
  const src = h.mesh.geometry, si = src.attributes.skinIndex, idx = src.index!.array;
  const want = new Map<number, number>(Object.entries(map).map(([n, i]) => [BONE_INDEX[n], i]));
  const pos: number[] = [], nrm: number[] = [], uv: number[] = [], sk: number[] = [], out: number[] = [];
  const P = src.attributes.position, N = src.attributes.normal, U = src.attributes.uv;
  const remap = new Map<number, number>();
  for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i], b = idx[i + 1], c = idx[i + 2];
    if (!want.has(si.getX(a)) || !want.has(si.getX(b)) || !want.has(si.getX(c))) continue;
    // r9-fp: leave out the forearm's end cap at the wrist (flat, facing down, at the wrist's height)
    const sa = si.getX(a), atWrist = (v: number) => Math.abs(P.getY(v) - wristY) < 0.004;
    if (wristY > 0 && (sa === BONE_INDEX.foreL || sa === BONE_INDEX.foreR) && atWrist(a) && atWrist(b) && atWrist(c)) continue;
    for (const v of [a, b, c]) {
      let n = remap.get(v);
      if (n === undefined) {
        n = pos.length / 3; remap.set(v, n);
        pos.push(P.getX(v), P.getY(v), P.getZ(v)); nrm.push(N.getX(v), N.getY(v), N.getZ(v)); uv.push(U.getX(v), U.getY(v));
        sk.push(want.get(si.getX(v))!, 0, 0, 0);
      }
      out.push(n);
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(nrm, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(sk, 4));
  g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(new Float32Array(sk.length).map((_, i) => (i % 4 ? 0 : 1)), 4));
  g.setIndex(out);
  return g;
}

// ---------------------------------------------------------------- r9-fp: the hands' photo swatch
/** texels per side: one photo tile (gg/photo.ts: 48 photo pixels at the GG body density), so it repeats seamlessly */
const SW = PHOTO_TILE; // r10-humans: the photo tile at full resolution
/** swatch density in the world (texels per metre): the NPC painter's body density, 128 px/m */
const SW_PPM = PHOTO_PPM;
/**
 * A small repeating texture of the GG painter's colour for `kind` (skin, leather, knit): the base colour shaded like
 * the painter does (shadeInto, warm in the darks) on the photo tile's local contrast, one photo pixel per texel.
 * Painted flat at once and again when the photos are in. v5 direction (not pixelated, realistic): smooth (linear,
 * mipmapped) and left out of the crunch, so the skin reads as skin at arm's length, not as blocks.
 */
function swatch(kind: string, base: RGB, k: number, amt: number): THREE.CanvasTexture {
  const cv = document.createElement('canvas');
  cv.width = cv.height = SW;
  const g = cv.getContext('2d')!;
  const img = g.createImageData(SW, SW), o = new Float32Array(3);
  const paint = () => {
    for (let j = 0; j < SW; j++) for (let i = 0; i < SW; i++) {
      // the photo's pixel under this texel, kept gentle (pores, creases and grain, no blotches)
      const lim = kind === 'skin' ? 0.12 : 0.16; // r10-humans: leather keeps more of its grain
      const pk = Math.min(1 + lim, Math.max(1 - lim, photoK(kind, (i + 0.5) / SW_PPM, -(j + 0.5) / SW_PPM, 0, 0, 1, amt)));
      shadeInto(o, base, k * pk, kind === 'skin' ? 0.25 : 0.12);
      const p = (j * SW + i) * 4;
      img.data[p] = o[0]; img.data[p + 1] = o[1]; img.data[p + 2] = o[2]; img.data[p + 3] = 255;
    }
    g.putImageData(img, 0, 0);
  };
  paint();
  const t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.anisotropy = 4;
  t.userData.keepSmooth = true;
  t.name = 'fp_' + kind;
  photosReady.then(() => { paint(); t.needsUpdate = true; });
  return t;
}

function handMat(name: string, map: THREE.Texture, roughness: number, fill: number): THREE.MeshStandardMaterial {
  // the NPCs' GG material (MeshStandardMaterial, matte), the per-vertex tints in the vertex colours; GG FPBody's little
  // fill light of their own (emissive from the same swatch) so the hands always read, even in the dark
  const m = wetMaterial(new THREE.MeshStandardMaterial({ map, vertexColors: true, roughness, metalness: 0, emissive: 0xffffff, emissiveMap: map, emissiveIntensity: fill }));
  m.name = name;
  return m;
}

// ---------------------------------------------------------------- GG's hand mesh (FPBody.handGeometry)
// r9-fp (v5 direction: rounded and real, not faceted): GG's segment layout and proportions, but each segment is a
// smooth tube of NS-point superellipse rings with domed ends, smooth normals within the segment (no flat facets),
// per-vertex tints (palm side, nails, knuckles: soft, not per facet) and cylindrical swatch UVs at 128 px/m
const NS = 14;
const _e1 = new THREE.Vector3(), _e2 = new THREE.Vector3(), _fn = new THREE.Vector3(), _rf = new THREE.Vector3();
type Tint = (n: THREE.Vector3, tip: boolean, ring: number) => THREE.Color;
class HandGeo {
  pos: number[] = []; nrm: number[] = []; col: number[] = []; si: number[] = []; uv: number[] = [];
  /** a per-segment pattern offset, for the swatch UVs */
  seg = 0;
  vert(p: THREE.Vector3, n: THREE.Vector3, c: THREE.Color, bone: number, u: number, v: number) {
    this.pos.push(p.x, p.y, p.z); this.nrm.push(n.x, n.y, n.z); this.col.push(c.r, c.g, c.b); this.si.push(bone, 0, 0, 0); this.uv.push(u, v);
  }
  /** Mirror everything onto the right hand (x -> -x, bones remapped). */
  mirror(boneMap: (b: number) => number) {
    const n = this.pos.length / 9;
    for (let t = 0; t < n; t++) {
      const o = t * 9;
      for (const k of [0, 2, 1]) {
        const i = o + k * 3;
        this.pos.push(-this.pos[i], this.pos[i + 1], this.pos[i + 2]);
        this.nrm.push(-this.nrm[i], this.nrm[i + 1], this.nrm[i + 2]);
        this.col.push(this.col[i], this.col[i + 1], this.col[i + 2]);
        this.si.push(boneMap(this.si[(o / 3 + k) * 4]), 0, 0, 0);
        const u = (t * 3 + k) * 2;
        this.uv.push(this.uv[u], this.uv[u + 1]);
      }
    }
  }
  geometry() {
    const g = new THREE.BufferGeometry(), n = this.pos.length / 3;
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.nrm, 3));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2));
    g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(this.si, 4));
    g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(new Float32Array(n * 4).map((_, i) => (i % 4 ? 0 : 1)), 4));
    g.computeBoundingSphere();
    return g;
  }
}

/**
 * One rounded segment: superellipse rings stacked along y (rings: [y, hx, hz, cx?, cz?]), exponent `ex` (2 = an
 * ellipse, higher = squarer: the palm), domed at both ends, rigidly skinned to `bone`; normals smoothed across the
 * segment's own surface (area weighted), so it shades like flesh, not facets.
 */
function prism(G: HandGeo, rings: number[][], bone: number, mat: THREE.Matrix4, tint: Tint, ex = 2.3, o: { caps?: boolean; inward?: boolean } = {}) {
  const caps = o.caps ?? true, inward = !!o.inward; // r10-humans: open tubes (a glove's cuff: its outside and its lining)
  const nr = rings.length, e = 2 / ex;
  const P: THREE.Vector3[] = [], ringOf: number[] = [], U: number[] = [], V: number[] = [];
  const axis = rings.map(([y, , , cx = 0, cz = 0]) => new THREE.Vector3(cx, y, cz).applyMatrix4(mat));
  // the segment's girth (for the UVs): the widest ring's perimeter
  let per = 0;
  for (const [, hx, hz] of rings) per = Math.max(per, Math.PI * (3 * (hx + hz) - Math.sqrt((3 * hx + hz) * (hx + 3 * hz))));
  const s = SW_PPM / SW, off = G.seg * 0.37;
  rings.forEach(([y, hx, hz, cx = 0, cz = 0], r) => {
    for (let k = 0; k <= NS; k++) {
      const a = (k / NS) * Math.PI * 2, c = Math.cos(a), sn = Math.sin(a);
      const x = hx * Math.sign(c) * Math.pow(Math.abs(c), e), z = hz * Math.sign(sn) * Math.pow(Math.abs(sn), e);
      P.push(new THREE.Vector3(cx + x, y, cz + z).applyMatrix4(mat)); ringOf.push(r);
      U.push((k / NS) * per * s + off); V.push(y * s);
    }
  });
  // domed ends: a cap point a little beyond each end ring, along the segment's axis
  const dome = (i: number, j: number) => {
    const [, hx, hz] = rings[i];
    return axis[i].clone().add(_e1.subVectors(axis[i], axis[j]).normalize().multiplyScalar(0.45 * Math.min(hx, hz)));
  };
  const c0 = P.length; P.push(dome(0, 1)); ringOf.push(-1); U.push(off + per * s * 0.5); V.push(rings[0][0] * s + 0.05);
  const c1 = P.length; P.push(dome(nr - 1, nr - 2)); ringOf.push(nr); U.push(off + per * s * 0.5); V.push(rings[nr - 1][0] * s - 0.05);
  const id = (r: number, k: number) => r * (NS + 1) + k;
  // each triangle with the inside point it faces away from (the band's mid-axis; for a cap, the next ring's centre)
  const tris: number[][] = [], refs: THREE.Vector3[] = [];
  for (let r = 0; r < nr - 1; r++) {
    const mid = axis[r].clone().add(axis[r + 1]).multiplyScalar(0.5);
    for (let k = 0; k < NS; k++) {
      tris.push([id(r, k), id(r, k + 1), id(r + 1, k + 1)], [id(r, k), id(r + 1, k + 1), id(r + 1, k)]); refs.push(mid, mid);
    }
  }
  if (caps) for (let k = 0; k < NS; k++) { tris.push([c0, id(0, k + 1), id(0, k)], [c1, id(nr - 1, k), id(nr - 1, k + 1)]); refs.push(axis[1], axis[nr - 2]); }
  // orient every triangle outward (away from the axis), then sum area-weighted normals per point (the seam column
  // k = NS shares its normal with k = 0)
  const N = P.map(() => new THREE.Vector3());
  const key = (i: number) => (i < c0 && i % (NS + 1) === NS ? i - NS : i);
  tris.forEach((t, ti) => {
    const [a, b, c] = t;
    _fn.subVectors(P[b], P[a]).cross(_e2.subVectors(P[c], P[a]));
    _rf.copy(P[a]).add(P[b]).add(P[c]).multiplyScalar(1 / 3).sub(refs[ti]);
    if ((_fn.dot(_rf) < 0) !== inward) { _fn.negate(); t[1] = c; t[2] = b; }
    for (const v of t) N[key(v)].add(_fn);
  });
  for (let i = 0; i < N.length; i++) { const kk = key(i); if (kk !== i) N[i].copy(N[kk]); }
  for (const n of N) n.normalize();
  for (const t of tris) for (const v of t) {
    const r = ringOf[v];
    G.vert(P[v], N[v], tint(N[v], r >= nr - 2, Math.max(0, Math.min(nr - 1, r))), bone, U[v], V[v]);
  }
  G.seg++;
}

interface HandCols { base: RGB; palm: RGB; nail: RGB; knuckle: RGB }
/** a gauntlet: half widths of the forearm it must cover (x, z, at the wrist and at the top) and its height */
interface Cuff { col: RGB; hx0: number; hz0: number; hx1: number; hz1: number; top: number }

/** r9-fp: how big the cut sleeve's forearm is just above the wrist (left side), so a gauntlet can cover it */
function wristSize(g: THREE.BufferGeometry, bone: number, wrist: number[], top: number): Omit<Cuff, 'col'> {
  const P = g.attributes.position, si = g.attributes.skinIndex;
  let hx0 = 0.02, hz0 = 0.024, hx1 = 0.02, hz1 = 0.024;
  for (let i = 0; i < P.count; i++) {
    if (si.getX(i) !== bone) continue;
    const y = P.getY(i) - wrist[1];
    if (y < -0.004 || y > top + 0.01) continue;
    const ax = Math.abs(P.getX(i) - wrist[0]), az = Math.abs(P.getZ(i) - wrist[2]);
    if (y < top * 0.5) { hx0 = Math.max(hx0, ax); hz0 = Math.max(hz0, az); } else { hx1 = Math.max(hx1, ax); hz1 = Math.max(hz1, az); }
  }
  // the gauntlet's chamfered octagon must clear the sleeve's rounder ring: a little bigger all round
  return { hx0: hx0 * 1.07, hz0: hz0 * 1.07, hx1: Math.max(hx0, hx1) * 1.1, hz1: Math.max(hz0, hz1) * 1.1, top }; // r10-humans: snug round tubes (was 1.12 / 1.16 round a squarer block)
}

/**
 * GG's articulated hand for both sides (built left, mirrored): vertex colours are per-vertex tints relative to the
 * swatch's base colour (palm side pinker, nails lighter, knuckles darker), linear. `fat` thickens it (gloves).
 */
function handGeometry(d: Dims, byName: Record<string, THREE.Bone>, bones: THREE.Bone[], C: HandCols, cuff: Cuff | null, fat = 1): THREE.BufferGeometry {
  const G = new HandGeo(), k = d.hand, S = (x: number) => x * k, F = (x: number) => x * k * fat;
  const bi = (n: string) => bones.indexOf(byName[n]);
  const hr = d.rest.handL;
  const at = (p: number[], q = new THREE.Quaternion()) => new THREE.Matrix4().compose(new THREE.Vector3(hr[0] + p[0], hr[1] + p[1], hr[2] + p[2]), q, new THREE.Vector3(1, 1, 1));
  const rel = (n: string) => { const r = d.rest[n]; return [r[0] - hr[0], r[1] - hr[1], r[2] - hr[2]]; };
  // tints relative to the swatch (which carries the base colour): linear ratios
  const lin = (c: RGB) => new THREE.Color().setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace);
  const B = lin(C.base), ratio = (c: RGB) => { const l = lin(c); return new THREE.Color(l.r / Math.max(1e-3, B.r), l.g / Math.max(1e-3, B.g), l.b / Math.max(1e-3, B.b)); };
  const ONE = new THREE.Color(1, 1, 1), PALM = ratio(C.palm), NAIL = ratio(C.nail), KNUCK = ratio(C.knuckle);
  const NAIL2 = ONE.clone().lerp(NAIL, 0.45);
  // r9-fp: per vertex now (smooth): the tints fade across the neighbouring band instead of stopping at a facet
  // r10-humans: a work glove (cuff given) is rounder than the bare hand (stuffed leather, not knuckles and tendons),
  // its fingertips scuffed darker, the palm side worn paler (C.palm)
  const glove = !!cuff, TIP = KNUCK.clone().lerp(new THREE.Color(0.55, 0.55, 0.6), 0.35);
  const tint = (kind: string): Tint => (n, tip, ring) => {
    if (n.x < -0.55) return PALM;                                     // the palm side faces the body (-x, left hand)
    if (glove && kind === 'nail' && tip && ring >= 3) return TIP;     // r10-humans: scuffed glove fingertips
    if (kind === 'nail' && tip && n.x > 0.35) return ring >= 3 ? NAIL : NAIL2; // the nail on the back of the tip
    if (kind !== 'palm' && ring <= 1 && n.x > 0.3) return KNUCK;        // the knuckle bulge over the joint
    return ONE;
  };
  const exF = glove ? 2.0 : 2.3, exP = glove ? 2.45 : 2.75; // r10-humans: rounder sections (the palm was a squarish 3: a box)
  // palm (a squarer section than the fingers)
  prism(G, [[S(0.016), F(0.0098), F(0.019), S(0.001)], [0, F(0.0118), F(0.0225)], [S(-0.03), F(0.0135), F(0.031), S(-0.0008)], [S(-0.06), F(0.0132), F(0.0365), S(-0.001)],
    [S(-0.081), F(0.0112), F(0.0375), S(-0.001)], [S(-0.089), F(0.0078), F(0.031), S(-0.0005)]], bi('handL'), at([0, 0, 0]), tint('palm'), exP);
  // r10-humans: a work glove's cuff: an open leather tube (was a capped, squarish block on the hand bone, which swung
  // out of the sleeve as a box whenever the wrist bent): the wrist band rides the hand, sewn on with a dark welt seam;
  // the cuff above it rides the forearm, flaring a little round the sleeve, a rolled hem at the top and the paler
  // lining showing inside it
  if (cuff) {
    const CC = ratio(cuff.col), top = cuff.top, SEAM = CC.clone().multiplyScalar(0.58), HEM = CC.clone().multiplyScalar(0.8);
    const LIN = ratio(mixc(cuff.col, [226, 206, 172], 0.45));
    const fx = (f: number) => cuff.hx0 + (cuff.hx1 - cuff.hx0) * f, fz = (f: number) => cuff.hz0 + (cuff.hz1 - cuff.hz0) * f;
    // the wrist band (hand bone): from the back of the hand to just past the wrist joint
    const band = [[S(-0.018), F(0.012), F(0.023)], [S(-0.013), F(0.0127), F(0.0243)], [S(-0.008), cuff.hx0 * 0.9, cuff.hz0 * 0.9], [0.002, cuff.hx0 * 0.93, cuff.hz0 * 0.93], [0.007, cuff.hx0 * 0.92, cuff.hz0 * 0.92]];
    prism(G, band, bi('handL'), at([0, 0, 0]), (_n, _t, ring) => (ring === 1 ? SEAM : ring === 0 ? KNUCK : CC), 2.05, { caps: false });
    // the cuff (forearm): overlapping the band, flaring to the hem
    // (a rounded-box section like the sleeve's, a little over it: an ellipse let the sleeve's corners poke through)
    const cf = [[-0.004, cuff.hx0 * 0.97, cuff.hz0 * 0.97], [top * 0.3, fx(0.25) * 1.03, fz(0.25) * 1.03], [top * 0.65, fx(0.6) * 1.05, fz(0.6) * 1.05], [top * 0.9, fx(0.92) * 1.08, fz(0.92) * 1.08], [top, fx(1) * 1.06, fz(1) * 1.06]];
    prism(G, cf, bi('ftwL'), at([0, 0, 0]), (_n, _t, ring) => (ring >= 3 ? HEM : CC), 2.6, { caps: false });
    const lining = [[top, fx(1) * 1.06, fz(1) * 1.06], [top - 0.004, fx(1) * 1.0, fz(1) * 1.0], [top * 0.5, fx(0.4) * 0.96, fz(0.4) * 0.96]];
    prism(G, lining, bi('ftwL'), at([0, 0, 0]), () => LIN, 2.6, { caps: false, inward: true });
  }
  // fingers
  FINGERS.forEach((fn) => {
    const Fd = FING[fn];
    Fd.len.forEach((len, j) => {
      const n = fn + (j + 1) + 'L';
      const tp = j === 2 ? 0.86 : 0.93, w = F(Fd.w * (1 - j * 0.07)), t = F(Fd.t * (1 - j * 0.08)), L = S(len);
      const rings = [[w * 0.55, t * 0.72, w * 0.7], [0, t, w], [-L, t * tp, w * tp]];
      rings.push(j === 2 ? [-L - w * 0.55, t * 0.55, w * 0.58] : [-L - w * 0.45, t * 0.78, w * 0.76]);
      prism(G, rings, bi(n), at(rel(n)), tint(j === 2 ? 'nail' : 'finger'), exF);
    });
  });
  // thumb (its base pad blends into the palm), along the thumb's rest direction
  const td = tdir(1), tq = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), new THREE.Vector3(td[0], td[1], td[2]));
  THUMB.len.forEach((len, j) => {
    const n = 'th' + (j + 1) + 'L';
    const w = F(THUMB.w * (1 - j * 0.06)), t = F(THUMB.t * (1 - j * 0.06)), L = S(len);
    const rings = j === 0 ? [[S(0.012), t * 0.9, w * 0.9], [0, t * 1.25, w * 1.2], [-L, t, w], [-L - w * 0.4, t * 0.8, w * 0.8]]
      : [[w * 0.5, t * 0.75, w * 0.75], [0, t, w], [-L, t * 0.88, w * 0.88], [-L - w * (j === 2 ? 0.55 : 0.4), t * 0.6, w * 0.62]];
    prism(G, rings, bi(n), at(rel(n), tq), tint(j === 2 ? 'nail' : j === 0 ? 'palm' : 'finger'), exF);
  });
  // the right hand mirrors the left (vertices reflected through x = 0; the rest pose is symmetric)
  const L2R = (b: number) => bones.indexOf(byName[bones[b].name.replace(/L$/, 'R')]);
  G.mirror(L2R);
  return G.geometry();
}

/**
 * a world-scene copy of a viewmodel material: no emissive fill; `tone` multiplies its colour (the hands on the wheel:
 * skin in the cab's cool shade loses the warmth real skin keeps from light scattered under it, so it is given back
 * there). Cached per material and tone, shared by every world rig.
 */
const unfilledCache = new WeakMap<THREE.Material, Map<string, THREE.MeshStandardMaterial>>();
function unfilled(m: THREE.MeshStandardMaterial, tone?: number[]): THREE.MeshStandardMaterial {
  let byTone = unfilledCache.get(m);
  if (!byTone) unfilledCache.set(m, byTone = new Map());
  const key = tone ? tone.join(',') : '';
  let c = byTone.get(key);
  if (!c) {
    c = wetMaterial(m.clone());
    c.emissiveIntensity = 0; c.emissiveMap = null; c.emissive.setRGB(0, 0, 0);
    if (tone) c.color.setRGB(tone[0], tone[1], tone[2]);
    c.name = m.name + '_world';
    byTone.set(key, c);
  }
  return c;
}

// ---------------------------------------------------------------- the rig
const _q = new THREE.Quaternion(), _qU = new THREE.Quaternion(), _qL = new THREE.Quaternion(), _qC = new THREE.Quaternion(), _qF = new THREE.Quaternion();
const _base = new THREE.Vector3(), _pole = new THREE.Vector3(), _ax = new THREE.Vector3(0, 1, 0);
const _tq = new THREE.Quaternion(), _tx = new THREE.Vector3(), _tv = new THREE.Vector3();
const _hd = new THREE.Vector3(), _axs = new THREE.Vector3(), _pl2 = new THREE.Vector3(), _mid = new THREE.Vector3(), _fd = new THREE.Vector3();
const POLE_SWING = [-1.2, -0.8, -0.4, 0, 0.4, 0.8, 1.2];

export class FPRig {
  /** the sleeves (body space: feet at y = 0, facing +z); the hands mesh rides along as its child */
  readonly mesh: THREE.SkinnedMesh;
  readonly hands: THREE.SkinnedMesh;
  /** the work gloves (null when the look has none): the same bones, shown instead of the bare hands */
  readonly gloves: THREE.SkinnedMesh | null;
  gloved = false;
  readonly bones: Record<string, THREE.Bone>;
  readonly dims: Dims;
  readonly look: HumanLook;
  private sockets: { L: THREE.Object3D; R: THREE.Object3D };

  /**
   * opts.world: the rig lives in the world scene (the station hands, the hands on the wheel) rather than the viewmodel:
   * no GG fill light of its own there (the world's light and shade are real), like the NPCs. opts.skinTone (world
   * rigs): a colour multiplier for the hands and gloves (not the sleeves), e.g. warmer in the cab's shade.
   */
  constructor(look: HumanLook = makeLook('player'), opts: { world?: boolean; skinTone?: [number, number, number] } = {}) {
    this.look = look;
    const parts = partsFor(look);
    const d = this.dims = parts.dims;
    const { bones, byName } = makeFPSkeleton(d);
    this.bones = byName;
    this.mesh = new THREE.SkinnedMesh(parts.sleeves, parts.mat);
    this.mesh.name = 'fp-arms';
    this.mesh.add(bones[0]);
    this.mesh.updateMatrixWorld(true);
    const skel = new THREE.Skeleton(bones);
    this.mesh.bind(skel);
    this.hands = new THREE.SkinnedMesh(parts.hands, parts.skinMat);
    this.hands.name = 'fp-hands';
    this.hands.bind(skel, this.mesh.matrixWorld);
    this.mesh.add(this.hands);
    this.gloves = parts.gloves && parts.gloveMat ? new THREE.SkinnedMesh(parts.gloves, parts.gloveMat) : null;
    if (this.gloves) { this.gloves.name = 'fp-gloves'; this.gloves.bind(skel, this.mesh.matrixWorld); this.mesh.add(this.gloves); this.gloves.visible = false; }
    for (const m of [this.mesh, this.hands, this.gloves]) if (m) { m.frustumCulled = false; m.castShadow = false; m.receiveShadow = true; }
    // r9-fp: world rigs share the geometry but not the viewmodel's fill light
    if (opts.world && MODE === 'gg') for (const m of [this.mesh, this.hands, this.gloves]) if (m) m.material = unfilled(m.material as THREE.MeshStandardMaterial, m === this.mesh ? undefined : opts.skinTone);
    const sock = (side: 'L' | 'R') => {
      const k = side === 'L' ? 1 : -1, o = new THREE.Object3D(), f = parts.fist;
      o.name = 'socket' + side;
      // inside the closed fist
      o.position.set(k * f.x, f.y, f.z);
      o.quaternion.setFromAxisAngle(new THREE.Vector3(1, 0, 0), Math.PI / 2);
      byName['hand' + side].add(o);
      return o;
    };
    this.sockets = { L: sock('L'), R: sock('R') };
  }

  socket(side: 'L' | 'R'): THREE.Object3D { return this.sockets[side]; }

  /**
   * The torso stays upright while the head pitches: the rig hangs off the eye, so looking down would tip the shoulders
   * forward with the view (forearms reaching in from the screen edge like long cones). This turns the body back
   * about the eye by the pitch (looking down only, mostly) and draws the shoulders in a little, so the upper arms stay
   * low and out of view and the forearms come up from below at their real length. pitch: radians, + up.
   */
  setTorso(pitch: number) {
    const d = this.dims, h = this.bones.hips;
    const a = Math.min(0, pitch) * 0.92 + Math.max(0, pitch) * 0.25;
    if (Math.abs(a - this.torsoA) < 1e-5) return;
    this.torsoA = a;
    // about the eye: hips = eye + R (hipsRest - eye)
    _tq.setFromAxisAngle(_tx.set(1, 0, 0), a);
    const r = d.rest.hips, e = d.eye;
    _tv.set(r[0] - e[0], r[1] - e[1], r[2] - e[2]).applyQuaternion(_tq);
    h.position.set(e[0] + _tv.x, e[1] + _tv.y, e[2] + _tv.z);
    h.quaternion.copy(_tq);
    // the shoulders draw in a touch as you look down (arms closer to the body)
    const k = Math.min(1, Math.max(0, -pitch) / 1.2);
    for (const [sd, s] of [['L', 1], ['R', -1]] as const) { const o = d.off['clav' + sd]; this.bones['clav' + sd].position.set(o[0] - s * 0.012 * k, o[1], o[2]); }
  }
  private torsoA = 0;

  /** shoulder (upper arm root) position in mesh space, with the torso as set */
  shoulder(side: 'L' | 'R', out: THREE.Vector3): THREE.Vector3 { return framePos(this.bones['uarm' + side], this.mesh, out); }

  /** work gloves on or off (a look without gloves stays bare) */
  setGloves(on: boolean) {
    this.gloved = on && !!this.gloves;
    this.hands.visible = !this.gloved;
    if (this.gloves) this.gloves.visible = this.gloved;
  }

  /**
   * Two-bone arm IK in body (mesh) space: the wrist onto `wrist`, the hand frame onto `handQ` (blended by w). The
   * elbow points down, out and back; the wrist's twist about the forearm is shared between the forearm and the hand.
   */
  armIK(side: 'L' | 'R', wrist: THREE.Vector3, handQ: THREE.Quaternion, w = 1) {
    const b = this.bones, k = side === 'L' ? 1 : -1;
    const clav = b['clav' + side], uarm = b['uarm' + side], farm = b['farm' + side], ftw = b['ftw' + side], hand = b['hand' + side];
    framePos(uarm, this.mesh, _base);
    frameRot(clav, this.mesh, _qC);
    _pole.set(k * 0.6, -1, -0.5).normalize();
    // swing the elbow round the shoulder-wrist line so the forearm lines up with the hand: a wrist never bends or
    // twists further than a real one, the hand keeps its exact pose
    _hd.set(0, -1, 0).applyQuaternion(handQ);
    _axs.subVectors(wrist, _base).normalize();
    let best = -Infinity, bestA = 0;
    for (const ang of POLE_SWING) {
      _pl2.copy(_pole).applyAxisAngle(_axs, ang * k);
      twoBone(_base, wrist, _pl2, this.dims.L.uarm, this.dims.L.farm, _qU, _qL, _mid);
      const fore = _fd.subVectors(wrist, _mid).normalize();
      // aligned forearm, a little preference for the natural (down and out) elbow
      const sc = fore.dot(_hd) - Math.abs(ang) * 0.12 - Math.max(0, _mid.y - _base.y) * 4;
      if (sc > best) { best = sc; bestA = ang; }
    }
    _pole.applyAxisAngle(_axs, bestA * k);
    twoBone(_base, wrist, _pole, this.dims.L.uarm, this.dims.L.farm, _qU, _qL);
    setFrameRot(uarm, _qC, _qU, w);
    frameRot(uarm, this.mesh, _qU);
    setFrameRot(farm, _qU, _qL, w);
    frameRot(farm, this.mesh, _qF);
    const tw = twistAboutY(_q.copy(_qF).invert().multiply(handQ));
    ftw.quaternion.setFromAxisAngle(_ax, tw * 0.6);
    _qF.multiply(ftw.quaternion);
    setFrameRot(hand, _qF, handQ, w);
  }

  dispose() { this.mesh.removeFromParent(); this.mesh.skeleton.dispose(); }
}
