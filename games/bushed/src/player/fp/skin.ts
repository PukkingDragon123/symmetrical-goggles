// Materials for the round-7 photo-scanned first-person hand (?fphand=scan, src/humans/fprig.ts): no pixel filter,
// full-resolution, linear, mipmapped.
//   scan skin  the photographic albedo, a normal map high-passed from it, a soft wrapped diffuse that lets red light
//              bleed past the terminator (cheap subsurface), pores up close
//   leather    work gloves: the same hand a little fuller, pebbled grain
//   flannel    the shirt sleeves woven from the look's sett: a 2/2 twill drawn thread by thread, brushed fuzz
//              (sheen), a bump from the thread floats
// r9-fp: the default hands are Gacha Garage's low-poly hands again (src/humans/fprig.ts, GG paint on a pixel swatch);
// the lofted hand's procedural skin / leather shader that lived here is gone. setHandsWet still drives the rain on
// the scan materials.
import * as THREE from 'three';
import type { Sett } from '../../humans/looks';
import { crunchTexture } from '../../gfx/crunch';

// ------------------------------------------------------------------ tileable noise helpers (CPU, at load)
function hash(i: number, j: number, s: number): number {
  let h = (i * 374761393 + j * 668265263 + s * 1442695041) | 0;
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967296;
}
/** periodic value noise on an n x n lattice (period n), smooth */
function vnoise(x: number, y: number, n: number, seed: number): number {
  const xi = Math.floor(x), yi = Math.floor(y), fx = x - xi, fy = y - yi;
  const u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  const m = (a: number) => ((a % n) + n) % n;
  const a = hash(m(xi), m(yi), seed), b = hash(m(xi + 1), m(yi), seed), c = hash(m(xi), m(yi + 1), seed), d = hash(m(xi + 1), m(yi + 1), seed);
  return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v;
}
function fbm(x: number, y: number, n: number, oct: number, seed: number): number {
  let s = 0, a = 0.5, t = 0;
  for (let o = 0; o < oct; o++) { s += vnoise(x, y, n, seed + o * 17) * a; t += a; x *= 2; y *= 2; n *= 2; a *= 0.5; }
  return s / t;
}
function dataTex(data: Uint8Array, size: number, srgb = false): THREE.DataTexture {
  const t = new THREE.DataTexture(data, size, size, THREE.RGBAFormat);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.magFilter = THREE.LinearFilter;
  t.minFilter = THREE.LinearMipmapLinearFilter;
  t.generateMipmaps = true;
  t.anisotropy = 8;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

let poreTex: THREE.DataTexture | null = null;
/** skin micro relief: shallow pores, a fine criss-cross of skin lines, soft unevenness (R = height, 0.5 = flat) */
function pores(): THREE.DataTexture {
  if (poreTex) return poreTex;
  const N = 256, h = new Float32Array(N * N);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) h[y * N + x] = (fbm(x / 32, y / 32, 8, 3, 11) - 0.5) * 0.5;
  // skin lines: two families of faint grooves crossing at ~60 degrees (the dermatoglyphic diamond pattern)
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const w = fbm(x / 16, y / 16, 16, 2, 5) * 6;
    const a = Math.sin((x * 0.5 + y * 0.87) * 0.42 + w), b = Math.sin((x * 0.5 - y * 0.87) * 0.37 + w * 1.3);
    h[y * N + x] -= (Math.pow(Math.max(0, a), 18) + Math.pow(Math.max(0, b), 18)) * 0.28;
  }
  // pores: small soft pits
  let s = 7;
  const rnd = () => ((s = Math.imul(s, 1664525) + 1013904223 | 0) >>> 0) / 4294967296;
  for (let k = 0; k < 2600; k++) {
    const cx = rnd() * N, cy = rnd() * N, r = 0.55 + rnd() * 0.9, d = 0.35 + rnd() * 0.45;
    const R = Math.ceil(r * 2.5);
    for (let j = -R; j <= R; j++) for (let i = -R; i <= R; i++) {
      const px = ((Math.floor(cx) + i) % N + N) % N, py = ((Math.floor(cy) + j) % N + N) % N;
      const dx = Math.floor(cx) + i - cx, dy = Math.floor(cy) + j - cy;
      h[py * N + px] -= d * Math.exp(-(dx * dx + dy * dy) / (r * r));
    }
  }
  const out = new Uint8Array(N * N * 4);
  for (let i = 0; i < N * N; i++) { const v = Math.max(0, Math.min(255, Math.round((0.62 + h[i] * 0.42) * 255))); out[i * 4] = out[i * 4 + 1] = out[i * 4 + 2] = v; out[i * 4 + 3] = 255; }
  poreTex = dataTex(out, N);
  return poreTex;
}

let grainTex: THREE.DataTexture | null = null;
/** leather: pebbled grain (cells), with fine creasing (R = height) */
function grain(): THREE.DataTexture {
  if (grainTex) return grainTex;
  const N = 256, C = 24;
  const pts: [number, number][] = [];
  for (let j = 0; j < C; j++) for (let i = 0; i < C; i++) pts.push([(i + 0.15 + hash(i, j, 3) * 0.7) * N / C, (j + 0.15 + hash(i, j, 4) * 0.7) * N / C]);
  const out = new Uint8Array(N * N * 4);
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const ci = Math.floor(x / (N / C)), cj = Math.floor(y / (N / C));
    let f1 = 1e9, f2 = 1e9;
    for (let dj = -1; dj <= 1; dj++) for (let di = -1; di <= 1; di++) {
      const ii = (ci + di + C) % C, jj = (cj + dj + C) % C;
      const p = pts[jj * C + ii];
      let dx = p[0] - x, dy = p[1] - y;
      if (dx > N / 2) dx -= N; if (dx < -N / 2) dx += N; if (dy > N / 2) dy -= N; if (dy < -N / 2) dy += N;
      const d = Math.hypot(dx, dy);
      if (d < f1) { f2 = f1; f1 = d; } else if (d < f2) f2 = d;
    }
    const edge = Math.min(1, (f2 - f1) / 2.2);
    let v = 0.35 + 0.45 * Math.sqrt(edge) + (fbm(x / 64, y / 64, 4, 3, 9) - 0.5) * 0.3;
    v -= Math.pow(Math.max(0, Math.sin(x * 0.11 + fbm(x / 32, y / 32, 8, 2, 2) * 9)), 30) * 0.25;
    const b = Math.max(0, Math.min(255, Math.round(v * 255)));
    out[(y * N + x) * 4] = out[(y * N + x) * 4 + 1] = out[(y * N + x) * 4 + 2] = b; out[(y * N + x) * 4 + 3] = 255;
  }
  grainTex = dataTex(out, N);
  return grainTex;
}

// a sleeve or hand passing right by the eye (reaching far forward, a station camera close over the work) would fill
// the screen: it dissolves (dithered, no sorting) inside 9..17 cm of the camera
const NEAR_FADE = /* glsl */`
{
  float camD = length(vViewPosition);
  if (camD < 0.17) {
    float dth = fract(52.9829189 * fract(dot(gl_FragCoord.xy, vec2(0.06711056, 0.00583715))));
    if (camD < mix(0.09, 0.17, dth)) discard;
  }
}
`;

/**
 * Red wraps further round the form than green and blue: soft, warm shading like light inside skin. desat (0..1)
 * takes that much of the colour out of the light falling on it, so firelight, lamplight and daylight all leave the
 * skin its own tone (the eye adapts to the light's colour; a camera does not).
 */
function wrapLight(src: string, w: string, desat = 0): string {
  const line = 'reflectedLight.directDiffuse += irradiance * diffuseBRDF * ( 1.0 - F );';
  const chunk = THREE.ShaderChunk.lights_physical_pars_fragment;
  if (!chunk.includes(line)) return src;
  return src.replace('#include <lights_physical_pars_fragment>', chunk.replace(line,
    `{ float nlw = dot( geometryNormal, directLight.direction ); vec3 ww = ${w}; vec3 wr = clamp( ( vec3( nlw ) + ww ) / ( 1.0 + ww ), 0.0, 1.0 );
       vec3 lc = mix( directLight.color, vec3( dot( directLight.color, vec3( 0.299, 0.587, 0.114 ) ) ), ${desat.toFixed(2)} );
       reflectedLight.directDiffuse += wr * lc * diffuseBRDF * ( 1.0 - F ); }`));
}

const wetU = { value: 0 };
/** set the hands' wetness (rain) 0..1 */
export function setHandsWet(w: number): void { wetU.value = w; }

// ------------------------------------------------------------------ flannel
const flannelCache = new Map<string, { map: THREE.DataTexture; bump: THREE.DataTexture; repeat: number }>();
/** the sett woven thread by thread: a 2/2 twill, brushed; returns colour + bump textures and the repeat (m) */
function weave(sett: Sett): { map: THREE.DataTexture; bump: THREE.DataTexture; repeat: number } {
  const key = JSON.stringify(sett);
  const hit = flannelCache.get(key);
  if (hit) return hit;
  const threads: THREE.Color[] = [];
  for (const [hex, n] of sett.stripes) { const c = new THREE.Color(hex); for (let i = 0; i < n; i++) threads.push(c); }
  const T = threads.length;
  const P = Math.max(4, Math.min(12, Math.floor(512 / T)));
  let N = 1; while (N < T * P) N *= 2;
  // resample to a power of two (nearest thread)
  const col = new Float32Array(N * N * 3), hgt = new Float32Array(N * N);
  const brushed = sett.brushed ?? 0.5;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
    const fx = x / N * T, fy = y / N * T;
    const i = Math.floor(fx), j = Math.floor(fy);
    const warpUp = sett.twill === false ? (i + j) % 2 === 0 : ((i + j) % 4) < 2;
    const c = warpUp ? threads[i] : threads[j];
    // the float of the thread on top: round across it, a little lighter in the middle
    const across = warpUp ? fx - i : fy - j;
    const prof = Math.sin(Math.PI * across);
    const n = fbm(x / 8, y / 8, N / 8, 3, 21) - 0.5;
    const k = 0.78 + 0.28 * prof + n * 0.22 * (0.5 + brushed);
    const o = (y * N + x) * 3;
    col[o] = c.r * k; col[o + 1] = c.g * k; col[o + 2] = c.b * k;
    hgt[y * N + x] = prof * 0.7 + n * 0.6;
  }
  // brushed nap: blur the colour a little
  const blur = (src: Float32Array, ch: number) => {
    const dst = new Float32Array(src.length);
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) for (let c = 0; c < ch; c++) {
      let s = 0;
      for (const [dx, dy, w] of [[0, 0, 4], [1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1]] as const) s += src[(((y + dy + N) % N) * N + ((x + dx + N) % N)) * ch + c] * w;
      dst[(y * N + x) * ch + c] = s / 8;
    }
    return dst;
  };
  const cb = brushed > 0.3 ? blur(col, 3) : col;
  // mildly pixelated (art direction v3): the woven sett box-filtered down to 64 px per repeat, crunch-filtered
  const M = 64, f = N / M;
  const small = new Float32Array(M * M * 3);
  for (let y = 0; y < M; y++) for (let x = 0; x < M; x++) for (let c = 0; c < 3; c++) {
    let acc = 0;
    for (let j = 0; j < f; j++) for (let i = 0; i < f; i++) acc += cb[((y * f + j) * N + (x * f + i)) * 3 + c];
    small[(y * M + x) * 3 + c] = acc / (f * f);
  }
  const map = new Uint8Array(M * M * 4), bump = new Uint8Array(4);
  for (let i = 0; i < M * M; i++) {
    for (let c = 0; c < 3; c++) map[i * 4 + c] = Math.max(0, Math.min(255, Math.round(Math.pow(Math.max(0, small[i * 3 + c]), 1 / 2.2) * 255)));
    map[i * 4 + 3] = 255;
  }
  void hgt; bump[0] = bump[1] = bump[2] = 128; bump[3] = 255;
  // a buffalo check repeats about every 7 cm; thinner setts scale with their thread count
  const mt = crunchTexture(dataTex(map, M, true));
  const out = { map: mt, bump: dataTex(bump, 1), repeat: Math.max(0.03, Math.min(0.11, T * 0.0011)) };
  flannelCache.set(key, out);
  return out;
}

/** the shirt sleeves: the look's sett as brushed flannel (UVs in metres / repeat) */
export function flannelMaterial(sett: Sett | undefined, fallback: THREE.Color): THREE.MeshPhysicalMaterial {
  const w = sett ? weave(sett) : null;
  const m = new THREE.MeshPhysicalMaterial({
    color: w ? 0xffffff : fallback, map: w?.map ?? null, roughness: 0.92, metalness: 0,
    sheen: 0.6, sheenRoughness: 0.8, sheenColor: new THREE.Color(0.22, 0.12, 0.1), side: THREE.FrontSide,
  });
  m.name = 'fp_flannel';
  m.userData.noMatte = true;
  m.userData.repeat = w?.repeat ?? 0.07;
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uWet = wetU;
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uWet;')
      .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + NEAR_FADE)
      .replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb *= 1.0 - 0.3 * uWet;');
  };
  m.customProgramCacheKey = () => 'fpFlannel';
  return m;
}

// ------------------------------------------------------------------ the scanned hand's skin
let scanTex: { map: THREE.Texture; normal: THREE.Texture } | null = null;
/**
 * The photo-textured hand (./handscan.ts): the photographic albedo, a normal map high-passed from it (creases,
 * knuckle wrinkles, pores, the nail edges), slightly glossier nails and knuckles from the photo's own brightness,
 * light wrapping red past the terminator like light inside skin, a whisper of pores up close.
 */
export function scanSkinMaterial(tint = new THREE.Color(1, 1, 1)): THREE.MeshStandardMaterial {
  if (!scanTex) {
    const L = new THREE.TextureLoader();
    // a 512 px photo texture: crisp texels up close, mipmapped at a distance (the shared crunch helper; the viewmodel is
    // skipped by the central pass, so the hands opt in here, filters only: the texture is already at its size)
    const crunch = (t: THREE.Texture) => crunchTexture(t);
    const map = crunch(L.load('assets/textures/fp_hand_albedo.jpg'));
    map.colorSpace = THREE.SRGBColorSpace;
    const normal = crunch(L.load('assets/textures/fp_hand_normal.jpg'));
    scanTex = { map, normal };
  }
  const m = new THREE.MeshStandardMaterial({
    color: tint, map: scanTex.map, normalMap: scanTex.normal, normalScale: new THREE.Vector2(0.5, 0.5), roughness: 0.58, metalness: 0,
    // a faint floor of the skin's own colour: dim rooms and night never turn the hands into black shapes
    emissive: new THREE.Color(0.07, 0.06, 0.055), emissiveMap: scanTex.map,
  });
  m.name = 'fp_skin_scan';
  m.userData.noMatte = true;
  const relief = pores();
  m.onBeforeCompile = (sh) => {
    sh.uniforms.tRelief = { value: relief };
    sh.uniforms.uWet = wetU;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vRest;\nvarying vec3 vRestN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRest = position; vRestN = normal;');
    sh.fragmentShader = wrapLight(sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform sampler2D tRelief; uniform float uWet;
varying vec3 vRest; varying vec3 vRestN;
float skTri(vec3 p, vec3 n) {
  vec3 w = pow(abs(n), vec3(4.0)); w /= (w.x + w.y + w.z + 1e-5);
  p *= 1.0 / 0.021;
  return texture2D(tRelief, p.yz).r * w.x + texture2D(tRelief, p.zx + 0.37).r * w.y + texture2D(tRelief, p.xy + 0.71).r * w.z;
}`)
      .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + NEAR_FADE)
      .replace('#include <map_fragment>', `#include <map_fragment>
float skH = skTri(vRest, vRestN) - 0.62;
float skLum = dot(diffuseColor.rgb, vec3(0.3, 0.59, 0.11));`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
// nails and stretched skin over the knuckles are brighter in the photo and shinier; pores a touch rougher
roughnessFactor = clamp(roughnessFactor - smoothstep(0.55, 0.8, skLum) * 0.22 + clamp(-skH, 0.0, 0.2) * 0.4, 0.22, 0.9);
roughnessFactor = mix(roughnessFactor, 0.3, uWet * 0.6);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{
  vec3 dpx = dFdx(-vViewPosition), dpy = dFdy(-vViewPosition);
  float hx = dFdx(skH), hy = dFdy(skH);
  vec3 r1 = cross(dpy, normal), r2 = cross(normal, dpx);
  float det = dot(dpx, r1);
  float fade = 1.0 - smoothstep(0.4, 1.2, length(vViewPosition));
  normal = normalize(abs(det) * normal - sign(det) * (hx * r1 + hy * r2) * 0.0 * fade);
}`), 'vec3(0.5, 0.24, 0.16)', 0.45);
  };
  m.customProgramCacheKey = () => 'fpSkinScan1';
  return m;
}

/**
 * Leather work gloves on the scanned hand's own shape: the scan's wrinkles (its normal map) become the creases of the
 * leather, a pebbled grain on top, tan hide darkened by wear and dirt on the palm and the fingertips (from the photo's
 * own palm brightness: the palm is the lighter side of the scan).
 */
export function scanGloveMaterial(leather: THREE.Color): THREE.MeshStandardMaterial {
  if (!scanTex) scanSkinMaterial();
  const m = new THREE.MeshStandardMaterial({ color: leather, map: scanTex!.map, normalMap: scanTex!.normal, normalScale: new THREE.Vector2(0.9, 0.9), roughness: 0.74, metalness: 0 });
  m.name = 'fp_glove_scan';
  m.userData.noMatte = true;
  const relief = grain();
  m.onBeforeCompile = (sh) => {
    sh.uniforms.tRelief = { value: relief };
    sh.uniforms.uWet = wetU;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vRest;\nvarying vec3 vRestN;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvRest = position; vRestN = normal;');
    sh.fragmentShader = wrapLight(sh.fragmentShader
      .replace('#include <common>', `#include <common>
uniform sampler2D tRelief; uniform float uWet;
varying vec3 vRest; varying vec3 vRestN;
float skTri(vec3 p, vec3 n) {
  vec3 w = pow(abs(n), vec3(4.0)); w /= (w.x + w.y + w.z + 1e-5);
  p *= 1.0 / 0.016;
  return texture2D(tRelief, p.yz).r * w.x + texture2D(tRelief, p.zx + 0.37).r * w.y + texture2D(tRelief, p.xy + 0.71).r * w.z;
}`)
      .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n' + NEAR_FADE)
      // the photo only steers wear: its brightness (palm lighter) darkens the leather where hands grip and rub
      .replace('#include <map_fragment>', `vec4 skPhoto = texture2D(map, vMapUv);
float skL = dot(skPhoto.rgb, vec3(0.3, 0.59, 0.11));
float skH = skTri(vRest, vRestN) - 0.5;
diffuseColor.rgb *= (0.92 + skH * 0.35) * mix(1.0, 0.62, smoothstep(0.42, 0.7, skL));
diffuseColor.rgb *= 1.0 - 0.3 * uWet;`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
roughnessFactor = clamp(roughnessFactor - smoothstep(0.42, 0.7, skL) * 0.18, 0.4, 0.9);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
{
  vec3 dpx = dFdx(-vViewPosition), dpy = dFdy(-vViewPosition);
  float hx = dFdx(skH), hy = dFdy(skH);
  vec3 r1 = cross(dpy, normal), r2 = cross(normal, dpx);
  float det = dot(dpx, r1);
  float fade = 1.0 - smoothstep(0.5, 1.4, length(vViewPosition));
  normal = normalize(abs(det) * normal - sign(det) * (hx * r1 + hy * r2) * 0.0 * fade);
}`), 'vec3(0.14, 0.11, 0.09)');
  };
  m.customProgramCacheKey = () => 'fpGloveScan1';
  return m;
}
