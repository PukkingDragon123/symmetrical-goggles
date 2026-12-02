// CREATURE PAGES (round 7): the one pass every creature atlas goes through (the 19 cryptids of the Book, the hound,
// the deer and moose, the small mammals and the new animals). Pure code (no DOM, no three.js): it runs in a worker
// (./worker.ts) and is called through ./index.ts.
//
// It rasterises the creature's mesh into its UV atlas, so every texel knows where it is on the body (model space:
// +y up, +z forward, metres), which way it faces and which way the fur lies across it. Then, PHOTOREAL (the default
// since the round-7 art override, "would this pass as a photograph?"):
//   - the source's photographed texture is kept as it is (the real animals, the scanned and baked cryptids);
//   - a photographed fur / hide / bark detail (assets/textures/creatures/detail_*.png, cut from real scans and
//     photos) is laid over procedurally painted pages, triplanar from the body's 3D surface (no seams);
//   - coats are recoloured by body region where an animal is made from another (a fox from the dog, a raccoon from
//     the bear), through the source's own fur detail, so the new coat is still a photographed coat;
//   - the eyes (the sd page's red channel) become small, dark, glossy real eyes: a near-black pupil in a very dark
//     brown iris, the shine left to the light (sd: low roughness); big painted eyes shrink to that and the rest
//     takes the colour of the face round them;
//   - the islands are grown into the gutters so mips and linear filtering never pull old colour into seams.
// photo: false keeps the old painterly pass (Kuwahara patches, brush strokes along the fur, painted form) as an option.
// Deterministic (seeded), about 0.1-0.5 s for a 1024-2048 atlas in the worker.

export type PaintStyle = 'fur' | 'hair' | 'feathers' | 'scales' | 'skin';
/** a coat zone: where (in model space) and what colour; weights are soft (0..1) and multiply */
export interface CoatZone {
  /** sRGB 0..255 */
  col: [number, number, number];
  /** 'lum' keeps the paint's value variation under the new colour, 'set' paints it flat (then strokes break it up) */
  mode?: 'lum' | 'set';
  /** 'lum': the source value that maps to col (default 0.45) */
  mid0?: number;
  /** how much (0..1) */
  k?: number;
  /** inside a sphere: [x, y, z, r, soft] */
  sphere?: [number, number, number, number, number];
  /** an ellipsoid: [x, y, z, rx, ry, rz, soft] */
  ellipsoid?: [number, number, number, number, number, number, number];
  /** y below h (soft s): [h, s] ; above: [h, s] */
  below?: [number, number]; above?: [number, number];
  /** z behind / ahead of: [z, s] */
  behind?: [number, number]; ahead?: [number, number];
  /** the surface faces down (n.y < -t): [t, s]; faces up: [t, s] */
  facesDown?: [number, number]; facesUp?: [number, number];
  /** |x| within [w, s] of the midline */
  mid?: [number, number];
  /** |x| in a band [x0, x1, s] off the midline (stripes) */
  xband?: [number, number, number];
  /** round each eye (found from the sd page): an ellipsoid [rx, ry, rz, soft] about the eye centre, stretched
   *  toward the midline (a raccoon's mask, a chickadee's cap) */
  aroundEyes?: [number, number, number, number];
  /** rings along an axis: [ox, oy, oz, dx, dy, dz, period, duty] (raccoon tail) */
  rings?: [number, number, number, number, number, number, number, number];
}
export interface PaintOpts {
  /** PHOTOREAL (the default since the round-7 art override): keep the source's photographic texture as it is (no
   *  patches, strokes or painted form); coats recolour through the source's own value detail; a photographed fur /
   *  hide / bark detail is laid over procedurally painted pages; eyes become small, dark, glossy real eyes.
   *  false = the painterly pass (patches and brush strokes), kept as an option */
  photo?: boolean;
  /** photographed micro-detail laid over the page (triplanar from the body's 3D surface): which photo */
  detail?: 'fur' | 'skin' | 'bark' | null;
  /** its scale (m per tile) and strength (default 0.12 m fur, 0.09 skin, 0.6 bark; 1) */
  detailScale?: number; detailK?: number;
  /** tone down saturated reds (0..1): a mouth that read as a cartoon gape becomes dark, wet flesh */
  tameReds?: number;
  style?: PaintStyle;
  /** the fur's lie in model space (default: back and a little down) */
  flow?: [number, number, number];
  /** stroke length and width (m) at a 1 m tall animal; scaled by the creature's size */
  len?: number; width?: number;
  /** how far the painting moves from the source (0..1) */
  strength?: number;
  /** Kuwahara radius (texels); 0 = from the atlas size */
  kuwahara?: number;
  /** the eyes (the sd page's red channel) as dark glossy beads: the bead radius (m). 0 / unset keeps the eyes as they
   *  are; an eye already that small is only darkened and glossed */
  bead?: number;
  /** repaint everything within this radius (m) of each eye's centre but the bead in the face's colour (big painted
   *  eyes with whites and red rims) */
  socket?: number;
  /** painted top light (0..0.3) */
  top?: number;
  /** saturation multiplier and value multiplier */
  sat?: number; val?: number;
  /** stroke contrast (value jitter) */
  jitter?: number;
  coat?: CoatZone[];
  seed?: number;
}
export interface PaintIn {
  col: Uint8Array; W: number; H: number;
  /** the detail photo (8-bit luminance, 128 = no change) for opts.detail */
  detail?: { data: Uint8Array; W: number; H: number } | null;
  sd: Uint8Array | null; sW: number; sH: number;
  pos: Float32Array | null; uv: Float32Array | null; index: Uint32Array | null;
  opts: PaintOpts;
}
export interface PaintOut { col: Uint8Array; sd: Uint8Array | null; ms: number; eyes: number; covered: number; phases: string }

// ------------------------------------------------------------------------------------------------ small helpers
function rng(seed: number) { let s = (seed >>> 0) || 1; return () => { s ^= s << 13; s ^= s >>> 17; s ^= s << 5; return (s >>> 0) / 4294967296; }; }
const clamp = (x: number, a: number, b: number) => (x < a ? a : x > b ? b : x);
const sstep = (a: number, b: number, x: number) => { const t = clamp((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
/** 3D value noise (-1..1), smooth */
function hash3(x: number, y: number, z: number, s: number) { let h = (x * 374761393 + y * 668265263 + z * 2147483647 + s * 1442695041) | 0; h = (h ^ (h >>> 13)) * 1274126177 | 0; return ((h ^ (h >>> 16)) >>> 0) / 4294967296; }
function noise3(x: number, y: number, z: number, s: number): number {
  const xi = Math.floor(x), yi = Math.floor(y), zi = Math.floor(z);
  let fx = x - xi, fy = y - yi, fz = z - zi;
  fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy); fz = fz * fz * (3 - 2 * fz);
  const c = (a: number, b: number, d: number) => hash3(xi + a, yi + b, zi + d, s);
  const x00 = c(0, 0, 0) + (c(1, 0, 0) - c(0, 0, 0)) * fx, x10 = c(0, 1, 0) + (c(1, 1, 0) - c(0, 1, 0)) * fx;
  const x01 = c(0, 0, 1) + (c(1, 0, 1) - c(0, 0, 1)) * fx, x11 = c(0, 1, 1) + (c(1, 1, 1) - c(0, 1, 1)) * fx;
  const y0 = x00 + (x10 - x00) * fy, y1 = x01 + (x11 - x01) * fy;
  return (y0 + (y1 - y0) * fz) * 2 - 1;
}

const STYLE: Record<PaintStyle, { len: number; width: number; flow: [number, number, number]; kuw: number; strength: number; jitter: number; cover: number; curl: number; keep: number }> = {
  fur: { len: 0.06, width: 0.0065, flow: [0, -0.45, -1], kuw: 1, strength: 0.8, jitter: 0.15, cover: 2.6, curl: 0.45, keep: 0.6 },
  hair: { len: 0.1, width: 0.008, flow: [0, -1, -0.12], kuw: 1, strength: 0.8, jitter: 0.14, cover: 2.4, curl: 0.3, keep: 0.55 },
  feathers: { len: 0.04, width: 0.01, flow: [0, -0.25, -1], kuw: 1, strength: 0.75, jitter: 0.1, cover: 1.8, curl: 0.15, keep: 0.6 },
  scales: { len: 0.018, width: 0.01, flow: [0, -0.2, -1], kuw: 0.8, strength: 0.6, jitter: 0.11, cover: 1.3, curl: 0.1, keep: 0.7 },
  skin: { len: 0.07, width: 0.013, flow: [0, -0.6, -1], kuw: 1, strength: 0.75, jitter: 0.08, cover: 1.4, curl: 0.4, keep: 0.5 },
};

// ------------------------------------------------------------------------------------------------ the pass
export function handPaint(inp: PaintIn): PaintOut {
  const t0 = Date.now();
  const { W, H } = inp, N = W * H, o = inp.opts, st = STYLE[o.style ?? 'fur'];
  const src = inp.col;
  const R = rng(o.seed ?? (W * 31 + H * 17 + src[(N >> 1) * 4] * 7 + src[(N >> 2) * 4 + 1]));
  // ---- 1. rasterise the mesh into the atlas: triangle id + barycentrics per texel
  const tri = new Int32Array(N).fill(-1);
  const b1 = new Float32Array(N), b2 = new Float32Array(N);
  const pos = inp.pos, uv = inp.uv;
  let nTri = 0, minY = Infinity, maxY = -Infinity, minZ = Infinity, maxZ = -Infinity;
  let idx: Uint32Array | null = inp.index;
  if (pos && uv) {
    const nv = pos.length / 3;
    if (!idx) { idx = new Uint32Array(nv); for (let i = 0; i < nv; i++) idx[i] = i; }
    nTri = (idx.length / 3) | 0;
    for (let i = 0; i < nv; i++) { const y = pos[i * 3 + 1], z = pos[i * 3 + 2]; if (y < minY) minY = y; if (y > maxY) maxY = y; if (z < minZ) minZ = z; if (z > maxZ) maxZ = z; }
    for (let t = 0; t < nTri; t++) {
      const a = idx[t * 3], b = idx[t * 3 + 1], c = idx[t * 3 + 2];
      let ua = uv[a * 2], va = uv[a * 2 + 1], ub = uv[b * 2], vb = uv[b * 2 + 1], uc = uv[c * 2], vc = uv[c * 2 + 1];
      const fu = Math.floor(Math.min(ua, ub, uc) + 1e-6), fv = Math.floor(Math.min(va, vb, vc) + 1e-6);
      ua -= fu; ub -= fu; uc -= fu; va -= fv; vb -= fv; vc -= fv;
      const ax = ua * W, ay = va * H, bx = ub * W, by = vb * H, cx = uc * W, cy = vc * H;
      const den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy);
      if (Math.abs(den) < 1e-9) continue;
      const x0 = Math.max(0, Math.floor(Math.min(ax, bx, cx))), x1 = Math.min(W - 1, Math.ceil(Math.max(ax, bx, cx)));
      const y0 = Math.max(0, Math.floor(Math.min(ay, by, cy))), y1 = Math.min(H - 1, Math.ceil(Math.max(ay, by, cy)));
      for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
        const px = x + 0.5, py = y + 0.5;
        const l1 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / den;
        const l2 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / den;
        const l3 = 1 - l1 - l2;
        if (l1 < -1e-4 || l2 < -1e-4 || l3 < -1e-4) continue;
        const k = y * W + x;
        tri[k] = t; b1[k] = l2; b2[k] = l3;   // weights of b and c (a gets 1 - b1 - b2)
      }
    }
  }
  const tm: string[] = []; let tl = Date.now(); const mark = (n: string) => { const t = Date.now(); tm.push(n + ' ' + (t - tl)); tl = t; };
  mark('rast');
  const covered = new Uint8Array(N);
  let nCov = 0;
  for (let k = 0; k < N; k++) if (tri[k] >= 0) { covered[k] = 1; nCov++; }
  if (!nCov) {
    // no mesh: a 2D-only pass over the whole page
    covered.fill(1); nCov = N;
  }
  // grow the coverage two texels (edge texels whose centres miss every triangle); extrapolated barycentrics
  for (let it = 0; it < 2 && pos; it++) {
    const add: number[] = [];
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      const k = y * W + x; if (tri[k] >= 0) continue;
      const n = x > 0 && tri[k - 1] >= 0 ? k - 1 : x < W - 1 && tri[k + 1] >= 0 ? k + 1 : y > 0 && tri[k - W] >= 0 ? k - W : y < H - 1 && tri[k + W] >= 0 ? k + W : -1;
      if (n >= 0) add.push(k, n);
    }
    for (let i = 0; i < add.length; i += 2) { const k = add[i], n = add[i + 1]; tri[k] = tri[n]; b1[k] = b1[n]; b2[k] = b2[n]; covered[k] = 2; }
  }
  // ---- per triangle: smooth normals (welded by position), the flow direction in texels and the texel density
  const tFlowX = new Float32Array(Math.max(1, nTri)), tFlowY = new Float32Array(Math.max(1, nTri)), tDens = new Float32Array(Math.max(1, nTri));
  const island = new Int32Array(Math.max(1, nTri));
  let vn: Float32Array | null = null;
  const size = Math.max(0.05, maxY - minY, (maxZ - minZ) * 0.7);
  const sizeK = clamp(size, 0.18, 2.2);
  if (pos && uv && idx) {
    const nv = pos.length / 3;
    // weld vertices by position for smooth normals, by UV for islands
    const pk = new Map<string, number>(), pid = new Int32Array(nv), uk = new Map<string, number>(), uid = new Int32Array(nv);
    for (let i = 0; i < nv; i++) {
      const kp = `${Math.round(pos[i * 3] * 2e3)},${Math.round(pos[i * 3 + 1] * 2e3)},${Math.round(pos[i * 3 + 2] * 2e3)}`;
      let p = pk.get(kp); if (p === undefined) { p = pk.size; pk.set(kp, p); } pid[i] = p;
      const ku = `${Math.round(uv[i * 2] * 2e5)},${Math.round(uv[i * 2 + 1] * 2e5)}`;
      let u = uk.get(ku); if (u === undefined) { u = uk.size; uk.set(ku, u); } uid[i] = u;
    }
    const acc = new Float32Array(pk.size * 3);
    const par = new Int32Array(uk.size); for (let i = 0; i < par.length; i++) par[i] = i;
    const find = (x: number): number => { while (par[x] !== x) { par[x] = par[par[x]]; x = par[x]; } return x; };
    for (let t = 0; t < nTri; t++) {
      const a = idx[t * 3], b = idx[t * 3 + 1], c = idx[t * 3 + 2];
      const e1x = pos[b * 3] - pos[a * 3], e1y = pos[b * 3 + 1] - pos[a * 3 + 1], e1z = pos[b * 3 + 2] - pos[a * 3 + 2];
      const e2x = pos[c * 3] - pos[a * 3], e2y = pos[c * 3 + 1] - pos[a * 3 + 1], e2z = pos[c * 3 + 2] - pos[a * 3 + 2];
      const nx = e1y * e2z - e1z * e2y, ny = e1z * e2x - e1x * e2z, nz = e1x * e2y - e1y * e2x;
      for (const v of [a, b, c]) { const p = pid[v]; acc[p * 3] += nx; acc[p * 3 + 1] += ny; acc[p * 3 + 2] += nz; }
      const ra = find(uid[a]), rb = find(uid[b]), rc = find(uid[c]);
      par[rb] = ra; par[find(rc)] = ra;
    }
    vn = new Float32Array(nv * 3);
    for (let i = 0; i < nv; i++) { const p = pid[i]; const x = acc[p * 3], y = acc[p * 3 + 1], z = acc[p * 3 + 2], l = Math.hypot(x, y, z) || 1; vn[i * 3] = x / l; vn[i * 3 + 1] = y / l; vn[i * 3 + 2] = z / l; }
    const fl = o.flow ?? st.flow; const fll = Math.hypot(fl[0], fl[1], fl[2]) || 1;
    for (let t = 0; t < nTri; t++) {
      const a = idx[t * 3], b = idx[t * 3 + 1], c = idx[t * 3 + 2];
      island[t] = find(uid[a]);
      const e1 = [pos[b * 3] - pos[a * 3], pos[b * 3 + 1] - pos[a * 3 + 1], pos[b * 3 + 2] - pos[a * 3 + 2]];
      const e2 = [pos[c * 3] - pos[a * 3], pos[c * 3 + 1] - pos[a * 3 + 1], pos[c * 3 + 2] - pos[a * 3 + 2]];
      const du1 = (uv[b * 2] - uv[a * 2]) * W, dv1 = (uv[b * 2 + 1] - uv[a * 2 + 1]) * H, du2 = (uv[c * 2] - uv[a * 2]) * W, dv2 = (uv[c * 2 + 1] - uv[a * 2 + 1]) * H;
      const det = du1 * dv2 - du2 * dv1;
      if (Math.abs(det) < 1e-9) { tFlowX[t] = 0; tFlowY[t] = 1; tDens[t] = 0; continue; }
      const T = [(e1[0] * dv2 - e2[0] * dv1) / det, (e1[1] * dv2 - e2[1] * dv1) / det, (e1[2] * dv2 - e2[2] * dv1) / det];
      const B = [(e2[0] * du1 - e1[0] * du2) / det, (e2[1] * du1 - e1[1] * du2) / det, (e2[2] * du1 - e1[2] * du2) / det];
      // the face normal and the fur's lie on it: combed back/down, straight down low on the legs, a slow swirl
      let nx = (vn[a * 3] + vn[b * 3] + vn[c * 3]), ny = (vn[a * 3 + 1] + vn[b * 3 + 1] + vn[c * 3 + 1]), nz = (vn[a * 3 + 2] + vn[b * 3 + 2] + vn[c * 3 + 2]);
      const nl = Math.hypot(nx, ny, nz) || 1; nx /= nl; ny /= nl; nz /= nl;
      const cy = (pos[a * 3 + 1] + pos[b * 3 + 1] + pos[c * 3 + 1]) / 3, cxp = (pos[a * 3] + pos[b * 3] + pos[c * 3]) / 3, czp = (pos[a * 3 + 2] + pos[b * 3 + 2] + pos[c * 3 + 2]) / 3;
      const leg = o.style === 'hair' ? 0 : sstep(0.42, 0.16, (cy - minY) / Math.max(1e-3, maxY - minY));
      let fx = fl[0] / fll * (1 - leg), fy = fl[1] / fll * (1 - leg) - leg, fz = fl[2] / fll * (1 - leg);
      const d = fx * nx + fy * ny + fz * nz; fx -= nx * d; fy -= ny * d; fz -= nz * d;
      let l = Math.hypot(fx, fy, fz);
      if (l < 0.25) { const dd = -ny; fx = -nx * dd * 0; fy = -1 - ny * dd; fz = -nz * dd; fx -= nx * (fy * ny); l = Math.hypot(fx, fy, fz); if (l < 1e-3) { fx = 0; fy = 0; fz = -1; l = 1; } }
      fx /= l; fy /= l; fz /= l;
      // swirl about the normal
      const sw = noise3(cxp * 9, cy * 9, czp * 9, 11) * st.curl;
      const cs = Math.cos(sw), sn = Math.sin(sw);
      const kx = ny * fz - nz * fy, ky = nz * fx - nx * fz, kz = nx * fy - ny * fx;
      const gx = fx * cs + kx * sn, gy = fy * cs + ky * sn, gz = fz * cs + kz * sn;
      const TT = T[0] * T[0] + T[1] * T[1] + T[2] * T[2], BB = B[0] * B[0] + B[1] * B[1] + B[2] * B[2], TB = T[0] * B[0] + T[1] * B[1] + T[2] * B[2];
      const TF = T[0] * gx + T[1] * gy + T[2] * gz, BF = B[0] * gx + B[1] * gy + B[2] * gz;
      const dm = TT * BB - TB * TB;
      if (Math.abs(dm) < 1e-20) { tFlowX[t] = 0; tFlowY[t] = 1; tDens[t] = 0; continue; }
      const ax = (TF * BB - BF * TB) / dm, ay = (BF * TT - TF * TB) / dm;
      const al = Math.hypot(ax, ay) || 1;
      tFlowX[t] = ax / al; tFlowY[t] = ay / al; tDens[t] = al;
    }
  }
  mark('tris');
  // per-texel position and normal (model space), and the broad colour noise (per vertex, interpolated)
  const P = new Float32Array(pos ? N * 3 : 0), Nn = new Float32Array(pos ? N * 3 : 0), Q = new Float32Array(pos && o.photo === false ? N * 2 : 0);
  let vq: Float32Array | null = null;
  if (pos && o.photo === false) {
    const nv = pos.length / 3, f = 1 / (0.09 * sizeK); vq = new Float32Array(nv * 2);
    for (let i = 0; i < nv; i++) {
      const x = pos[i * 3] * f, y = pos[i * 3 + 1] * f, z = pos[i * 3 + 2] * f;
      vq[i * 2] = noise3(x, y, z, 3);
      vq[i * 2 + 1] = noise3(x * 2.3, y * 2.3, z * 2.3, 5) * 0.6 + noise3(x * 0.4, y * 0.4, z * 0.4, 7) * 0.4;
    }
  }
  if (pos && idx && vn) {
    for (let k = 0; k < N; k++) {
      const t = tri[k]; if (t < 0) continue;
      const a = idx[t * 3], b = idx[t * 3 + 1], c = idx[t * 3 + 2], wb = b1[k], wc = b2[k], wa = 1 - wb - wc;
      for (let j = 0; j < 3; j++) {
        P[k * 3 + j] = pos[a * 3 + j] * wa + pos[b * 3 + j] * wb + pos[c * 3 + j] * wc;
        Nn[k * 3 + j] = vn[a * 3 + j] * wa + vn[b * 3 + j] * wb + vn[c * 3 + j] * wc;
      }
      if (vq) { Q[k * 2] = vq[a * 2] * wa + vq[b * 2] * wb + vq[c * 2] * wc; Q[k * 2 + 1] = vq[a * 2 + 1] * wa + vq[b * 2 + 1] * wb + vq[c * 2 + 1] * wc; }
      const l = Math.hypot(Nn[k * 3], Nn[k * 3 + 1], Nn[k * 3 + 2]) || 1; Nn[k * 3] /= l; Nn[k * 3 + 1] /= l; Nn[k * 3 + 2] /= l;
    }
  }

  mark('texels');
  // ---- 2. colour (painted in sRGB: a mean over dark speckles stays dark), Kuwahara patches
  const lin = new Float32Array(N * 3);
  for (let k = 0; k < N; k++) { lin[k * 3] = src[k * 4] / 255; lin[k * 3 + 1] = src[k * 4 + 1] / 255; lin[k * 3 + 2] = src[k * 4 + 2] / 255; }
  const r = Math.max(1, Math.round((o.kuwahara || Math.max(2, Math.min(6, Math.max(W, H) / 280))) * st.kuw));
  // the underpainting: soft colour masses (a two-pass box blur ~ gaussian) with a light Kuwahara for crisp edges
  const photo = o.photo ?? true;
  const kuw = photo ? lin : kuwahara(lin, W, H, Math.max(1, Math.round(r * 0.5)));
  for (let c = 0; c < 3 && !photo; c++) {
    const ch = new Float32Array(N); for (let k = 0; k < N; k++) ch[k] = kuw[k * 3 + c];
    const b = boxBlur(boxBlur(ch, W, H, Math.max(1, r >> 1)), W, H, Math.max(1, r >> 1));
    for (let k = 0; k < N; k++) kuw[k * 3 + c] = b[k];
  }
  mark('kuwahara');
  const strength = photo ? 0 : o.strength ?? st.strength;
  // out: the painted patches; det: the source's own detail under the same colour moves (strokes take their colour
  // from a mix of the two, so spots, bars and markings survive the patches)
  // (photoreal: the detail IS the paint, so one buffer serves both)
  const out = new Float32Array(N * 3), det = photo ? out : new Float32Array(N * 3);
  const top = o.top ?? 0.1, sat = o.sat ?? (photo ? 1 : 1.06), val = o.val ?? 1;
  for (let k = 0; k < N; k++) {
    if (!covered[k]) { out[k * 3] = det[k * 3] = lin[k * 3]; out[k * 3 + 1] = det[k * 3 + 1] = lin[k * 3 + 1]; out[k * 3 + 2] = det[k * 3 + 2] = lin[k * 3 + 2]; continue; }
    let cr = lin[k * 3] + (kuw[k * 3] - lin[k * 3]) * strength;
    let cg = lin[k * 3 + 1] + (kuw[k * 3 + 1] - lin[k * 3 + 1]) * strength;
    let cb = lin[k * 3 + 2] + (kuw[k * 3 + 2] - lin[k * 3 + 2]) * strength;
    let fr = 1, fg = 1, fb = 1;
    if (pos && tri[k] >= 0 && !photo) {
      // broad warm/cool and value drifts, in 3D (no seams)
      const n1 = Q[k * 2], n2 = Q[k * 2 + 1];
      const warm = n1 * 0.07;
      const v = 1 + n2 * 0.1;
      // painted form: lighter facing the sky, darker underneath
      const ny = Nn[k * 3 + 1];
      const form = (1 + top * ny) * (ny < -0.35 ? 1 - top * 0.8 * (-ny - 0.35) : 1);
      fr = (1 + warm) * v * form; fg = (1 + warm * 0.25) * v * form; fb = (1 - warm) * v * form;
    }
    cr *= fr; cg *= fg; cb *= fb;
    let dr = lin[k * 3] * fr, dg = lin[k * 3 + 1] * fg, db = lin[k * 3 + 2] * fb;
    // saturation about the luminance
    const L = cr * 0.2126 + cg * 0.7152 + cb * 0.0722, Ld = dr * 0.2126 + dg * 0.7152 + db * 0.0722;
    out[k * 3] = Math.max(0, L + (cr - L) * sat); out[k * 3 + 1] = Math.max(0, L + (cg - L) * sat); out[k * 3 + 2] = Math.max(0, L + (cb - L) * sat);
    dr = Math.max(0, Ld + (dr - Ld) * sat); dg = Math.max(0, Ld + (dg - Ld) * sat); db = Math.max(0, Ld + (db - Ld) * sat);
    det[k * 3] = dr; det[k * 3 + 1] = dg; det[k * 3 + 2] = db;
  }

  // ---- 5 (before the strokes, so they break the new colours up). coat zones
  let eyeC: number[] = [];
  if (o.coat && pos && inp.sd && o.coat.some((z) => z.aroundEyes)) eyeC = findEyes(inp, P, tri);
  // photoreal recolouring keeps the photo's own fur detail: its luminance relative to a local blur
  let relL: Float32Array | null = null;
  if (o.coat && pos && photo) {
    const L = new Float32Array(N); for (let k = 0; k < N; k++) L[k] = lin[k * 3] * 0.2126 + lin[k * 3 + 1] * 0.7152 + lin[k * 3 + 2] * 0.0722;
    const b = boxBlur(boxBlur(L, W, H, 6), W, H, 6);
    relL = new Float32Array(N); for (let k = 0; k < N; k++) relL[k] = clamp((L[k] + 0.02) / (b[k] + 0.02), 0.45, 1.7);
  }
  if (o.coat && pos) {
    for (let k = 0; k < N; k++) {
      if (tri[k] < 0) continue;
      const x = P[k * 3], y = P[k * 3 + 1], z = P[k * 3 + 2], nx = Nn[k * 3], ny = Nn[k * 3 + 1];
      for (const zn of o.coat) {
        let w = zn.k ?? 1;
        if (zn.sphere) { const [sx, sy, sz, sr, ss] = zn.sphere; w *= sstep(sr + ss, sr - ss, Math.hypot(x - sx, y - sy, z - sz)); }
        if (zn.ellipsoid) { const [ex, ey, ez, rx, ry, rz, ss] = zn.ellipsoid; const dd = Math.hypot((x - ex) / rx, (y - ey) / ry, (z - ez) / rz); w *= sstep(1 + ss, 1 - ss, dd); }
        if (zn.below) w *= sstep(zn.below[0] + zn.below[1], zn.below[0] - zn.below[1], y);
        if (zn.above) w *= sstep(zn.above[0] - zn.above[1], zn.above[0] + zn.above[1], y);
        if (zn.behind) w *= sstep(zn.behind[0] + zn.behind[1], zn.behind[0] - zn.behind[1], z);
        if (zn.ahead) w *= sstep(zn.ahead[0] - zn.ahead[1], zn.ahead[0] + zn.ahead[1], z);
        if (zn.facesDown) w *= sstep(zn.facesDown[0] - zn.facesDown[1], zn.facesDown[0] + zn.facesDown[1], -ny);
        if (zn.facesUp) w *= sstep(zn.facesUp[0] - zn.facesUp[1], zn.facesUp[0] + zn.facesUp[1], ny);
        if (zn.mid) w *= sstep(zn.mid[0] + zn.mid[1], zn.mid[0] - zn.mid[1], Math.abs(x));
        if (zn.xband) { const ax = Math.abs(x); w *= sstep(zn.xband[0] - zn.xband[2], zn.xband[0] + zn.xband[2], ax) * sstep(zn.xband[1] + zn.xband[2], zn.xband[1] - zn.xband[2], ax); }
        if (zn.aroundEyes) {
          const [rx, ry, rz, sft] = zn.aroundEyes; let best = 0;
          for (let e = 0; e < eyeC.length; e += 3) {
            // stretched toward the midline so the two eyes' patches join over the nose bridge
            const ex = eyeC[e], ey = eyeC[e + 1], ez = eyeC[e + 2], mx = Math.abs(x) < Math.abs(ex) && Math.sign(x) === Math.sign(ex) ? 0 : x - ex;
            const dd = Math.hypot(mx / rx, (y - ey) / ry, (z - ez) / rz);
            best = Math.max(best, sstep(1 + sft, 1 - sft, dd));
          }
          w *= best;
        }
        if (zn.rings) {
          const [ox, oy, oz, dx, dy, dz, per, duty] = zn.rings; const dl = Math.hypot(dx, dy, dz) || 1;
          const s = ((x - ox) * dx + (y - oy) * dy + (z - oz) * dz) / dl;
          if (s < 0) w = 0; else { const ph = (s / per) % 1; w *= sstep(0, 0.06, ph) * sstep(duty + 0.06, duty, ph); }
        }
        if (w <= 0.001) continue;
        const cr = zn.col[0] / 255, cg = zn.col[1] / 255, cb = zn.col[2] / 255;
        for (let ai = 0; ai < (det === out ? 1 : 2); ai++) {
          const A = ai ? det : out;
          let tr = cr, tg = cg, tb = cb;
          if (relL && (zn.mode ?? 'lum') === 'set') { const q = relL[k]; tr = cr * q; tg = cg * q; tb = cb * q; }
          else if ((zn.mode ?? 'lum') === 'lum') {
            // keep the value variation: the paint's luminance relative to a mid tone, applied to the new colour
            const L = A[k * 3] * 0.2126 + A[k * 3 + 1] * 0.7152 + A[k * 3 + 2] * 0.0722;
            const rel = clamp(Math.pow(L / (zn.mid0 ?? 0.45), 0.9), 0.35, 1.8);
            tr = cr * rel; tg = cg * rel; tb = cb * rel;
          }
          A[k * 3] += (tr - A[k * 3]) * w; A[k * 3 + 1] += (tg - A[k * 3 + 1]) * w; A[k * 3 + 2] += (tb - A[k * 3 + 2]) * w;
        }
        void nx;
      }
    }
  }

  mark('colour');
  // ---- 4. brush strokes along the lie of the fur
  const base = photo ? out : out.slice();
  const lenM = (o.len ?? st.len) * sizeK, widM = (o.width ?? st.width) * Math.sqrt(sizeK);
  const jitter = o.jitter ?? st.jitter;
  let strokes = 1;
  const sid = new Int32Array(photo ? 1 : N), sw = new Float32Array(photo ? 1 : N);
  if (pos && !photo) {
    // mean stroke footprint in texels for the stroke count
    let dSum = 0, dN = 0; for (let t = 0; t < nTri; t += Math.max(1, (nTri / 400) | 0)) if (tDens[t] > 0) { dSum += tDens[t]; dN++; }
    const dMean = dN ? dSum / dN : W;
    const Lt = clamp(lenM * dMean, 3, 36), Wt = clamp(widM * dMean, 1.2, 4.5);
    const count = Math.round(nCov / (Lt * Wt) * st.cover);
    for (let s = 0; s < count; s++) {
      const k0 = (R() * N) | 0;
      const t = tri[k0]; if (t < 0 || covered[k0] !== 1) continue;
      const isl = island[t], dens = tDens[t] || dMean;
      const L = clamp(lenM * dens * (0.6 + R() * 0.8), 2.5, 40), Wd = clamp(widM * dens * (0.75 + R() * 0.5), 1.1, 5);
      const ox = k0 % W + R(), oy = (k0 / W | 0) + R();
      // the stroke's colour: the paint under its root, a value jitter, lighter on the lit side, a touch of hue
      const ny = Nn[k0 * 3 + 1];
      const vj = 1 + (R() + R() + R() - 1.5) * jitter * 1.4 + ny * 0.035;
      const hj = (R() - 0.5) * 0.04;
      const kp = st.keep, k3 = k0 * 3;
      const sr = base[k3] * (1 - kp) + det[k3] * kp, sg = base[k3 + 1] * (1 - kp) + det[k3 + 1] * kp, sb = base[k3 + 2] * (1 - kp) + det[k3 + 2] * kp;
      const cr = sr * vj * (1 + hj), cg = sg * vj, cb = sb * vj * (1 - hj);
      const alpha = 0.55 + R() * 0.4;
      // walk the streamline (both stroke ends taper)
      let x = ox, y = oy, dx = tFlowX[t], dy = tFlowY[t];
      if (o.style === 'scales') { const a = R() * Math.PI * 2; dx = Math.cos(a); dy = Math.sin(a); }
      const steps = Math.ceil(L / 0.7);
      for (let i = 0; i <= steps; i++) {
        const u = i / steps, taper = Math.sin(Math.PI * clamp(u * 0.92 + 0.04, 0, 1));
        const tipK = 0.88 + 0.22 * u;              // dark root, light tip
        const hw = Wd * 0.5 * (0.55 + 0.45 * taper);
        const xi = Math.floor(x), yi = Math.floor(y), rr = Math.ceil(hw + 0.5);
        for (let yy = yi - rr; yy <= yi + rr; yy++) {
          if (yy < 0 || yy >= H) continue;
          for (let xx = xi - rr; xx <= xi + rr; xx++) {
            if (xx < 0 || xx >= W) continue;
            const k = yy * W + xx, tk = tri[k];
            if (tk < 0 || island[tk] !== isl) continue;
            // a soft round dab; the dabs of one stroke merge (each texel takes the stroke's strongest cover once)
            const dd = Math.hypot(xx + 0.5 - x, yy + 0.5 - y);
            const cov = clamp(hw + 0.5 - dd, 0, 1);
            if (cov <= 0) continue;
            const w2 = alpha * taper * cov;
            const w1 = sid[k] === strokes ? sw[k] : 0;
            if (w2 <= w1) continue;
            const a = (w2 - w1) / (1 - w1 + 1e-6);
            sid[k] = strokes; sw[k] = w2;
            out[k * 3] += (cr * tipK - out[k * 3]) * a; out[k * 3 + 1] += (cg * tipK - out[k * 3 + 1]) * a; out[k * 3 + 2] += (cb * tipK - out[k * 3 + 2]) * a;
          }
        }
        // follow the field
        const kk = (Math.min(H - 1, Math.max(0, y | 0))) * W + Math.min(W - 1, Math.max(0, x | 0)), tt = tri[kk];
        if (tt >= 0 && island[tt] === isl && o.style !== 'scales') {
          const fx = tFlowX[tt], fy = tFlowY[tt];
          // keep the direction's sense (no flips at seams)
          const sgn = fx * dx + fy * dy < 0 ? -1 : 1;
          dx = dx * 0.6 + fx * sgn * 0.4; dy = dy * 0.6 + fy * sgn * 0.4;
          const dl = Math.hypot(dx, dy) || 1; dx /= dl; dy /= dl;
        } else if (tt < 0 || island[tt] !== isl) break;
        x += dx * 0.7; y += dy * 0.7;
      }
      strokes++;
    }
  }

  // ---- saturated reds toned down to dark flesh
  if (o.tameReds) {
    for (let k = 0; k < N; k++) {
      if (!covered[k]) continue;
      const r = out[k * 3], g = out[k * 3 + 1], b = out[k * 3 + 2], mx = Math.max(g, b);
      if (r < 0.2 || r < mx * 1.35) continue;
      const sat = clamp((r - mx) / r * 1.6, 0, 1) * o.tameReds, L = r * 0.3 + g * 0.59 + b * 0.11;
      out[k * 3] += (L * 1.05 - r) * sat; out[k * 3 + 1] += (L * 0.72 - g) * sat; out[k * 3 + 2] += (L * 0.68 - b) * sat;
    }
  }
  // ---- photographed micro-detail (fur, hide, bark) over a procedurally painted page: triplanar, seamless
  if (pos && inp.detail && o.detail) {
    const D = inp.detail, sc = 1 / (o.detailScale ?? (o.detail === 'fur' ? 0.12 : o.detail === 'skin' ? 0.09 : 0.6)), kd = (o.detailK ?? 1) * 2;
    const samp = (u: number, v: number) => {
      const x = (u - Math.floor(u)) * D.W, y = (v - Math.floor(v)) * D.H, x0 = x | 0, y0 = y | 0, fx = x - x0, fy = y - y0;
      const x1 = (x0 + 1) % D.W, y1 = (y0 + 1) % D.H;
      const a = D.data[y0 * D.W + x0], b = D.data[y0 * D.W + x1], c = D.data[y1 * D.W + x0], d = D.data[y1 * D.W + x1];
      return ((a + (b - a) * fx) * (1 - fy) + (c + (d - c) * fx) * fy) / 255 - 0.5;
    };
    for (let k = 0; k < N; k++) {
      if (tri[k] < 0) continue;
      const x = P[k * 3] * sc, y = P[k * 3 + 1] * sc, z = P[k * 3 + 2] * sc;
      let wx = Math.abs(Nn[k * 3]), wy = Math.abs(Nn[k * 3 + 1]), wz = Math.abs(Nn[k * 3 + 2]);
      wx *= wx * wx * wx; wy *= wy * wy * wy; wz *= wz * wz * wz; const ws = wx + wy + wz || 1;
      // fur runs back and down: the side and top projections are turned so the photo's strands lie along the body
      const d = (samp(z, y) * wx + samp(z, x) * wy + samp(x, y) * wz) / ws;
      const f = Math.max(0.35, 1 + d * kd);
      out[k * 3] *= f; out[k * 3 + 1] *= f; out[k * 3 + 2] *= f;
    }
  }
  // keep the source's value structure (its AO, its markings' weight): match the local mean luminance (a 17 px box)
  if (pos && !photo) {
    const lum = (a: Float32Array) => { const L = new Float32Array(N); for (let k = 0; k < N; k++) L[k] = a[k * 3] * 0.2126 + a[k * 3 + 1] * 0.7152 + a[k * 3 + 2] * 0.0722; return L; };
    const ls = boxBlur(lum(det), W, H, 8), lo = boxBlur(lum(out), W, H, 8);
    for (let k = 0; k < N; k++) {
      if (!covered[k]) continue;
      const f = clamp((ls[k] + 0.01) / (lo[k] + 0.01), 0.75, 1.3) * val;
      out[k * 3] *= f; out[k * 3 + 1] *= f; out[k * 3 + 2] *= f;
    }
  }
  mark('strokes');
  // ---- 6. bead eyes
  let sdOut: Uint8Array | null = inp.sd ? inp.sd.slice() : null;
  let eyes = 0;
  if (inp.sd && pos && (o.bead ?? 0) > 0) eyes = beadEyes(inp, out, P, Nn, tri, covered, sdOut!, o.bead ?? 0, o.socket ?? 0);

  mark('eyes');
  // ---- back to bytes, the gutters grown from the painted islands
  const res = new Uint8Array(N * 4);
  for (let k = 0; k < N; k++) {
    res[k * 4] = clamp(out[k * 3] * 255, 0, 255); res[k * 4 + 1] = clamp(out[k * 3 + 1] * 255, 0, 255); res[k * 4 + 2] = clamp(out[k * 3 + 2] * 255, 0, 255); res[k * 4 + 3] = src[k * 4 + 3];
  }
  if (pos) growGutters(res, covered, W, H, 6);
  mark('gutters');
  void strokes;
  return { col: res, sd: sdOut, ms: Date.now() - t0, eyes, covered: nCov, phases: tm.join(', ') };
}

/** a Kuwahara filter (4 quadrants of (r+1)^2, the least varied wins) on linear rgb, via one box-filtered image */
function kuwahara(lin: Float32Array, W: number, H: number, r: number): Float32Array {
  const N = W * H, s = r + 1;
  // box sums of an s x s window anchored at its top-left: mean rgb and mean luminance and luminance^2
  const ch = 5, src = new Float32Array(N * ch);
  for (let k = 0; k < N; k++) {
    const R = Math.max(0, lin[k * 3]), G = Math.max(0, lin[k * 3 + 1]), B = Math.max(0, lin[k * 3 + 2]), L = Math.sqrt(R * 0.2126 + G * 0.7152 + B * 0.0722);
    src[k * ch] = R; src[k * ch + 1] = G; src[k * ch + 2] = B; src[k * ch + 3] = L; src[k * ch + 4] = L * L;
  }
  const hs = new Float32Array(N * ch), box = new Float32Array(N * ch);
  for (let y = 0; y < H; y++) for (let c = 0; c < ch; c++) {
    let acc = 0;
    for (let x = 0; x < W; x++) {
      acc += src[(y * W + x) * ch + c];
      if (x >= s) acc -= src[(y * W + x - s) * ch + c];
      // window [x - s + 1, x]
      hs[(y * W + x) * ch + c] = acc;
    }
  }
  // vertical running sums, row by row (cache friendly)
  const col = new Float32Array(W * ch);
  for (let y = 0; y < H; y++) {
    const row = y * W * ch, old = (y - s) * W * ch;
    for (let i = 0; i < W * ch; i++) {
      col[i] += hs[row + i];
      if (y >= s) col[i] -= hs[old + i];
      box[row + i] = col[i];
    }
  }
  // box[x, y] covers [x - r, x] x [y - r, y]; quadrants of pixel p: ending at p, at p + (r, 0), at p + (0, r), at p + (r, r)
  const out = new Float32Array(N * 3), inv = 1 / (s * s);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    let best = Infinity, bk = -1;
    for (let q = 0; q < 4; q++) {
      const qx = Math.min(W - 1, Math.max(r, x + (q & 1 ? r : 0))), qy = Math.min(H - 1, Math.max(r, y + (q & 2 ? r : 0)));
      const kq = (qy * W + qx) * ch;
      const m = box[kq + 3] * inv, v = box[kq + 4] * inv - m * m;
      if (v < best) { best = v; bk = kq; }
    }
    const k = (y * W + x) * 3;
    // (running float sums can leave a hair below zero in black regions)
    out[k] = Math.max(0, box[bk] * inv); out[k + 1] = Math.max(0, box[bk + 1] * inv); out[k + 2] = Math.max(0, box[bk + 2] * inv);
  }
  return out;
}

/** a box blur of a single channel (radius r), separable running sums */
function boxBlur(a: Float32Array, W: number, H: number, r: number): Float32Array {
  const t = new Float32Array(W * H), o = new Float32Array(W * H), n = 2 * r + 1;
  for (let y = 0; y < H; y++) {
    let acc = 0; const row = y * W;
    for (let x = -r; x <= r; x++) acc += a[row + clamp(x, 0, W - 1)];
    for (let x = 0; x < W; x++) { t[row + x] = acc / n; acc += a[row + Math.min(W - 1, x + r + 1)] - a[row + Math.max(0, x - r)]; }
  }
  for (let x = 0; x < W; x++) {
    let acc = 0;
    for (let y = -r; y <= r; y++) acc += t[clamp(y, 0, H - 1) * W + x];
    for (let y = 0; y < H; y++) { o[y * W + x] = acc / n; acc += t[Math.min(H - 1, y + r + 1) * W + x] - t[Math.max(0, y - r) * W + x]; }
  }
  return o;
}
/** grow the painted texels into the uncovered gutter (n texels) */
function growGutters(px: Uint8Array, covered: Uint8Array, W: number, H: number, n: number) {
  const m = covered.slice();
  let front: number[] = [];
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const k = y * W + x; if (m[k]) continue;
    if ((x > 0 && m[k - 1]) || (x < W - 1 && m[k + 1]) || (y > 0 && m[k - W]) || (y < H - 1 && m[k + W])) front.push(k);
  }
  for (let it = 0; it < n && front.length; it++) {
    const done: number[] = [];
    for (const k of front) {
      if (m[k]) continue;
      const x = k % W, y = (k / W) | 0;
      let r = 0, g = 0, b = 0, c = 0;
      for (const [dx, dy] of NB) {
        const xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue;
        const kk = yy * W + xx; if (m[kk] !== 1 && m[kk] !== 2) continue;
        r += px[kk * 4]; g += px[kk * 4 + 1]; b += px[kk * 4 + 2]; c++;
      }
      if (c) { px[k * 4] = r / c; px[k * 4 + 1] = g / c; px[k * 4 + 2] = b / c; done.push(k); }
    }
    const next: number[] = [];
    for (const k of done) m[k] = 2;
    for (const k of done) {
      const x = k % W, y = (k / W) | 0;
      if (x > 0 && !m[k - 1]) next.push(k - 1); if (x < W - 1 && !m[k + 1]) next.push(k + 1);
      if (y > 0 && !m[k - W]) next.push(k - W); if (y < H - 1 && !m[k + W]) next.push(k + W);
    }
    front = next;
  }
}
const NB = [[1, 0], [-1, 0], [0, 1], [0, -1]] as const;

/** eye centres (x, y, z triples) from the sd page's red channel, one per side */
function findEyes(inp: PaintIn, P: Float32Array, tri: Int32Array): number[] {
  const { W, H, sW, sH } = inp, N = W * H;
  const acc = [0, 0, 0, 0, 0, 0, 0, 0];
  for (let k = 0; k < N; k++) {
    if (tri[k] < 0) continue;
    const x = k % W, y = (k / W) | 0, s4 = (Math.min(sH - 1, (y * sH / H) | 0) * sW + Math.min(sW - 1, (x * sW / W) | 0)) * 4;
    if (inp.sd![s4] < 70) continue;
    const o = P[k * 3] > 0 ? 0 : 4;
    acc[o] += P[k * 3]; acc[o + 1] += P[k * 3 + 1]; acc[o + 2] += P[k * 3 + 2]; acc[o + 3]++;
  }
  const out: number[] = [];
  for (const o of [0, 4]) if (acc[o + 3] > 3) out.push(acc[o] / acc[o + 3], acc[o + 1] / acc[o + 3], acc[o + 2] / acc[o + 3]);
  // a mirrored UV layout paints both eyes with one side's texels: mirror the one we found
  if (out.length === 3) out.push(-out[0], out[1], out[2]);
  return out;
}
/** the eyes (sd red channel) as small glossy beads; returns how many eyes */
function beadEyes(inp: PaintIn, out: Float32Array, P: Float32Array, Nn: Float32Array, tri: Int32Array, covered: Uint8Array, sd: Uint8Array, bead: number, socket: number): number {
  const photo = inp.opts.photo ?? true;
  const { W, H, sW, sH } = inp, N = W * H;
  const sdAt = (k: number) => { const x = k % W, y = (k / W) | 0; const sx = Math.min(sW - 1, (x * sW / W) | 0), sy = Math.min(sH - 1, (y * sH / H) | 0); return (sy * sW + sx) * 4; };
  // eye texels, clustered in 3D (greedy: within 2.5 cm of a cluster's seed)
  const eye: number[] = [];
  for (let k = 0; k < N; k++) if (covered[k] === 1 && inp.sd![sdAt(k)] > 70) eye.push(k);
  if (!eye.length) return 0;
  const cl: { sx: number; sy: number; sz: number; n: number; ks: number[]; nx: number; ny: number; nz: number }[] = [];
  for (const k of eye) {
    const x = P[k * 3], y = P[k * 3 + 1], z = P[k * 3 + 2];
    // one cluster per eye: same side of the midline, close together
    let c = cl.find((q) => (q.sx / q.n > 0) === (x > 0) && Math.hypot(q.sx / q.n - x, q.sy / q.n - y, q.sz / q.n - z) < 0.025);
    if (!c) { c = { sx: 0, sy: 0, sz: 0, n: 0, ks: [], nx: 0, ny: 0, nz: 0 }; cl.push(c); }
    c.sx += x; c.sy += y; c.sz += z; c.n++; c.ks.push(k); c.nx += Nn[k * 3]; c.ny += Nn[k * 3 + 1]; c.nz += Nn[k * 3 + 2];
  }
  let nEyes = 0;
  for (const c of cl) {
    if (c.n < 4) continue;
    const cx = c.sx / c.n, cy = c.sy / c.n, cz = c.sz / c.n;
    let rad = 0; for (const k of c.ks) rad = Math.max(rad, Math.hypot(P[k * 3] - cx, P[k * 3 + 1] - cy, P[k * 3 + 2] - cz));
    // the eye's outward axis (its texels' mean normal) and the visible front of the eyeball (the bead sits there)
    let ax = c.nx, ay = c.ny, az = c.nz; const al = Math.hypot(ax, ay, az) || 1; ax /= al; ay /= al; az /= al;
    let fx = 0, fy = 0, fz = 0, fn = 0;
    for (const k of c.ks) { const d = (P[k * 3] - cx) * ax + (P[k * 3 + 1] - cy) * ay + (P[k * 3 + 2] - cz) * az; if (d > rad * 0.25) { fx += P[k * 3]; fy += P[k * 3 + 1]; fz += P[k * 3 + 2]; fn++; } }
    const ex = fn ? fx / fn : cx, ey = fn ? fy / fn : cy, ez = fn ? fz / fn : cz;
    const hx = ex - ax * 0.0, hy = ey, hz = ez;
    if (rad < bead * 1.6 && !socket) {
      // already a bead: darken it to a glossy near-black, keeping its shading; one catch-light up front
      const rb = rad;
      for (const k of c.ks) {
        const x = P[k * 3], y = P[k * 3 + 1], z = P[k * 3 + 2], s4 = sdAt(k);
        const L = out[k * 3] * 0.2126 + out[k * 3 + 1] * 0.7152 + out[k * 3 + 2] * 0.0722;
        let v = Math.min(0.09, 0.04 + L * 0.12);
        const hl = Math.hypot(x - (hx + ax * rb * 0.3), y - (hy + rb * 0.45), z - (hz + az * rb * 0.3)) / (rb * 0.3);
        if (hl < 1 && !photo) v = Math.max(v, 0.85 * (1 - hl * hl));
        // a real eye: a near-black pupil in a very dark brown iris; the shine comes from the light (sd: glossy)
        if (photo) { const u = Math.hypot(x - ex, y - ey, z - ez) / rb; v = 0.03 + 0.05 * clamp((u - 0.45) / 0.5, 0, 1); out[k * 3] = v * 1.35; out[k * 3 + 1] = v * 1.0; out[k * 3 + 2] = v * 0.7; sd[s4 + 1] = 18; continue; }
        out[k * 3] = v * 1.05; out[k * 3 + 1] = v * 0.97; out[k * 3 + 2] = v * 0.92;
        sd[s4 + 1] = 30;
      }
      nEyes++;
      continue;
    }
    // a big painted eye: a bead at its front, the rest (and its whites and rims out to `socket`) in the face's colour
    const rb = Math.max(bead, Math.min(rad * 0.62, bead * 1.4));
    const Rs = Math.max(socket, rad * 1.15);
    let lr = 0, lg = 0, lb = 0, ln = 0;
    const R1 = Rs * 1.15, R2 = Rs * 1.7;
    for (let k = 0; k < N; k++) {
      if (covered[k] !== 1) continue;
      const dx = P[k * 3] - cx, dy = P[k * 3 + 1] - cy, dz = P[k * 3 + 2] - cz;
      if (Math.abs(dx) > R2 || Math.abs(dy) > R2 || Math.abs(dz) > R2) continue;
      const d = Math.hypot(dx, dy, dz);
      if (d < R1 || d > R2 || inp.sd![sdAt(k)] > 40) continue;
      // skip whites and reds (rims) when sampling the face
      const r0 = out[k * 3], g0 = out[k * 3 + 1], b0 = out[k * 3 + 2];
      if (r0 > g0 * 1.6 && r0 > 0.25) continue;
      lr += r0; lg += g0; lb += b0; ln++;
    }
    const hasLid = ln > 6;
    if (hasLid) { lr /= ln; lg /= ln; lb /= ln; } else { lr = 0.2; lg = 0.16; lb = 0.13; }
    for (let k = 0; k < N; k++) {
      if (tri[k] < 0) continue;
      const x = P[k * 3], y = P[k * 3 + 1], z = P[k * 3 + 2];
      if ((x > 0) !== (cx > 0)) continue;
      if (Math.abs(x - cx) > Rs || Math.abs(y - cy) > Rs || Math.abs(z - cz) > Rs) continue;
      const dc = Math.hypot(x - cx, y - cy, z - cz); if (dc > Rs) continue;
      const d = Math.hypot(x - ex, y - ey, z - ez);
      const s4 = sdAt(k), isEye = inp.sd![s4] > 70;
      if (d < rb && isEye) {
        const u = d / rb, low = clamp(0.5 - (y - ey) / rb * 0.5, 0, 1);
        let v = 0.045 + 0.05 * low * (1 - u);
        const hl = Math.hypot(x - (ex + ax * rb * 0.3), y - (ey + rb * 0.42), z - (ez + az * rb * 0.3)) / (rb * 0.28);
        if (hl < 1 && !photo) v = 0.85 * (1 - hl * hl) + v;
        if (photo) { v = 0.03 + 0.05 * clamp((u - 0.45) / 0.5, 0, 1); out[k * 3] = v * 1.35; out[k * 3 + 1] = v; out[k * 3 + 2] = v * 0.7; sd[s4] = 255; sd[s4 + 1] = 16; continue; }
        out[k * 3] = v * 1.05; out[k * 3 + 1] = v * 0.95; out[k * 3 + 2] = v * 0.9;
        sd[s4] = 255; sd[s4 + 1] = 28;
      } else {
        const w = isEye ? 1 : sstep(Rs, Rs * 0.8, dc);
        const ring = sstep(rb * 1.7, rb, d);
        const k2 = 1 - 0.45 * ring;
        out[k * 3] += (lr * k2 - out[k * 3]) * w; out[k * 3 + 1] += (lg * k2 - out[k * 3 + 1]) * w; out[k * 3 + 2] += (lb * k2 - out[k * 3 + 2]) * w;
        if (isEye) { sd[s4] = 0; sd[s4 + 1] = Math.max(sd[s4 + 1], 150); }
      }
    }
    nEyes++;
  }
  return nEyes;
}
