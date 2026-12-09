// The first-person arms on the Gacha Garage model, shared by the viewmodel (src/player/arms.ts), the station hands
// (src/game/cooking/hands.ts) and the hands on the wheel (src/vehicles/driverhands.ts), so every first-person hand in
// the game is the same one.
//
// r11-humans: Gacha Garage's CURRENT first-person arms, as-is (gg-latest src/game/FPBody.js buildArms / armTexture /
// limbGeometry, src/game/handFit.js), replacing round 10's rounded 14-sided "suede" hands and gloves:
//   - a blocky, flat-shaded low-poly limb per side (GG's BlockGeo): chamfered octagon boxes for the sleeve, upper arm,
//     forearm, palm and the three segments of every finger and the thumb, welded ring to ring, hinge blocks at the
//     elbow and every knuckle so it bends without cracks; built for the left arm and mirrored
//   - painted by the player's own GG painters (src/humans/gg/paint.ts makePainters: the same flannel, cuffs, skin,
//     knuckles, palm creases, finger joints and nails as the NPCs) into GG's arm texture layout: a strip round the arm
//     from the shoulder past the wrist, then islands for the palm and every finger / thumb segment. BUSHED paints it
//     at 4x GG's 256 px (full-resolution direction), smooth filtered
//   - work gloves are GG's painted gloves (the painter's glovePx on the same hand): a second texture on the same mesh
//   - GG's matte material with its little emissive fill so the hands always read (none on world rigs)
//   - GG's hand rig: FING / THUMB / thumb frames (src/humans/rig.ts), the thumb kept out of the fingers (handfit.ts)
//
//   const rig = new FPRig(makeLook('player'));
//   parent.add(rig.mesh);                       // body space: feet at y = 0, facing +z (rig.dims.eye = the eye)
//   rig.armIK('R', wrist, handQ);               // body-space wrist target + hand frame
//   applyFingers(rig.bones, 'R', fingers);      // src/player/fp/grip.ts
//   rig.socket('R').add(tool);                  // grip at the origin, handle +Y, edge +Z
//   rig.setGloves(true);                        // work gloves on (tools, logs, the forge)
import * as THREE from 'three';
import type { HumanLook } from './looks';
import { makeLook } from './looks';
import { lookToSpec } from './spec';
import { buildPlan } from './gg/body';
import { makePainters } from './gg/paint';
import { garmentLines } from './gg/anatomy';
import { q8 } from './gg/paintlib';
import { photosReady } from './gg/photo';
import type { Props, Spec, Joints } from './gg/types';
import { FINGERS, FING, FW, THUMB, THUMB_Q, FIST_C, fpDims, makeFPSkeleton, twoBone, setFrameRot, frameRot, framePos, twistAboutY } from './rig';
import type { Dims } from './rig';
import { wetMaterial } from './model';
import { registerHandFit } from '../player/fp/grip';

// ---------------------------------------------------------------- shared per look: geometry and materials
interface Parts {
  P: Props; dims: Dims; geo: THREE.BufferGeometry;
  /** bare hands / GG's painted work gloves (null when the look has none) */
  mat: THREE.MeshStandardMaterial; gloveMat: THREE.MeshStandardMaterial | null;
  /** inside the closed fist (left hand, hand-bone space) */
  fist: THREE.Vector3;
}
const cache = new Map<string, Parts>();
const keyOf = (L: HumanLook) => L.name + ':' + L.seed + ':' + JSON.stringify(L).length;
const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
const lerp = (a: number, b: number, t: number) => a + (b - a) * t;

function partsFor(look: HumanLook): Parts {
  const key = keyOf(look);
  const hit = cache.get(key);
  if (hit) return hit;
  const parts = partsGG(look);
  cache.set(key, parts);
  return parts;
}

/** GG FPBody.buildArms: the player's proportions, the arm texture (bare and gloved) and the blocky limbs */
function partsGG(look: HumanLook): Parts {
  const spec = lookToSpec(look) as Spec;
  const { P, J } = buildPlan(spec, undefined) as unknown as { P: Props; J: Joints };
  const dims = fpDims(P, J);
  const { bones, byName } = makeFPSkeleton(dims);
  const bare = { ...spec, gloves: null } as Spec;
  const tex = armTexture(bare, P);
  const gtex = spec.gloves ? armTexture(spec, P) : null;
  const geo = limbGeometry(P, dims, tex, bones, byName);
  const mk = (t: ArmTex, name: string) => {
    // GG: a little fill light of their own (emissive) so your hands always read, even in a dark interior
    const m = wetMaterial(new THREE.MeshStandardMaterial({ map: t.map, vertexColors: true, roughness: 0.78, metalness: 0, emissive: 0xffffff, emissiveMap: t.map, emissiveIntensity: 0.13 }));
    m.name = name;
    return m;
  };
  return { P, dims, geo, mat: mk(tex, 'fp_arms'), gloveMat: gtex ? mk(gtex, 'fp_arms_gloved') : null, fist: new THREE.Vector3(FIST_C[0] * dims.hand, FIST_C[1] * dims.hand, FIST_C[2] * dims.hand) };
}

// ---------------------------------------------------------------- GG FPBody.armTexture
/** BUSHED paints GG's 256 px layout at this multiple (full resolution) */
const SC = 4;
interface ArmTex {
  map: THREE.CanvasTexture; cuffY: number; sleeve: string; uScale: number;
  v: (y: number) => number; palm: (u: number, v: number) => [number, number]; digit: (fi: number, j: number) => (u: number, v: number) => [number, number];
}
/**
 * The arms' own texture (GG: 256 x 256; here SC times that): a strip on the left (u round the arm, v down it from the
 * shoulder to below the wrist, columns 64-71 repeat 0-7 for the wrap), then islands for the palm and for every segment
 * of every finger and the thumb. Everything is painted by the person's own painters (src/humans/gg/paint.ts) at
 * matching points of their body, so the sleeves are their cloth (flannel check, creases, cuffs, wear) and the hands get
 * the same skin with knuckles, palm creases, finger joints and nails (or their work gloves). Painted at once, and
 * again when the photo detail (gg/photo.ts) is in.
 */
function armTexture(spec: Spec, P: Props): ArmTex {
  const H = P.H, gl = garmentLines(spec, P) as { cuffY: number; sleeve: string };
  const cuffY = gl.cuffY, sleeve = gl.sleeve;
  const yTop = P.shoulderY + 0.02 * H, yBot = P.wristY - 0.15 * H, S = 256 * SC;
  const cv = document.createElement('canvas');
  cv.width = S; cv.height = S;
  const ctx = cv.getContext('2d')!, img = ctx.createImageData(S, S), d = img.data;
  const map = new THREE.CanvasTexture(cv);
  map.colorSpace = THREE.SRGBColorSpace;
  map.magFilter = THREE.LinearFilter; map.minFilter = THREE.LinearMipmapLinearFilter; // (GG: nearest; BUSHED v5+: smooth)
  map.anisotropy = 4;
  map.userData.keepSmooth = true;
  map.name = 'fp_arms';
  const paint = () => {
    const pt = makePainters(spec, P) as unknown as Record<string, (c: unknown, o: Float32Array) => void>;
    const o = new Float32Array(4);
    const c = { x: 0, y: 0, z: 0, i: 0, j: 0, f: { s0: 0, s1: 0.3 }, seg: { meta: {}, part: '' }, part: '', nx: 0, ny: 0, nz: 0, px: 0.004 / SC, kind: 'side', e: 0, rb: 0.1, rt: 0.1, rh: 0.2, lu: 0, lt: 0, tube: true };
    const put = (i: number, j: number) => { const q = (j * S + i) * 4; d[q] = q8(o[0]); d[q + 1] = q8(o[1]); d[q + 2] = q8(o[2]); d[q + 3] = 255; };
    const angle = (U: number) => (U - 0.25) * Math.PI * 2; // BlockGeo's octagon u -> direction (cos, sin) in the (ex, ez) plane
    const setN = (a: number) => { c.nx = Math.cos(a); c.ny = 0; c.nz = Math.sin(a); const ang = Math.atan2(c.nx, c.nz); c.e = (ang - Math.round(ang / (Math.PI / 2)) * (Math.PI / 2)) / (Math.PI / 4); };
    const aw = P.armX, W64 = 64 * SC;
    // the arm strip
    for (let r = 0; r < S; r++) {
      const y = yBot + (1 - (r + 0.5) / S) * (yTop - yBot);
      for (let i = 0; i < 72 * SC; i++) {
        const U = ((i % W64) + 0.5) / W64, a = angle(U);
        setN(a);
        c.y = y; c.x = P.shX + c.nx * aw * 0.8; c.z = c.nz * aw * 0.85; c.i = i % W64; c.j = r; c.lu = U; c.lt = (y - yBot) / (yTop - yBot);
        c.part = y > P.elbowY ? 'uarm' : y > P.wristY ? 'farm' : 'palm';
        o[0] = o[1] = o[2] = 128; o[3] = 255;
        if (y > P.wristY - 0.004 * H) { if (c.part === 'palm') c.part = 'farm'; pt.body(c, o); } else { c.part = 'palm'; pt.hand(c, o); } // r11-humans: the strip just under the wrist is the arm's (as 'palm' the body painter took it for the trousers: a blue band under the glove cuff)
        put(i, r);
      }
    }
    // hand islands (left hand, rest pose): palm, then fingers 0-3 and the thumb (4), three segments each
    const handK = H * (P.f ? 0.92 : 1), handZ = 0.004 * H;
    for (let r = 0; r < 64 * SC; r++) for (let i = 0; i < 72 * SC; i++) {
      const U = ((i % W64) + 0.5) / W64, a = angle(U), t = (r + 0.5) / (64 * SC);
      setN(a);
      c.part = 'palm'; c.y = P.wristY - t * 0.05 * handK; c.x = P.shX + c.nx * 0.0085 * handK; c.z = handZ + c.nz * 0.022 * handK;
      c.i = 72 * SC + i; c.j = r; c.lu = U; c.lt = 1 - t; c.px = 0.004 / SC;
      o[0] = o[1] = o[2] = 128; o[3] = 255; pt.hand(c, o); put(72 * SC + i, r);
    }
    const LEN = [0.95, 1, 0.95, 0.78];
    for (let fi = 0; fi < 5; fi++) for (let j = 0; j < 3; j++) {
      const th = fi === 4, span = th ? [0, 0.34, 0.68, 1] : [0, 0.45, 0.75, 1];
      for (let r = 0; r < 28 * SC; r++) for (let i = 0; i < 36 * SC; i++) {
        const U = ((i % (32 * SC)) + 0.5) / (32 * SC), a = angle(U), v = (r + 0.5) / (28 * SC);
        setN(a);
        c.part = th ? 'thumb' : 'fingers'; c.lt = span[j] + (span[j + 1] - span[j]) * v; c.rh = (th ? 0.073 : 0.054 * LEN[fi]) * handK;
        c.x = P.shX + c.nx * 0.005; c.y = P.wristY - 0.05 * handK - c.lt * c.rh; c.z = handZ + c.nz * 0.005;
        c.i = (144 + j * 37) * SC + i; c.j = fi * 30 * SC + r; c.lu = U; c.px = 0.0018 / SC;
        o[0] = o[1] = o[2] = 128; o[3] = 255; pt.hand(c, o); put(c.i, c.j);
      }
    }
    ctx.putImageData(img, 0, 0);
    map.needsUpdate = true;
  };
  paint();
  photosReady.then(() => paint());
  const island = (x0: number, y0: number, w: number, hh: number) => (u: number, vl: number): [number, number] => [(x0 + u * w) / 256, 1 - (y0 + Math.max(0, Math.min(1, vl)) * hh) / 256];
  return {
    map, cuffY, sleeve, v: (y) => clamp((y - yBot) / (yTop - yBot), 0.002, 0.998), uScale: 64 / 256,
    palm: island(72, 0, 64, 64), digit: (fi, j) => island(144 + j * 37, fi * 30, 32, 28),
  };
}

// ---------------------------------------------------------------- GG FPBody: BlockGeo + limbGeometry
type W = [number, number][];
type Tint = ((n: THREE.Vector3, i: number) => number[]) | undefined;
type UVQ = ((i: number) => ((u: number, ri: number, p: THREE.Vector3) => [number, number]) | null) | undefined;
interface Ring { y: number; hx: number; hz: number; ox?: number; oz?: number; ch?: number; w?: W }
const ONE = [1, 1, 1];
const X = new THREE.Vector3(1, 0, 0), Y = new THREE.Vector3(0, 1, 0), Z = new THREE.Vector3(0, 0, 1);
const _v2 = new THREE.Vector3(), _v3 = new THREE.Vector3(), _v4 = new THREE.Vector3(), _c = new THREE.Vector3();

/** Chamfered-box cross-section (8 corners, x / z half sizes, chamfer as a share of the smaller one). */
function octagon(hx: number, hz: number, ch: number): number[][] {
  const c = ch * Math.min(hx, hz);
  return [[hx, hz - c], [hx - c, hz], [-hx + c, hz], [-hx, hz - c], [-hx, -hz + c], [-hx + c, -hz], [hx - c, -hz], [hx, -hz + c]];
}

/**
 * Blocky low-poly limbs: chamfered boxes lofted ring by ring, flat shaded (every face its own vertices and normal),
 * skinned per ring. A ring weighted to a different bone than its neighbour welds two blocks together, so joints bend
 * without cracks; hinge blocks across the joints keep the corners filled when they bend a long way.
 */
class BlockGeo {
  pos: number[] = []; nrm: number[] = []; uv: number[] = []; col: number[] = []; si: number[] = []; sw: number[] = []; idx: number[] = [];
  constructor(private texV: (y: number) => number, private uScale = 1) {}
  get count() { return this.pos.length / 3; }
  vert(p: THREE.Vector3, n: THREE.Vector3, u: number, col: number[], w: W, uvf: ((u: number, p: THREE.Vector3) => [number, number]) | null) {
    this.pos.push(p.x, p.y, p.z); this.nrm.push(n.x, n.y, n.z);
    if (uvf) { const t = uvf(u, p); this.uv.push(t[0], t[1]); } else this.uv.push(u * this.uScale, this.texV(p.y));
    this.col.push(col[0], col[1], col[2]);
    let s = 0;
    for (const x of w) s += x[1];
    for (let i = 0; i < 4; i++) { const x = w[i]; this.si.push(x ? x[0] : 0); this.sw.push(x ? x[1] / (s || 1) : 0); }
  }
  /** One flat face (3 or 4 points, any winding) turned to face away from `ref`. */
  face(pts: THREE.Vector3[], us: number[], ws: W[], ref: THREE.Vector3, tint: ((n: THREE.Vector3) => number[]) | null, uvf: ((u: number, p: THREE.Vector3, i: number) => [number, number]) | null) {
    const A = pts[0], n = _v2.subVectors(pts[1], A).cross(_v3.subVectors(pts[2], A));
    if (pts.length === 4 && n.lengthSq() < 1e-16) n.subVectors(pts[2], A).cross(_v3.subVectors(pts[3], A));
    if (n.lengthSq() < 1e-16) return;
    n.normalize();
    let order = pts.map((_, i) => i);
    if (n.dot(_v4.subVectors(A, ref)) < 0) { n.negate(); order = order.reverse(); }
    const col = tint ? tint(n) : ONE, b = this.count;
    for (const i of order) this.vert(pts[i], n, us[i], col, ws[i], uvf ? (u, p) => uvf(u, p, i) : null);
    this.idx.push(b, b + 1, b + 2);
    if (pts.length === 4) this.idx.push(b, b + 2, b + 3);
  }
  /**
   * rings stacked along -ey from `o` (rest rig space); ex / ez span the cross-section. o.ch: chamfer, o.caps: 'both' |
   * 'start' | 'end' | 'none', o.tint(normal, i) -> rgb multiplier (i: segment index, -1 start cap, -2 end cap).
   */
  loft(o: { ex: THREE.Vector3; ey: THREE.Vector3; ez: THREE.Vector3; o: THREE.Vector3; ch?: number; caps?: string; tint?: Tint; uvQuad?: UVQ }, rings: Ring[]) {
    const { ex, ey, ez } = o, O = o.o, ch = o.ch ?? 0.3;
    const C = rings.map((R) => _c.copy(O).addScaledVector(ey, R.y).addScaledVector(ex, R.ox || 0).addScaledVector(ez, R.oz || 0).clone());
    const P = rings.map((R, i) => octagon(R.hx, R.hz, R.ch ?? ch).map(([x, z]) => C[i].clone().addScaledVector(ex, x).addScaledVector(ez, z)));
    const U = octagon(1, 1, ch).map(([x, z]) => (Math.atan2(z, x) / (Math.PI * 2) + 1.25) % 1);
    for (let i = 0; i < rings.length - 1; i++) {
      const A = P[i], B = P[i + 1], ref = C[i].clone().add(C[i + 1]).multiplyScalar(0.5), wa = rings[i].w!, wb = rings[i + 1].w!;
      const tint = o.tint ? (n: THREE.Vector3) => o.tint!(n, i) : null;
      for (let k = 0; k < 8; k++) {
        const k2 = (k + 1) % 8;
        const u0 = U[k];
        let u1 = U[k2];
        if (u1 < u0) u1 += 1;
        const uq = o.uvQuad ? o.uvQuad(i) : null;
        this.face([A[k], A[k2], B[k2], B[k]], [u0, u1, u1, u0], [wa, wa, wb, wb], ref, tint, uq ? (u, p, j) => uq(u, j < 2 ? i : i + 1, p) : null);
      }
    }
    const cap = (i: number, j: number, id: number) => {
      const ref = C[j], w = rings[i].w!, tint = o.tint ? (n: THREE.Vector3) => o.tint!(n, id) : null;
      const uq = o.uvQuad ? o.uvQuad(Math.min(i, rings.length - 2)) : null;
      for (let k = 0; k < 8; k++) this.face([C[i], P[i][k], P[i][(k + 1) % 8]], [0.5, U[k], U[(k + 1) % 8]], [w, w, w], ref, tint, uq ? (u, p) => uq(u, i, p) : null);
    };
    const caps = o.caps ?? 'both';
    if (caps === 'both' || caps === 'start') cap(0, 1, -1);
    if (caps === 'both' || caps === 'end') cap(rings.length - 1, rings.length - 2, -2);
  }
  /** Mirror everything (x -> -x) with remapped bones. */
  mirror(boneMap: (b: number) => number) {
    const n = this.count, ni = this.idx.length;
    for (let i = 0; i < n; i++) {
      this.pos.push(-this.pos[i * 3], this.pos[i * 3 + 1], this.pos[i * 3 + 2]);
      this.nrm.push(-this.nrm[i * 3], this.nrm[i * 3 + 1], this.nrm[i * 3 + 2]);
      this.uv.push(this.uv[i * 2], this.uv[i * 2 + 1]);
      this.col.push(this.col[i * 3], this.col[i * 3 + 1], this.col[i * 3 + 2]);
      for (let j = 0; j < 4; j++) { this.si.push(boneMap(this.si[i * 4 + j])); this.sw.push(this.sw[i * 4 + j]); }
    }
    for (let t = 0; t < ni; t += 3) this.idx.push(this.idx[t] + n, this.idx[t + 2] + n, this.idx[t + 1] + n);
  }
  geometry() {
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(this.pos, 3));
    g.setAttribute('normal', new THREE.Float32BufferAttribute(this.nrm, 3));
    g.setAttribute('uv', new THREE.Float32BufferAttribute(this.uv, 2));
    g.setAttribute('color', new THREE.Float32BufferAttribute(this.col, 3));
    g.setAttribute('skinIndex', new THREE.Uint16BufferAttribute(this.si, 4));
    g.setAttribute('skinWeight', new THREE.Float32BufferAttribute(this.sw, 4));
    g.setIndex(this.idx);
    g.computeBoundingSphere();
    return g;
  }
}

/**
 * GG FPBody.limbGeometry: the left arm in the rest pose as welded blocks (sleeve over a boxy upper arm, an elbow hinge
 * block, a forearm that twists along its length, a wrist welded to a flat palm, chunky three-segment fingers and thumb
 * with knuckle hinge blocks at every joint), flat shaded, then mirrored for the right arm. GG's bones map onto
 * BUSHED's rig: arm -> uarm, fore -> farm, the forearm's twist (GG: two twist bones) blends farm -> ftw, hand -> hand,
 * GG's finger bones -> ix/md/rg/pk 1-3, the thumb -> th1-3 (built in GG's relaxed thumb frame).
 */
function limbGeometry(P: Props, d: Dims, T: ArmTex, bones: THREE.Bone[], byName: Record<string, THREE.Bone>): THREE.BufferGeometry {
  const k = d.hand, ar = clamp(P.armX / 0.0447, 0.7, 1.3);
  const bi = (n: string) => bones.indexOf(byName[n]);
  const G = new BlockGeo(T.v, T.uScale);
  const shX = d.rest.uarmL[0], sh = P.shoulderY, el = P.elbowY, wr = P.wristY;
  const Lf = el - wr;
  const ARM = bi('uarmL'), FORE = bi('farmL'), TW = bi('ftwL'), HAND = bi('handL');
  const AX = { ex: X, ey: Y, ez: Z, o: new THREE.Vector3(shX, 0, 0) };
  const HINGE_X = { ex: Y, ey: X, ez: Z }; // a block across the elbow (it bends about the arm's x)
  // the forearm twist spread along it: the elbow end on the forearm bone, the wrist end on the twist bone
  const tw = (y: number): W => { const s = clamp((el - y) / Lf, 0, 1); return s < 1e-3 ? [[FORE, 1]] : s > 0.999 ? [[TW, 1]] : [[FORE, 1 - s], [TW, s]]; };
  const up = [[sh + 0.012, 0.032, 0.036, -0.003], [sh - 0.03, 0.041, 0.044, 0], [el + 0.07, 0.037, 0.0395, 0], [el - 0.004, 0.035, 0.037, 0]];
  const fore = [[el + 0.012, 0.036, 0.037, -0.002], [el - 0.04, 0.039, 0.0405, 0], [el - 0.45 * Lf, 0.0335, 0.037, 0], [el - 0.8 * Lf, 0.025, 0.032, 0], [wr + 0.012, 0.0205, 0.0298, 0]];
  const prof = (L: number[][], y: number): number[] => {
    if (y >= L[0][0]) return L[0];
    for (let i = 0; i < L.length - 1; i++) if (y <= L[i][0] && y >= L[i + 1][0]) { const t = (L[i][0] - y) / (L[i][0] - L[i + 1][0]); return [y, lerp(L[i][1], L[i + 1][1], t), lerp(L[i][2], L[i + 1][2], t), lerp(L[i][3], L[i + 1][3], t)]; }
    return L[L.length - 1];
  };
  const ring = (p: number[], w: W, grow = 0, extra: Partial<Ring> = {}): Ring => ({ y: p[0], hx: p[1] * ar + grow, hz: p[2] * ar + grow, oz: p[3] * ar, w, ...extra });
  const dark = () => [0.42, 0.42, 0.46];
  // --- skin: upper arm (inside the sleeve), the elbow hinge, forearm -> wrist -> palm in one welded piece
  G.loft({ ...AX }, up.map((p) => ring(p, [[ARM, 1]])));
  const hr = 0.037 * ar, hw = 0.034 * ar;
  G.loft({ ...HINGE_X, o: new THREE.Vector3(shX, el, -0.002 * ar), ch: 0.42 }, [{ y: -hw, hx: hr, hz: hr, w: [[FORE, 1]] }, { y: hw, hx: hr, hz: hr, w: [[FORE, 1]] }]);
  const PALM = [[-0.003, 0.0178, 0.0292, -0.0006, 0], [-0.03, 0.0162, 0.0358, -0.0018, 0.0012], [-0.062, 0.0152, 0.0384, -0.0012, 0], [-0.083, 0.0142, 0.0388, -0.0006, 0], [-0.0935, 0.0098, 0.0345, 0.0004, 0]];
  const arm: Ring[] = fore.map((p) => ring(p, tw(p[0])));
  const nArm = arm.length;
  for (const [y, hx, hz, ox, oz] of PALM) arm.push({ y: wr + y * k, hx: hx * k, hz: hz * k, ox: ox * k, oz: oz * k, w: [[HAND, 1]], ch: 0.26 });
  const palmV = (ri: number) => (ri < nArm ? 0 : (-PALM[ri - nArm][0] - 0.003) / (0.0935 - 0.003));
  G.loft({ ...AX, uvQuad: (i) => (i >= nArm ? (u, ri) => T.palm(u, palmV(ri)) : null) }, arm);
  // --- fingers: rigid blocks per segment, overlapping into hinge blocks at each joint (the knuckles)
  const digit = (base: THREE.Vector3, F: { ex: THREE.Vector3; ey: THREE.Vector3; ez: THREE.Vector3 }, b0: number[], lens: number[], w0: number, t0: number, thumb: boolean, fi: number) => {
    const { ex, ey, ez } = F;
    let o = base.clone();
    lens.forEach((L, j) => {
      const b = b0[j], w = w0 * (1 - j * 0.06), t = t0 * (1 - j * 0.07);
      const rings: Ring[] = j === 0 && thumb ? [
        { y: 0.016 * k, hx: t * 1.1, hz: w * 1.15, w: [[HAND, 1]] }, { y: 0.004 * k, hx: t * 1.38, hz: w * 1.32, w: [[HAND, 0.75], [b, 0.25]] },
        { y: -0.008 * k, hx: t * 1.32, hz: w * 1.26, w: [[HAND, 0.35], [b, 0.65]] }, { y: -L * 0.55, hx: t * 1.1, hz: w * 1.06, w: [[b, 1]] },
        { y: -L, hx: t, hz: w, w: [[b, 1]] }, { y: -L - 0.3 * w, hx: t * 0.84, hz: w * 0.86, w: [[b, 1]] },
      ] : j === 2 ? [
        { y: 0.3 * w, hx: t * 0.84, hz: w * 0.86 }, { y: 0, hx: t * 0.95, hz: w * 0.95 }, { y: -L + 0.35 * w, hx: t * 0.88, hz: w * 0.9 }, { y: -L - 0.15 * w, hx: t * 0.55, hz: w * 0.62 },
      ] : [
        { y: j ? 0.3 * w : 0.012 * k, hx: t * 0.86, hz: w * 0.88 }, { y: 0, hx: t * 0.98, hz: w * 0.98 }, { y: -L, hx: t * 0.94, hz: w * 0.94 }, { y: -L - 0.3 * w, hx: t * 0.8, hz: w * 0.82 },
      ];
      for (const r of rings) r.w = r.w || [[b, 1]];
      const isl = T.digit(fi, j), r0 = rings[0].y, r1 = rings[rings.length - 1].y;
      G.loft({ ex, ey, ez, o, ch: 0.32, uvQuad: () => (u, ri) => isl(u, (r0 - rings[ri].y) / (r0 - r1)) }, rings);
      // the hinge block at this segment's root (knuckle), turning with it about the digit's z
      if (j > 0 || !thumb) {
        const r = t * (j ? 0.9 : 0.95);
        G.loft({ ex, ey: ez, ez: ey, o, ch: 0.42, uvQuad: () => (u) => isl(u, 0.04) }, [{ y: -w * 0.86, hx: r, hz: r, w: [[b, 1]] }, { y: w * 0.86, hx: r, hz: r, w: [[b, 1]] }]);
      }
      o = o.clone().addScaledVector(ey, -L);
    });
  };
  const hp = d.rest.handL;
  FINGERS.forEach((f, fi) => {
    const F = FING[f];
    digit(new THREE.Vector3(hp[0] + F.k[0] * k, hp[1] + F.k[1] * k, hp[2] + F.k[2] * k), { ex: X, ey: Y, ez: Z }, [1, 2, 3].map((j) => bi(f + j + 'L')), F.len.map((x) => x * k), F.w * k * FW, F.t * k * 1.06, false, fi);
  });
  const tq = THUMB_Q.L.relax;
  digit(new THREE.Vector3(hp[0] + THUMB.base[0] * k, hp[1] + THUMB.base[1] * k, hp[2] + THUMB.base[2] * k), { ex: X.clone().applyQuaternion(tq), ey: Y.clone().applyQuaternion(tq), ez: Z.clone().applyQuaternion(tq) },
    [1, 2, 3].map((j) => bi('th' + j + 'L')), THUMB.len.map((x) => x * k), THUMB.w * k * 1.06, THUMB.t * k * 1.06, true, 4);
  // --- sleeve: a size up from the arm, hinged at the elbow when it reaches past it, a cuff band and the dark inside of the hem
  const cuff = T.cuffY, long = T.sleeve === 'long', off = 0.0065 * ar;
  const hem = (L: number[][], w: (y: number) => W): Ring[] => {
    const p = prof(L, cuff), lip = (long ? 0.0028 : 0.0042) * ar;
    return [ring(prof(L, cuff + 0.013), w(cuff + 0.013), off, { y: cuff + 0.013 }), ring(prof(L, cuff + 0.0125), w(cuff + 0.0125), off + lip, { y: cuff + 0.0125 }),
      ring(p, w(cuff), off + lip, { y: cuff }), ring(p, w(cuff), 0.0014 * ar, { y: cuff + 0.002 })];
  };
  const sleeveTint = (nRings: number): Tint => (_n, i) => (i === nRings - 2 ? dark() : ONE);
  if (cuff > el + 0.01) {
    // short sleeve: ends above the elbow
    const rs = up.filter((p) => p[0] > cuff + 0.02).map((p) => ring(p, [[ARM, 1]], off));
    rs.push(...hem(up, () => [[ARM, 1]]));
    G.loft({ ...AX, caps: 'start', tint: sleeveTint(rs.length) }, rs);
  } else {
    G.loft({ ...AX }, up.map((p) => ring(p, [[ARM, 1]], off)));
    const sr = hr + off;
    G.loft({ ...HINGE_X, o: new THREE.Vector3(shX, el, -0.002 * ar), ch: 0.42 }, [{ y: -hw - off, hx: sr, hz: sr, w: [[FORE, 1]] }, { y: hw + off, hx: sr, hz: sr, w: [[FORE, 1]] }]);
    const rs = fore.filter((p) => p[0] > cuff + 0.02).map((p) => ring(p, tw(p[0]), off));
    rs.push(...hem(fore, tw));
    G.loft({ ...AX, caps: 'start', tint: sleeveTint(rs.length) }, rs);
  }
  const L2R = (b: number) => { const n = bones[b]?.name ?? ''; return /L$/.test(n) ? bi(n.replace(/L$/, 'R')) : b; };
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
  /** GG's blocky arms and hands, one skinned mesh (body space: feet at y = 0, facing +z) */
  readonly mesh: THREE.SkinnedMesh;
  gloved = false;
  readonly bones: Record<string, THREE.Bone>;
  readonly dims: Dims;
  readonly look: HumanLook;
  private sockets: { L: THREE.Object3D; R: THREE.Object3D };
  private mats: { bare: THREE.Material; glove: THREE.Material | null };

  /**
   * opts.world: the rig lives in the world scene (the station hands, the hands on the wheel) rather than the viewmodel:
   * no GG fill light of its own there (the world's light and shade are real), like the NPCs. opts.skinTone (world
   * rigs): a colour multiplier, e.g. warmer in the cab's shade (r11-humans: one painted texture for sleeves and hands
   * now, so it is applied at half strength).
   */
  constructor(look: HumanLook = makeLook('player'), opts: { world?: boolean; skinTone?: [number, number, number] } = {}) {
    this.look = look;
    const parts = partsFor(look);
    const d = this.dims = parts.dims;
    const { bones, byName } = makeFPSkeleton(d);
    this.bones = byName;
    // r9-fp: world rigs share the geometry but not the viewmodel's fill light
    const tone = opts.skinTone ? opts.skinTone.map((v) => 1 + (v - 1) * 0.5) : undefined;
    const W = (m: THREE.MeshStandardMaterial) => (opts.world ? unfilled(m, tone) : m);
    this.mats = { bare: W(parts.mat), glove: parts.gloveMat ? W(parts.gloveMat) : null };
    this.mesh = new THREE.SkinnedMesh(parts.geo, this.mats.bare);
    this.mesh.name = 'fp-arms';
    this.mesh.add(bones[0]);
    this.mesh.updateMatrixWorld(true);
    this.mesh.bind(new THREE.Skeleton(bones));
    this.mesh.frustumCulled = false; this.mesh.castShadow = false; this.mesh.receiveShadow = true;
    registerHandFit(byName, d); // r11-humans: GG handFit (the thumb never sinks into the fingers)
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

  /** work gloves on or off (a look without gloves stays bare)  */
  setGloves(on: boolean) {
    this.gloved = on && !!this.mats.glove;
    this.mesh.material = this.gloved ? this.mats.glove! : this.mats.bare; // r11-humans: GG's painted gloves (the same hand)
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
