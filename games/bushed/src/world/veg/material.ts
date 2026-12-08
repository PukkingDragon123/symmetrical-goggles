// Ground-cover materials: Lambert (masses of small plants) or Standard (rocks, logs, stumps) patched with
//   * wind: sway by height (aWind.x metres at full strength), leaf flutter (aWind.z), and gusts that roll across the
//     ground as wavy, patchy fronts travelling with the wind (G.uWindStrength / uGust), so you can watch a gust
//     cross a meadow. Matte: Lambert plants, rough (1.0) rocks and wood, low environment reflection
//   * colour: world-space patches (dry / lush, light / dark) plus a per-clump jitter (uTintAmt: grass 1, flowers less)
//   * pushers: plants bend away from G.uPushers (player = slot 0, hound, creatures, Jeep, trailer) and from a short
//     trail of the player's recent positions, so brushed grass springs back over ~1.5 s with a little overshoot
//   * trampling: plants stay pressed flat where the trample map (veg/trample.ts) or the wheel ruts of the marks map
//     say something walked or drove, lying along the direction of travel
//   * distance fade: screen-space dither between uFade.x and uFade.y metres from G.uCamPos (stable, no popping)
//   * rocks / logs: world-space triplanar pixel texture (hard axis pick keeps texels crisp) and moss on top faces
import * as THREE from 'three';
import { G, MAX_PUSHERS } from '../../gfx/globals';
import { loadTex } from '../../gfx/tex';
import { marks } from '../marks';
import { trample } from './trample';
import { alphaToCoverage, look, pixelPresentation } from '../../game/quality';

/** r9-look: the ground colour a blade's root fades from (linear; about the terrain's re-tinted meadow layer, a shade
 * darker: the soil between the stems) */
export const GROUND_COL = { value: new THREE.Vector3(0.11, 0.128, 0.034) };

export const TRAIL_N = 8;
/** recent player positions (xyz) and age in seconds (w); maintained by GroundCover.update */
export const TRAIL = { value: Array.from({ length: TRAIL_N }, () => new THREE.Vector4(0, -999, 0, 99)) };

export interface VegMatOpts {
  kind: 'plant' | 'rock' | 'wood' | 'moss';
  map?: THREE.Texture | null;
  normalMap?: THREE.Texture | null;
  /** fade distance band (start, end) in metres */
  fade: [number, number];
  /** plants: bend from pushers */
  push?: boolean;
  /** rocks/wood: triplanar tile size (m); 0 = use mesh uvs */
  triplanar?: number;
  /** moss on upward faces 0..1 (rocks / logs / stumps) */
  moss?: number;
  /** plants: bent normals kept on back faces */
  keepNormal?: boolean;
  alphaTest?: number;
  side?: THREE.Side;
  roughness?: number;
  vertexColors?: boolean;
  /** translucency for leaves */
  trans?: number;
  /** plants: strength of the world-space colour patches and per-clump jitter (default 1) */
  tint?: number;
  /** rocks: crustose lichen blotches 0..1 */
  lichen?: number;
  /** r9-look (pixel presentation): grass held low right around the camera (fine blades the player sees over) */
  nearCap?: boolean;
}

const V_COMMON = /* glsl */ `
attribute vec4 aWind;
uniform float uTime; uniform vec2 uWindDir; uniform float uWindStrength; uniform float uGust;
uniform vec3 uCamPos; uniform vec4 uPushers[${MAX_PUSHERS}]; uniform vec4 uTrail[${TRAIL_N}];
uniform vec2 uFade; uniform float uTintAmt;
uniform sampler2D uFlatMap; uniform vec3 uFlatWin; uniform sampler2D uMarksMap; uniform vec2 uMarksOrigin; uniform float uMarksSize;
varying float vVegFade; varying vec3 vVegW; varying vec3 vVegN; varying vec3 vVegTint; varying float vVegBase;
float vegHv(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vegVNv(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(vegHv(i), vegHv(i + vec2(1, 0)), f.x), mix(vegHv(i + vec2(0, 1)), vegHv(i + vec2(1, 1)), f.x), f.y); }
// travelling gust fronts: crests move with the wind, their fronts are wavy, gusts come in patches
float vegGust(vec2 p) {
  vec2 wd = uWindDir, sd = vec2(-wd.y, wd.x);
  float a = dot(p, wd), c = dot(p, sd);
  float w = sin(a * 0.055 - uGust + 1.7 * sin(c * 0.035 + uGust * 0.11)) * 0.5 + 0.5;
  float w2 = sin(a * 0.15 - uGust * 2.3 + c * 0.06) * 0.5 + 0.5;
  float patchy = 0.5 + 0.5 * vegVNv(vec2(a * 0.012 - uGust * 0.05, c * 0.03));
  return clamp(w * w * w * patchy * 1.5 + w2 * w * 0.22, 0.0, 1.0);
}
vec3 vegPush(vec3 o, vec3 p, float h) {
  vec3 off = vec3(0.0);
  for (int i = 0; i < ${MAX_PUSHERS}; i++) {
    vec4 q = uPushers[i];
    if (q.w <= 0.0) continue;
    vec2 d = o.xz - q.xz;
    float l = length(d);
    float R = q.w + 0.35;
    if (l > R || abs(o.y - q.y) > 2.5) continue;
    float k = 1.0 - l / R;
    vec2 dir = l > 1e-3 ? d / l : vec2(1.0, 0.0);
    off += vec3(dir.x, 0.0, dir.y) * k * h * 0.9 - vec3(0.0, k * h * 0.55, 0.0);
  }
  for (int i = 0; i < ${TRAIL_N}; i++) {
    vec4 q = uTrail[i];
    if (q.w > 2.0) continue;
    vec2 d = o.xz - q.xz;
    float l = length(d);
    float R = 0.85;
    if (l > R || abs(o.y - q.y) > 2.5) continue;
    float k = (1.0 - l / R) * exp(-q.w * 2.6) * (cos(q.w * 7.0) * 0.85 + 0.15);
    vec2 dir = l > 1e-3 ? d / l : vec2(1.0, 0.0);
    off += vec3(dir.x, 0.0, dir.y) * k * h * 0.7 - vec3(0.0, max(k, 0.0) * h * 0.4, 0.0);
  }
  // remembered trampling: the trample map (walking, creatures, vehicles) and the wheel ruts
  {
    vec2 fu = (p.xz - uFlatWin.xy) / uFlatWin.z;
    vec4 f = vec4(0.0, 0.5, 0.5, 0.0);
    if (fu.x > 0.002 && fu.y > 0.002 && fu.x < 0.998 && fu.y < 0.998) f = texture2D(uFlatMap, fu);
    vec2 mu = (p.xz - uMarksOrigin) / uMarksSize;
    float rut = 0.0;
    if (mu.x > 0.0 && mu.y > 0.0 && mu.x < 1.0 && mu.y < 1.0) rut = texture2D(uMarksMap, mu).g;
    float amt = max(smoothstep(0.03, 0.75, f.r), smoothstep(0.02, 0.25, rut));
    if (amt > 0.0) {
      float hh = vegHv(o.xz * 1.37) * 6.2832;
      vec2 rd = vec2(cos(hh), sin(hh));
      vec2 fd = f.gb * 2.0 - 1.0;
      float dl = length(fd);
      vec2 dir = dl > 0.25 ? normalize(mix(rd, fd / dl, 0.7)) : rd;
      off += vec3(dir.x, 0.0, dir.y) * amt * h * 0.85 - vec3(0.0, amt * h * 0.62, 0.0);
    }
  }
  float m = length(off);
  return m > h * 0.95 ? off * (h * 0.95 / m) : off;
}
`;

const V_BEGIN = /* glsl */ `
#include <begin_vertex>
{
  mat4 vM = modelMatrix;
  #ifdef USE_INSTANCING
  vM = modelMatrix * instanceMatrix;
  #endif
  vec3 o = vM[3].xyz;
  vVegFade = distance(o.xz, uCamPos.xz);
  vec3 wp = (vM * vec4(transformed, 1.0)).xyz;
  vVegBase = max(wp.y - o.y, 0.0); // r9-look: height above the root (blades fade from the ground's colour)
  vec3 off = vec3(0.0);
  vVegTint = vec3(1.0);
  #ifdef VEG_WIND
  {
    float ws = uWindStrength;
    vec2 wd = uWindDir;
    float ph = dot(o.xz, vec2(0.37, 0.53)) + aWind.w * 6.283;
    float gust = vegGust(o.xz) * (0.35 + ws);
    float sway = ws * (0.2 + 1.25 * gust) + (0.08 + ws * 0.35) * sin(uTime * (1.3 + aWind.w) + ph);
    off += vec3(wd.x, 0.0, wd.y) * sway * aWind.x;
    off.y -= abs(sway) * aWind.x * 0.3;
    off += vec3(sin(uTime * 6.7 + ph * 3.0 + wp.y * 3.0), sin(uTime * 8.3 + ph * 2.0) * 0.6, sin(uTime * 7.4 + ph * 2.7 + wp.x * 3.0)) * aWind.z * (0.012 + 0.05 * ws + 0.07 * gust);
    // colour patches: dry / lush over ~25 m, light / dark over ~6 m, a little per-clump jitter
    float n1 = vegVNv(o.xz / 23.0 + 7.1), n2 = vegVNv(o.xz / 6.5 - 3.3), h1 = vegHv(o.xz * 0.731);
    vec3 t = mix(vec3(0.84, 1.03, 0.8), vec3(1.17, 1.04, 0.72), smoothstep(0.38, 0.82, n1));
    t *= 0.86 + 0.28 * n2;
    t *= 1.0 + (h1 - 0.5) * vec3(0.22, 0.16, 0.2);
    vVegTint = mix(vec3(1.0), t, uTintAmt);
  }
  #endif
  #ifdef VEG_PUSH
  off += vegPush(o, wp, aWind.y);
  #endif
  #ifdef VEG_NEARCAP
  // r9-look: within a few metres of the camera the tufts shrink to half height, so the near meadow reads as fine
  // blades at the feet instead of a wall of magnified cards
  off.y -= max(wp.y - o.y, 0.0) * 0.5 * (1.0 - smoothstep(1.5, 7.0, vVegFade));
  #endif
  mat3 vM3 = mat3(vM);
  float vS2 = max(1e-6, dot(vM3[0], vM3[0]));
  transformed += (transpose(vM3) * off) / vS2;
  vVegW = wp + off;
  vVegN = normalize(vM3 * objectNormal);
}
`;

const F_COMMON = /* glsl */ `
uniform vec2 uFade; uniform float uWet; uniform float uSnow; uniform float uMoss; uniform float uTri; uniform float uTrans; uniform float uLichen;
uniform sampler2D uMossMap; uniform vec3 uVegSun; uniform vec3 uGroundCol;
varying float vVegFade; varying vec3 vVegW; varying vec3 vVegN; varying vec3 vVegTint; varying float vVegBase;
float vegIGN(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
float vegH(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vegVN(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
  return mix(mix(vegH(i), vegH(i + vec2(1, 0)), f.x), mix(vegH(i + vec2(0, 1)), vegH(i + vec2(1, 1)), f.x), f.y); }
`;

const F_DITHER = /* glsl */ `
void main() {
  {
    float t = clamp((vVegFade - uFade.x) / max(uFade.y - uFade.x, 1e-3), 0.0, 1.0);
    if (vegIGN(gl_FragCoord.xy) < t) discard;
  }
`;

let mossTex: THREE.Texture | null = null;

export function vegMaterial(o: VegMatOpts): THREE.Material {
  const isPlant = o.kind === 'plant';
  const m: THREE.MeshLambertMaterial | THREE.MeshStandardMaterial = isPlant
    // (r10-look polish: alpha-to-coverage under MSAA: anti-aliased blade and leaf edges)
    ? new THREE.MeshLambertMaterial({ map: o.map ?? null, alphaTest: o.alphaTest ?? 0.5, side: o.side ?? THREE.DoubleSide, vertexColors: o.vertexColors ?? true, alphaToCoverage: alphaToCoverage() })
    : new THREE.MeshStandardMaterial({
      map: o.map ?? null, normalMap: o.normalMap ?? null, roughness: o.roughness ?? 1, metalness: 0, envMapIntensity: 0.35,
      vertexColors: o.vertexColors ?? false, side: o.side ?? THREE.FrontSide, alphaTest: o.alphaTest ?? 0,
    });
  if (!mossTex) mossTex = loadTex('veg/moss.png', { repeat: true });
  const fade = { value: new THREE.Vector2(o.fade[0], o.fade[1]) };
  const moss = { value: o.moss ?? 0 };
  const tri = { value: o.triplanar ?? 0 };
  const trans = { value: o.trans ?? (isPlant ? 0.35 : 0) };
  const tint = { value: o.tint ?? 1 };
  const lichen = { value: o.lichen ?? 0 };
  const wind = isPlant;
  const push = !!o.push;
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, {
      uTime: G.uTime, uWindDir: G.uWindDir, uWindStrength: G.uWindStrength, uGust: G.uGust, uCamPos: G.uCamPos,
      uPushers: G.uPushers, uTrail: TRAIL, uFade: fade, uWet: G.uWet, uSnow: G.uSnow, uMoss: moss, uTri: tri,
      uMossMap: { value: mossTex }, uTrans: trans, uTintAmt: tint, uLichen: lichen, uVegSun: G.uSunDir, uGroundCol: GROUND_COL,
      uFlatMap: { value: trample.texture }, uFlatWin: trample.uWin, uMarksMap: { value: marks.texture }, uMarksOrigin: marks.uOrigin, uMarksSize: marks.uSize,
    });
    let vs = sh.vertexShader;
    vs = vs.replace('#include <common>', `#include <common>\n${wind ? '#define VEG_WIND\n' : ''}${push ? '#define VEG_PUSH\n' : ''}${o.nearCap ? '#define VEG_NEARCAP\n' : ''}${V_COMMON}`);
    vs = vs.replace('#include <begin_vertex>', V_BEGIN);
    sh.vertexShader = vs;
    let fs = sh.fragmentShader;
    fs = fs.replace('#include <common>', '#include <common>\n' + F_COMMON);
    fs = fs.replace(/void main\(\)\s*\{/, F_DITHER);
    if (o.triplanar) {
      // triplanar projection in world space: hard-picked in the pixel-art look (crisp texels on any orientation),
      // blended across the three planes in the photoreal look (no seams where the planes meet)
      fs = fs.replace('#include <map_fragment>', look.pixelArt ? `
        #ifdef USE_MAP
        {
          vec3 an = abs(vVegN);
          vec2 tuv = an.y > max(an.x, an.z) ? vVegW.xz : (an.x > an.z ? vVegW.zy : vVegW.xy);
          tuv /= uTri;
          diffuseColor *= texture2D(map, tuv);
        }
        #endif` : `
        #ifdef USE_MAP
        {
          vec3 tw = pow(abs(vVegN), vec3(4.0));
          tw /= max(tw.x + tw.y + tw.z, 1e-4);
          vec4 tc = texture2D(map, vVegW.zy / uTri) * tw.x + texture2D(map, vVegW.xz / uTri) * tw.y + texture2D(map, vVegW.xy / uTri) * tw.z;
          diffuseColor *= tc;
        }
        #endif`);
    }
    if (o.kind !== 'plant') {
      fs = fs.replace('#include <color_fragment>', `#include <color_fragment>
        {
          vec3 qq = ${look.pixelArt ? 'floor(vVegW * 20.0) / 20.0' : 'vVegW'};
          vec2 q = qq.xz + qq.y * 0.37;
          float n = vegVN(q * 1.3) * 0.55 + vegVN(q * 4.0) * 0.3 + vegVN(q * 11.0) * 0.15;
          float up = vVegN.y;
          float mm = uMoss * (0.15 + 1.15 * smoothstep(0.2, 0.85, up)) + (n - 0.5) * 1.3;
          if (mm > 0.55) {
            vec3 an = abs(vVegN);
            vec2 muv = an.y > max(an.x, an.z) ? vVegW.xz : (an.x > an.z ? vVegW.zy : vVegW.xy);
            vec3 mc = texture2D(uMossMap, muv / 1.6).rgb;
            diffuseColor.rgb = ${look.pixelArt ? 'mix(mc * vec3(0.82, 0.9, 0.75), mc, step(0.66, mm))' : 'mix(diffuseColor.rgb, mix(mc * vec3(0.82, 0.9, 0.75), mc, smoothstep(0.6, 0.75, mm)), smoothstep(0.55, 0.62, mm))'};
          }
          if (uLichen > 0.0 && mm <= 0.55) {
            // crustose lichen rosettes on the sides: pale grey-green map lichen, the odd orange Xanthoria
            vec2 lq = ${look.pixelArt ? 'floor(vVegW.xz * 24.0 + vVegW.y * 9.0) / 24.0' : '(vVegW.xz * 24.0 + vVegW.y * 9.0) / 24.0'};
            float l1 = vegVN(lq * 3.1 + 17.0) * 0.7 + vegVN(lq * 9.0) * 0.3;
            float l2 = vegVN(lq * 2.3 - 31.0);
            float side = 1.0 - abs(up) * 0.6;
            if (l1 * side > 0.62 - 0.08 * uLichen) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.68, 0.74, 0.6) * (0.85 + 0.3 * l2), 0.8);
            else if (l2 > 0.8 && l1 > 0.45) diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.86, 0.52, 0.16), 0.75);
          }
          diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.88, 0.91, 0.95), step(0.6, uSnow * (0.3 + 0.9 * max(up, 0.0)) + (n - 0.5) * 0.3));
          diffuseColor.rgb *= 1.0 - 0.3 * uWet;
        }`);
      fs = fs.replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.55, uWet);');
    } else {
      // r9-look (pixel presentation): clumps and strokes, not salt and pepper. Each texel is measured against the card's
      // own average colour (a coarse mip of the same spot): pale specks (seed heads, light texels) are clamped to it
      // and the rest settles into two tones, a lit stroke and a shaded one
      const strokes = pixelPresentation() ? `
        #ifdef USE_MAP
        {
          vec3 W3 = vec3(0.2126, 0.7152, 0.0722);
          // the average is taken a couple of mips up but never wider than ~11 texels, so it stays inside this
          // plant's card (a plain bias reached across the whole atlas far away and turned every plant grey-olive)
          vec2 tsz = vec2(textureSize(map, 0));
          vec2 ddx = dFdx(vMapUv) * tsz, ddy = dFdy(vMapUv) * tsz;
          float lod = 0.5 * log2(max(max(dot(ddx, ddx), dot(ddy, ddy)), 1e-6));
          vec3 av = textureLod(map, vMapUv, max(lod, min(lod + 2.0, 3.5))).rgb;
          float ra = clamp(dot(diffuseColor.rgb, W3) / (dot(av, W3) + 1e-3), 0.65, 1.25);
          ra = mix(ra, ra > 1.0 ? 1.12 : 0.86, ${look.style === 'R' ? '0.35' : '0.55'});
          // (the photo-real default keeps half the texture's own detail; the stylised variants paint more)
          diffuseColor.rgb = mix(av * ra, diffuseColor.rgb, ${look.style === 'R' ? '0.5' : '0.3'});
          // blades fatten into tufts: coverage from a slightly coarser mip, cut low (the atlas's clear texels carry
          // the blades' colour, so the filled gaps match)
          // (none where the texels are magnified: near blades stay fine; full from about two mips down)
          float fat = smoothstep(0.12, 0.3, textureLod(map, vMapUv, max(lod, min(lod + 1.5, 3.0))).a) * smoothstep(0.0, 2.0, lod);
          diffuseColor.a = max(diffuseColor.a, fat);
        }
        #endif` : look.pixelArt ? '' : `
        #ifdef USE_MAP
        {
          // r10-look (polish): coverage kept on the distant mips (as the tree crowns): a thin blade's alpha averages
          // below the cut a few metres out and the sward thinned to stalks and seed heads; scaled up with the mip
          // level it stays a full, dense sward into the distance
          vec2 cvTs = vec2(textureSize(map, 0));
          vec2 cvDx = dFdx(vMapUv * cvTs), cvDy = dFdy(vMapUv * cvTs);
          float cvLod = 0.5 * log2(max(max(dot(cvDx, cvDx), dot(cvDy, cvDy)), 1e-8));
          diffuseColor.a *= 1.0 + clamp(cvLod, 0.0, 4.0) * 0.32;
        }
        #endif`;
      // r10-look (polish): the full-resolution look keeps the cards' own green (r9 pulled it toward the soil's olive
      // for the pixel palette) and roots each blade in a deep, shaded green rather than bare soil, so a sward reads
      // lush and dense at its base
      const photo = !look.pixelArt && !pixelPresentation();
      const tone = photo
        ? `diffuseColor.rgb = mix(vec3(vl), diffuseColor.rgb, 0.95) * vec3(0.98, 1.03, 0.9);
          vec3 root = mix(uGroundCol, diffuseColor.rgb * vec3(0.4, 0.5, 0.3), 0.6);
          diffuseColor.rgb = mix(root, diffuseColor.rgb, 0.22 + 0.78 * smoothstep(0.0, 0.28, vVegBase));`
        : `diffuseColor.rgb = mix(vec3(vl), diffuseColor.rgb, 0.78) * vec3(1.06, 0.98, 0.86);
          diffuseColor.rgb = mix(uGroundCol, diffuseColor.rgb, 0.3 + 0.7 * smoothstep(0.0, 0.2, vVegBase));`;
      fs = fs.replace('#include <color_fragment>', `#include <color_fragment>${strokes}
        diffuseColor.rgb *= vVegTint;
        {
          // r9-look: one ground, not two worlds: the cards' green a little less saturated and warmer (toward the
          // terrain's meadow layer, which is pulled the other way in terrain.ts), and every blade rooted in the
          // ground's colour, fading to its own toward the tip
          float vl = dot(diffuseColor.rgb, vec3(0.2126, 0.7152, 0.0722));
          ${tone}
        }
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.86, 0.9, 0.95), step(0.7, uSnow * (0.5 + 0.6 * vVegN.y)));
        diffuseColor.rgb *= 1.0 - 0.2 * uWet;`);
      if (o.keepNormal !== false) {
        fs = fs.replace('#include <normal_fragment_begin>', THREE.ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;', ''));
      }
      // r9-look: plants light like the ground they stand on: the shading normal leans well toward up (the terrain's),
      // so a sward is not brighter or darker than the soil beside it
      fs = fs.replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        normal = normalize(mix(normal, normalize((viewMatrix * vec4(0.0, 1.0, 0.0, 0.0)).xyz), 0.6));`);
      // light through the leaves only against a low sun (golden hour), never a self-lit glow at noon
      fs = fs.replace('#include <lights_fragment_begin>', `#include <lights_fragment_begin>
        #if NUM_DIR_LIGHTS > 0
        {
          float tt = pow(max(dot(-geometryViewDir, directLight.direction), 0.0), 3.0);
          reflectedLight.directDiffuse += directLight.color * diffuseColor.rgb * tt * uTrans * (1.0 - smoothstep(0.12, 0.45, uVegSun.y));
        }
        #endif`);
    }
    // r9-look: plants mark their pixels (alpha 0.997) so the pixel presentation draws no ink outlines inside them
    // (r10-look: not under alpha-to-coverage, whose coverage is the fragment's alpha)
    if (isPlant && !m.alphaToCoverage) fs = fs.replace('#include <dithering_fragment>', '#include <dithering_fragment>\n  gl_FragColor.a = 0.997;');
    sh.fragmentShader = fs;
  };
  m.customProgramCacheKey = () => `bushed-veg4:${o.kind}:${wind ? 1 : 0}${push ? 1 : 0}:${o.triplanar ? 1 : 0}:${o.keepNormal === false ? 0 : 1}:${o.nearCap ? 1 : 0}`;
  m.userData.fade = fade;
  return m;
}

/** depth material for shadow casting (same wind + fade dither + alpha) */
export function vegDepthMaterial(o: VegMatOpts): THREE.MeshDepthMaterial {
  const m = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: o.map ?? null, alphaTest: o.map && o.kind === 'plant' ? 0.5 : 0 });
  if (o.kind === 'plant') m.side = THREE.DoubleSide;
  const fade = { value: new THREE.Vector2(o.fade[0], o.fade[1]) };
  const wind = o.kind === 'plant';
  m.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, {
      uTime: G.uTime, uWindDir: G.uWindDir, uWindStrength: G.uWindStrength, uGust: G.uGust, uCamPos: G.uCamPos,
      uPushers: G.uPushers, uTrail: TRAIL, uFade: fade, uTintAmt: { value: 0 },
      uFlatMap: { value: trample.texture }, uFlatWin: trample.uWin, uMarksMap: { value: marks.texture }, uMarksOrigin: marks.uOrigin, uMarksSize: marks.uSize,
    });
    sh.vertexShader = sh.vertexShader.replace('#include <common>', `#include <common>\n${wind ? '#define VEG_WIND\n' : ''}${o.push ? '#define VEG_PUSH\n' : ''}${o.nearCap ? '#define VEG_NEARCAP\n' : ''}${V_COMMON}`)
      .replace('#include <begin_vertex>', V_BEGIN.replace('vVegN = normalize(vM3 * objectNormal);', 'vVegN = vec3(0.0, 1.0, 0.0);'));
    sh.fragmentShader = sh.fragmentShader.replace('#include <common>', '#include <common>\nuniform vec2 uFade; varying float vVegFade;\nfloat vegIGN(vec2 p) { return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }')
      .replace(/void main\(\)\s*\{/, F_DITHER);
  };
  m.customProgramCacheKey = () => `bushed-veg2-depth:${wind ? 1 : 0}${o.push ? 1 : 0}:${o.map ? 1 : 0}:${o.nearCap ? 1 : 0}`;
  return m;
}
