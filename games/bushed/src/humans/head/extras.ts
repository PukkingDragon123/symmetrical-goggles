// r7-faces: what a head wears, fitted to that head: wire-framed glasses (thin tube rims, real lenses, temples to the
// ears, a chain behind the neck for readers on a chain) and hats built from the skull's own shape (a knit toque with
// a folded cuff and an optional pom-pom, a ball cap with a curved visor, a hunting cap with ear flaps). Everything
// is rigid on the head bone (coordinates relative to the head joint) and shares materials per colour.
import * as THREE from 'three';
import type { Glasses, Hat, Props } from '../gg/types';
import { crunchTexture } from '../../gfx/crunch';
import { mergeGeometries } from 'three/examples/jsm/utils/BufferGeometryUtils.js';
import { clothTile, plaid } from '../body/cloth';

/** one draw per material: merge a group's meshes that share one (glasses rims and temples, a cap and its visor) */
function mergeByMaterial(grp: THREE.Group): THREE.Group {
  // r8-humans: a material with vertex colours gets white ones on the meshes that have none (else they draw black),
  // and the colours survive the merge
  for (const c of grp.children) {
    const m = c as THREE.Mesh;
    if (m.isMesh && !Array.isArray(m.material) && (m.material as THREE.MeshStandardMaterial).vertexColors && !m.geometry.attributes.color) m.geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array(m.geometry.attributes.position.count * 3).fill(1), 3));
  }
  const by = new Map<THREE.Material, THREE.Mesh[]>();
  for (const c of grp.children) { const m = c as THREE.Mesh; if (m.isMesh && !Array.isArray(m.material)) { const l = by.get(m.material) || []; l.push(m); by.set(m.material, l); } }
  for (const [mat, list] of by) {
    if (list.length < 2) continue;
    const geos = list.map((m) => { m.updateMatrix(); const g = m.geometry.index ? m.geometry : m.geometry; const c = g.clone(); c.applyMatrix4(m.matrix); for (const k of Object.keys(c.attributes)) if (k !== 'position' && k !== 'normal' && k !== 'uv' && k !== 'color') c.deleteAttribute(k); if (!c.attributes.uv) c.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(c.attributes.position.count * 2), 2)); return c.index ? c : c; });
    const merged = mergeGeometries(geos.map((g) => (g.index ? g : g)), false);
    if (!merged) continue;
    const one = new THREE.Mesh(merged, mat);
    one.castShadow = list.some((m) => m.castShadow); one.receiveShadow = true; one.renderOrder = list[0].renderOrder;
    for (const m of list) { m.removeFromParent(); m.geometry.dispose(); }
    for (const g of geos) g.dispose();
    grp.add(one);
  }
  return grp;
}

const V3 = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);

/** the height of a hat's band (body space): a toque sits lower on the forehead than a cap */
export function hatLine(browY: number, hu: number, kind: string): number {
  return browY + (kind === 'toque' ? 0.06 : 0.15) * hu;
}

// ------------------------------------------------------------------------------------------------ materials
const mats = new Map<string, THREE.Material>();
function shared<M extends THREE.Material>(key: string, make: () => M): M {
  let m = mats.get(key) as M | undefined;
  if (!m) { m = make(); mats.set(key, m); }
  return m;
}
const css = (c: number[]) => new THREE.Color().setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace);

let knitTex: THREE.Texture | null = null;
/** a rib-knit pattern: columns of V-shaped stitches with yarn shading (grey: the material colour tints it) */
function knit(): THREE.Texture {
  if (knitTex) return knitTex;
  const W = 128, H = 128, c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d')!;
  const im = g.createImageData(W, H), d = im.data;
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const noise = new Float32Array(W * H).map(() => rnd());
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    // 16 stitch columns (8 knit ribs + 8 purl channels), 16 stitch rows
    const cw = W / 16, ch = H / 16;
    const col = Math.floor(x / cw), fx = (x % cw) / cw, fy = (y % ch) / ch;
    const rib = col % 2 === 0;
    let v: number;
    if (rib) {
      // a V: two slanted loops meeting at the bottom of the stitch
      const side = fx < 0.5 ? fx * 2 : (1 - fx) * 2;            // 0 at the edge, 1 at the middle
      const loop = Math.abs((fy * 0.9 + (1 - side) * 0.55) % 1 - 0.5) * 2;
      v = 0.62 + 0.38 * (1 - loop) * (0.55 + 0.45 * Math.sin(side * Math.PI * 0.5));
      v *= 0.82 + 0.18 * Math.sin(fx * Math.PI);
    } else {
      // the purl channel between ribs: recessed, bumpy
      v = 0.34 + 0.16 * Math.sin(fy * Math.PI * 2) * Math.sin(fx * Math.PI);
    }
    v *= 0.88 + 0.24 * noise[y * W + x];
    const i = (y * W + x) * 4;
    d[i] = d[i + 1] = d[i + 2] = clamp(v * 255, 0, 255); d[i + 3] = 255;
  }
  g.putImageData(im, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping;
  knitTex = crunchTexture(t);
  return knitTex;
}
let twillTex: THREE.Texture | null = null;
/** cotton twill (caps): fine diagonal weave and wear */
function twill(): THREE.Texture {
  if (twillTex) return twillTex;
  const W = 128, c = document.createElement('canvas'); c.width = W; c.height = W;
  const g = c.getContext('2d')!, im = g.createImageData(W, W), d = im.data;
  let seed = 3;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  for (let y = 0; y < W; y++) for (let x = 0; x < W; x++) {
    const diag = ((x + y) % 4) < 2 ? 1 : 0.86;
    const v = (0.8 + 0.14 * diag + 0.1 * (rnd() - 0.5)) * 255;
    const i = (y * W + x) * 4; d[i] = d[i + 1] = d[i + 2] = v; d[i + 3] = 255;
  }
  g.putImageData(im, 0, 0);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping;
  twillTex = crunchTexture(t);
  return twillTex;
}

// ------------------------------------------------------------------------------------------------ glasses
export interface GlassesFit { eyeL: THREE.Vector3; eyeR: THREE.Vector3; earL: THREE.Vector3; earR: THREE.Vector3; noseTip: THREE.Vector3; browMid: THREE.Vector3; occiput: THREE.Vector3; eyeR0: number }

export function buildGlasses(spec: Glasses, f: GlassesFit, headJ: THREE.Vector3): THREE.Group {
  const grp = new THREE.Group();
  grp.name = 'glasses';
  const reading = !!spec.chain || spec.kind === 'round';
  const frameMat = shared('glasses:frame:' + spec.col.join(','), () => new THREE.MeshStandardMaterial({ color: css(spec.col), metalness: 1, roughness: 0.32 }));
  const lensMat = shared('glasses:lens', () => new THREE.MeshStandardMaterial({ color: 0x8c989c, metalness: 0.0, roughness: 0.05, transparent: true, opacity: 0.1, depthWrite: false, envMapIntensity: 0.6 })); // r8-humans: less sky in the lenses (they read as white eyes in daylight)
  // lenses: small ovals in front of the eyes (readers sit low, down the nose)
  const w = reading ? 0.0205 : 0.023, h = reading ? 0.0135 : 0.017;
  const drop = reading ? 0.0075 : 0.002;
  const zFront = Math.max(f.eyeL.z, f.eyeR.z) + f.eyeR0 * 1.08 + (reading ? 0.017 : 0.012);
  const pts: THREE.Vector3[][] = [];
  const centres: THREE.Vector3[] = [];
  for (const e of [f.eyeL, f.eyeR]) {
    const sx = Math.sign(e.x) || 1;
    const c = V3(e.x + sx * 0.0015, e.y - drop, zFront - Math.abs(e.x) * 0.06);
    centres.push(c);
    const ring: THREE.Vector3[] = [];
    for (let i = 0; i < 28; i++) {
      const a = (i / 28) * Math.PI * 2;
      // a soft rounded rectangle (superellipse), flatter on top for readers
      const ca = Math.cos(a), sa = Math.sin(a);
      const px = Math.sign(ca) * Math.pow(Math.abs(ca), 0.75) * w, py = Math.sign(sa) * Math.pow(Math.abs(sa), reading && sa > 0 ? 0.55 : 0.8) * h;
      ring.push(V3(c.x + px, c.y + py, c.z - (px * sx) * 0.12));
    }
    pts.push(ring);
  }
  const tube = (p: THREE.Vector3[], r: number, closed: boolean, seg = 5) => {
    const curve = new THREE.CatmullRomCurve3(p.map((v) => v.clone().sub(headJ)), closed, 'centripetal');
    const g = new THREE.TubeGeometry(curve, Math.max(8, p.length * 2), r, seg, closed);
    const m = new THREE.Mesh(g, frameMat);
    m.castShadow = false;
    grp.add(m);
  };
  for (const ring of pts) tube(ring, 0.0007, true);
  for (let k = 0; k < 2; k++) {
    // the lens: a flat fan inside the rim
    const ring = pts[k], c = centres[k];
    const pos: number[] = [c.x - headJ.x, c.y - headJ.y, c.z - headJ.z];
    for (const p of ring) pos.push(p.x - headJ.x, p.y - headJ.y, p.z - headJ.z);
    const idx: number[] = [];
    for (let i = 0; i < ring.length; i++) idx.push(0, 1 + i, 1 + ((i + 1) % ring.length));
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setIndex(idx); g.computeVertexNormals();
    const lm = new THREE.Mesh(g, lensMat); lm.renderOrder = 2;
    grp.add(lm);
  }
  // the bridge: an arch between the inner tops of the rims
  const inL = pts[0].reduce((a, p) => (p.x < a.x ? p : a)), inR = pts[1].reduce((a, p) => (p.x > a.x ? p : a));
  const top = (inL.y + inR.y) / 2 + h * 0.35;
  tube([V3(inL.x, top - h * 0.25, inL.z), V3(0, top + 0.0015, inL.z + 0.001), V3(inR.x, top - h * 0.25, inR.z)], 0.0007, false, 4);
  // temples: from the outer edge of each rim back over the ear, then a bend down behind it
  const ends: THREE.Vector3[] = [];
  for (let k = 0; k < 2; k++) {
    const ring = pts[k], sx = k === 0 ? 1 : -1;
    const out = ring.reduce((a, p) => (p.x * sx > a.x * sx ? p : a));
    const ear = k === 0 ? f.earL : f.earR;
    const hx = Math.abs(ear.x) * 0.93;
    const a0 = V3(out.x + sx * 0.002, out.y + h * 0.3, out.z - 0.002);
    const a1 = V3(sx * hx, a0.y - 0.001, a0.z - 0.03);
    const a2 = V3(sx * hx * 1.0, ear.y + 0.012, ear.z + 0.004);
    const a3 = V3(sx * hx * 0.96, ear.y - 0.006, ear.z - 0.016);
    tube([a0, a1, a2, a3], 0.0008, false, 4);
    ends.push(a3);
  }
  if (spec.chain) {
    // a fine chain looping from the temple ends down behind the neck
    const back = V3(0, f.occiput.y - 0.105, f.occiput.z + 0.02);
    const pL = ends[0], pR = ends[1];
    const chain: THREE.Vector3[] = [];
    for (let i = 0; i <= 16; i++) {
      const t = i / 16, side = t < 0.5 ? pL : pR, u = t < 0.5 ? t * 2 : (1 - t) * 2;
      // a catenary-ish sag from each end to the nape
      const p = side.clone().lerp(back, u);
      p.y -= Math.sin(u * Math.PI) * 0.018;
      p.x *= 1 + Math.sin(u * Math.PI) * 0.15;
      chain.push(p);
    }
    tube(chain, 0.00045, false, 3);
  }
  return mergeByMaterial(grp);
}

// ------------------------------------------------------------------------------------------------ hats
export interface HatFit { P: Props; rows: Float32Array; ND: number; tris: Uint16Array; browY: number; zc: number; earL: THREE.Vector3; earR: THREE.Vector3; hair: boolean }

/** ring stitching: rings[k] are closed loops of the same length; uv per point */
function lathe(rings: THREE.Vector3[][], uvs: [number, number][][], closeTop: THREE.Vector3 | null, topUV: [number, number] = [0.5, 1]): THREE.BufferGeometry {
  const pos: number[] = [], uv: number[] = [], idx: number[] = [];
  const n = rings[0].length;
  for (let k = 0; k < rings.length; k++) for (let i = 0; i <= n; i++) {
    const p = rings[k][i % n]; pos.push(p.x, p.y, p.z);
    const u = uvs[k][i % n]; uv.push(i === n ? u[0] + (uvs[k][1][0] - uvs[k][0][0]) * n : u[0], u[1]);
  }
  const W = n + 1;
  for (let k = 0; k + 1 < rings.length; k++) for (let i = 0; i < n; i++) {
    const a = k * W + i, b = a + 1, c = a + W, d = c + 1;
    idx.push(a, b, d, a, d, c);
  }
  if (closeTop) {
    const t = pos.length / 3; pos.push(closeTop.x, closeTop.y, closeTop.z); uv.push(topUV[0], topUV[1]);
    const k = rings.length - 1;
    for (let i = 0; i < n; i++) idx.push(k * W + i, k * W + i + 1, t);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
  g.setIndex(idx);
  g.computeVertexNormals();
  return g;
}

/**
 * The skull as seen from its axis: per azimuth bin, the largest radius of the head's surface in a height band (the
 * triangles are cut by planes through the band, so a sparse low-poly cranium still gives a full ring).
 */
function skullRadius(f: HatFit, y0: number, y1: number, bins: number, withEars = false): number[] {
  const r = new Array(bins).fill(0);
  const R = f.rows, T = f.tris;
  const ex = Math.abs(f.earL.x) * 0.84, ez = f.earL.z, ey = f.earL.y;
  const put = (x: number, y: number, z: number) => {
    if (!withEars && Math.abs(x) > ex && Math.abs(z - ez) < 0.04 && y < ey + 0.04 && y > ey - 0.05) return;
    const th = Math.atan2(x, z - f.zc), rr = Math.hypot(x, z - f.zc);
    const b = ((Math.round((th / (Math.PI * 2)) * bins) % bins) + bins) % bins;
    if (rr > r[b]) r[b] = rr;
  };
  const planes = [y0, (y0 + y1) / 2, y1];
  for (let t = 0; t < T.length; t += 3) {
    const a = T[t] * 3, b = T[t + 1] * 3, c = T[t + 2] * 3;
    const ya = R[a + 1], yb = R[b + 1], yc = R[c + 1];
    const lo = Math.min(ya, yb, yc), hi = Math.max(ya, yb, yc);
    if (hi < y0 || lo > y1) continue;
    for (const v of [a, b, c]) if (R[v + 1] >= y0 && R[v + 1] <= y1) put(R[v], R[v + 1], R[v + 2]);
    for (const yp of planes) {
      if (yp < lo || yp > hi) continue;
      const pts: number[][] = [];
      for (const [p, q] of [[a, b], [b, c], [c, a]]) {
        const yp0 = R[p + 1], yq = R[q + 1];
        if ((yp0 - yp) * (yq - yp) > 0 || yp0 === yq) continue;
        const k = (yp - yp0) / (yq - yp0);
        pts.push([R[p] + (R[q] - R[p]) * k, yp, R[p + 2] + (R[q + 2] - R[p + 2]) * k]);
      }
      if (pts.length >= 2) for (let s = 0; s <= 4; s++) { const k = s / 4; put(pts[0][0] + (pts[1][0] - pts[0][0]) * k, yp, pts[0][2] + (pts[1][2] - pts[0][2]) * k); }
    }
  }
  // gaps: interpolate across from the nearest filled bins either side
  if (r.some((v) => v > 0)) for (let i = 0; i < bins; i++) {
    if (r[i]) continue;
    let l = 1, h = 1;
    while (!r[(i - l + bins * 4) % bins] && l < bins) l++;
    while (!r[(i + h) % bins] && h < bins) h++;
    const a = r[(i - l + bins * 4) % bins], c = r[(i + h) % bins];
    r[i] = a + (c - a) * (l / (l + h));
  }
  return r;
}

export function buildHat(spec: Hat, f: HatFit, headJ: THREE.Vector3): THREE.Group | null {
  const grp = new THREE.Group();
  grp.name = 'hat';
  const P = f.P, hu = P.hu;
  const kind = spec.kind === 'trapper' ? 'trapper' : spec.kind === 'cap' ? 'cap' : 'toque';
  const y0 = hatLine(f.browY, hu, kind);
  const N = 48; // r8-humans: 8 samples per cap panel (the seams fall on samples)
  let crownY = -Infinity;
  for (let i = 0; i < f.ND; i++) crownY = Math.max(crownY, f.rows[i * 3 + 1]);
  // the skull in slices (every 5 mm from just under the band to the crown): per azimuth, the largest radius
  const DY = 0.005, ys: number[] = [], sl: number[][] = [];
  for (let y = y0 - 0.015; y <= crownY + 1e-4; y += DY) { ys.push(y); sl.push(skullRadius(f, y - DY * 0.75, y + DY * 0.75, N)); }
  for (const r of sl) { const c = r.slice(); for (let i = 0; i < N; i++) r[i] = (c[(i + N - 1) % N] + 2 * c[i] + c[(i + 1) % N]) / 4; }
  const skull = (b: number, y: number) => {
    if (y >= crownY) return 0;
    const u = clamp((y - ys[0]) / DY, 0, ys.length - 1), i0 = Math.floor(u), i1 = Math.min(ys.length - 1, i0 + 1), t = u - i0;
    return sl[i0][b] * (1 - t) + sl[i1][b] * t;
  };
  const clr = kind === 'toque' ? 0.0075 : 0.0055;
  /** the hat's surface radius at a height: the skull offset outward (rounding over the crown) */
  const hatR = (b: number, y: number) => Math.max(skull(b, y - clr * 0.85), skull(b, y)) + clr;
  /** a hat's crown: the skull offset outward up to mid-height, then an elliptic dome rounding over to the top */
  const domeR = (b: number, y: number, yTop: number, midK: number) => {
    const ym = y0 + (yTop - y0) * midK;
    const r = hatR(b, y);
    if (y <= ym) return r;
    const u = clamp((y - ym) / (yTop - ym), 0, 1);
    return Math.max(r, hatR(b, ym) * Math.sqrt(Math.max(0, 1 - u * u)));
  };
  const ring = (y: number, rr: (th: number, b: number) => number, dz = 0): THREE.Vector3[] => {
    const out: THREE.Vector3[] = [];
    for (let i = 0; i < N; i++) { const th = (i / N) * Math.PI * 2; const r = rr(th, i); out.push(V3(Math.sin(th) * r - headJ.x, y - headJ.y, f.zc + Math.cos(th) * r + dz - headJ.z)); }
    return out;
  };
  const uvRow = (v: number, rep: number): [number, number][] => Array.from({ length: N }, (_, i) => [(i / N) * rep, v] as [number, number]);
  const col = spec.col, col2 = spec.col2 || spec.col;
  const topY = crownY + clr;
  if (kind === 'toque') {
    const mat = shared('hat:knit:' + col.join(','), () => new THREE.MeshStandardMaterial({ map: knit(), color: css(col), roughness: 0.96 }));
    const mat2 = shared('hat:knit:' + col2.join(','), () => new THREE.MeshStandardMaterial({ map: knit(), color: css(col2), roughness: 0.96 }));
    const rep = 9;
    // the dome: hugging the skull from under the cuff to the crown, then a little loose knit gathered on top
    const rings: THREE.Vector3[][] = [], uvs: [number, number][][] = [];
    const K = 16, yTop = topY + 0.016, H = yTop - y0;
    for (let k = 0; k < K; k++) {
      const t = 0.02 + 0.975 * Math.sin((k / K) * Math.PI / 2);
      const y = y0 + H * t;
      const ease = 1 + 0.035 * Math.sin(t * Math.PI);          // knit stands off the skull a touch mid-way
      rings.push(ring(y, (_, b) => domeR(b, y, yTop, 0.42) * ease, -0.012 * t * t));
      uvs.push(uvRow(t * 3.2, rep));
    }
    const top = V3(-headJ.x, yTop - headJ.y, f.zc - 0.012 - headJ.z);
    const dome = new THREE.Mesh(lathe(rings, uvs, top, [0, 3.3]), mat);
    dome.castShadow = true; grp.add(dome);
    // the folded cuff: a double layer over the dome, its bottom edge rolled
    const cr: THREE.Vector3[][] = [], cu: [number, number][][] = [];
    const cuffProf: [number, number][] = [[-0.0045, 0.001], [-0.004, 0.0045], [-0.0008, 0.0062], [0.008, 0.0066], [0.04, 0.006], [0.05, 0.0046], [0.055, 0.0015]];
    cuffProf.forEach(([dy, dr], k) => { cr.push(ring(y0 + dy, (_, b) => hatR(b, y0 + Math.max(0, dy)) + dr)); cu.push(uvRow(k * 0.16, rep)); });
    const cuff = new THREE.Mesh(lathe(cr, cu, null), mat2);
    cuff.castShadow = true; grp.add(cuff);
    if (spec.pom) {
      // a yarn pom-pom: a lumpy ball, soft (no knit pattern: up close it would glitter)
      const g = new THREE.IcosahedronGeometry(0.03, 3);
      const p = g.attributes.position as THREE.BufferAttribute;
      for (let i = 0; i < p.count; i++) {
        const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
        const k = 1 + 0.07 * Math.sin(x * 260) * Math.sin(y * 230 + 1) * Math.sin(z * 250 + 2) + 0.05 * Math.sin(x * 90 + y * 70);
        p.setXYZ(i, x * k, y * k * 0.92, z * k);
      }
      g.computeVertexNormals();
      const pm = shared('hat:pom:' + col2.join(','), () => new THREE.MeshStandardMaterial({ color: css(col2), roughness: 1 }));
      const pom = new THREE.Mesh(g, pm);
      pom.position.copy(top).add(V3(0, 0.022, 0));
      pom.castShadow = true; grp.add(pom);
    }
  } else {
    // ball cap / hunting cap: a six-panel crown, a curved visor, (hunting cap) ear flaps
    // cotton twill for a ball cap, felted wool for a hunting cap (Poly Haven scans, tinted)
    const fab = kind === 'trapper' ? 'wool' : 'linen';
    // r8-humans: a hunting cap in a brushed wool buffalo check (its colour and a near-black), not a plain shell
    const dark = col.map((v) => Math.round(v * 0.22 + 6)) as [number, number, number];
    const mat = kind === 'trapper'
      ? shared('hat:plaid:vc:' + col.join(','), () => new THREE.MeshStandardMaterial({ map: plaid({ stripes: [[col, 0.045], [dark, 0.045]], twill: true, brushed: 0.9 }, 'wool'), color: 0xffffff, roughness: 0.97, vertexColors: true }))
      : shared('hat:' + fab + ':vc:' + col.join(','), () => new THREE.MeshStandardMaterial({ map: clothTile(fab), color: css(col), roughness: 0.9, vertexColors: true }));
    const mat2 = shared('hat:' + fab + ':' + col2.join(','), () => new THREE.MeshStandardMaterial({ map: clothTile(fab), color: css(col2), roughness: 0.92 }));
    const puff = kind === 'trapper' ? 0.0034 : 0.0012; // r8-humans: a padded wool crown stands off more
    const yTop = topY + (kind === 'cap' ? 0.006 : 0.008); // r8-humans: a hunting cap's crown sits lower (was 0.012)
    // r8-humans: soft cloth, not a shell. The front panels stand up (a ball cap's front is nearly upright, its top
    // slopes away to the back; a hunting cap's crown is flatter all round), the six panels pillow out between their
    // seams and pinch in at them, and the cloth has a little give (a slow wobble) instead of a perfect dome
    const seams = 6;
    const panel = (th: number) => Math.abs(Math.sin((th * seams) / 2));          // 0 on a seam, 1 mid-panel
    const midF = kind === 'cap' ? 0.6 : 0.5, midB = kind === 'cap' ? 0.2 : 0.42;
    const crownR = (b: number, y: number, th: number) => {
      const t = clamp((y - y0) / (yTop - y0), 0, 1), front = 0.5 + 0.5 * Math.cos(th);
      const base = (domeR(b, y, yTop, midB + (midF - midB) * front) + puff) * (1 + 0.03 * Math.sin(t * Math.PI) * (0.55 + 0.45 * Math.cos(th)));
      const pillow = (kind === 'cap' ? 0.0024 : 0.0046) * Math.sin(Math.min(1, t * 1.2) * Math.PI) * (Math.pow(panel(th), 0.6) - 0.62);
      const gv = kind === 'cap' ? 1 : 1.9;   // r8-humans: the wool crown slumps and creases more than twill
      const give = gv * (0.0011 * Math.sin(th * 5 + 1.3) * Math.sin(t * Math.PI) + 0.0008 * Math.sin(th * 3 - 0.7) * t + 0.0005 * Math.sin(th * 11 + 0.4) * Math.sin(t * Math.PI * 2));
      return base + pillow + give;
    };
    const rings: THREE.Vector3[][] = [], uvs: [number, number][][] = [];
    const K = 14, H = yTop - y0 + 0.004;
    for (let k = 0; k < K; k++) {
      const t = 0.985 * Math.sin((k / K) * Math.PI / 2);
      const y = y0 - 0.004 + H * t;
      rings.push(ring(y, (th, b) => crownR(b, y, th)));
      uvs.push(uvRow(t * 1.6, 6));
    }
    const top = V3(-headJ.x, yTop + 0.001 - headJ.y, f.zc - 0.004 - headJ.z);
    const cg = lathe(rings, uvs, top, [0, 1.7]);
    {
      // r8-humans: the stitched seams between the panels and round the band, a shade darker (a hat, not a shell)
      const cp = cg.attributes.position as THREE.BufferAttribute, cc = new Float32Array(cp.count * 3);
      for (let i = 0; i < cp.count; i++) {
        const x = cp.getX(i) + headJ.x, y = cp.getY(i) + headJ.y, z = cp.getZ(i) + headJ.z - f.zc;
        const th = Math.atan2(x, z), d = Math.abs(((th / (Math.PI * 2 / seams)) % 1 + 1.5) % 1 - 0.5) * (Math.PI * 2 / seams);
        const t = clamp((y - y0) / (yTop - y0), 0, 1);
        const sh = (1 - 0.3 * Math.exp(-((d / 0.05) ** 2)) * (t < 0.97 ? 1 : 0)) * (1 - 0.18 * clamp(1 - (y - y0) / 0.01, 0, 1));
        cc[i * 3] = cc[i * 3 + 1] = cc[i * 3 + 2] = sh;
      }
      cg.setAttribute('color', new THREE.BufferAttribute(cc, 3));
    }
    const crown = new THREE.Mesh(cg, mat);
    crown.castShadow = true; grp.add(crown);
    const btn = new THREE.Mesh(new THREE.SphereGeometry(0.006, 8, 5, 0, Math.PI * 2, 0, Math.PI / 2), mat);
    btn.position.copy(top).add(V3(0, -0.001, 0)); grp.add(btn);
    // the visor: a curved plate out from the band at the front
    const reach = kind === 'trapper' ? 0.042 : 0.072, span = 0.88;
    const vp: number[] = [], vuv: number[] = [], vi: number[] = [];
    const S = 16, T = 5;
    const bandR = (th: number) => { const b = ((Math.round((th / (Math.PI * 2)) * N) % N) + N) % N; return hatR(b, y0) + puff; };
    for (let layer = 0; layer < 2; layer++) {
      for (let i = 0; i <= S; i++) {
        const th = -span + (2 * span * i) / S;
        for (let j = 0; j <= T; j++) {
          const t = j / T;
          const r0 = bandR(th) - 0.007;   // tucked into the crown
          const out = reach * Math.sqrt(Math.max(0, 1 - Math.pow(th / span, 2))) * t;
          const r = r0 + out;
          const curl = 0.02 * Math.pow(Math.abs(th / span), 1.6) * t;
          const y = y0 + 0.002 - out * 0.22 - curl - layer * 0.006 + (layer && j === T ? 0.002 : 0);
          const rr = r + (layer && j === T ? -0.002 : 0);
          vp.push(Math.sin(th) * rr - headJ.x, y - headJ.y, f.zc + Math.cos(th) * rr - headJ.z);
          vuv.push(i / S * 0.6, t * 0.25);
        }
      }
    }
    const L = (S + 1) * (T + 1);
    const vu: number[] = [];
    for (let i = 0; i < S; i++) for (let j = 0; j < T; j++) {
      const a = i * (T + 1) + j, b = a + 1, c = a + T + 1, d = c + 1;
      vi.push(a, c, d, a, d, b);
      vu.push(L + a, L + d, L + c, L + a, L + b, L + d);
    }
    for (let i = 0; i < S; i++) { const a = i * (T + 1) + T, c = (i + 1) * (T + 1) + T; vi.push(a, L + a, L + c, a, L + c, c); }
    // the top and the rounded edge in the cap's cloth; the underside darker (it is in the visor's own shade)
    const under = shared('hat:under:' + fab + ':' + col.join(','), () => new THREE.MeshStandardMaterial({ map: clothTile(fab), color: css(col.map((v) => v * 0.55)), roughness: 0.95, envMapIntensity: 0.4 }));
    for (const [ix, m] of [[vi, kind === 'cap' ? mat : mat2], [vu, under]] as [number[], THREE.Material][]) {
      const vg = new THREE.BufferGeometry();
      vg.setAttribute('position', new THREE.Float32BufferAttribute(vp, 3)); vg.setAttribute('uv', new THREE.Float32BufferAttribute(vuv, 2));
      vg.setIndex(ix); vg.computeVertexNormals();
      const visor = new THREE.Mesh(vg, m);
      visor.castShadow = true; grp.add(visor);
    }
    if (kind === 'cap' && spec.col2 && false) {
      // a trucker's front panel in the second colour: a thin shell over the front of the crown
      const pos: number[] = [], uv: number[] = [], idx: number[] = [];
      const R0 = 7, C = 10;
      for (let k = 0; k < R0; k++) {
        const t = (k / (R0 - 1)) * 0.7, y = y0 - 0.003 + H * t;
        for (let i = 0; i <= C; i++) {
          const th = -0.95 + 1.9 * i / C, b = ((Math.round((th / (Math.PI * 2)) * N) % N) + N) % N;
          const r = crownR(b, y, th) + 0.0012;
          pos.push(Math.sin(th) * r - headJ.x, y - headJ.y, f.zc + Math.cos(th) * r - headJ.z); uv.push(i / C, t);
        }
      }
      const W = C + 1;
      for (let k = 0; k + 1 < R0; k++) for (let i = 0; i < C; i++) { const a = k * W + i, b = a + 1, c = a + W, d = c + 1; idx.push(a, b, d, a, d, c); }
      const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
      grp.add(new THREE.Mesh(g, mat2));
    }
    if (kind === 'trapper') {
      // ear flaps and a back flap in one soft curtain, hanging down over the ears and flaring out at the hem, fur lined
      const earR = skullRadius(f, f.earL.y - 0.035, f.earL.y + 0.035, N, true);
      const fur = shared('hat:fur:' + col2.join(','), () => new THREE.MeshStandardMaterial({ map: clothTile('knit'), color: css(col2.map((v) => Math.min(255, v * 0.95 + 8))), roughness: 1 }));
      const C = 28, K = 6;
      const skullRadius1 = (b: number, y: number) => Math.max(hatR(b, y) - 0.004, hatR(b, Math.min(y0, y + 0.02)) - 0.006);
      const thA = 1.2, thB = Math.PI * 2 - 1.2;             // from in front of the left ear round the back to the right
      const outer: THREE.Vector3[][] = [], inner: THREE.Vector3[][] = [];
      for (let k = 0; k <= K; k++) {
        const t = k / K;
        const ro: THREE.Vector3[] = [], ri: THREE.Vector3[] = [];
        for (let c = 0; c <= C; c++) {
          const u = c / C, th = thA + (thB - thA) * u;
          const b = ((Math.round((th / (Math.PI * 2)) * N) % N) + N) % N;
          const side = Math.abs(Math.sin(th));                        // 1 over the ears, 0 at the back
          const hem = f.earL.y - 0.035 - 0.012 * side;                  // the flaps hang lowest over the ears
          const tipRound = Math.min(1, Math.min(u, 1 - u) / 0.08);      // rounded front corners
          const yTopF = y0 + 0.006, yBot = hem + (1 - tipRound) * 0.03;
          const y = yTopF + (yBot - yTopF) * t;
          const base = Math.max(skullRadius1(b, y), earR[b] + 0.005);
          // floppy: it stands off more at the hem, and the felt has a slow wave in it (r8-humans: not a rigid shell)
          const r = base + puff + 0.004 + 0.016 * t * t * (0.5 + 0.5 * side) + 0.005 * t * Math.sin(u * 17 + 0.8) * (0.4 + 0.6 * side) + 0.0018 * Math.sin(t * Math.PI) * Math.sin(u * 7.3 + 2.1);
          ro.push(V3(Math.sin(th) * r - headJ.x, y - headJ.y, f.zc + Math.cos(th) * r - headJ.z));
          ri.push(V3(Math.sin(th) * (r - 0.006) - headJ.x, y + 0.0015 - headJ.y, f.zc + Math.cos(th) * (r - 0.006) - headJ.z));
        }
        outer.push(ro); inner.push(ri);
      }
      const sheet = (rowsIn: THREE.Vector3[][], m: THREE.Material, flip: boolean) => {
        const pos: number[] = [], uv: number[] = [], idx: number[] = [];
        for (let k = 0; k <= K; k++) for (let c = 0; c <= C; c++) { const p = rowsIn[k][c]; pos.push(p.x, p.y, p.z); uv.push(c / C * 2.2, k / K * 0.4); }
        const W = C + 1;
        for (let k = 0; k < K; k++) for (let c = 0; c < C; c++) {
          const a = k * W + c, b = a + 1, cc = a + W, d = cc + 1;
          if (flip) idx.push(a, cc, d, a, d, b); else idx.push(a, d, cc, a, b, d);
        }
        const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeVertexNormals();
        const me = new THREE.Mesh(g, m); me.castShadow = true; grp.add(me);
      };
      sheet(outer, mat, false);
      sheet(inner, fur, true);
      // the hem and the front edges: a thick rolled edge of fur
      // (r8-humans: a fluffy fur trim, tufted, not a smooth piping)
      const furRoll = (pts: THREE.Vector3[], segs: number, r: number) => {
        const g = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), segs, r, 8, false);
        const pa = g.attributes.position as THREE.BufferAttribute, na = g.attributes.normal as THREE.BufferAttribute;
        for (let i = 0; i < pa.count; i++) {
          const x = pa.getX(i), y = pa.getY(i), z = pa.getZ(i);
          const tuft = r * (0.45 * Math.abs(Math.sin(x * 900 + z * 700)) * Math.abs(Math.sin(y * 800 + 1.7)) + 0.2 * Math.sin(i * 12.9898) ** 2);
          pa.setXYZ(i, x + na.getX(i) * tuft, y + na.getY(i) * tuft, z + na.getZ(i) * tuft);
        }
        g.computeVertexNormals();
        const me = new THREE.Mesh(g, fur); me.castShadow = true; grp.add(me);
      };
      furRoll(outer[K].map((p, c) => p.clone().lerp(inner[K][c], 0.5)), 56, 0.0068);
      for (const c of [0, C]) furRoll(outer.map((row, k) => row[c].clone().lerp(inner[k][c], 0.5)), 12, 0.0062);
    }
  }
  return mergeByMaterial(grp);
}
