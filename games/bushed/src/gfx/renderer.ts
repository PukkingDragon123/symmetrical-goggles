// r10-look (ART DIRECTION v5, "Gacha Garage realism"): the DEFAULT is now the full-resolution path below, with the
// light of the current Gacha Garage renderer (gg-latest src/core/renderer.js) ported in: the world drawn at native
// resolution (devicePixelRatio-aware, capped by the preset's maxDpr / maxPx) into a 4x multisampled HDR target on High /
// Ultra (MSAA; FXAA on Low / Medium), GTAO (horizon-based ambient occlusion from the depth buffer, at the preset's
// aoScale, depth-aware blur and upsample), soft PCF sun shadows (gfx/shadowkernel.ts: the GG 12-16 tap kernel, the box
// fading at its edge; a 4096 map on High), bloom on real highlights only (the threshold above a sunlit wall by day,
// capped so a sun glint never balloons), eye adaptation, and the GG grade: saturation, hue-true contrast in log space
// round mid grey, a light lift floor, a hint of warm highlights / cool shade, AgX with Blender's "punchy" look, a light
// lens vignette, no chromatic aberration, almost no grain; then FXAA (no MSAA) and the GG finish: a contrast-adaptive
// sharpen. A triangular dither goes in before the 8-bit target (no banding). Every mipmapped texture gets anisotropic
// filtering (installAniso, as in GG). No ink outlines, no palette, no pixel filter.
// What follows describes round 9's pixel presentation, now a hidden opt-in only ('?pixel=N', quality.ts):
// r9-look (ART DIRECTION v4, retuned): the default is the PIXEL PRESENTATION: world + viewmodel drawn at about 540
// px tall (an integer number of device pixels each: quality.ts pixelSizeFor / the Pixel size setting), every step
// below at that resolution with the full r8 light, then in the composite the pixel stage and an exact integer
// nearest upscale to the screen. The default variant 'R' is photo-real with a pixel crispness: a faint folk-palette
// grade (a ~64-colour palette through a 32^3 LUT, mixed at 0.15), no banding, an 8-bit dither in smooth gradients only,
// no ink. The stylised variants (PIXEL_POST.A subtler / .B stronger, '?pixstyle=a|b') add banding, a strong palette,
// Bayer dither and 1 px ink outlines on silhouettes (the inverse depth's second difference, never inside foliage or
// grass, which mark alpha 0.997; '?ink' adds them to 'R'). No FXAA, no motion blur, no film grain, no frame-to-frame
// jitter in the atmosphere; the camera's yaw / pitch snap to whole pixels while drawing (pixelSnap). '?smooth' keeps
// the r8 full-resolution look described below.
// The renderer: world + viewmodel drawn into an HDR target (full resolution by default; a low internal resolution in
// the opt-in pixel-art look, quality.ts `look`), then a post chain:
//   0. sky probe: the sky function baked into a small equirect target (reflections for the lake and puddles)
//   1. atmosphere (half res): a jittered ray march through the sun's shadow map and the ground-mist field:
//      god rays through the canopy, dawn mist in the hollows and over the lake (lit by the low sun, shadowed by the
//      trees), dusty air inside the interiors (the sun through a window stands in the room as a beam), and analytic
//      in-scatter halos around practical lights (lanterns, windows, campfires). Dust motes (one Points draw, not on
//      Low) drift around the camera and sparkle only where the shadow map lets the sun in
//   2. shafts: sky/sun mask at quarter res, radial blur toward the sun (light streaming past the treeline)
//   3. bloom: soft-knee bright-pass at quarter res, blurred at 1/4, 1/8 and 1/16 (tight core + wide glow)
//   4. composite at internal res: SSAO (half res, depth-aware blur), lake reflections (screen-space ray march, sky
//      probe fallback, Fresnel, wind roughness, the sun's glitter path), height fog (full-resolution look: the
//      materials draw unfogged and the world fog's density is applied here, thinning with height, in the colour of
//      the sky low in the same direction plus the sun's / moon's forward scatter; the pixel-art look keeps the
//      materials' fog and an aerial-perspective blend toward the horizon sky),
//      atmosphere, Mie glow, shafts, bloom, eye adaptation (mean log luminance, part of the way), AgX tone map with a
//      print-film S-curve (the pixel-art look: its old filmic curve), grade (exposure, contrast, lift/gamma/gain,
//      white balance, saturation), vignette, fine grain (pixel-art look: ordered dither + quantise)
//   The world's environment is the sky probe prefiltered into a PMREM (updateEnvironment): sky image-based light.
//   5. motion blur (inside the composite, before the lake / atmosphere / tone map): camera blur from the depth buffer
//      reprojected with last frame's view-projection, per-object blur for tracked movers (the Jeep, the trailer,
//      anything passed to trackMotion) from a small velocity pass; the viewmodel and the DOM HUD never smear
//   6. to the screen: FXAA with a light sharpen (and a linear upscale where the preset renders below native), or the
//      pixel-art look's nearest-neighbour upscale.
// The viewmodel (arms, tools, journal) is drawn into the same target with its depth squashed into [0, VM_DEPTH]
// of the depth range, so it always wins against the world without clearing the world's depth (the post chain reads
// it: atmosphere, shafts, haze, the lake, motion blur).
import * as THREE from 'three';
import { G, WATER_GLSL } from './globals';
import { SKY_GLSL, SKY_UNIFORMS } from './sky';
import { MatteWatcher } from './matte';
import { crunchFlush, setCrunchAnisotropy } from './crunch';
import { setPaintRenderer, paintFlush, paint, PAINT_POST, textTexture, paintPixelSize } from './paint'; // r13-look
import { CullWatcher, setCullFocal, setMainView, setFogCull } from './cull';
import { motionBlur, currentQuality, look, pixelPresentation, pixelSizeFor } from '../game/quality';
import { setShadowTaps } from './shadowkernel'; // r10-look: the GG soft-shadow kernel (patches three's chunks at import)
import { SHADOW_LEAN } from './sky';

/** the viewmodel's share of the depth range (window depth 0..VM_DEPTH); world depths are always above it */
const VM_DEPTH = 0.04;

const VERT = /* glsl */`
varying vec2 vUv;
void main() { vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }
`;

export interface Grade {
  exposure: number; lift: THREE.Vector3; gamma: THREE.Vector3; gain: THREE.Vector3; saturation: number;
  vignette: number; grain: number; shafts: number; bloom: number; mie: number; quant: number;
  /** split toning: + warm highlights / teal shadows, - cooler (night) */
  warm: number;
  /** contrast around mid grey (1 = neutral) */
  contrast: number;
  /** god-ray air density multiplier (0 = no shafts in the air) */
  air: number;
  /** aerial perspective: how much distant land takes the colour of the sky at the horizon behind it (0..1) */
  aerial: number;
}

export function defaultGrade(): Grade {
  return {
    exposure: 1.0,
    lift: new THREE.Vector3(0.0, 0.004, 0.012),
    gamma: new THREE.Vector3(1.0, 1.0, 1.0),
    gain: new THREE.Vector3(1.0, 1.0, 1.0),
    saturation: 0.92, vignette: 0.14, grain: 0.04, shafts: 0.6, bloom: 0.5, mie: 0.6, quant: 0, // r10-look: a light lens vignette (GG 0.1)
    warm: 0.2, contrast: 1.05, air: 0.6, aerial: 0.3,
  };
}

/**
 * r10-look (ported from GG installAniso): anisotropic filtering on every mipmapped 2D texture at the preset's level,
 * whatever made it (three only sets it where a texture asks, and never for nearest magnification): the context's
 * texParameteri is hooked so a mipmapped minification filter brings the anisotropy with it; a higher own setting stays.
 */
function installAniso(r: THREE.WebGLRenderer, level: () => number): void {
  const gl = r.getContext() as WebGL2RenderingContext & { bshAniso?: boolean };
  const ext = gl.getExtension('EXT_texture_filter_anisotropic') as { MAX_TEXTURE_MAX_ANISOTROPY_EXT: number; TEXTURE_MAX_ANISOTROPY_EXT: number } | null;
  if (!ext || gl.bshAniso) return;
  gl.bshAniso = true;
  const max = Number(gl.getParameter(ext.MAX_TEXTURE_MAX_ANISOTROPY_EXT)) || 1;
  const MIP = new Set<number>([gl.LINEAR_MIPMAP_LINEAR, gl.NEAREST_MIPMAP_LINEAR, gl.LINEAR_MIPMAP_NEAREST, gl.NEAREST_MIPMAP_NEAREST]);
  const T2D = new Set<number>([gl.TEXTURE_2D, gl.TEXTURE_2D_ARRAY]);
  const pi = gl.texParameteri.bind(gl), pf = gl.texParameterf.bind(gl), A = ext.TEXTURE_MAX_ANISOTROPY_EXT;
  let lastMag = -1; // r13-look: three sets the magnification filter just before the minification filter
  gl.texParameteri = (target: number, pname: number, param: number) => {
    pi(target, pname, param);
    if (pname === gl.TEXTURE_MAG_FILTER) { lastMag = param; return; }
    // r13-look (FONTS): text (paint.ts crispText: NEAREST + LINEAR_MIPMAP_NEAREST) never gets it: an anisotropic
    // filter overrides nearest magnification (Direct3D, SwiftShader) and smears the pixel glyphs
    if (pname === gl.TEXTURE_MIN_FILTER && T2D.has(target) && param === gl.LINEAR_MIPMAP_NEAREST && lastMag === gl.NEAREST) { pf(target, A, 1); return; }
    const a = level();
    if (pname === gl.TEXTURE_MIN_FILTER && T2D.has(target) && MIP.has(param) && a > 1) pf(target, A, Math.min(max, a));
  };
  gl.texParameterf = (target: number, pname: number, param: number) => pf(target, pname, pname === A ? Math.min(max, Math.max(param, level() || 1)) : param);
}

function fsQuad(mat: THREE.Material): THREE.Mesh {
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute([-1, -1, 0, 3, -1, 0, -1, 3, 0], 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute([0, 0, 2, 0, 0, 2], 2));
  const m = new THREE.Mesh(g, mat);
  m.frustumCulled = false;
  return m;
}

const MAX_LIGHTS = 8;

const COMMON = /* glsl */`
float bayer4(vec2 p) {
  vec2 q = mod(floor(p), 4.0);
  int i = int(q.x) + int(q.y) * 4;
  float m[16] = float[16](0.,8.,2.,10.,12.,4.,14.,6.,3.,11.,1.,9.,15.,7.,13.,5.);
  return m[i] / 16.0;
}
float linDepth(float d, float n, float f) { float z = d * 2.0 - 1.0; return (2.0 * n * f) / (f + n - z * (f - n)); }
`;

// r9-look: the folk palette (ART DIRECTION v4): 8 ramps x 8 steps in OKLab, dark to light, each ramp's hue leaning
// toward dusk violet in the shade and toward warm amber in the light (the pixel-art hue shift): inkblack to bone,
// rust, amber, moss, pine, teal, sky and dusk violet. Built once; the composite reads it through a 32^3 LUT that maps
// every display colour to its nearest palette colour (OKLab distance).
const okToLin = (L: number, a: number, b: number): [number, number, number] => {
  const l_ = L + 0.3963377774 * a + 0.2158037573 * b, m_ = L - 0.1055613458 * a - 0.0638541728 * b, s_ = L - 0.0894841775 * a - 1.2914855480 * b;
  const l = l_ ** 3, m = m_ ** 3, q = s_ ** 3;
  return [4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * q, -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * q, -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * q];
};
const linToOk = (r: number, g: number, b: number): [number, number, number] => {
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b);
  const q = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * q, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * q, 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * q];
};
const toLin = (c: number) => (c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
const toSrgb = (c: number) => (c <= 0.0031308 ? c * 12.92 : 1.055 * c ** (1 / 2.4) - 0.055);
/** the ~64-colour folk palette as sRGB 0..1 triples */
export function folkPalette(): [number, number, number][] {
  // [hue (OKLCh degrees), peak chroma, darkest L, lightest L]
  const ramps: [number, number, number, number][] = [
    [75, 0.02, 0.1, 0.94],   // inkblack .. bone
    [36, 0.12, 0.16, 0.8],   // rust
    [72, 0.13, 0.2, 0.9],    // amber
    [118, 0.1, 0.16, 0.86],  // moss
    [155, 0.075, 0.14, 0.8], // pine
    [200, 0.07, 0.16, 0.84], // teal
    [245, 0.09, 0.18, 0.88], // sky
    [298, 0.075, 0.12, 0.8], // dusk violet
  ];
  const out: [number, number, number][] = [];
  const lerpH = (a: number, b: number, t: number) => { let d = ((b - a + 540) % 360) - 180; return a + d * t; };
  for (const [h0, cm, l0, l1] of ramps) {
    for (let i = 0; i < 8; i++) {
      const t = i / 7, L = l0 + (l1 - l0) * t;
      const h = t < 0.5 ? lerpH(h0, 290, (0.5 - t) * 0.35) : lerpH(h0, 80, (t - 0.5) * 0.35);
      let c = cm * Math.sin(Math.PI * (0.12 + 0.8 * t));
      let rgb: [number, number, number] = [0, 0, 0];
      for (let k = 0; k < 24; k++) {
        const hr = (h * Math.PI) / 180;
        rgb = okToLin(L, c * Math.cos(hr), c * Math.sin(hr));
        if (rgb.every((v) => v >= -1e-4 && v <= 1.0001)) break;
        c *= 0.9;
      }
      out.push(rgb.map((v) => toSrgb(Math.max(0, Math.min(1, v)))) as [number, number, number]);
    }
  }
  return out;
}
/** 32^3 LUT: display colour -> nearest folk palette colour */
function paletteLut(): THREE.Data3DTexture {
  const N = 32, pal = folkPalette(), okp = pal.map((c) => linToOk(toLin(c[0]), toLin(c[1]), toLin(c[2])));
  const data = new Uint8Array(N * N * N * 4);
  for (let b = 0; b < N; b++) for (let g = 0; g < N; g++) for (let r = 0; r < N; r++) {
    const o = linToOk(toLin(r / (N - 1)), toLin(g / (N - 1)), toLin(b / (N - 1)));
    let best = 0, bd = 1e9;
    for (let i = 0; i < okp.length; i++) {
      // lightness weighs a little less than hue: the palette keeps the light's values, steers its colours
      const dL = (o[0] - okp[i][0]) * 0.8, da = o[1] - okp[i][1], db = o[2] - okp[i][2];
      const dd = dL * dL + da * da + db * db;
      if (dd < bd) { bd = dd; best = i; }
    }
    const k = ((b * N + g) * N + r) * 4, c = pal[best];
    data[k] = Math.round(c[0] * 255); data[k + 1] = Math.round(c[1] * 255); data[k + 2] = Math.round(c[2] * 255); data[k + 3] = 255;
  }
  const t = new THREE.Data3DTexture(data, N, N, N);
  t.format = THREE.RGBAFormat; t.type = THREE.UnsignedByteType;
  t.minFilter = t.magFilter = THREE.NearestFilter;
  t.wrapS = t.wrapT = t.wrapR = THREE.ClampToEdgeWrapping;
  t.unpackAlignment = 1; t.needsUpdate = true;
  return t;
}

/** r9-look: the pixel presentation's post knobs (R the photo-real default; A subtler, B stronger stylised pixel art).
 * bands 0 = no banding; styl 1 = the stylised extras (tight pixel bloom) */
export interface PixelPost { pal: number; dither: number; bands: number; ink: number; crease: number; styl: number }
export const PIXEL_POST: Record<'A' | 'B' | 'R', PixelPost> = {
  A: { pal: 0.4, dither: 0.75, bands: 40, ink: 0.55, crease: 0, styl: 1 },
  B: { pal: 0.78, dither: 1.0, bands: 24, ink: 0.85, crease: 0.45, styl: 1 },
  R: { pal: 0.15, dither: 0.35, bands: 0, ink: 0, crease: 0, styl: 0 },
};

export class Renderer {
  readonly gl: THREE.WebGLRenderer;
  /** screen pixels per internal pixel (2 = half resolution) */
  pixel = 2;
  grade = defaultGrade();
  /** sun direction (world, towards the sun) and colour for shafts / Mie */
  sunDir = new THREE.Vector3(0.3, 0.6, 0.2).normalize();
  sunColor = new THREE.Color(1, 0.9, 0.7);
  fogColor = new THREE.Color(0.5, 0.55, 0.6);
  /** the half-res atmosphere pass (god rays, mist, light halos); off = cheaper */
  atmosphere = true;
  /** r10-look: anisotropic filtering level for every mipmapped texture (installAniso; the preset's, set each frame) */
  anisoLevel = 16;
  /** r10-look: samples of the scene's multisampled target (0 = none), as of the last resize */
  msaa = 0;
  /** r10-look: AgX exposure (the GG grade's tone exposure; calibrated so the mid-tones sit where the r8 curve had them) */
  toneExposure = 2.0;
  /** r10-look: Blender's "punchy" look on top of AgX (GG: power 1.35, saturation 1.3) */
  agxPower = 1.3;
  agxSat = 1.18;

  private rt!: THREE.WebGLRenderTarget;
  private ldr!: THREE.WebGLRenderTarget;
  private volRT!: THREE.WebGLRenderTarget;
  private qA!: THREE.WebGLRenderTarget;
  private qB!: THREE.WebGLRenderTarget;
  private eA!: THREE.WebGLRenderTarget;
  private eB!: THREE.WebGLRenderTarget;
  private sA!: THREE.WebGLRenderTarget;
  private sB!: THREE.WebGLRenderTarget;
  private shaftRT!: THREE.WebGLRenderTarget;
  private probe: THREE.WebGLRenderTarget;
  private cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  private scene = new THREE.Scene();
  private quad: THREE.Mesh;
  private mProbe: THREE.ShaderMaterial;
  private mVol: THREE.ShaderMaterial;
  private mMask: THREE.ShaderMaterial;
  private mRadial: THREE.ShaderMaterial;
  private mBright: THREE.ShaderMaterial;
  private mBlur: THREE.ShaderMaterial;
  private mComp: THREE.ShaderMaterial;
  private mBlit: THREE.ShaderMaterial;
  private w = 1; private h = 1;
  private frame = 0;
  // scratch (no per-frame allocation)
  private v3 = new THREE.Vector3();
  private v3b = new THREE.Vector3();
  private sunUv = new THREE.Vector2();
  private lights: THREE.PointLight[] = [];
  /** every point / spot light in the world (rescanned every 45 frames) */
  private lamps: (THREE.PointLight | THREE.SpotLight)[] = [];
  private lightScanAt = -1;
  private lightPickL: THREE.PointLight[] = [];
  private lightPickS: number[] = [];
  private lightOrder: number[] = [];
  // lamp shadow scheduling (cube maps refreshed round robin, nearest first)
  private lampBudget = 0;
  private lampAge = new WeakMap<THREE.Light, number>();
  private lampCand: THREE.PointLight[] = [];
  private lampPos = new WeakMap<THREE.Light, [THREE.Vector3, THREE.Vector3]>();
  // motion blur
  /** debug / capture: a fixed frame time for the blur (seconds); 0 = measured */
  fixedDt = 0;
  /** r8b-story: the pause notebook's defocus, 0..1: the world goes soft behind the book; the viewmodel stays sharp */
  defocus = 0;
  /** debug: the size culling's focal length in pixels (0 = from the internal resolution and the camera) */
  cullFocal = 0;
  private lastT = 0;
  private prevVP = new THREE.Matrix4();
  private curVP = new THREE.Matrix4();
  private prevCamPos = new THREE.Vector3();
  private prevCamDir = new THREE.Vector3();
  private hasPrev = false;
  private velRT!: THREE.WebGLRenderTarget;
  // eye adaptation: this frame's mean log luminance (1 x 1) and the adapted value (ping-pong)
  private lumNow: THREE.WebGLRenderTarget;
  private lumA: THREE.WebGLRenderTarget;
  private lumB: THREE.WebGLRenderTarget;
  private mLum: THREE.ShaderMaterial;
  private mAdapt: THREE.ShaderMaterial;
  private lumFresh = true;
  // screen-space ambient occlusion (half res) + its depth-aware blur
  private aoRT!: THREE.WebGLRenderTarget;
  private aoRT2!: THREE.WebGLRenderTarget;
  private mSSAO: THREE.ShaderMaterial;
  private mAOBlur: THREE.ShaderMaterial;
  /** ambient occlusion strength cap (contact shadows under logs, at trunk feet, in the cabin's corners; the preset's
   *  `ao` decides, this caps it); 0 = off */
  ao = 1;
  // sky image-based lighting: the sky probe prefiltered (PMREM) every few frames, set as the world's environment
  private pmrem: THREE.PMREMGenerator | null = null;
  private envRT: THREE.WebGLRenderTarget | null = null;
  private envAt = -1e9;
  private envSun = new THREE.Vector3();
  /** how strongly the sky lights and reflects in standard materials (the hemisphere light carries the rest) */
  envIntensity = 0.4;
  /** height fog (full-resolution look): the world fog's density applies at y = hfogY and falls off by hfogFall per
   *  metre above it; fogSun = the sun's / moon's forward-scatter glow in the haze */
  hfogY = 12;
  hfogFall = 0.01;
  /** the height fog's density relative to the world fog's (which also sets the fog culling distance): clear air
   *  over the first few hundred metres, the far ridges still dissolve before the culling distance */
  fogScale = 0.62;
  fogSun = 0.16;
  /**
   * eye adaptation (the full-resolution look): the exposure follows the scene's mean brightness part of the way, so
   * the deep forest at dusk is not a black hole and an open lake at noon does not burn. `adapt` 0..1 = how much of
   * the way (0 = off: the time-of-day exposure alone), `adaptSpeed` per second (captures set it high to settle at
   * once), `adaptKey` = the mean luminance the time-of-day exposures were tuned for
   */
  adapt = 0.55;
  /** r10-look: indoors, the warm bounce fill as a fraction of the room's mean light (0 = none) */
  bounce = 0.4; // r10-look: 0.22 was invisible after the polish (indoor shadows went darker)
  adaptSpeed = 1.1;
  adaptKey = 0.085;
  private mVel: THREE.ShaderMaterial;
  private velCam = new THREE.PerspectiveCamera();
  private velScene = new THREE.Scene();
  private prevModel = new WeakMap<THREE.Object3D, THREE.Matrix4>();
  private velSeen: THREE.Object3D[] = [];
  private tracked = new Set<THREE.Object3D>();
  private autoTracked = new WeakSet<THREE.Object3D>();
  private vmProj = new THREE.Matrix4();
  private vmSquash = new THREE.Matrix4().set(1, 0, 0, 0, 0, 1, 0, 0, 0, 0, VM_DEPTH, VM_DEPTH - 1, 0, 0, 0, 1);
  private taps = 0;
  private matte = new MatteWatcher();
  private culler = new CullWatcher();
  /** indoor volumes where the ground mist must not reach (the game's interior boxes); null = look for them on the
   *  game object (window.__game.interiors) */
  mistHoles: THREE.Box3[] | null = null;
  private holeCount = -1;
  // dust motes: specks drifting in a box around the camera, lit only where the sun's shadow map lets the light in
  // (they sparkle in a window's beam and in the canopy's shafts and vanish in the shade); one draw call
  private motes: THREE.Points | null = null;
  private moteScene = new THREE.Scene();
  /** dust motes outdoors (pollen in the low sun's shafts) relative to indoors (0..1) */
  motesOutdoor = 0.3;
  // indoors: a small sun-depth map of the building alone (its walls, roof and furniture: the cabin's lamp layer 4, or
  // any shadow-casting mesh around the interior box, tagged with layer 7), so the window beams in the dusty air survive
  // the trees outside blocking the real sun. Without it there is no dusty air at all (no veil over a whole room).
  private bldRT: THREE.WebGLRenderTarget | null = null;
  private bldCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.5, 120);
  private bldCast: THREE.Mesh[] = [];
  private bldScanAt = -1e9;
  private bldScanHole = -1;
  private bldAt = -1e9;
  private bldHole = -1;
  private bldDepth = new THREE.MeshDepthMaterial();
  private bldSph = new THREE.Sphere();
  private bldBias = new THREE.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);

  constructor(canvas: HTMLCanvasElement) {
    this.gl = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance', stencil: false });
    this.gl.setPixelRatio(1);
    this.gl.shadowMap.enabled = true;
    this.gl.shadowMap.type = THREE.PCFShadowMap;
    this.gl.toneMapping = THREE.NoToneMapping;
    this.gl.outputColorSpace = THREE.LinearSRGBColorSpace;
    this.gl.autoClear = false;
    installAniso(this.gl, () => this.anisoLevel); // r10-look
    setPaintRenderer(this.gl); // r13-look: the texture paint runs on this context

    // ---- sky probe (equirect: u = azimuth, v = elevation)
    this.probe = new THREE.WebGLRenderTarget(128, 64, { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, depthBuffer: false });
    this.probe.texture.wrapS = THREE.RepeatWrapping;
    this.mProbe = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        ${SKY_GLSL}
        uniform vec3 uGroundCol;
        varying vec2 vUv;
        void main() {
          float az = (vUv.x - 0.5) * 6.2831853, el = (vUv.y - 0.5) * 3.14159265;
          vec3 d = vec3(cos(el) * cos(az), sin(el), cos(el) * sin(az));
          vec3 c = skyColor(d, 0.0);
          // below the horizon: the lit forest floor (the image-based light's bounce; reflections never look down)
          c = mix(c, uGroundCol, smoothstep(0.0, -0.2, d.y));
          gl_FragColor = vec4(c, 1.0);
        }`,
      uniforms: { ...SKY_UNIFORMS, uGroundCol: { value: new THREE.Color(0.05, 0.045, 0.03) } },
      depthTest: false, depthWrite: false,
    });

    // ---- atmosphere: god rays + mist + light halos (half res). out: rgb in-scatter, a = transmittance
    const lightsU = { value: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector4()) };
    const lightsC = { value: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector4()) };
    const lightsS = { value: Array.from({ length: MAX_LIGHTS }, () => new THREE.Vector4()) };
    this.mVol = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        precision highp sampler2DShadow;
        uniform sampler2D tDepth; uniform sampler2DShadow tShadow; uniform mat4 uShadowMatrix; uniform float uShadowOn;
        uniform sampler2D tMist; uniform vec4 uMistBox; uniform float uMist;
        uniform mat4 uInvProj; uniform mat4 uCamWorld; uniform vec3 uCamPos; uniform float uNear; uniform float uFar;
        uniform vec3 uSunDir; uniform vec3 uSunCol; uniform vec3 uAmb; uniform float uAir; uniform vec2 uRes;
        uniform float uTime; uniform vec2 uWindDir; uniform float uDust; uniform float uStable;
        uniform sampler2DShadow tBld; uniform mat4 uBldMatrix; uniform float uBldOn;
        uniform vec4 uL[${MAX_LIGHTS}]; uniform vec4 uLC[${MAX_LIGHTS}]; uniform vec4 uLS[${MAX_LIGHTS}]; uniform int uNL; uniform int uSteps; uniform vec4 uHoleC[4]; uniform vec3 uHoleH[4];
        varying vec2 vUv;
        ${COMMON}
        float vh(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float vn(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(vh(i), vh(i + vec2(1, 0)), f.x), mix(vh(i + vec2(0, 1)), vh(i + vec2(1, 1)), f.x), f.y); }
        float sunLit(vec3 p) {
          if (uShadowOn < 0.5) return 1.0;
          vec4 sc = uShadowMatrix * vec4(p, 1.0);
          sc.xyz /= sc.w;
          if (sc.x < 0.001 || sc.y < 0.001 || sc.x > 0.999 || sc.y > 0.999 || sc.z > 1.0) return 1.0;
          return texture(tShadow, vec3(sc.xy, sc.z - 0.0015));
        }
        // indoors: the sun through the building's own openings (a small sun-depth map of the walls and roof alone, so
        // the trees outside do not put the window beam out; it is weaker where they do block the real sun)
        float bldLit(vec3 p) {
          vec4 sc = uBldMatrix * vec4(p, 1.0);
          sc.xyz /= sc.w;
          if (sc.x < 0.001 || sc.y < 0.001 || sc.x > 0.999 || sc.y > 0.999 || sc.z > 1.0) return 1.0;
          return texture(tBld, vec3(sc.xy, sc.z - 0.002));
        }
        // the buildings' interiors as oriented boxes (centre + rotation about Y, half extents): mist fades out over the
        // last 0.3 m inside the walls, so nothing outside a rotated cabin's corners is cut away
        float indoor(vec3 p) {
          float k = 0.0;
          for (int i = 0; i < 4; i++) {
            vec3 d = p - uHoleC[i].xyz;
            float c = cos(uHoleC[i].w), s = sin(uHoleC[i].w);
            vec3 l = abs(vec3(c * d.x - s * d.z, d.y, s * d.x + c * d.z));
            vec3 h = uHoleH[i];
            vec3 a = 1.0 - smoothstep(h - 0.3, h, l);
            k = max(k, a.x * a.y * a.z);
          }
          return k;
        }
        float mistAt(vec3 p, float ind) {
          if (ind > 0.99) return 0.0;
          vec2 m = texture2D(tMist, (p.xz - uMistBox.xy) / uMistBox.zw).rg;
          float k = clamp((m.r - p.y) / 2.2, 0.0, 1.0);
          if (k <= 0.0) return 0.0;
          vec2 q = p.xz * 0.045 - uWindDir * uTime * 0.25;
          float n = vn(q) * 0.6 + vn(q * 2.7 + vec2(uTime * 0.05, 3.0)) * 0.4;
          return k * k * (0.25 + 0.75 * smoothstep(0.2, 0.75, n)) * (1.0 - ind);
        }
        void main() {
          float d = texture2D(tDepth, vUv).r;
          vec4 ndc = vec4(vUv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0);
          vec4 vp = uInvProj * ndc; vp /= vp.w;
          float dist = d > 0.99999 ? 1e4 : length(vp.xyz);
          vec3 rd = normalize((uCamWorld * vec4(vp.xyz, 0.0)).xyz);
          float mu = dot(rd, uSunDir);
          // Henyey-Greenstein, forward lobe + a little isotropic
          float g = 0.6, hg = (1.0 - g * g) / pow(1.0 + g * g - 2.0 * g * mu, 1.5);
          float phase = 0.02 + hg * 0.12;
          float jit = bayer4(gl_FragCoord.xy) + (uStable > 0.5 ? 0.0 : vh(gl_FragCoord.xy + fract(uTime) * 61.0) * 0.25);
          // dusty air only while the camera itself is indoors (a small interior cell seen from outside would glow as
          // a lit ball in the open); indoors the steps are spread evenly over the room so a narrow window beam is not
          // skipped between two far-apart samples
          float dustOn = uBldOn > 0.5 ? uDust * step(0.5, indoor(uCamPos)) : 0.0;
          float maxT = min(dist, dustOn > 0.0 ? 16.0 : 150.0);
          float T = 1.0; vec3 S = vec3(0.0);
          vec3 Sa = vec3(0.0); float litN = 0.0, airN = 0.0;
          float mistOn = uMist;
          float N = float(uSteps);
          for (int i = 0; i < 32; i++) {
            if (i >= uSteps) break;
            float f0 = (float(i) + jit) / N;
            float t = dustOn > 0.0 ? maxT * f0 : maxT * f0 * f0, dt = dustOn > 0.0 ? maxT / N : maxT * 2.0 * f0 / N;
            vec3 p = uCamPos + rd * t;
            float lit = sunLit(p);
            float ind = indoor(p);
            float air = uAir * 0.0018 * (1.0 - smoothstep(42.0, 60.0, t));
            float dm = mistOn > 0.001 ? mistOn * 0.0045 * mistAt(p, ind) : 0.0;
            vec3 Ls = uSunCol * phase * lit;
            // indoors: dusty air (drifting, uneven), so the low sun through a window stands in the room as a beam
            float dust = ind > 0.0 && dustOn > 0.0 ? dustOn * ind * (0.45 + 0.55 * vn(p.xz * 2.3 + vec2(p.y * 1.7, uTime * 0.04))) : 0.0;
            float dlit = lit;
            if (dust > 0.0) dlit = bldLit(p) * (0.45 + 0.55 * lit);
            Sa += T * air * Ls * dt; litN += lit * air; airN += air;
            S += T * (dust * uSunCol * (phase * 0.9 + 0.035) * dlit + dm * (min(Ls * 0.25, vec3(0.35)) + uAmb)) * dt;
            T *= exp(-dm * dt);
          }
          // r10-look: the sunlit air reads as shafts only where the ray also crosses shade: a ray through the canopy
          // (mostly shadowed, lit in gaps) is lifted, so the beams stand out between the trunks, while a ray across an
          // open clearing (lit all the way) is held back and leaves no grey veil over the treeline
          float shade = airN > 0.0 ? 1.0 - litN / airN : 0.0;
          S += Sa * (uStable > 0.5 ? 1.0 : mix(0.3, 2.6, smoothstep(0.08, 0.75, shade)));
          // practical lights: analytic single scattering along the ray (lantern and campfire halos in the air)
          vec3 pm = uCamPos + rd * min(dist, 6.0);
          float dens = 0.012 + 0.08 * uMist * mistAt(pm, indoor(pm));
          for (int i = 0; i < ${MAX_LIGHTS}; i++) {
            if (i >= uNL) break;
            vec3 v = uL[i].xyz - uCamPos;
            float tc = dot(v, rd);
            float h2 = max(dot(v, v) - tc * tc, 0.0004);
            float h = sqrt(h2);
            float tEnd = min(dist, tc + uL[i].w);
            float I = (atan((tEnd - tc) / h) + atan(tc / h)) / h;
            // occluded light cores (lamps indoors seen through walls) barely glow
            float vis = 1.0;
            if (uLS[i].w > 0.5) { float sd = linDepth(texture2D(tDepth, uLS[i].xy).r, uNear, uFar); vis = sd < uLS[i].z - 0.35 ? 0.12 : 1.0; }
            float fall = 1.0 - smoothstep(0.0, uL[i].w, h);
            S += uLC[i].rgb * max(I, 0.0) * dens * fall * vis * 0.08;
          }
          gl_FragColor = vec4(S, T);
        }`,
      uniforms: {
        tDepth: { value: null }, tShadow: G.uShadowMap, uShadowMatrix: G.uShadowMatrix, uShadowOn: { value: 0 },
        tMist: G.uMistMap, uMistBox: G.uMistBox, uMist: { value: 0 },
        uInvProj: { value: new THREE.Matrix4() }, uCamWorld: { value: new THREE.Matrix4() }, uCamPos: { value: new THREE.Vector3() },
        uNear: { value: 0.1 }, uFar: { value: 1000 },
        uSunDir: G.uSunDir, uSunCol: G.uSunCol, uAmb: { value: new THREE.Color() }, uAir: { value: 1 }, uRes: { value: new THREE.Vector2() },
        uTime: G.uTime, uWindDir: G.uWindDir, uDust: { value: 0.15 }, uStable: { value: 0 },
        tBld: { value: null }, uBldMatrix: { value: new THREE.Matrix4() }, uBldOn: { value: 0 },
        uL: lightsU, uLC: lightsC, uLS: lightsS, uNL: { value: 0 }, uSteps: { value: 22 },
        uHoleC: { value: Array.from({ length: 4 }, () => new THREE.Vector4(1e6, 1e6, 1e6, 0)) }, uHoleH: { value: Array.from({ length: 4 }, () => new THREE.Vector3(-1, -1, -1)) },
      },
      depthTest: false, depthWrite: false,
    });
    this.mMask = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        uniform sampler2D tColor; uniform sampler2D tDepth; uniform vec2 uSunUv; uniform float uSunVis;
        varying vec2 vUv;
        void main() {
          float d = texture2D(tDepth, vUv).r;
          vec3 c = texture2D(tColor, vUv).rgb;
          float sky = step(0.99999, d);
          float l = dot(c, vec3(0.3, 0.55, 0.15));
          float near = 1.0 - smoothstep(0.0, 0.55, distance(vUv * vec2(1.6, 1.0), uSunUv * vec2(1.6, 1.0)));
          gl_FragColor = vec4(vec3(sky * min(l, 4.0) * (0.2 + near) * uSunVis), 1.0);
        }`,
      uniforms: { tColor: { value: null }, tDepth: { value: null }, uSunUv: { value: new THREE.Vector2() }, uSunVis: { value: 1 } },
      depthTest: false, depthWrite: false,
    });
    this.mRadial = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        uniform sampler2D tSrc; uniform vec2 uSunUv; uniform float uStep;
        varying vec2 vUv;
        void main() {
          vec2 dir = (uSunUv - vUv) * uStep / 24.0;
          vec2 p = vUv; float w = 1.0; vec3 s = vec3(0.0); float tw = 0.0;
          for (int i = 0; i < 24; i++) { s += texture2D(tSrc, p).rgb * w; tw += w; w *= 0.955; p += dir; }
          gl_FragColor = vec4(s / tw, 1.0);
        }`,
      uniforms: { tSrc: { value: null }, uSunUv: { value: new THREE.Vector2() }, uStep: { value: 1 } },
      depthTest: false, depthWrite: false,
    });
    this.mBright = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        uniform sampler2D tSrc; uniform float uThresh; uniform vec2 uTexel; uniform float uClamp; varying vec2 vUv;
        // (r9-look: capped keeping the hue, lower indoors: a bulb in a shade glows warm, not a white blob)
        vec3 tap(vec2 o) { vec3 c = texture2D(tSrc, vUv + o * uTexel).rgb; float m = max(c.r, max(c.g, c.b)); return m > uClamp ? c * (uClamp / m) : c; }
        void main() {
          // 4-tap box (the source is 4x larger) so small lamps and sparks are not missed
          vec3 c = (tap(vec2(-1.0, -1.0)) + tap(vec2(1.0, -1.0)) + tap(vec2(-1.0, 1.0)) + tap(vec2(1.0, 1.0))) * 0.25;
          float l = max(c.r, max(c.g, c.b));
          // soft knee
          float k = uThresh * 0.5;
          float s = clamp(l - uThresh + k, 0.0, 2.0 * k);
          s = s * s / (4.0 * k + 1e-4);
          float w = max(s, l - uThresh) / max(l, 1e-4);
          gl_FragColor = vec4(c * w, 1.0);
        }`,
      uniforms: { tSrc: { value: null }, uThresh: { value: 1.0 }, uTexel: { value: new THREE.Vector2() }, uClamp: { value: 60 } },
      depthTest: false, depthWrite: false,
    });
    this.mBlur = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        uniform sampler2D tSrc; uniform vec2 uDir; varying vec2 vUv;
        void main() {
          vec3 s = texture2D(tSrc, vUv).rgb * 0.227;
          s += (texture2D(tSrc, vUv + uDir * 1.385).rgb + texture2D(tSrc, vUv - uDir * 1.385).rgb) * 0.316;
          s += (texture2D(tSrc, vUv + uDir * 3.23).rgb + texture2D(tSrc, vUv - uDir * 3.23).rgb) * 0.070;
          gl_FragColor = vec4(s, 1.0);
        }`,
      uniforms: { tSrc: { value: null }, uDir: { value: new THREE.Vector2() } },
      depthTest: false, depthWrite: false,
    });
    this.mComp = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        uniform sampler2D tColor; uniform sampler2D tDepth; uniform sampler2D tShaft; uniform sampler2D tBloom; uniform sampler2D tBloom2;
        uniform sampler2D tBloom3; uniform sampler2D tVol; uniform sampler2D tProbe; uniform float uVolOn;
        uniform sampler2D tLum; uniform float uAdapt; uniform float uAdaptKey; uniform float uAdaptMax;
        uniform vec2 uRes; uniform float uTime; uniform float uFrame; uniform vec2 uWindDir; uniform float uWind;
        uniform mat4 uInvProj; uniform mat4 uCamWorld; uniform mat4 uViewProj; uniform vec3 uCamPos; uniform float uNear; uniform float uFar;
        uniform vec3 uSunDir; uniform vec3 uSunCol; uniform vec3 uFogCol; uniform vec3 uLightDir; uniform vec3 uLightCol; uniform vec4 uLake;
        uniform float uExposure; uniform vec3 uLift; uniform vec3 uGamma; uniform vec3 uGain; uniform float uSat; uniform float uWarm; uniform float uCon;
        uniform float uVig; uniform float uGrain; uniform float uShafts; uniform float uBloom; uniform float uMie; uniform float uQuant;
        uniform float uFlash; uniform float uDamage; uniform float uCold; uniform float uFade; uniform float uAerial; uniform float uPhoto;
        uniform sampler2D tAO; uniform float uAO; uniform vec3 uHFog; uniform float uFogSun;
        uniform vec4 uHoleC[4]; uniform vec3 uHoleH[4]; uniform float uIndoorWarm; uniform float uVolSoft; uniform float uBounce;
        uniform float uMoonK; uniform float uVolK; uniform float uPix; uniform float uPalMix; uniform float uDither; uniform float uBands; uniform float uInk; uniform float uCrease; uniform float uStyl; uniform float uHdrCap;
        uniform highp sampler3D tPal;
        uniform vec2 uAORes; uniform float uToneExp; uniform float uAgxPow; uniform float uAgxSat; // r10-look
        uniform float uPaint; uniform float uPaintGrade; uniform float uPaintLevels; uniform float uPaintCell; // r13-look
        float indoorC(vec3 p) {
          float k = 0.0;
          for (int i = 0; i < 4; i++) {
            vec3 d = p - uHoleC[i].xyz;
            float c = cos(uHoleC[i].w), s = sin(uHoleC[i].w);
            vec3 l = abs(vec3(c * d.x - s * d.z, d.y, s * d.x + c * d.z));
            vec3 a = 1.0 - smoothstep(uHoleH[i] - 0.3, uHoleH[i], l);
            k = max(k, a.x * a.y * a.z);
          }
          return k;
        }
        uniform mat4 uPrevVP; uniform float uMB; uniform float uMBMax; uniform sampler2D tVel; uniform float uVelOn;
        uniform float uDefocus; // r8b-story
        varying vec2 vUv;
        ${COMMON}
        ${WATER_GLSL}
        float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233)) + uFrame * 0.618) * 43758.5453); }
        ${THREE.ShaderChunk.tonemapping_pars_fragment}
        vec3 filmic(vec3 x) {
          // pixel-art look: ACES (Narkowicz) with a gentle shoulder
          x *= 0.9;
          return clamp((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0.0, 1.0);
        }
        vec3 toSRGB(vec3 c) { return mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c)); }
        // r10-look: AgX with Blender's "punchy" look (gg-latest renderer.js ggAgX: three's AgX, Filament's fit of
        // Blender's, then a power and a saturation round the luminance): a film shoulder that keeps hues true in the
        // highlights and real blacks. In: scene-referred linear; out: display-referred linear (before the sRGB curve)
        float bshAgxSig(float x) { float x2 = x * x, x4 = x2 * x2; return 15.5 * x4 * x2 - 40.14 * x4 * x + 31.96 * x4 - 6.868 * x2 * x + 0.4298 * x2 + 0.1191 * x - 0.00232; }
        vec3 bshAgX(vec3 color) {
          const mat3 toR2020 = mat3(vec3(0.6274, 0.0691, 0.0164), vec3(0.3293, 0.9195, 0.0880), vec3(0.0433, 0.0113, 0.8956));
          const mat3 fromR2020 = mat3(vec3(1.6605, -0.1246, -0.0182), vec3(-0.5876, 1.1329, -0.1006), vec3(-0.0728, -0.0083, 1.1187));
          const mat3 inset = mat3(vec3(0.856627153315983, 0.137318972929847, 0.11189821299995), vec3(0.0951212405381588, 0.761241990602591, 0.0767994186031903), vec3(0.0482516061458583, 0.101439036467562, 0.811302368396859));
          const mat3 outset = mat3(vec3(1.1271005818144368, -0.1413297634984383, -0.14132976349843826), vec3(-0.11060664309660323, 1.157823702216272, -0.11060664309660294), vec3(-0.016493938717834573, -0.016493938717834257, 1.2519364065950405));
          const float minEv = -12.47393, maxEv = 4.026069;
          color = inset * (toR2020 * (color * uToneExp));
          color = clamp((log2(max(color, vec3(1e-10))) - minEv) / (maxEv - minEv), 0.0, 1.0);
          color = vec3(bshAgxSig(color.r), bshAgxSig(color.g), bshAgxSig(color.b));
          float luma = dot(color, vec3(0.2126, 0.7152, 0.0722));
          color = pow(max(color, vec3(0.0)), vec3(uAgxPow));
          color = luma + uAgxSat * (color - luma);
          color = fromR2020 * pow(max(outset * color, vec3(0.0)), vec3(2.2));
          return clamp(color, 0.0, 1.0);
        }
        // r10-look: GTAO at a reduced resolution, brought up depth-aware (GG AOUpsampleShader): the four nearest AO
        // texels blended like a bilinear lookup, each weighted by how close its depth is to this pixel's (no halos)
        float aoAt(vec2 uv, float vz) {
          vec2 p = uv * uAORes - 0.5, b = floor(p), f = p - b;
          float ao = 0.0, ws = 0.0;
          for (int j = 0; j < 2; j++) for (int i = 0; i < 2; i++) {
            vec2 t = (b + vec2(float(i), float(j)) + 0.5) / uAORes;
            vec2 a = texture2D(tAO, t).rg;
            float bw = (i == 0 ? 1.0 - f.x : f.x) * (j == 0 ? 1.0 - f.y : f.y);
            float w = bw / (0.01 + abs(a.g - vz) / max(-vz, 1e-3));
            ao += a.r * w; ws += w;
          }
          return clamp(ao / max(ws, 1e-6), 0.0, 1.0);
        }
        vec3 probe(vec3 d) {
          d.y = max(d.y, 0.0);
          vec2 uv = vec2(atan(d.z, d.x) / 6.2831853 + 0.5, asin(clamp(d.y, -1.0, 1.0)) / 3.14159265 + 0.5);
          return texture2D(tProbe, uv).rgb;
        }
        // half-res atmosphere, upsampled with depth weights so tree edges stay crisp
        vec4 volAt(vec2 uv, float dl) {
          vec2 hres = uRes * uVolK; // (r9-look: the pixel presentation marches at the full art resolution)
          vec2 base = floor(uv * hres - 0.5) + 0.5;
          vec4 acc = vec4(0.0); float tw = 0.0;
          // indoors the dusty-air march is dithered: a wider (4x4 tent) gather melts the dither into a smooth beam
          int n = uVolSoft > 0.5 ? 4 : 2; float o = uVolSoft > 0.5 ? -1.0 : 0.0, fk = uVolSoft > 0.5 ? 0.4 : 1.0;
          for (int j = 0; j < 4; j++) for (int i = 0; i < 4; i++) {
            if (i >= n || j >= n) continue;
            vec2 tp = base + vec2(float(i) + o, float(j) + o);
            vec2 tuv = tp / hres;
            float td = linDepth(texture2D(tDepth, tuv).r, uNear, uFar);
            vec2 f = abs(uv * hres - tp);
            float w = max(1.0 - f.x * fk, 0.0) * max(1.0 - f.y * fk, 0.0) + 1e-3;
            w *= 1.0 / (1e-3 + abs(td - dl) / max(dl, 1.0) * 30.0);
            acc += texture2D(tVol, tuv) * w; tw += w;
          }
          return acc / tw;
        }

        void main() {
          vec2 px = floor(vUv * uRes) + 0.5;
          vec2 uv = px / uRes;
          // subtle chromatic fringing toward the edges
          vec2 cc = uv - 0.5;
          // (r10-look: no chromatic aberration, as GG: it smeared the frame's edges)
          vec4 src = texture2D(tColor, uv);
          vec3 col = src.rgb;
          // (r10-look, GG black-frame guard: a NaN / Inf from one material never reaches the bloom or the frame)
          if (any(isnan(col)) || any(isinf(col))) col = vec3(0.0);
          col = min(col, vec3(256.0));
          // r9-look (pixel presentation): no orphan pixels in foliage and grass: a lone speck unlike all four of its
          // (mutually alike) neighbours takes their colour, so a meadow reads as clumps, not salt and pepper
          if (uPix > 0.5 && src.a > 0.9955 && src.a < 0.9985) {
            vec2 t1 = 1.0 / uRes;
            vec3 nL = texture2D(tColor, uv - vec2(t1.x, 0.0)).rgb, nR = texture2D(tColor, uv + vec2(t1.x, 0.0)).rgb;
            vec3 nD = texture2D(tColor, uv - vec2(0.0, t1.y)).rgb, nU = texture2D(tColor, uv + vec2(0.0, t1.y)).rgb;
            vec3 W3 = vec3(0.2126, 0.7152, 0.0722);
            float c0 = log2(dot(col, W3) + 1e-3);
            vec4 nl = log2(vec4(dot(nL, W3), dot(nR, W3), dot(nD, W3), dot(nU, W3)) + 1e-3);
            vec4 dn = abs(nl - c0);
            float nmin = min(min(nl.x, nl.y), min(nl.z, nl.w)), nmax = max(max(nl.x, nl.y), max(nl.z, nl.w));
            // (and any local extreme: a speck brighter or darker than all four takes the middle two's colour)
            if (min(min(dn.x, dn.y), min(dn.z, dn.w)) > 0.55 && nmax - nmin < 0.5) col = (nL + nR + nD + nU) * 0.25;
            else if (c0 > nmax + 0.35 || c0 < nmin - 0.6) {
              vec4 w4 = step(vec4(nmin + 1e-4), nl) * step(nl, vec4(nmax - 1e-4)); // the two middle neighbours
              float ws = w4.x + w4.y + w4.z + w4.w;
              col = ws > 0.5 ? (nL * w4.x + nR * w4.y + nD * w4.z + nU * w4.w) / ws : (nL + nR + nD + nU) * 0.25;
            }
          }
          // r9-look: indoors the brightest surfaces (a bulb, the inside of its shade) are capped, keeping their hue
          if (uHdrCap < 1e3) { float hm = max(col.r, max(col.g, col.b)); if (hm > uHdrCap) col *= uHdrCap / hm; }
          float d = texture2D(tDepth, uv).r;

          // view ray + linear distance
          vec4 ndc = vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0);
          vec4 vp = uInvProj * ndc; vp /= vp.w;
          float dist = length(vp.xyz);
          vec3 rd = normalize((uCamWorld * vec4(vp.xyz, 0.0)).xyz);
          float sky = step(0.99999, d);
          if (sky > 0.5) dist = uFar;
          float dl = -vp.z;

          // ---- motion blur: camera velocity from the depth reprojected with last frame's view-projection, tracked
          // movers from the velocity pass where it matches this depth; the viewmodel (squashed depth) stays sharp
          // and is never gathered into the world
          if (uMB > 0.0 && d > ${VM_DEPTH.toFixed(3)}) {
            vec4 pc = uPrevVP * vec4((uCamWorld * vec4(vp.xyz, 1.0)).xyz, 1.0);
            vec2 vel = pc.w > 1e-4 ? uv - (pc.xy / pc.w * 0.5 + 0.5) : vec2(0.0);
            float onObj = 0.0;
            if (uVelOn > 0.5) {
              vec4 ov = texture2D(tVel, uv);
              if (ov.a > 0.5 && abs(ov.b - dl) < 0.08 + 0.03 * dl) { vel = ov.rg; onObj = 1.0; }
            }
            vec2 vpx = vel * uRes * uMB;
            float L = length(vpx);
            if (L > uMBMax) { vpx *= uMBMax / L; L = uMBMax; }
            if (L > 0.75) {
              vec2 dv = vpx / uRes;
              float jit = bayer4(px) - 0.5;
              vec3 acc = col; float tw = 1.0;
              // about one tap per 1.5 px of streak, up to the preset's MB_TAPS
              int nt = int(clamp(ceil(L / 1.5), 3.0, float(MB_TAPS)));
              float fn = float(nt);
              for (int i = 0; i < MB_TAPS; i++) {
                if (i >= nt) break;
                float t = (float(i) + 0.5 + jit) / fn - 0.5;
                vec2 q = uv + dv * t;
                float w = step(${VM_DEPTH.toFixed(3)}, texture2D(tDepth, q).r);
                // the world does not gather a tracked mover's pixels (the cab's pillars and dash stay crisp-edged
                // while the road streaks past them); movers gather everything (they smear over what is behind)
                if (uVelOn > 0.5 && onObj < 0.5) w *= 1.0 - 0.85 * texture2D(tVel, q).a;
                acc += texture2D(tColor, q).rgb * w; tw += w;
              }
              col = acc / tw;
            }
          }

          // ---- r8b-story: the pause notebook's defocus: a golden-angle disc gathered from the world only (the hands and
          // the book, at the viewmodel's squashed depth, stay sharp and are never gathered)
          if (uDefocus > 0.0 && d > ${VM_DEPTH.toFixed(3)}) {
            float rad = uDefocus * uRes.y * 0.012, rot = bayer4(px) * 6.2832;
            vec3 acc = col; float tw = 1.0;
            for (int i = 0; i < 16; i++) {
              float fi = float(i);
              float a = fi * 2.39996 + rot, r = sqrt((fi + 0.5) / 16.0) * rad;
              vec2 q = uv + vec2(cos(a), sin(a)) * r / uRes;
              float w = step(${VM_DEPTH.toFixed(3)}, texture2D(tDepth, q).r);
              acc += texture2D(tColor, q).rgb * w; tw += w;
            }
            col = mix(col, acc / tw, min(1.0, uDefocus * 1.5));
          }

          // ---- indoors by day: the warm bounce off the log walls and the floorboards (the sky light that the image-based
          // light brings in is cool and flat)
          if (uIndoorWarm > 0.0 && sky < 0.5 && d > ${VM_DEPTH.toFixed(3)}) {
            float ik = indoorC(uCamPos + rd * dist);
            // r10-look: a warm fill in proportion to the room's own mean light (the frame's measured luminance, before
            // the exposure): light off the sunlit floorboards and the lamp-lit log walls, laid in before the ambient
            // occlusion so the corners and the undersides of the shelves stay dark
            if (uBounce > 0.0) col += vec3(1.0, 0.72, 0.46) * exp2(texture2D(tLum, vec2(0.5)).r) * uBounce * ik;
            col *= mix(vec3(1.0), vec3(1.2, 1.1, 0.97), uIndoorWarm * ik);
          }
          // ---- ambient occlusion: contact darkening in the creases of the world (not the sky, not the viewmodel)
          if (uAO > 0.0 && sky < 0.5 && d > ${VM_DEPTH.toFixed(3)}) col *= mix(1.0, aoAt(uv, vp.z), uAO);

          // ---- lake: the water material marks its pixels with alpha < 1 (alpha = its opacity)
          vec3 wp = uCamPos + rd * dist;
          if (src.a < 0.995 && uLake.w > 0.0 && sky < 0.5 && abs(wp.y - uLake.y) < 0.05 + dist * 0.0006) {
            vec3 n = waterNormal(wp.xz, 1.0);
            // flatten the normal with distance (pixel ripples average out), keep the wind patches
            n = normalize(mix(n, vec3(0.0, 1.0, 0.0), smoothstep(30.0, 220.0, dist) * 0.6));
            vec3 r = reflect(rd, n);
            r.y = max(r.y, 0.02);
            float F = 0.02 + 0.98 * pow(1.0 - max(dot(-rd, n), 0.0), 5.0);
            vec3 refl = probe(r);
            // the sun's own reflection: a hot core and a soft glitter path (the probe is too coarse to hold the disc)
            float smu = max(dot(r, uSunDir), 0.0);
            // (r9-look, pixel art: a crisp disc and a short, narrow path instead of a broad soft column)
            refl += uSunCol * (pow(smu, 2400.0) * 12.0 + (uPix > 0.5 ? pow(smu, 900.0) * 0.1 : pow(smu, 260.0) * 0.12)) * smoothstep(-0.02, 0.05, uSunDir.y);
            // (r9-look, pixel art: the moon's reflection is a crisp disc and a short narrow path, drawn here: the
            // coarse probe holds no moon in this look)
            if (uPix > 0.5 && uMoonK > 0.001) { float lmu = max(dot(r, uLightDir), 0.0); refl += vec3(0.82, 0.88, 1.0) * (pow(lmu, 2600.0) * 2.6 + pow(lmu, 700.0) * 0.1) * uMoonK; }
            // screen-space march for the treeline, the cabin, the far shore
            float t = 0.6;
            float hitK = 0.0; vec3 hitC = vec3(0.0);
            for (int i = 0; i < 30; i++) {
              t = t * 1.17 + 0.25;
              vec3 q = wp + r * t;
              vec4 cp = uViewProj * vec4(q, 1.0);
              if (cp.w <= 0.0) break;
              vec2 suv = cp.xy / cp.w * 0.5 + 0.5;
              if (suv.x < 0.0 || suv.x > 1.0 || suv.y < 0.0 || suv.y > 1.0) break;
              float sd = texture2D(tDepth, suv).r;
              float sdl = linDepth(sd, uNear, uFar);
              if (sd < 0.99999 && cp.w > sdl + 0.05 && cp.w - sdl < max(1.5, t * 0.35)) {
                float edge = smoothstep(1.0, 0.86, suv.y) * smoothstep(0.0, 0.06, suv.x) * smoothstep(1.0, 0.94, suv.x);
                hitK = edge; hitC = texture2D(tColor, suv).rgb;
                break;
              }
            }
            refl = mix(refl, hitC, hitK);
            // the cold dark lake: reflections dominate at grazing angles, the body colour looking down
            float k = min(F * 0.9, 0.86) * (1.0 - 0.35 * (1.0 - src.a) / 0.5);
            col = mix(col, refl, k);
          }

          // ---- height fog (full-resolution look; it replaces the materials' flat grey exp2 fog): denser low (the
          // lake, the hollows), thinner up the ridges, in the colour of the sky low in the same direction (warm
          // toward the sun, blue away from it, navy at night) plus the sun's / moon's forward scatter (a glow in the
          // haze around the light), so the far shore melts into the sky behind it instead of a milky grey veil.
          // Transmittance falls as exp(-(density * length)^2) like the old fog: clear air near, solid far
          if (uHFog.x > 0.0 && sky < 0.5 && d > ${VM_DEPTH.toFixed(3)}) {
            float kf = uHFog.y;
            float kfy = kf * rd.y * dist;
            float hf = exp(-kf * clamp(uCamPos.y - uHFog.z, -40.0, 200.0));
            float Lf = dist * hf * (abs(kfy) > 1e-3 ? (1.0 - exp(-kfy)) / kfy : 1.0 - 0.5 * kfy);
            // no fog on a building's indoor surfaces: the room's air reads clear
            float od = Lf * uHFog.x * (1.0 - indoorC(uCamPos + rd * dist));
            float fogT = exp(-od * od);
            // r13-look v2: painted fog: the haze steps in bands (ordered dither across each band's edge, in art pixels)
            if (uPaint > 0.5) {
              float fq = fogT * 7.0, fb = floor(fq);
              float ft = clamp((fq - fb - 0.5 + 0.08) / 0.16, 0.0, 1.0); // (a narrow dithered edge: no screen door)
              fogT = (fb + (ft > bayer4(floor(px / uPaintCell)) ? 1.0 : 0.0)) / 7.0;
            }
            vec3 fc = probe(normalize(vec3(rd.x, max(rd.y, 0.0) * 0.5 + 0.03, rd.z)));
            float fmu = dot(rd, uLightDir);
            float fhg = 0.0337 / pow(1.5776 - 1.52 * fmu, 1.5);
            fc += uLightCol * fhg * uFogSun;
            col = mix(fc, col, fogT);
          }
          // ---- aerial perspective (pixel-art look): past the near ground, the land takes on the colour of the sky
          // low behind it (warm toward the sun, cool blue away from it), so ridges and the far shore stack up
          else if (sky < 0.5 && uAerial > 0.0 && d > ${VM_DEPTH.toFixed(3)}) {
            float ap = (1.0 - exp(-max(dist - 25.0, 0.0) * 0.0045)) * uAerial;
            vec3 hz = probe(normalize(vec3(rd.x, max(rd.y, 0.0) * 0.4 + 0.035, rd.z)));
            col = mix(col, hz, ap);
          }

          // ---- atmosphere (god rays, mist, lamp halos)
          if (uVolOn > 0.5) {
            vec4 vol = volAt(uv, dl);
            col = col * vol.a + vol.rgb;
          }

          // Mie forward scatter: haze glows toward the sun, stronger with distance
          float mu = max(dot(rd, uSunDir), 0.0);
          float phase = pow(mu, 8.0) * 0.7 + pow(mu, 48.0) * 1.6;
          // (r10-look: none over the first 35 m and thinner after, so the clearing and the treeline across it stay
          // crisp instead of greyed; the old pixel-art look keeps its haze)
          float haze = uPhoto > 0.5 ? 1.0 - exp(-max(dist - 35.0, 0.0) * 0.008) : 1.0 - exp(-dist * 0.012);
          // (none on indoor surfaces: the walls keep the sun out of the room's air)
          if (sky < 0.5) haze *= 1.0 - indoorC(uCamPos + rd * dist);
          col += uSunCol * phase * haze * uMie * (1.0 - sky * 0.6);

          col += texture2D(tShaft, uv).rgb * uSunCol * uShafts;
          // (r9-look, pixel art: a tight core and a small halo; the wide soft glow mostly goes)
          vec3 bw = uPix > 0.5 ? mix(vec3(0.5, 0.7, 0.9), vec3(0.62, 0.26, 0.06), uStyl) : vec3(0.5, 0.7, 0.9);
          col += (texture2D(tBloom, uv).rgb * bw.x + texture2D(tBloom2, uv).rgb * bw.y + texture2D(tBloom3, uv).rgb * bw.z) * uBloom;
          col += vec3(1.0, 0.95, 0.85) * uFlash;

          col *= uExposure;
          // eye adaptation: part of the way toward the tuned mean brightness, within two stops either way
          if (uAdapt > 0.0) {
            float lm = exp2(texture2D(tLum, vec2(0.5)).r);
            col *= clamp(pow(uAdaptKey / max(lm * uExposure, 1e-4), uAdapt), 0.55, uAdaptMax);
          }
          float l;
          if (uPhoto > 0.5) {
            // ---- r10-look: the Gacha Garage grade (gg-latest GradeShader) in scene-referred linear, then AgX punchy.
            // saturation, then contrast in log space round mid grey on the luminance only (hues and saturation kept): the
            // darks settle into real blacks, the highlights open up before the shoulder rolls them off
            col = max(col, vec3(0.0));
            l = dot(col, vec3(0.2126, 0.7152, 0.0722));
            col = mix(vec3(l), col, uSat);
            float lc = 0.18 * pow(max(l, 1e-5) / 0.18, uCon);
            col *= lc / max(l, 1e-5);
            l = lc;
            // the time of day's white balance (sky.ts: a camera left on daylight prints golden hour amber, night cool)
            col *= uGain;
            // a light lift floor (GG: added to the darkest tones, gone by the mid-tones)
            col += uLift * 0.08 * (0.05 / (0.05 + l));
            // a hint of warm highlights; the shade takes a little of the blue sky that fills it (warm key, cool fill),
            // hue-limited: only neutral darks take it, so red-brown bark in shade never turns magenta
            col *= 1.0 + vec3(0.05, 0.02, -0.035) * max(uWarm, 0.0) * smoothstep(0.08, 1.0, l);
            float chroma = (max(col.r, max(col.g, col.b)) - min(col.r, min(col.g, col.b))) / max(max(col.r, max(col.g, col.b)), 1e-4);
            float coolK = (0.5 + max(-uWarm, 0.0) * 0.8 + max(uWarm - 0.5, 0.0) * 0.6) * (1.0 - 0.7 * smoothstep(0.15, 0.5, chroma));
            col *= 1.0 + vec3(-0.035, 0.0, 0.05) * coolK * (1.0 - smoothstep(0.0, 0.16, l));
            col = bshAgX(col);
            col = pow(max(col, 0.0), 1.0 / uGamma);
          } else {
            // contrast in log space around mid grey (the shoulder handles the highlights)
            col = 0.18 * pow(max(col, vec3(1e-5)) / 0.18, vec3(uCon));
            col = filmic(col);
            // grade
            col = pow(max(col, 0.0), 1.0 / uGamma);
            col = col * uGain + uLift * (1.0 - col);
            l = dot(col, vec3(0.2126, 0.7152, 0.0722));
            // split toning: warm highlights / teal shadows by day, blue shadows at night (firelight stays orange)
            col += max(uWarm, 0.0) * vec3(0.055, 0.022, -0.04) * smoothstep(0.25, 0.85, l);
            col += (0.35 + max(-uWarm, 0.0) * 1.0) * vec3(-0.010, 0.003, 0.016) * (1.0 - smoothstep(0.0, 0.32, l));
            col = max(col, 0.0);
            l = dot(col, vec3(0.2126, 0.7152, 0.0722));
            col = mix(vec3(l), col, uSat);
          }
          l = dot(col, vec3(0.2126, 0.7152, 0.0722));
          // cold: desaturate and push blue at the edges
          float r2 = dot(cc, cc);
          col = mix(col, mix(vec3(l), col, 0.6) * vec3(0.88, 0.95, 1.08), uCold * smoothstep(0.05, 0.4, r2));
          // damage: red vignette
          col = mix(col, col * vec3(1.0, 0.35, 0.3), uDamage * smoothstep(0.08, 0.45, r2));
          // vignette
          col *= 1.0 - uVig * smoothstep(0.12, 0.7, r2 * 1.3);
          col = toSRGB(clamp(col, 0.0, 1.0));
          // grain (per internal pixel, animated): film grain, strongest in the mid tones
          float g = hash(px + floor(uTime * 24.0) * 17.0) - 0.5;
          col += g * uGrain * (1.2 - l) * (0.5 + 2.0 * l * (1.0 - l));
          // pixel-art look only: ordered dither + quantise (PS2 banding, without ugly steps)
          if (uQuant > 0.5) col = floor(col * uQuant + 0.5 + (bayer4(px) - 0.5) * 0.9) / uQuant;
          // ---- r9-look: the pixel presentation (ART DIRECTION v4). Per art pixel, in display space:
          //   1. ink: a 1 px dark outline on the near side of a silhouette (a neighbour clearly farther, or the sky),
          //      the local colour darkened (so it takes the local hue), never on foliage or grass (their materials
          //      mark alpha 0.997); variant B also inks hard creases (the depth's second derivative: wall corners)
          //   2. banding: each channel in uBands steps
          //   3. a 4x4 Bayer ordered dither ONLY where the picture is a smooth gradient (sky, fog, shadow falloff,
          //      shafts): the local contrast of the HDR source picks it, textures and edges stay clean
          //   4. the folk palette (a 32^3 LUT to the nearest of ~64 colours), mixed in by uPalMix
          else if (uPix > 0.5) {
            vec2 tx = 1.0 / uRes;
            // inverse depth is affine across any plane on screen: its second difference is ~0 on flat ground and
            // water however grazing, and large where a near surface stops in front of a far one
            float iC = d < 0.99999 ? 1.0 / linDepth(d, uNear, uFar) : 0.0;
            float dL = texture2D(tDepth, uv - vec2(tx.x, 0.0)).r, dR = texture2D(tDepth, uv + vec2(tx.x, 0.0)).r;
            float dD = texture2D(tDepth, uv - vec2(0.0, tx.y)).r, dU = texture2D(tDepth, uv + vec2(0.0, tx.y)).r;
            float iL = dL < 0.99999 ? 1.0 / linDepth(dL, uNear, uFar) : 0.0, iR = dR < 0.99999 ? 1.0 / linDepth(dR, uNear, uFar) : 0.0;
            float iD = dD < 0.99999 ? 1.0 / linDepth(dD, uNear, uFar) : 0.0, iU = dU < 0.99999 ? 1.0 / linDepth(dU, uNear, uFar) : 0.0;
            float fol = step(0.9955, src.a) * step(src.a, 0.9985);
            float edge = 0.0;
            if (sky < 0.5 && fol < 0.5 && uInk > 0.0) {
              float sx = (iL + iR - 2.0 * iC) / iC, sy = (iD + iU - 2.0 * iC) / iC;
              // the near side of a silhouette (a neighbour much farther): negative
              edge = step(0.09, -min(sx, sy));
              // variant B: hard creases too (wall corners, box edges), near the camera only
              if (uCrease > 0.0 && d > ${VM_DEPTH.toFixed(3)} && iC > 1.0 / 40.0) edge = max(edge, uCrease * step(0.035, max(abs(sx), abs(sy))) * step(-0.09, min(sx, sy)));
              edge *= smoothstep(1.0 / 400.0, 1.0 / 150.0, iC); // (inverse depth: fades out from 150 to 400 m)
              // r9-look: no ink on thin things (twigs, wires, stems at most 4 px across: farther on both sides
              // within 4 px), which it would turn into black sticks, and none against leaves (a twig among leaf cards)
              if (edge > 0.0) {
                float fr = iC * 0.92;
                // per side: is a pixel 1..4 px away farther (or sky)?
                vec4 fS = vec4(step(iL, fr), step(iR, fr), step(iD, fr), step(iU, fr));
                vec4 fW = fS;
                for (int k = 2; k <= 4; k++) {
                  float o = float(k);
                  vec4 dk = vec4(texture2D(tDepth, uv - vec2(o * tx.x, 0.0)).r, texture2D(tDepth, uv + vec2(o * tx.x, 0.0)).r,
                                 texture2D(tDepth, uv - vec2(0.0, o * tx.y)).r, texture2D(tDepth, uv + vec2(0.0, o * tx.y)).r);
                  for (int j = 0; j < 4; j++) fW[j] = max(fW[j], dk[j] < 0.99999 ? step(1.0 / linDepth(dk[j], uNear, uFar), fr) : 1.0);
                }
                float thin = max(fS.x * fW.y + fS.y * fW.x, fS.z * fW.w + fS.w * fW.z);
                float aL = texture2D(tColor, uv - vec2(tx.x, 0.0)).a, aR = texture2D(tColor, uv + vec2(tx.x, 0.0)).a;
                float aD = texture2D(tColor, uv - vec2(0.0, tx.y)).a, aU = texture2D(tColor, uv + vec2(0.0, tx.y)).a;
                float fN = max(max(step(0.9955, aL) * step(aL, 0.9985), step(0.9955, aR) * step(aR, 0.9985)),
                               max(step(0.9955, aD) * step(aD, 0.9985), step(0.9955, aU) * step(aU, 0.9985)));
                edge *= (1.0 - min(thin, 1.0)) * (1.0 - fN);
              }
            }
            col = mix(col, col * mix(0.62, 0.3, uInk) * vec3(0.95, 0.92, 1.0), edge * uInk);
            // a smooth gradient: the HDR source changes little across this pixel's neighbours
            float c0 = log2(dot(src.rgb, vec3(0.2126, 0.7152, 0.0722)) + 1e-3);
            float gx = abs(log2(dot(texture2D(tColor, uv + vec2(tx.x, 0.0)).rgb, vec3(0.2126, 0.7152, 0.0722)) + 1e-3) - c0);
            float gy = abs(log2(dot(texture2D(tColor, uv + vec2(0.0, tx.y)).rgb, vec3(0.2126, 0.7152, 0.0722)) + 1e-3) - c0);
            float smoothK = max(sky, 1.0 - smoothstep(0.05, 0.22, max(gx, gy))) * (1.0 - edge) * (1.0 - fol);
            float bd = (bayer4(px) - 0.5) * uDither * smoothK;
            // (no banding in the default: an 8-bit dither in the gradients only)
            vec3 qc = uBands > 0.5 ? floor(col * uBands + 0.5 + bd) / uBands : col + (bayer4(px) - 0.5) * smoothK / 255.0;
            vec3 pc = texture(tPal, clamp(col + bd * 0.09, 0.0, 1.0) * (31.0 / 32.0) + 0.5 / 32.0).rgb;
            col = mix(qc, pc, uPalMix);
          }
          // r13-look (ART DIRECTION v8): the painted grade, then an ordered dither with coarse levels ONLY in dark smooth
          // gradients (night sky, shadow falloff, fog, a lamp's pool fading out), in art-pixel cells; everything else
          // keeps the full-resolution triangular dither
          else if (uPaint > 0.5) {
            vec3 W3p = vec3(0.2126, 0.7152, 0.0722);
            float lp = dot(col, W3p);
            // shade leans dusk violet-blue, light leans warm amber (multiplicative: black stays black); indoors the
            // shade stays neutral-warm (r13-look v2: the cabin's grey floorboards went violet)
            float pIn = sky < 0.5 && d > ${VM_DEPTH.toFixed(3)} ? indoorC(uCamPos + rd * dist) : 0.0;
            col *= 1.0 + uPaintGrade * (mix(vec3(-0.015, -0.004, 0.025), vec3(0.01, 0.0, -0.012), pIn) * (1.0 - smoothstep(0.04, 0.42, lp)) * smoothstep(0.0, 0.05, lp)
                                     + vec3(0.02, 0.006, -0.02) * smoothstep(0.5, 0.95, lp));
            // r13-look v2: a painted sky: the gradient (and the clouds) in flat bands, an ordered dither across each
            // band's edge, in art pixels
            // (the value steps, the hue kept: banding each channel apart tinted the cloud edges pink)
            if (sky > 0.5) {
              float sl = dot(col, W3p), sq = sl * 18.0, sb = floor(sq);
              float st = clamp((sq - sb - 0.5 + 0.1) / 0.2, 0.0, 1.0);
              float slq = (sb + (st > bayer4(floor(px / uPaintCell)) ? 1.0 : 0.0)) / 18.0;
              col *= slq / max(sl, 1e-4);
            }
            // a painter's mid-tone richness
            lp = dot(col, W3p);
            col = mix(vec3(lp), col, 1.0 + 0.1 * uPaintGrade * smoothstep(0.08, 0.3, lp) * (1.0 - smoothstep(0.6, 0.9, lp)));
            // r13-look: smooth = a gentle change over +-2 px both ways: a painted texel's flat inside (no change) and its
            // edges (a palette step) are not gradients, so textured walls and floors keep their clusters undithered
            vec2 tq = 2.0 / uRes;
            float q0 = log2(dot(src.rgb, W3p) + 1e-3);
            float qa = abs(log2(dot(texture2D(tColor, uv + vec2(tq.x, 0.0)).rgb, W3p) + 1e-3) - q0);
            float qb = abs(log2(dot(texture2D(tColor, uv - vec2(tq.x, 0.0)).rgb, W3p) + 1e-3) - q0);
            float qc = abs(log2(dot(texture2D(tColor, uv + vec2(0.0, tq.y)).rgb, W3p) + 1e-3) - q0);
            float qd = abs(log2(dot(texture2D(tColor, uv - vec2(0.0, tq.y)).rgb, W3p) + 1e-3) - q0);
            float qm = max(max(qa, qb), max(qc, qd));
            float smoothQ = smoothstep(0.002, 0.008, qm) * (1.0 - smoothstep(0.05, 0.14, qm));
            // (r13-look v2, lead QA: only the real darks, never the first-person hands, at a lower amplitude: felt in a
            // gentle gradient, never a screen door over the frame)
            float darkQ = 1.0 - smoothstep(0.03, 0.13, dot(col, W3p));
            float kq = smoothQ * darkQ * step(0.5, uPaintLevels) * step(${VM_DEPTH.toFixed(3)}, d);
            float bq = (bayer4(floor(px / uPaintCell)) - 0.5) * 0.55;
            vec3 dq = floor(col * uPaintLevels + 0.5 + bq) / max(uPaintLevels, 1.0);
            col = mix(col + (hash(px * 1.37 + 3.1) + hash(px * 0.71 + 11.3) - 1.0) / 255.0, dq, kq);
          }
          // full-resolution look: a triangular dither before the 8-bit target kills banding in the sky, the fog and
          // dim interiors (r10-look, GG finish)
          else col += (hash(px * 1.37 + 3.1) + hash(px * 0.71 + 11.3) - 1.0) / 255.0;
          col *= 1.0 - uFade;
          gl_FragColor = vec4(clamp(col, 0.0, 1.0), 1.0);
        }`,
      uniforms: {
        tColor: { value: null }, tDepth: { value: null }, tShaft: { value: null }, tBloom: { value: null }, tBloom2: { value: null },
        tBloom3: { value: null }, tVol: { value: null }, tProbe: { value: null }, uVolOn: { value: 1 },
        tLum: { value: null }, uAdapt: { value: 0 }, uAdaptKey: { value: 0.16 }, uAdaptMax: { value: 2.4 },
        uRes: { value: new THREE.Vector2() }, uTime: G.uTime, uFrame: { value: 0 }, uWindDir: G.uWindDir, uWind: G.uWindStrength,
        uInvProj: { value: new THREE.Matrix4() }, uCamWorld: { value: new THREE.Matrix4() }, uViewProj: { value: new THREE.Matrix4() },
        uCamPos: { value: new THREE.Vector3() }, uNear: { value: 0.1 }, uFar: { value: 1000 },
        uSunDir: { value: new THREE.Vector3() }, uSunCol: { value: new THREE.Color() }, uFogCol: { value: new THREE.Color() },
        uLightDir: G.uSunDir, uLightCol: G.uSunCol, uLake: G.uLake,
        uExposure: { value: 1 }, uLift: { value: new THREE.Vector3() }, uGamma: { value: new THREE.Vector3(1, 1, 1) },
        uGain: { value: new THREE.Vector3(1, 1, 1) }, uSat: { value: 1 }, uWarm: { value: 0 }, uCon: { value: 1 },
        uVig: { value: 0.3 }, uGrain: { value: 0.04 },
        uShafts: { value: 0.6 }, uBloom: { value: 0.5 }, uMie: { value: 0.6 }, uQuant: { value: 48 },
        uFlash: { value: 0 }, uDamage: { value: 0 }, uCold: { value: 0 }, uFade: { value: 0 }, uAerial: { value: 0.3 }, uPhoto: { value: 1 }, toneMappingExposure: { value: 1 },
        tAO: { value: null }, uAO: { value: 0 }, uHFog: { value: new THREE.Vector3() }, uFogSun: { value: 0.16 },
        uHoleC: { value: null }, uHoleH: { value: null }, uIndoorWarm: { value: 0 }, uVolSoft: { value: 0 }, uBounce: { value: 0 },
        uPrevVP: { value: new THREE.Matrix4() }, uMB: { value: 0 }, uMBMax: { value: 40 }, tVel: { value: null }, uVelOn: { value: 0 },
        uDefocus: { value: 0 }, // r8b-story
        uAORes: { value: new THREE.Vector2(1, 1) }, uToneExp: { value: 2 }, uAgxPow: { value: 1.3 }, uAgxSat: { value: 1.18 }, // r10-look
        uMoonK: { value: 0 }, uVolK: { value: 0.5 }, uPix: { value: 0 }, uPalMix: { value: 0.78 }, uDither: { value: 1 }, uBands: { value: 24 }, uInk: { value: 0.85 }, uCrease: { value: 0 }, uStyl: { value: 1 }, uHdrCap: { value: 1e4 }, tPal: { value: null }, // r9-look
        uPaint: { value: 0 }, uPaintGrade: { value: 1 }, uPaintLevels: { value: 36 }, uPaintCell: { value: 1 }, // r13-look
      },
      defines: { MB_TAPS: 10 },
      depthTest: false, depthWrite: false,
    });
    // per-object velocity for tracked movers: clip-space motion (uv units), view depth, coverage
    this.mVel = new THREE.ShaderMaterial({
      vertexShader: /* glsl */`
        #include <common>
        #include <skinning_pars_vertex>
        uniform mat4 uPrevModel; uniform mat4 uPrevVP;
        varying vec4 vCur; varying vec4 vPrev; varying float vDepth;
        void main() {
          vec3 transformed = position;
          #include <skinbase_vertex>
          #include <skinning_vertex>
          vec4 lp = vec4(transformed, 1.0);
          #ifdef USE_INSTANCING
            lp = instanceMatrix * lp;
          #endif
          vec4 mv = modelViewMatrix * lp;
          vCur = projectionMatrix * mv;
          vPrev = uPrevVP * (uPrevModel * lp);
          vDepth = -mv.z;
          gl_Position = vCur;
        }`,
      fragmentShader: /* glsl */`
        uniform float uSkip;
        varying vec4 vCur; varying vec4 vPrev; varying float vDepth;
        void main() {
          if (uSkip > 0.5) discard;
          vec2 a = vCur.xy / vCur.w, b = vPrev.xy / max(vPrev.w, 1e-4);
          gl_FragColor = vec4((a - b) * 0.5, vDepth, 1.0);
        }`,
      uniforms: { uPrevModel: { value: new THREE.Matrix4() }, uPrevVP: { value: new THREE.Matrix4() }, uSkip: { value: 0 } },
      fog: false, lights: false, side: THREE.DoubleSide,
    });
    this.velScene.overrideMaterial = this.mVel;
    this.velScene.matrixWorldAutoUpdate = false;
    this.velCam.matrixAutoUpdate = false; this.velCam.matrixWorldAutoUpdate = false;
    this.mVel.onBeforeRender = (_r, _s, _c, _g, object) => {
      const u = this.mVel.uniforms;
      const prev = this.prevModel.get(object);
      u.uPrevModel.value.copy(prev ?? object.matrixWorld);
      const m = (object as THREE.Mesh).material as THREE.Material | THREE.Material[];
      const mm = Array.isArray(m) ? m[0] : m;
      u.uSkip.value = mm && (mm.transparent || mm.visible === false) ? 1 : 0;
      this.mVel.uniformsNeedUpdate = true;
      this.velSeen.push(object);
    };
    // to the screen: FXAA (luma edge search along the local gradient) + a light unsharp mask, or a plain copy
    this.mBlit = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        uniform sampler2D tSrc; uniform vec2 uTexel; uniform float uAA; uniform float uSharp; uniform float uPx;
        uniform sampler2D tDepth; uniform float uVmCrisp; // r13-look
        varying vec2 vUv;
        const vec3 LU = vec3(0.299, 0.587, 0.114);
        void main() {
          // r9-look: the pixel presentation: each art pixel is exactly uPx x uPx device pixels (nearest)
          if (uPx > 0.5) { gl_FragColor = vec4(texture2D(tSrc, (floor(gl_FragCoord.xy / uPx) + 0.5) * uTexel).rgb, 1.0); return; }
          vec3 rgbM = texture2D(tSrc, vUv).rgb;
          // r13-look (FONTS): a document in the hands (paper slip, notebook, the Book, the phone): the viewmodel's pixels
          // as they are, 1:1 (no FXAA, no sharpen: pixel type stays whole pixels)
          if (uVmCrisp > 0.5 && texture2D(tDepth, vUv).r < ${VM_DEPTH.toFixed(3)}) { gl_FragColor = vec4(rgbM, 1.0); return; }
          // r10-look: with MSAA (no FXAA) the GG finish alone: a light contrast-adaptive sharpen (less where the local
          // contrast is already high: no halos)
          if (uAA < 0.5) {
            if (uSharp <= 0.0) { gl_FragColor = vec4(rgbM, 1.0); return; }
            vec3 n = texture2D(tSrc, vUv + vec2(0.0, uTexel.y)).rgb, s = texture2D(tSrc, vUv - vec2(0.0, uTexel.y)).rgb;
            vec3 e = texture2D(tSrc, vUv + vec2(uTexel.x, 0.0)).rgb, w = texture2D(tSrc, vUv - vec2(uTexel.x, 0.0)).rgb;
            vec3 mn = min(rgbM, min(min(n, s), min(e, w))), mx = max(rgbM, max(max(n, s), max(e, w)));
            vec3 amt = clamp(min(mn, 1.0 - mx) / max(mx, vec3(1e-3)), 0.0, 1.0);
            vec3 k = -sqrt(amt) * uSharp * 0.2;
            gl_FragColor = vec4(clamp((rgbM + (n + s + e + w) * k) / (1.0 + 4.0 * k), 0.0, 1.0), 1.0);
            return;
          }
          vec3 rgbNW = texture2D(tSrc, vUv + vec2(-1.0, -1.0) * uTexel).rgb;
          vec3 rgbNE = texture2D(tSrc, vUv + vec2(1.0, -1.0) * uTexel).rgb;
          vec3 rgbSW = texture2D(tSrc, vUv + vec2(-1.0, 1.0) * uTexel).rgb;
          vec3 rgbSE = texture2D(tSrc, vUv + vec2(1.0, 1.0) * uTexel).rgb;
          float lNW = dot(rgbNW, LU), lNE = dot(rgbNE, LU), lSW = dot(rgbSW, LU), lSE = dot(rgbSE, LU), lM = dot(rgbM, LU);
          float lMin = min(lM, min(min(lNW, lNE), min(lSW, lSE)));
          float lMax = max(lM, max(max(lNW, lNE), max(lSW, lSE)));
          vec2 dir = vec2(-((lNW + lNE) - (lSW + lSE)), (lNW + lSW) - (lNE + lSE));
          float red = max((lNW + lNE + lSW + lSE) * 0.25 * (1.0 / 8.0), 1.0 / 128.0);
          float rcp = 1.0 / (min(abs(dir.x), abs(dir.y)) + red);
          dir = clamp(dir * rcp, vec2(-8.0), vec2(8.0)) * uTexel;
          vec3 a = 0.5 * (texture2D(tSrc, vUv + dir * (1.0 / 3.0 - 0.5)).rgb + texture2D(tSrc, vUv + dir * (2.0 / 3.0 - 0.5)).rgb);
          vec3 b = a * 0.5 + 0.25 * (texture2D(tSrc, vUv - dir * 0.5).rgb + texture2D(tSrc, vUv + dir * 0.5).rgb);
          float lB = dot(b, LU);
          vec3 c = (lB < lMin || lB > lMax) ? a : b;
          // sharpen what FXAA and the upscale soften (r10-look: GG's contrast-adaptive amount, only where the edge
          // search left the pixel alone)
          float edge = clamp((lMax - lMin) * 4.0, 0.0, 1.0);
          vec3 blur = (rgbNW + rgbNE + rgbSW + rgbSE) * 0.25;
          vec3 camt = clamp(min(min(rgbM, blur), 1.0 - max(rgbM, blur)) / max(max(rgbM, blur), vec3(1e-3)), 0.0, 1.0);
          c += (rgbM - blur) * uSharp * sqrt(camt) * (1.0 - edge);
          gl_FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
        }`,
      uniforms: { tSrc: { value: null }, uTexel: { value: new THREE.Vector2() }, uAA: { value: 1 }, uSharp: { value: 0.25 }, uPx: { value: 0 }, tDepth: { value: null }, uVmCrisp: { value: 0 } }, // r13-look: tDepth, uVmCrisp
      depthTest: false, depthWrite: false,
    });
    // eye adaptation: 64 taps of the HDR picture (centre-weighted, the viewmodel and very bright sky clipped) -> mean
    // log2 luminance, then a temporal blend toward it
    const rt1 = () => new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: false });
    this.lumNow = rt1(); this.lumA = rt1(); this.lumB = rt1();
    this.mLum = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        uniform sampler2D tColor; uniform sampler2D tDepth;
        void main() {
          float acc = 0.0, tw = 0.0;
          for (int j = 0; j < 8; j++) for (int i = 0; i < 8; i++) {
            vec2 uv = (vec2(float(i), float(j)) + 0.5) / 8.0;
            uv = 0.5 + (uv - 0.5) * 0.92;
            if (texture2D(tDepth, uv).r < ${VM_DEPTH.toFixed(3)}) continue;
            vec3 c = texture2D(tColor, uv).rgb;
            float l = clamp(dot(c, vec3(0.2126, 0.7152, 0.0722)), 1e-4, 6.0);
            vec2 d = (uv - 0.5) * vec2(1.6, 2.0);
            float w = 1.0 - 0.6 * clamp(dot(d, d), 0.0, 1.0);
            acc += log2(l) * w; tw += w;
          }
          gl_FragColor = vec4(tw > 0.0 ? acc / tw : -3.0, 0.0, 0.0, 1.0);
        }`,
      uniforms: { tColor: { value: null }, tDepth: { value: null } },
      depthTest: false, depthWrite: false,
    });
    this.mAdapt = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        uniform sampler2D tPrev; uniform sampler2D tNow; uniform float uRate;
        void main() { gl_FragColor = vec4(mix(texture2D(tPrev, vec2(0.5)).r, texture2D(tNow, vec2(0.5)).r, uRate), 0.0, 0.0, 1.0); }`,
      uniforms: { tPrev: { value: null }, tNow: { value: null }, uRate: { value: 1 } },
      depthTest: false, depthWrite: false,
    });
    // ---- r10-look: GTAO (ground-truth ambient occlusion, the horizon-based method GG gets from three's GTAOPass; here
    // straight from the scene's depth buffer, no normal pass, no extra draw calls). Per pixel: the normal rebuilt from
    // depth, then uDirs slices round the view vector (rotated per pixel); in each slice the highest horizon on both
    // sides within uRadius metres (6 steps each way, denser near the pixel, falling off toward the radius so a tree in
    // front of a far hill does not darken it), and the cosine-weighted visible arc between them against the normal.
    // out: r = visibility, g = view depth (the blur and the composite's depth-aware upsample read it)
    this.mSSAO = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        uniform sampler2D tDepth; uniform mat4 uProj; uniform mat4 uInvProj; uniform vec2 uRes; uniform vec2 uDepthRes; uniform float uRadius; uniform int uDirs;
        varying vec2 vUv;
        vec3 vpos(vec2 uv) { float d = texture2D(tDepth, uv).r; vec4 p = uInvProj * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return p.xyz / p.w; }
        float ign(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
        float facos(float x) { float a = abs(x); float r = (-0.156583 * a + 1.5707963) * sqrt(max(1.0 - a, 0.0)); return x >= 0.0 ? r : 3.14159265 - r; }
        void main() {
          float d = texture2D(tDepth, vUv).r;
          if (d > 0.99999 || d < ${VM_DEPTH.toFixed(3)}) { gl_FragColor = vec4(1.0, -1e4, 0.0, 1.0); return; }
          vec3 P = vpos(vUv);
          if (-P.z > 90.0) { gl_FragColor = vec4(1.0, P.z, 0.0, 1.0); return; }
          // the normal from the full-resolution depth (the neighbour on the nearer side of each axis: no seams at edges)
          vec2 px = 1.0 / uDepthRes;
          vec3 px1 = vpos(vUv + vec2(px.x, 0.0)), px0 = vpos(vUv - vec2(px.x, 0.0));
          vec3 py1 = vpos(vUv + vec2(0.0, px.y)), py0 = vpos(vUv - vec2(0.0, px.y));
          vec3 dx = abs(px1.z - P.z) < abs(P.z - px0.z) ? px1 - P : P - px0;
          vec3 dy = abs(py1.z - P.z) < abs(P.z - py0.z) ? py1 - P : P - py0;
          vec3 N = normalize(cross(dx, dy));
          vec3 V = normalize(-P);
          if (dot(N, V) < 0.0) N = -N;
          // the radius grows a little with distance (contact shadows still read at the far side of the yard)
          float R = uRadius * (1.0 + 0.012 * -P.z);
          float rPx = R * uProj[1][1] * 0.5 * uRes.y / -P.z;
          rPx = min(rPx, uRes.y * 0.1);
          if (rPx < 1.5) { gl_FragColor = vec4(1.0, P.z, 0.0, 1.0); return; }
          float fRange = 0.615 * R, fMul = -1.0 / fRange, fAdd = (R - fRange) / fRange + 1.0;
          float n0 = ign(gl_FragCoord.xy), n1 = fract(n0 * 7.31 + ign(gl_FragCoord.yx + 13.0) * 0.5);
          float vis = 0.0; float nd = float(uDirs);
          for (int di = 0; di < 4; di++) {
            if (di >= uDirs) break;
            float phi = (float(di) + n0) * 3.14159265 / nd;
            vec2 om = vec2(cos(phi), sin(phi));
            vec3 dir3 = vec3(om, 0.0);
            vec3 ortho = dir3 - dot(dir3, V) * V;
            vec3 axis = normalize(cross(ortho, V));
            vec3 pn = N - axis * dot(N, axis);
            float pnl = length(pn);
            float cn = clamp(dot(pn, V) / max(pnl, 1e-4), 0.0, 1.0);
            float n = sign(dot(ortho, pn)) * facos(cn);
            float lo0 = cos(n + 1.5707963), lo1 = cos(n - 1.5707963);
            float hc0 = lo0, hc1 = lo1;
            for (int si = 0; si < 6; si++) {
              float t = (float(si) + n1) / 6.0;
              vec2 o = om * max(t * t * rPx, float(si) + 1.0) / uRes;
              vec3 s0 = vpos(vUv + o) - P, s1 = vpos(vUv - o) - P;
              float l0 = length(s0), l1 = length(s1);
              float c0 = dot(s0, V) / max(l0, 1e-4), c1 = dot(s1, V) / max(l1, 1e-4);
              c0 = mix(lo0, c0, clamp(l0 * fMul + fAdd, 0.0, 1.0));
              c1 = mix(lo1, c1, clamp(l1 * fMul + fAdd, 0.0, 1.0));
              hc0 = max(hc0, c0); hc1 = max(hc1, c1);
            }
            pnl = mix(pnl, 1.0, 0.05);
            float h0 = -facos(hc1), h1 = facos(hc0);
            h0 = n + clamp(h0 - n, -1.5707963, 1.5707963);
            h1 = n + clamp(h1 - n, -1.5707963, 1.5707963);
            float sn = sin(n);
            vis += pnl * ((cn + 2.0 * h0 * sn - cos(2.0 * h0 - n)) + (cn + 2.0 * h1 * sn - cos(2.0 * h1 - n))) * 0.25;
          }
          vis = clamp(vis / nd, 0.0, 1.0);
          vis = mix(vis, 1.0, smoothstep(55.0, 90.0, -P.z));
          gl_FragColor = vec4(vis, P.z, 0.0, 1.0);
        }`,
      uniforms: { tDepth: { value: null }, uProj: { value: new THREE.Matrix4() }, uInvProj: { value: new THREE.Matrix4() }, uRes: { value: new THREE.Vector2() }, uDepthRes: { value: new THREE.Vector2() }, uRadius: { value: 0.55 }, uDirs: { value: 3 } },
      depthTest: false, depthWrite: false,
    });
    this.mAOBlur = new THREE.ShaderMaterial({
      vertexShader: VERT,
      fragmentShader: /* glsl */`
        uniform sampler2D tSrc; uniform vec2 uTexel; varying vec2 vUv;
        void main() {
          vec2 c = texture2D(tSrc, vUv).rg;
          float acc = 0.0, tw = 0.0;
          for (int j = -2; j <= 2; j++) for (int i = -2; i <= 2; i++) {
            vec2 s = texture2D(tSrc, vUv + vec2(float(i), float(j)) * uTexel).rg;
            float w = 1.0 / (1e-3 + abs(s.y - c.y) / max(-c.y, 1.0) * 40.0);
            w *= 1.0 - 0.1 * float(i * i + j * j);
            acc += s.r * w; tw += w;
          }
          gl_FragColor = vec4(acc / max(tw, 1e-4), c.y, 0.0, 1.0);
        }`,
      uniforms: { tSrc: { value: null }, uTexel: { value: new THREE.Vector2() } },
      depthTest: false, depthWrite: false,
    });
    this.buildMotes();
    // the composite reads the interior boxes too (the warm bounce indoors)
    this.mComp.uniforms.uHoleC = this.mVol.uniforms.uHoleC; this.mComp.uniforms.uHoleH = this.mVol.uniforms.uHoleH;
    this.quad = fsQuad(this.mComp);
    this.scene.add(this.quad);
    this.resize();
  }

  private buildMotes(): void {
    const N = 640;
    const seed = new Float32Array(N * 4);
    for (let i = 0; i < N * 4; i++) seed[i] = Math.random();
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.BufferAttribute(new Float32Array(N * 3), 3));
    g.setAttribute('seed', new THREE.BufferAttribute(seed, 4));
    const vu = this.mVol.uniforms;
    const m = new THREE.ShaderMaterial({
      vertexShader: /* glsl */`
        precision highp sampler2DShadow;
        uniform vec3 uCam; uniform float uTime; uniform sampler2DShadow tShadow; uniform mat4 uShadowMatrix; uniform float uShadowOn;
        uniform vec3 uSunCol; uniform vec4 uHoleC[4]; uniform vec3 uHoleH[4]; uniform float uOut; uniform float uSize;
        attribute vec4 seed;
        varying vec3 vCol;
        float indoor(vec3 p) {
          float k = 0.0;
          for (int i = 0; i < 4; i++) {
            vec3 d = p - uHoleC[i].xyz;
            float c = cos(uHoleC[i].w), s = sin(uHoleC[i].w);
            vec3 l = abs(vec3(c * d.x - s * d.z, d.y, s * d.x + c * d.z));
            vec3 a = 1.0 - smoothstep(uHoleH[i] - 0.3, uHoleH[i], l);
            k = max(k, a.x * a.y * a.z);
          }
          return k;
        }
        void main() {
          const float B = 7.0;
          float ph = seed.w * 6.2831853;
          vec3 drift = vec3(sin(uTime * 0.13 + ph), 0.6 * sin(uTime * 0.07 + ph * 1.7), cos(uTime * 0.11 + ph * 2.3)) * 0.3
            + vec3(0.03, -0.012, 0.02) * uTime;
          vec3 p = uCam + mod(seed.xyz * B + drift - uCam, B) - B * 0.5;
          float lit = 0.0;
          vec4 sc = uShadowMatrix * vec4(p, 1.0);
          sc.xyz /= sc.w;
          if (uShadowOn > 0.5 && sc.x > 0.001 && sc.y > 0.001 && sc.x < 0.999 && sc.y < 0.999 && sc.z < 1.0) lit = texture(tShadow, vec3(sc.xy, sc.z - 0.0015));
          float amt = lit * mix(uOut, 1.0, indoor(p) * step(0.5, indoor(uCam)));
          vec4 mv = modelViewMatrix * vec4(p, 1.0);
          float dist = -mv.z;
          // they glint as they tumble
          float tw = 0.25 + 0.75 * pow(0.5 + 0.5 * sin(uTime * (1.1 + 2.0 * seed.w) + seed.x * 40.0), 4.0);
          vCol = uSunCol * amt * tw * 0.3 * smoothstep(0.3, 0.7, dist) * (1.0 - smoothstep(2.6, 3.4, dist));
          gl_Position = projectionMatrix * mv;
          gl_PointSize = dot(vCol, vec3(1.0)) > 1e-3 ? clamp(uSize / dist, 1.0, 4.0) : 0.0;
        }`,
      fragmentShader: /* glsl */`
        varying vec3 vCol;
        void main() { vec2 c = gl_PointCoord - 0.5; gl_FragColor = vec4(vCol * exp(-dot(c, c) * 12.0), 1.0); }`,
      uniforms: {
        uCam: { value: new THREE.Vector3() }, uTime: G.uTime, tShadow: G.uShadowMap, uShadowMatrix: G.uShadowMatrix, uShadowOn: G.uShadowOn,
        uSunCol: G.uSunCol, uHoleC: vu.uHoleC, uHoleH: vu.uHoleH, uOut: { value: 0.3 }, uSize: { value: 4 },
      },
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
    });
    this.motes = new THREE.Points(g, m);
    this.motes.frustumCulled = false;
    this.moteScene.add(this.motes);
  }

  /** the interior box (index into the mist holes) the camera stands in, or -1 */
  private cameraHole(): number {
    const u = this.mVol.uniforms, p = G.uCamPos.value;
    for (let i = 0; i < 4; i++) {
      const C = u.uHoleC.value[i] as THREE.Vector4, H = u.uHoleH.value[i] as THREE.Vector3;
      if (H.x <= 0) continue;
      const dx = p.x - C.x, dz = p.z - C.z, c = Math.cos(C.w), sn = Math.sin(C.w);
      if (Math.abs(c * dx - sn * dz) < H.x && Math.abs(p.y - C.y) < H.y && Math.abs(sn * dx + c * dz) < H.z) return i;
    }
    return -1;
  }

  /** refresh the building's own sun-depth map while the camera is indoors (every few frames); true when usable */
  private updateBuildingSun(world: THREE.Scene, hole: number): boolean {
    if (hole < 0 || G.uSunDir.value.y < 0.02) return false;
    if (this.frame - this.bldScanAt > 120 || hole !== this.bldScanHole) {
      this.bldScanAt = this.frame; this.bldScanHole = hole;
      for (const m of this.bldCast) m.layers.disable(7);
      this.bldCast.length = 0;
      const C = this.mVol.uniforms.uHoleC.value[hole] as THREE.Vector4, H = this.mVol.uniforms.uHoleH.value[hole] as THREE.Vector3;
      const c = Math.cos(C.w), s = Math.sin(C.w), sph = this.bldSph;
      world.traverse((o) => {
        const m = o as THREE.Mesh;
        if (!m.isMesh || !m.castShadow || !m.visible || (m as THREE.InstancedMesh).isInstancedMesh || (m as THREE.SkinnedMesh).isSkinnedMesh) return;
        if (!m.layers.isEnabled(4)) {
          // the building around this interior: small enough not to be terrain or a forest chunk, and touching the box
          const geo = m.geometry;
          if (!geo.boundingSphere) geo.computeBoundingSphere();
          sph.copy(geo.boundingSphere!).applyMatrix4(m.matrixWorld);
          if (sph.radius > 30) return;
          const dx = sph.center.x - C.x, dz = sph.center.z - C.z, r = sph.radius + 0.5;
          if (Math.abs(c * dx - s * dz) > H.x + r || Math.abs(s * dx + c * dz) > H.z + r || Math.abs(sph.center.y - C.y) > H.y + r) return;
        }
        this.bldCast.push(m);
      });
      for (const m of this.bldCast) m.layers.enable(7);
    }
    if (!this.bldCast.length) return false;
    if (!this.bldRT) {
      this.bldRT = new THREE.WebGLRenderTarget(512, 512, { depthBuffer: true });
      const dt = new THREE.DepthTexture(512, 512);
      dt.compareFunction = THREE.LessEqualCompare;
      dt.minFilter = dt.magFilter = THREE.LinearFilter;
      this.bldRT.depthTexture = dt;
    }
    if (hole === this.bldHole && this.frame - this.bldAt < 6) return true;
    this.bldHole = hole; this.bldAt = this.frame;
    const u = this.mVol.uniforms;
    const C = u.uHoleC.value[hole] as THREE.Vector4, H = u.uHoleH.value[hole] as THREE.Vector3;
    const R = Math.max(H.x, H.y, H.z) + 3;
    const cam = this.bldCam;
    cam.left = -R; cam.right = R; cam.top = R; cam.bottom = -R; cam.near = 0.5; cam.far = 120;
    cam.updateProjectionMatrix();
    cam.position.set(C.x, C.y, C.z).addScaledVector(G.uSunDir.value, 60);
    cam.lookAt(C.x, C.y, C.z);
    cam.updateMatrixWorld();
    cam.layers.set(7);
    const gl = this.gl;
    const sm = gl.shadowMap.needsUpdate, smAuto = gl.shadowMap.autoUpdate;
    gl.shadowMap.autoUpdate = false; gl.shadowMap.needsUpdate = false;
    const ov = world.overrideMaterial, bg = world.background;
    world.overrideMaterial = this.bldDepth; world.background = null;
    gl.setRenderTarget(this.bldRT);
    gl.clear(true, true, false);
    gl.render(world, cam);
    world.overrideMaterial = ov; world.background = bg;
    gl.shadowMap.autoUpdate = smAuto; gl.shadowMap.needsUpdate = sm;
    (u.uBldMatrix.value as THREE.Matrix4).copy(this.bldBias).multiply(cam.projectionMatrix).multiply(cam.matrixWorldInverse);
    u.tBld.value = this.bldRT.depthTexture;
    return true;
  }

  /** screen-space effect knobs driven by the game (0..1 each) */
  fx = { flash: 0, damage: 0, cold: 0, fade: 0 };

  /** true while the opt-in pixel-art look is on (quality.ts `look`), as of the last resize */
  get pixelArt(): boolean { return this.lookPixel; }
  private lookPixel = false;
  // r9-look: the v4 pixel presentation (the default): low internal resolution at an integer pixel size, nearest
  // upscale, the r8 light, then palette / dither / banding / ink outlines in the composite. FXAA and motion blur off.
  /** true while the v4 pixel presentation is on, as of the last resize */
  get pixelPresent(): boolean { return this.pix; }
  private pix = false;
  /** device pixels per art pixel (the pixel presentation) */
  pixSize = 3;
  /** the post knobs; lookdev can change them live (defaults: look.style) */
  pixelPost: PixelPost = look.ink ? { ...PIXEL_POST[look.style], ink: Math.max(PIXEL_POST[look.style].ink, 0.85), crease: Math.max(PIXEL_POST[look.style].crease, 0.45) } : { ...PIXEL_POST[look.style] };
  private palLut: THREE.Data3DTexture | null = null;

  /**
   * r13-look (FONTS): true while a document fills part of the view (a viewmodel mesh showing text, about 20 degrees or
   * more across: a paper slip, the notebook, the Book, the phone): the scene is drawn at native scale (Low draws at
   * 0.8 otherwise) and the blit copies the viewmodel's pixels 1:1, so the pixel type stays crisp on every preset
   */
  private viewText = false;
  /** r13-look v2: screen pixels per picture pixel in the full-resolution look (the painted look's art pixel), as of the last resize */
  private artK = 1;
  private vtV = new THREE.Vector3();
  private vtC = new THREE.Vector3();
  private watchViewText(view: THREE.Scene, viewCam: THREE.Camera): void {
    let big = 0;
    viewCam.getWorldPosition(this.vtC);
    view.traverseVisible((o) => {
      const mesh = o as THREE.Mesh;
      if (!mesh.isMesh || !mesh.geometry) return;
      const ms = Array.isArray(mesh.material) ? mesh.material : [mesh.material];
      if (!ms.some((m) => m && textTexture((m as THREE.MeshBasicMaterial).map))) return;
      const g = mesh.geometry;
      if (!g.boundingSphere) g.computeBoundingSphere();
      if (!g.boundingSphere) return;
      const r = g.boundingSphere.radius * mesh.matrixWorld.getMaxScaleOnAxis();
      const d = this.vtV.copy(g.boundingSphere.center).applyMatrix4(mesh.matrixWorld).distanceTo(this.vtC);
      big = Math.max(big, r / Math.max(d, 1e-3));
    });
    const up = this.viewText ? big > 0.12 : big > 0.18; // (hysteresis: no flip-flop while it is raised)
    if (up === this.viewText) return;
    this.viewText = up;
    if (!this.pix && !this.lookPixel && ((currentQuality().renderScale ?? 1) < 1 || this.artK > 1 || paintPixelSize(currentQuality().name, this.gl.domElement.height) > 1)) this.resize();
  }

  resize(): void {
    const c = this.gl.domElement;
    const W = Math.max(1, c.clientWidth || window.innerWidth), H = Math.max(1, c.clientHeight || window.innerHeight);
    const q = currentQuality();
    this.lookPixel = look.pixelArt;
    this.pix = !this.lookPixel && pixelPresentation();
    if (this.pix) {
      // r9-look: an integer number of device pixels per art pixel (about 400 art pixels tall, or the setting); the
      // target is rounded up and the blit crops the last partial pixel, so every art pixel is the same size
      const dpr = window.devicePixelRatio || 1;
      const bw = Math.max(1, Math.round(W * dpr)), bh = Math.max(1, Math.round(H * dpr));
      this.gl.setSize(bw, bh, false);
      this.pixel = pixelSizeFor(H); // (mirrors the setting: the pause card compares against it)
      this.pixSize = Math.max(1, Math.round(this.pixel * dpr));
      this.w = Math.max(64, Math.ceil(bw / this.pixSize));
      this.h = Math.max(64, Math.ceil(bh / this.pixSize));
    } else if (this.lookPixel) {
      // the old look: a low internal resolution, nearest-neighbour upscaled (pixel = the player's pixel size)
      const px = Math.max(1, Math.round(this.pixel));
      this.gl.setSize(W, H, false);
      this.w = Math.max(64, Math.round(W / px));
      this.h = Math.max(64, Math.round(H / px));
    } else {
      // full resolution (HiDPI up to the preset's cap), the preset's render scale, FXAA on the way to the screen
      // (r10-look, as GG pixelRatioFor: devicePixelRatio-aware, capped by maxDpr and by the preset's most pixels)
      let dpr = Math.min(window.devicePixelRatio || 1, q.maxDpr ?? 1);
      if (q.maxPx && W * H * dpr * dpr > q.maxPx) dpr = Math.sqrt(q.maxPx / Math.max(1, W * H));
      const bw = Math.max(1, Math.round(W * dpr)), bh = Math.max(1, Math.round(H * dpr));
      this.gl.setSize(bw, bh, false);
      // r13-look (FONTS): native while a document is up in the hands (its pixel type is drawn 1:1, see viewText)
      // r13-look v2: the painted look's art pixel (paintPixelSize): the picture drawn k times smaller, rounded up,
      // and blown up nearest in whole screen pixels by the blit (it crops the last partial pixel)
      this.artK = this.viewText ? 1 : paintPixelSize(q.name, bh);
      const sc = this.viewText || this.artK > 1 ? 1 : Math.max(0.5, Math.min(1, q.renderScale ?? 1));
      this.w = Math.max(64, this.artK > 1 ? Math.ceil(bw / this.artK) : Math.round(bw * sc));
      this.h = Math.max(64, this.artK > 1 ? Math.ceil(bh / this.artK) : Math.round(bh * sc));
    }
    const filt = this.lookPixel || this.pix ? THREE.NearestFilter : THREE.LinearFilter;
    // the page's stylesheet asks for pixelated scaling (the old look); the full-resolution look scales smoothly
    c.style.imageRendering = this.lookPixel || this.pix ? 'pixelated' : 'auto';
    for (const t of [this.rt, this.ldr, this.volRT, this.qA, this.qB, this.eA, this.eB, this.sA, this.sB, this.shaftRT]) t?.dispose();
    const depth = new THREE.DepthTexture(this.w, this.h);
    depth.type = THREE.UnsignedIntType;
    // r10-look: MSAA (GG High / Ultra): the scene and the viewmodel go into a multisampled HDR target, resolved (colour
    // and depth) after each draw; the post chain reads the resolved textures. Not in the pixel looks. '?msaa=N' overrides.
    let ms = this.lookPixel || this.pix ? 0 : (q.msaa ?? 0);
    try { const u = new URLSearchParams(location.search).get('msaa'); if (u !== null) ms = Number(u) || 0; } catch { /* no location */ }
    this.msaa = Math.max(0, Math.min(ms, this.gl.capabilities.maxSamples || 0));
    this.rt = new THREE.WebGLRenderTarget(this.w, this.h, {
      type: THREE.HalfFloatType, minFilter: filt, magFilter: filt, depthTexture: depth, samples: this.msaa,
    });
    this.ldr = new THREE.WebGLRenderTarget(this.w, this.h, { minFilter: filt, magFilter: filt, depthBuffer: false });
    const mk = (w: number, h: number, near = false) => new THREE.WebGLRenderTarget(Math.max(8, w), Math.max(8, h), {
      type: THREE.HalfFloatType, minFilter: near ? THREE.NearestFilter : THREE.LinearFilter, magFilter: near ? THREE.NearestFilter : THREE.LinearFilter, depthBuffer: false,
    });
    // (r9-look: the pixel presentation marches the atmosphere at the full art resolution: no half-res blocks)
    this.volRT = this.pix ? mk(this.w, this.h, true) : mk(this.w >> 1, this.h >> 1, true);
    this.aoRT?.dispose(); this.aoRT2?.dispose();
    // (the pixel presentation: occlusion at the full art resolution, it is small; no half-res blocks crawling)
    // (r10-look: the preset's aoScale, GG: half on High, full on Ultra)
    const ak = this.pix ? 1 : Math.max(0.25, Math.min(1, q.aoScale ?? 0.5));
    const aw = Math.round(this.w * ak), ah = Math.round(this.h * ak);
    this.aoRT = mk(aw, ah, true); this.aoRT2 = mk(aw, ah, true);
    this.qA = mk(this.w >> 2, this.h >> 2); this.qB = mk(this.w >> 2, this.h >> 2);
    this.eA = mk(this.w >> 3, this.h >> 3); this.eB = mk(this.w >> 3, this.h >> 3);
    this.sA = mk(this.w >> 4, this.h >> 4); this.sB = mk(this.w >> 4, this.h >> 4);
    this.shaftRT = mk(this.w >> 2, this.h >> 2);
    this.velRT?.dispose();
    this.velRT = new THREE.WebGLRenderTarget(this.w, this.h, {
      type: THREE.HalfFloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, depthBuffer: true, samples: 0,
    });
    this.hasPrev = false;
  }

  /** objects whose own motion blurs (drawn into the velocity pass); the vehicles and the first-person body are
   *  found automatically */
  trackMotion(obj: THREE.Object3D): void { this.tracked.add(obj); }

  get internalSize(): [number, number] { return [this.w, this.h]; }

  /** debug: the adapted mean luminance (linear, before exposure); reads the GPU back, so not for every frame */
  debugLum(): number {
    const b = new Uint16Array(4);
    this.gl.readRenderTargetPixels(this.lumA, 0, 0, 1, 1, b);
    return Math.pow(2, THREE.DataUtils.fromHalfFloat(b[0]));
  }

  private pass(mat: THREE.ShaderMaterial, target: THREE.WebGLRenderTarget | null): void {
    this.quad.material = mat;
    this.gl.setRenderTarget(target);
    this.gl.render(this.scene, this.cam);
  }

  private blur(src: THREE.WebGLRenderTarget, tmp: THREE.WebGLRenderTarget, dst: THREE.WebGLRenderTarget): void {
    this.mBlur.uniforms.tSrc.value = src.texture; this.mBlur.uniforms.uDir.value.set(1 / tmp.width, 0);
    this.pass(this.mBlur, tmp);
    this.mBlur.uniforms.tSrc.value = tmp.texture; this.mBlur.uniforms.uDir.value.set(0, 1 / tmp.height);
    this.pass(this.mBlur, dst);
  }

  /**
   * the interior cells (Place.interior: world AABBs tiling each building's rotated floor rectangle) as at most four
   * oriented boxes for the mist mask, one per building: cells within 30 m of each other belong together; the box
   * turns with the rotation that wraps the cell centres tightest, snapped to the building's own rotation.y (its group
   * among the world's children) when that fits as well; it reaches half a cell past the outer centres
   */
  private updateHoles(world?: THREE.Scene): void {
    const boxes = this.mistHoles ?? ((globalThis as unknown as { __game?: { interiors?: THREE.Box3[] } }).__game?.interiors ?? null);
    if (!boxes || boxes.length === this.holeCount) return;
    this.holeCount = boxes.length;
    const cl: { box: THREE.Box3; cells: THREE.Box3[] }[] = [];
    const c = new THREE.Vector3(), cc = new THREE.Vector3();
    for (const b of boxes) {
      b.getCenter(c);
      let hit = cl.find((k) => k.box.getCenter(cc).distanceTo(c) < 30);
      if (!hit && cl.length < 4) { cl.push({ box: b.clone(), cells: [b] }); continue; }
      hit ??= cl[cl.length - 1];
      hit.box.union(b); hit.cells.push(b);
    }
    const u = this.mVol.uniforms;
    for (let i = 0; i < 4; i++) {
      const C = u.uHoleC.value[i] as THREE.Vector4, H = u.uHoleH.value[i] as THREE.Vector3;
      const k = cl[i];
      if (!k) { C.set(1e6, 1e6, 1e6, 0); H.set(-1, -1, -1); continue; }
      const pts = k.cells.map((b) => b.getCenter(new THREE.Vector3()));
      const extent = (r: number) => {
        const cs = Math.cos(r), sn = Math.sin(r);
        let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
        for (const p of pts) { const lx = cs * p.x - sn * p.z, lz = sn * p.x + cs * p.z; x0 = Math.min(x0, lx); x1 = Math.max(x1, lx); z0 = Math.min(z0, lz); z1 = Math.max(z1, lz); }
        return { x0, x1, z0, z1, area: (x1 - x0 + 0.5) * (z1 - z0 + 0.5) };
      };
      // the turn that wraps the cell centres tightest (1 degree steps) ...
      let rot = 0, ba = 1e18;
      for (let a = 0; a < 90; a++) { const r = THREE.MathUtils.degToRad(a), e = extent(r); if (e.area < ba) { ba = e.area; rot = r; } }
      // ... replaced by the building's exact turn: a world child (the place's group) with its origin in the cluster
      // whose rotation wraps the cells as tightly (the forest / terrain groups at the origin do not)
      k.box.getCenter(c);
      let best = 1e9;
      if (world) for (const o of world.children) {
        if (!(o as THREE.Group).isGroup || Math.abs(o.rotation.x) > 1e-3 || Math.abs(o.rotation.z) > 1e-3) continue;
        const p = o.position;
        if (p.x < k.box.min.x || p.x > k.box.max.x || p.z < k.box.min.z || p.z > k.box.max.z) continue;
        const d = Math.hypot(p.x - c.x, p.z - c.z);
        if (d < best && extent(o.rotation.y).area <= ba * 1.03) { best = d; rot = o.rotation.y; }
      }
      const r = rot;
      if (pts.length === 1) {
        // a single exact box (axis-aligned placements)
        const b = k.cells[0];
        b.getCenter(c);
        C.set(c.x, c.y, c.z, 0); H.set((b.max.x - b.min.x) / 2, (b.max.y - b.min.y) / 2, (b.max.z - b.min.z) / 2);
        continue;
      }
      const e = extent(r);
      // the cell spacing along each local axis: the smallest gap between distinct projected centres
      const gap = (vals: number[]) => { vals.sort((a, b) => a - b); let g = 1e9; for (let j = 1; j < vals.length; j++) { const d = vals[j] - vals[j - 1]; if (d > 0.02) g = Math.min(g, d); } return g < 1e8 ? g : 0.5; };
      const cs = Math.cos(r), sn = Math.sin(r);
      const gx = gap(pts.map((p) => cs * p.x - sn * p.z)), gz = gap(pts.map((p) => sn * p.x + cs * p.z));
      const lx = (e.x0 + e.x1) / 2, lz = (e.z0 + e.z1) / 2;
      // back to world: the inverse of (lx, lz) = R(p)
      const wx = cs * lx + sn * lz, wz = -sn * lx + cs * lz;
      C.set(wx, (k.box.min.y + k.box.max.y) / 2, wz, r);
      H.set((e.x1 - e.x0 + gx) / 2, (k.box.max.y - k.box.min.y) / 2, (e.z1 - e.z0 + gz) / 2);
    }
  }

  /** every point / spot light under the world (cheap: every 45 frames) */
  private scanLights(world: THREE.Scene): void {
    if (this.frame < this.lightScanAt) return;
    this.lightScanAt = this.frame + 45;
    this.lights.length = 0; this.lamps.length = 0;
    world.traverse((o) => {
      if ((o as THREE.PointLight).isPointLight) { this.lights.push(o as THREE.PointLight); this.lamps.push(o as THREE.PointLight); }
      else if ((o as THREE.SpotLight).isSpotLight) this.lamps.push(o as THREE.SpotLight);
    });
  }

  private static shown(o: THREE.Object3D): boolean {
    for (let p: THREE.Object3D | null = o; p; p = p.parent) if (!p.visible) return false;
    return true;
  }

  /** the brightest point lights near the camera (lanterns, windows, fires) for the air halos */
  private pickLights(camera: THREE.PerspectiveCamera): number {
    const cp = camera.position;
    const L = this.lightPickL, S = this.lightPickS, O = this.lightOrder;
    L.length = 0; S.length = 0; O.length = 0;
    for (const l of this.lights) {
      if (l.intensity < 0.05 || !l.parent || !Renderer.shown(l)) continue;
      l.getWorldPosition(this.v3);
      const d = this.v3.distanceTo(cp);
      if (d > 90) continue;
      O.push(L.length); L.push(l); S.push(l.intensity / (1 + d * d * 0.02));
    }
    O.sort((a, b) => S[b] - S[a]);
    const n = Math.min(MAX_LIGHTS, O.length);
    const u = this.mVol.uniforms;
    for (let i = 0; i < n; i++) {
      const l = L[O[i]];
      l.getWorldPosition(this.v3);
      const range = l.distance > 0 ? Math.min(l.distance, 14) : 10;
      (u.uL.value[i] as THREE.Vector4).set(this.v3.x, this.v3.y, this.v3.z, range);
      (u.uLC.value[i] as THREE.Vector4).set(l.color.r * l.intensity, l.color.g * l.intensity, l.color.b * l.intensity, 0);
      // screen position + view depth for the occlusion test
      this.v3b.copy(this.v3).applyMatrix4(camera.matrixWorldInverse);
      const vz = -this.v3b.z;
      this.v3b.copy(this.v3).project(camera);
      const on = vz > 0.1 && Math.abs(this.v3b.x) < 1 && Math.abs(this.v3b.y) < 1 ? 1 : 0;
      (u.uLS.value[i] as THREE.Vector4).set(this.v3b.x * 0.5 + 0.5, this.v3b.y * 0.5 + 0.5, vz, on);
    }
    return n;
  }

  /**
   * Lamp shadows on a budget. Moving spot lights (flashlight, headlights) refresh every shadow frame while lit, fixed
   * ones every 6th; point-light cubes (six passes each) refresh round robin, stalest first, at `lampCubesPerFrame` cubes
   * per frame within `lampShadowDist` (every ~10 s beyond it): a lantern's shadows rarely move. Dark lamps keep their
   * last map. castShadow itself never changes here (no shader recompiles).
   */
  private scheduleLamps(camera: THREE.PerspectiveCamera): void {
    const q = currentQuality();
    const cp = camera.position;
    const cand = this.lampCand; cand.length = 0;
    // only frames that render shadow maps at all (the game refreshes them every q.shadowEvery frames) hand out work
    const sm = this.gl.shadowMap;
    const shadowFrame = sm.enabled && (sm.autoUpdate || sm.needsUpdate);
    this.lampBudget = Math.min(this.lampBudget + q.lampCubesPerFrame, 2);
    for (const l of this.lamps) {
      if (!l.castShadow || !l.parent) continue;
      const sh = l.shadow;
      sh.autoUpdate = false;
      if (!shadowFrame) { sh.needsUpdate = false; continue; }
      const lit = l.intensity > 0.02 && Renderer.shown(l);
      if (!lit) { sh.needsUpdate = false; continue; }
      l.getWorldPosition(this.v3);
      const d = this.v3.distanceTo(cp);
      if ((l as THREE.SpotLight).isSpotLight) {
        // the forest's shadow proxies (layer 1) also fall in the flashlight / headlights, like the sun's
        if (sh.camera.layers.isEnabled(0)) sh.camera.layers.enable(1);
        if (d > Math.max(45, q.lampShadowDist * 2) && this.lampAge.has(l)) { sh.needsUpdate = false; continue; }
        // moving spots (the flashlight, headlights) every shadow frame, fixed ones (the cabin's spill) every 6th
        const sp = l as THREE.SpotLight;
        sp.target.getWorldPosition(this.v3b);
        let mem = this.lampPos.get(l);
        if (!mem) { mem = [new THREE.Vector3(1e9, 0, 0), new THREE.Vector3()]; this.lampPos.set(l, mem); }
        const moved = mem[0].distanceToSquared(this.v3) > 1e-4 || mem[1].distanceToSquared(this.v3b) > 1e-4;
        mem[0].copy(this.v3); mem[1].copy(this.v3b);
        const age = this.frame - (this.lampAge.get(l) ?? -1e6);
        sh.needsUpdate = moved || age >= 6;
        if (sh.needsUpdate) this.lampAge.set(l, this.frame);
        continue;
      }
      sh.needsUpdate = false;
      // a lamp whose cube was never drawn would light nothing (an empty shadow map reads as fully shadowed): every
      // lit lamp within sight gets its first cube; past lampShadowDist it is only refreshed now and then
      if (d > 90) continue;
      const age = this.frame - (this.lampAge.get(l) ?? -1e6);
      if (d > q.lampShadowDist && age < 600) continue;
      cand.push(l as THREE.PointLight);
    }
    if (!shadowFrame) return;
    if (!cand.length) { this.lampBudget = 0; return; }
    while (this.lampBudget >= 1 && cand.length) {
      // stalest first (never rendered = most stale), nearer wins ties
      let bi = 0, bs = -1e9;
      for (let i = 0; i < cand.length; i++) {
        const age = this.frame - (this.lampAge.get(cand[i]) ?? -1e6);
        cand[i].getWorldPosition(this.v3);
        const sc = age - this.v3.distanceTo(cp) * 0.5;
        if (sc > bs) { bs = sc; bi = i; }
      }
      const l = cand[bi];
      l.shadow.needsUpdate = true;
      this.lampAge.set(l, this.frame);
      cand.splice(bi, 1);
      this.lampBudget -= 1;
    }
  }

  /** the vehicles (game.jeep / truck / trailer / vehicle .root) and the first-person body (it turns with the camera,
   *  so it must not smear like the world) join the velocity pass on their own */
  private autoTrack(world: THREE.Scene): void {
    const g = (globalThis as unknown as { __game?: Record<string, { root?: THREE.Object3D } | null | undefined> }).__game;
    const add = (o: THREE.Object3D | undefined | null) => { if (o && o.isObject3D && !this.autoTracked.has(o)) { this.autoTracked.add(o); this.trackMotion(o); } };
    if (g) for (const k of ['jeep', 'truck', 'trailer', 'vehicle']) add(g[k]?.root);
    for (const c of world.children) if (c.name === 'fp-body') add(c);
  }

  /** per-object velocity of the tracked movers near the camera (rigid motion; skinned meshes use their pose). Drawn
   *  as a stand-in scene that lists the tracked roots (their parents are untouched; matrices are already current from
   *  the main render), so the pass costs only their draws */
  private velocityPass(world: THREE.Scene, camera: THREE.PerspectiveCamera): boolean {
    if (this.frame % 60 === 1) this.autoTrack(world);
    const roots = this.velScene.children;
    roots.length = 0;
    for (const o of this.tracked) {
      if (!o.parent || !Renderer.shown(o)) continue;
      o.getWorldPosition(this.v3);
      if (this.v3.distanceToSquared(camera.position) < 120 * 120) roots.push(o);
    }
    if (!roots.length) return false;
    const vc = this.velCam;
    vc.projectionMatrix.copy(camera.projectionMatrix); vc.projectionMatrixInverse.copy(camera.projectionMatrixInverse);
    vc.matrixWorld.copy(camera.matrixWorld); vc.matrixWorldInverse.copy(camera.matrixWorldInverse);
    this.mVel.uniforms.uPrevVP.value.copy(this.hasPrev ? this.prevVP : this.curVP);
    const gl = this.gl;
    const sm = gl.shadowMap.needsUpdate, smAuto = gl.shadowMap.autoUpdate;
    gl.shadowMap.autoUpdate = false; gl.shadowMap.needsUpdate = false;
    this.velSeen.length = 0;
    gl.setRenderTarget(this.velRT);
    gl.setClearColor(0x000000, 0);
    gl.clear(true, true, false);
    gl.render(this.velScene, vc);
    gl.shadowMap.autoUpdate = smAuto; gl.shadowMap.needsUpdate = sm;
    roots.length = 0;
    // remember this frame's transforms for the next
    for (const o of this.velSeen) {
      let m = this.prevModel.get(o);
      if (!m) { m = new THREE.Matrix4(); this.prevModel.set(o, m); }
      m.copy(o.matrixWorld);
    }
    return true;
  }

  /**
   * sky image-based lighting: the sky probe (with the lit ground below the horizon) prefiltered into a PMREM and set
   * as the world's environment, so every standard material gets the real sky's soft light and reflections. Rebuilt
   * when the sun has moved a little or every few seconds (the clouds drift); not in the pixel-art look
   */
  private updateEnvironment(world: THREE.Scene): void {
    if (this.lookPixel || this.envIntensity <= 0) { if (world.environment === this.envRT?.texture) world.environment = null; return; }
    const moved = this.envSun.distanceToSquared(this.sunDir) > 0.0004;
    if (this.envRT && !moved && this.frame - this.envAt < 240) { world.environment = this.envRT.texture; world.environmentIntensity = this.envIntensity; return; }
    this.envAt = this.frame; this.envSun.copy(this.sunDir);
    if (!this.pmrem) { this.pmrem = new THREE.PMREMGenerator(this.gl); }
    // the bounce from below: the forest floor lit by the sun and the sky
    const gc = this.mProbe.uniforms.uGroundCol.value as THREE.Color;
    gc.copy(G.uSunCol.value).multiplyScalar(Math.max(0, G.uSunDir.value.y) * 0.05);
    this.v3c.copy(G.uSkyHor.value).multiplyScalar(0.06);
    gc.add(this.v3c);
    gc.r *= 0.9; gc.g *= 0.85; gc.b *= 0.6;
    this.pass(this.mProbe, this.probe);
    this.probe.texture.mapping = THREE.EquirectangularReflectionMapping;
    const prevTarget = this.gl.getRenderTarget();
    this.envRT = this.pmrem.fromEquirectangular(this.probe.texture, this.envRT as THREE.WebGLCubeRenderTarget | null) as unknown as THREE.WebGLRenderTarget;
    this.gl.setRenderTarget(prevTarget);
    world.environment = this.envRT.texture;
    world.environmentIntensity = this.envIntensity;
  }
  private v3c = new THREE.Color();

  /** set the world's sky environment now (before a shader precompile, so materials compile with it once) */
  primeEnvironment(world: THREE.Scene): void {
    this.pass(this.mProbe, this.probe);
    this.envAt = -1e9;
    this.updateEnvironment(world);
  }

  render(world: THREE.Scene, camera: THREE.PerspectiveCamera, view?: THREE.Scene, viewCam?: THREE.Camera): void {
    // r9-look: pixel-stable view (the pixel presentation): while drawing, the camera's yaw and pitch snap to whole art
    // pixels, so a slow pan moves the picture by whole pixels instead of crawling through every texel; restored after
    // (the game, the UI projections and the next frame see the true orientation)
    if (!this.pix || !this.pixelSnap) { this.draw(world, camera, view, viewCam); return; }
    this.snapQ.copy(camera.quaternion);
    this.snapE.setFromQuaternion(camera.quaternion, 'YXZ');
    const step = THREE.MathUtils.degToRad(camera.fov) / this.h;
    this.snapE.x = Math.round(this.snapE.x / step) * step;
    this.snapE.y = Math.round(this.snapE.y / step) * step;
    camera.quaternion.setFromEuler(this.snapE);
    camera.updateMatrixWorld(true);
    try { this.draw(world, camera, view, viewCam); } finally {
      camera.quaternion.copy(this.snapQ);
      camera.updateMatrixWorld(true);
      camera.matrixWorldInverse.copy(camera.matrixWorld).invert();
    }
  }
  /** r13-look: the texture paint's time budget per frame (ms) after the first frames; paintAll: no budget */
  paintBudget = 10;
  paintAll = false;
  /** r9-look: snap the view to whole art pixels while drawing (pixel presentation only) */
  pixelSnap = true;
  private snapQ = new THREE.Quaternion();
  private snapE = new THREE.Euler(0, 0, 0, 'YXZ');

  private draw(world: THREE.Scene, camera: THREE.PerspectiveCamera, view?: THREE.Scene, viewCam?: THREE.Camera): void {
    const gl = this.gl;
    this.frame++;
    // newly added objects (places, props, creatures streaming in) get the matte shading model
    this.matte.watch(world); if (view) this.matte.watch(view, true);
    if (view && viewCam && (this.frame & 7) === 0) this.watchViewText(view, viewCam); // r13-look (FONTS)
    const qn = currentQuality().name;
    const aniso = Math.min(this.lookPixel ? 8 : qn === 'low' ? 4 : qn === 'medium' ? 8 : 16, this.gl.capabilities.getMaxAnisotropy());
    this.anisoLevel = aniso; // r10-look: every mipmapped texture (installAniso)
    setShadowTaps(currentQuality().shadowTaps ?? 12); // r10-look: the GG soft-shadow kernel's taps for new shaders
    setCrunchAnisotropy(aniso);
    this.matte.flush(this.frame, aniso);
    // textures handed to the texture crunch whose images arrived since: downsampled before their first upload
    crunchFlush();
    // r13-look: textures queued by the matte pass painted before their first upload (all of them on the first frames
    // and while a place streams in behind the loading screen, then a frame budget)
    paintFlush(this.frame <= 3 || this.paintAll ? Infinity : this.paintBudget);
    // ... and screen-size culling (world only: the viewmodel sits at the view camera's origin)
    this.culler.watch(world); this.culler.flush(this.frame);
    // (the full-resolution look culls by the angular size of the old half-resolution picture, at most 400 rows, so
    // drawing at native resolution does not bring back the sub-pixel clutter and its draw calls)
    const cullRows = this.lookPixel ? this.h : Math.min(this.h * 0.5, 400);
    setCullFocal(this.cullFocal > 0 ? this.cullFocal : (cullRows * 0.5) / Math.tan(THREE.MathUtils.degToRad(camera.fov) * 0.5));
    // exp2 fog: transmittance exp(-(d * density)^2) < 0.8 % past 2.2 / density
    const fog = world.fog as THREE.FogExp2 | null;
    setFogCull(fog && (fog as THREE.FogExp2).isFogExp2 && fog.density > 1e-4 ? 2.2 / fog.density : 1e9);
    camera.updateMatrixWorld();
    G.uCamPos.value.setFromMatrixPosition(camera.matrixWorld);
    // r10-look: the sun's shadow box leans toward where you look (sky.ts, next frame: GG fitSunShadow)
    camera.getWorldDirection(SHADOW_LEAN); SHADOW_LEAN.y = 0;
    if (SHADOW_LEAN.lengthSq() > 1e-6) SHADOW_LEAN.normalize();
    // sky probe first: the lake and wet ground read it this frame
    this.pass(this.mProbe, this.probe);
    G.uSkyProbe.value = this.probe.texture;

    const q = currentQuality();
    this.updateEnvironment(world);
    this.scanLights(world);
    this.scheduleLamps(camera);

    this.curVP.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    setMainView(this.curVP);
    gl.setRenderTarget(this.rt);
    gl.setClearColor(this.fogColor, 1);
    gl.clear(true, true, false);
    // full-resolution look: the materials draw without fog (a uniform, no recompile) and the composite's height
    // fog takes over with the same density, so the fog culling above is unchanged
    const postFog = !this.lookPixel && fog && (fog as THREE.FogExp2).isFogExp2 ? fog.density : 0;
    if (postFog > 0) fog!.density = 0;
    gl.render(world, camera);
    if (postFog > 0) fog!.density = postFog;
    // dust motes in the sunlight (not on Low, not at night: the moon's light is too dim to catch them)
    if (this.motes && !this.lookPixel && q.name !== 'low' && G.uSunDir.value.y > 0.02 && G.uShadowMap.value) {
      const mu = (this.motes.material as THREE.ShaderMaterial).uniforms;
      G.uShadowOn.value = gl.shadowMap.enabled ? 1 : 0;
      mu.uCam.value.copy(G.uCamPos.value);
      mu.uOut.value = this.motesOutdoor * (1 - THREE.MathUtils.smoothstep(G.uSunDir.value.y, 0.15, 0.5) * 0.6);
      mu.uSize.value = (this.h * 0.5) / Math.tan(THREE.MathUtils.degToRad(camera.fov) * 0.5) * 0.012;
      this.motes.geometry.setDrawRange(0, q.name === 'medium' ? 320 : 640);
      gl.render(this.moteScene, camera);
    }
    if (view && viewCam) {
      // the viewmodel's depth squashed in front of the world's (the world's depth survives for the post chain)
      const vc = viewCam as THREE.PerspectiveCamera;
      this.vmProj.copy(vc.projectionMatrix);
      vc.projectionMatrix.premultiply(this.vmSquash);
      gl.render(view, viewCam);
      vc.projectionMatrix.copy(this.vmProj);
    }
    const g = this.grade;

    // motion blur: this frame's view-projection (above), the frame time, cuts (teleports, cutscene jumps) reset it
    const now = performance.now();
    const dt = this.fixedDt > 0 ? this.fixedDt : THREE.MathUtils.clamp((now - (this.lastT || now - 16.7)) / 1000, 1 / 240, 1 / 12);
    this.lastT = now;
    camera.getWorldDirection(this.v3b);
    if (this.hasPrev && (camera.position.distanceTo(this.prevCamPos) > 4 || this.v3b.dot(this.prevCamDir) < 0.6)) this.hasPrev = false;
    const mbOn = !this.pix && motionBlur.on && motionBlur.strength > 0.01; // r9-look: no motion blur in pixel art
    const velOn = mbOn && this.velocityPass(world, camera);

    // ambient occlusion (full-resolution look)
    const aoAmt = Math.min(this.ao, q.ao ?? this.ao);
    const aoOn = !this.lookPixel && aoAmt > 0;
    if (aoOn) {
      const su = this.mSSAO.uniforms;
      su.tDepth.value = this.rt.depthTexture;
      su.uProj.value.copy(camera.projectionMatrix); su.uInvProj.value.copy(camera.projectionMatrixInverse);
      su.uRes.value.set(this.aoRT.width, this.aoRT.height);
      su.uDepthRes.value.set(this.w, this.h); // r10-look: GTAO
      su.uDirs.value = this.pix ? 2 : Math.max(1, Math.min(4, q.aoDirs || 2));
      this.pass(this.mSSAO, this.aoRT);
      this.mAOBlur.uniforms.tSrc.value = this.aoRT.texture;
      this.mAOBlur.uniforms.uTexel.value.set(1 / this.aoRT.width, 1 / this.aoRT.height);
      this.pass(this.mAOBlur, this.aoRT2);
    }

    // eye adaptation (full-resolution look only): measure, then blend toward it (a cut or a fresh start snaps)
    const adaptOn = !this.lookPixel && this.adapt > 0;
    if (adaptOn) {
      this.mLum.uniforms.tColor.value = this.rt.texture; this.mLum.uniforms.tDepth.value = this.rt.depthTexture;
      this.pass(this.mLum, this.lumNow);
      const au = this.mAdapt.uniforms;
      au.tPrev.value = this.lumA.texture; au.tNow.value = this.lumNow.texture;
      au.uRate.value = this.lumFresh || !this.hasPrev ? 1 : 1 - Math.exp(-dt * this.adaptSpeed);
      this.pass(this.mAdapt, this.lumB);
      const t = this.lumA; this.lumA = this.lumB; this.lumB = t;
      this.lumFresh = false;
    }

    // sun on screen
    const sp = this.v3.copy(this.sunDir).multiplyScalar(1000).add(camera.position).project(camera);
    const sunUv = this.sunUv.set(sp.x * 0.5 + 0.5, sp.y * 0.5 + 0.5);
    const facing = camera.getWorldDirection(this.v3b).dot(this.sunDir);
    const vis = THREE.MathUtils.smoothstep(facing, 0.0, 0.5) * THREE.MathUtils.smoothstep(this.sunDir.y, -0.05, 0.08);

    // atmosphere
    const volOn = this.atmosphere;
    const camHole = this.cameraHole();
    if (volOn) {
      const u = this.mVol.uniforms;
      u.tDepth.value = this.rt.depthTexture;
      u.uShadowOn.value = gl.shadowMap.enabled && G.uShadowMap.value ? 1 : 0;
      G.uShadowOn.value = u.uShadowOn.value;
      u.uMist.value = G.uMistMap.value ? G.uMist.value : 0;
      u.uInvProj.value.copy(camera.projectionMatrixInverse); u.uCamWorld.value.copy(camera.matrixWorld);
      u.uCamPos.value.setFromMatrixPosition(camera.matrixWorld);
      u.uNear.value = camera.near; u.uFar.value = camera.far;
      (u.uAmb.value as THREE.Color).copy(G.uFogCol.value).lerp(G.uSkyHor.value, 0.4).multiplyScalar(0.9);
      u.uAir.value = g.air;
      u.uRes.value.set(this.volRT.width, this.volRT.height);
      u.uNL.value = this.pickLights(camera);
      // (cheap: it re-reads the interiors only when their count changes, so a place streamed in is known at once)
      if (this.frame % 10 === 1) this.updateHoles(world);
      // march steps scale with the preset (the jittered start hides the banding)
      u.uSteps.value = Math.max(4, Math.min(32, q.atmoSteps | 0));
      u.uStable.value = this.pix ? 1 : 0; // r9-look: no frame-to-frame noise in the march (it crawls at low resolution)
      u.uBldOn.value = q.name !== 'low' && !this.lookPixel && this.updateBuildingSun(world, camHole) ? 1 : 0;
      this.pass(this.mVol, this.volRT);
    }

    // shafts
    if (g.shafts > 0 && vis > 0.001) {
      this.mMask.uniforms.tColor.value = this.rt.texture;
      this.mMask.uniforms.tDepth.value = this.rt.depthTexture;
      this.mMask.uniforms.uSunUv.value.copy(sunUv);
      this.mMask.uniforms.uSunVis.value = vis;
      this.pass(this.mMask, this.qA);
      this.mRadial.uniforms.uSunUv.value.copy(sunUv);
      this.mRadial.uniforms.tSrc.value = this.qA.texture; this.mRadial.uniforms.uStep.value = 1.0;
      this.pass(this.mRadial, this.qB);
      this.mRadial.uniforms.tSrc.value = this.qB.texture; this.mRadial.uniforms.uStep.value = 0.35;
      this.pass(this.mRadial, this.shaftRT);
    } else {
      gl.setRenderTarget(this.shaftRT); gl.setClearColor(0x000000, 1); gl.clear(true, false, false);
    }

    // bloom: threshold follows the exposure, so a lantern blooms the same at noon and at night
    this.mBright.uniforms.tSrc.value = this.rt.texture;
    // r10-look (GG): only real highlights bloom, and lightly: by day the threshold sits above a sunlit pale wall (no
    // glow haze over the lit ground), lower at night for the lamps and windows against the dark; the source is capped
    // a little over the threshold (GG: + 1.2) so the sun's disc or a glint never balloons into a white halo
    const thr = (this.pix ? 1.05 : 2.0 - 0.8 * G.uDarkness.value) / Math.max(0.5, g.exposure);
    this.mBright.uniforms.uThresh.value = thr;
    // r9-look: indoors a lamp's bloom source is capped low (a warm bulb in a shade, not a white blob)
    const indoorCam = camHole >= 0;
    this.mBright.uniforms.uClamp.value = indoorCam ? 2.2 / Math.max(0.5, g.exposure) : this.pix ? 60 : thr + 1.5 / Math.max(0.5, g.exposure);
    this.mBright.uniforms.uTexel.value.set(1 / this.w, 1 / this.h);
    this.pass(this.mBright, this.qA);
    this.blur(this.qA, this.qB, this.qA);
    this.mBlur.uniforms.tSrc.value = this.qA.texture; this.mBlur.uniforms.uDir.value.set(1 / this.eA.width, 0);
    this.pass(this.mBlur, this.eB);
    this.mBlur.uniforms.tSrc.value = this.eB.texture; this.mBlur.uniforms.uDir.value.set(0, 1 / this.eA.height);
    this.pass(this.mBlur, this.eA);
    this.mBlur.uniforms.tSrc.value = this.eA.texture; this.mBlur.uniforms.uDir.value.set(1 / this.sA.width, 0);
    this.pass(this.mBlur, this.sB);
    this.mBlur.uniforms.tSrc.value = this.sB.texture; this.mBlur.uniforms.uDir.value.set(0, 1 / this.sA.height);
    this.pass(this.mBlur, this.sA);

    const u = this.mComp.uniforms;
    u.tColor.value = this.rt.texture; u.tDepth.value = this.rt.depthTexture;
    u.tShaft.value = this.shaftRT.texture; u.tBloom.value = this.qA.texture; u.tBloom2.value = this.eA.texture; u.tBloom3.value = this.sA.texture;
    u.tVol.value = this.volRT.texture; u.uVolOn.value = volOn ? 1 : 0; u.tProbe.value = this.probe.texture;
    u.uRes.value.set(this.w, this.h); u.uFrame.value = this.frame % 1000;
    u.uInvProj.value.copy(camera.projectionMatrixInverse); u.uCamWorld.value.copy(camera.matrixWorld);
    u.uViewProj.value.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    u.uCamPos.value.setFromMatrixPosition(camera.matrixWorld);
    u.uNear.value = camera.near; u.uFar.value = camera.far;
    u.uSunDir.value.copy(this.sunDir); u.uSunCol.value.copy(this.sunColor); u.uFogCol.value.copy(this.fogColor);
    u.uExposure.value = g.exposure; u.uLift.value.copy(g.lift); u.uGamma.value.copy(g.gamma); u.uGain.value.copy(g.gain);
    u.uSat.value = g.saturation; u.uWarm.value = g.warm; u.uCon.value = g.contrast;
    u.uVig.value = g.vignette; u.uGrain.value = g.grain; u.uShafts.value = g.shafts * vis;
    u.uBloom.value = g.bloom * (camHole >= 0 ? 0.4 : 1); // r9-look: a softer glow indoors
    u.uHdrCap.value = camHole >= 0 ? 4 / Math.max(0.5, g.exposure) : 1e4;
    u.uMie.value = g.mie * THREE.MathUtils.smoothstep(this.sunDir.y, -0.1, 0.05) * (volOn ? 0.35 : 1);
    u.uQuant.value = this.lookPixel ? (g.quant > 0 ? g.quant : 48) : 0;
    u.uAerial.value = g.aerial ?? 0;
    // height fog: the world fog's density at y = hfogY, thinning by hfogFall per metre above it
    (u.uHFog.value as THREE.Vector3).set(postFog * this.fogScale, this.hfogFall, this.hfogY);
    // (by moonlight the haze barely glows: a bright halo around the moon frosts the far treeline)
    u.uFogSun.value = this.fogSun * (1 - 0.9 * G.uDarkness.value);
    // (r10-look: a whisper of it: the muddy orange cast is gone, the lamps and the sun bring their own colour)
    u.uIndoorWarm.value = camHole >= 0 && !this.lookPixel ? (this.pix ? 0.8 : 0.25) * (1 - G.uDarkness.value) : 0;
    // r10-look: the warm bounce fill indoors (full-resolution look, needs the measured luminance)
    u.uBounce.value = camHole >= 0 && !this.lookPixel && !this.pix && adaptOn ? this.bounce : 0;
    u.uVolSoft.value = camHole >= 0 ? 1 : 0;
    u.uPhoto.value = this.lookPixel ? 0 : 1;
    u.tAO.value = this.aoRT2.texture; u.uAO.value = aoOn ? aoAmt : 0;
    u.uAORes.value.set(this.aoRT2.width, this.aoRT2.height);
    u.uToneExp.value = this.toneExposure; u.uAgxPow.value = this.agxPower; u.uAgxSat.value = this.agxSat; // r10-look
    // (the night keeps its darkness: a little less adaptation, but enough that the moonlit trunks and the sky
    // gaps read in the deep forest)
    const dark = G.uDarkness.value;
    const lowSun = 1 - THREE.MathUtils.smoothstep(this.sunDir.y, 0.05, 0.35);
    u.tLum.value = this.lumA.texture; u.uAdapt.value = adaptOn ? this.adapt * (1 - 0.2 * dark) * (1 - 0.15 * lowSun * (1 - dark)) : 0; u.uAdaptKey.value = this.adaptKey;
    u.uAdaptMax.value = 2.4 + 2.2 * dark;
    u.uGrain.value = this.lookPixel ? g.grain : this.pix ? 0 : g.grain * 0.1; // (r10-look: GG's near-zero grain)
    // r9-look: the pixel presentation's post
    u.uPix.value = this.pix ? 1 : 0;
    u.uVolK.value = this.pix ? 1 : 0.5;
    u.uMoonK.value = this.pix ? G.uDarkness.value * SKY_UNIFORMS.uStars.value * (0.35 + 0.65 * SKY_UNIFORMS.uMoonLit.value) : 0;
    if (this.pix) {
      const pp = this.pixelPost;
      this.palLut ??= paletteLut();
      u.tPal.value = this.palLut;
      u.uPalMix.value = pp.pal; u.uDither.value = pp.dither; u.uBands.value = pp.bands > 0 ? Math.max(4, pp.bands) : 0; u.uInk.value = pp.ink; u.uCrease.value = pp.crease;
      u.uStyl.value = pp.styl;
    }
    // r13-look: the painted grade and the dark-gradient dither (the full-resolution look only)
    u.uPaint.value = paint.post && !this.pix && !this.lookPixel ? 1 : 0;
    u.uPaintGrade.value = PAINT_POST.grade; u.uPaintLevels.value = PAINT_POST.levels;
    u.uPaintCell.value = Math.max(1, Math.round(this.h / PAINT_POST.rows));
    u.uFlash.value = this.fx.flash; u.uDamage.value = this.fx.damage; u.uCold.value = this.fx.cold; u.uFade.value = this.fx.fade;
    // motion blur: a 1/40 s shutter at strength 1, whatever the frame rate; the streak is capped at 7 % of the width
    if (q.blurTaps !== this.taps) { this.taps = q.blurTaps; this.mComp.defines.MB_TAPS = Math.max(4, this.taps | 0); this.mComp.needsUpdate = true; }
    u.uPrevVP.value.copy(this.hasPrev ? this.prevVP : this.curVP);
    u.uMB.value = mbOn && this.hasPrev ? motionBlur.strength * (1 / 40) / dt : 0;
    u.uMBMax.value = this.w * 0.07;
    u.tVel.value = this.velRT.texture; u.uVelOn.value = velOn ? 1 : 0;
    u.uDefocus.value = this.defocus; // r8b-story
    this.pass(this.mComp, this.ldr);
    this.prevVP.copy(this.curVP);
    this.prevCamPos.copy(camera.position); camera.getWorldDirection(this.prevCamDir);
    this.hasPrev = true;
    const bu = this.mBlit.uniforms;
    bu.tSrc.value = this.ldr.texture;
    bu.uTexel.value.set(1 / this.w, 1 / this.h);
    // (r10-look: FXAA only where there is no MSAA; the preset's finishing sharpen, firmer where it upscales)
    bu.uAA.value = this.lookPixel || this.pix || this.msaa > 0 || this.artK > 1 ? 0 : 1;
    bu.uSharp.value = this.lookPixel || this.pix || this.artK > 1 ? 0 : (q.sharp ?? 0.22) + (this.w < this.gl.domElement.width * 0.95 ? 0.25 : 0);
    bu.uPx.value = this.pix ? this.pixSize : this.artK > 1 ? this.artK : 0; // r13-look v2: the art pixel, nearest
    bu.tDepth.value = this.rt.depthTexture; bu.uVmCrisp.value = this.viewText && !this.pix && !this.lookPixel ? 1 : 0; // r13-look
    this.pass(this.mBlit, null);
  }
}
