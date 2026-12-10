// Lake water: a dark, cold, tannin-stained northern lake.
//   body     deep water near-black teal, shallows clear amber-brown over the stones (depth from a baked map)
//   surface  smooth wind ripples at several scales and drifting wind patches (cat's paws), shared with the Renderer
//   light    sun glitter: a soft glitter path where ripple facets catch the sun (bloom picks up the brightest)
//   shore    clear shallows over the bed and a thin broken line of dark scum at the waterline (no foam)
//   mirror   the Renderer reflects the treeline and sky in screen space (the material marks its pixels with
//            alpha = opacity through custom alpha blending, so the post pass knows where the water is)
// r13-world: the small map's river (makeRiver: the same water in a strip along its course, at the lake's level, so
// the Renderer mirrors it too) and creek (makeCreek: a ribbon down the creek's bed, tea-brown and running, its
// ripples carried downstream; it leaves the buffer's alpha alone, it is not at the lake's level)
import * as THREE from 'three';
import { WORLD, SPOTS, heightAt, RIVER, CREEK } from './layout';
import { G, WATER_GLSL } from '../gfx/globals';
import { pixelPresentation } from '../game/quality';

function bakeDepth(cx: number, cz: number, size: number, n: number, sizeZ = size, nz = n): THREE.DataTexture {
  const data = new Uint16Array(n * nz);
  for (let j = 0; j < nz; j++) for (let i = 0; i < n; i++) {
    const x = cx - size / 2 + ((i + 0.5) / n) * size, z = cz - sizeZ / 2 + ((j + 0.5) / nz) * sizeZ;
    data[j * n + i] = THREE.DataUtils.toHalfFloat(WORLD.waterY - heightAt(x, z));
  }
  const t = new THREE.DataTexture(data, n, nz, THREE.RedFormat, THREE.HalfFloatType);
  t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearFilter;
  t.wrapS = t.wrapT = THREE.ClampToEdgeWrapping;
  t.needsUpdate = true;
  return t;
}

export function makeLake(L: { x: number; z: number; r: number } = SPOTS.lake, o: { rMul?: number; global?: boolean } = {}): THREE.Mesh { // r11-world: also Lac des Brumes (src/world/reserve)
  const R = L.r * (o.rMul ?? 1.6);
  const geo = new THREE.CircleGeometry(R, 96);
  geo.rotateX(-Math.PI / 2);
  const depthTex = bakeDepth(L.x, L.z, R * 2, 256);
  const m = new THREE.Mesh(geo, waterMaterial(depthTex, new THREE.Vector4(L.x - R, L.z - R, R * 2, R * 2), L.x, L.z));
  m.position.set(L.x, WORLD.waterY, L.z);
  m.receiveShadow = true;
  m.renderOrder = 1;
  if (o.global ?? true) G.uLake.value.set(L.x, WORLD.waterY, L.z, R); // r11-world: the second lake leaves the global alone
  return m;
}

/** r13-world: the river along the north edge of the small map: a strip at the lake's level along its course */
export function makeRiver(): THREE.Mesh | null {
  if (RIVER.length < 2) return null;
  const HW = 21;
  let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9;
  for (const [x, z] of RIVER) { x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); }
  x0 -= HW; x1 += HW; z0 -= HW; z1 += HW;
  const pos: number[] = [], idx: number[] = [];
  RIVER.forEach(([x, z], i) => {
    const a = RIVER[Math.max(0, i - 1)], b = RIVER[Math.min(RIVER.length - 1, i + 1)], l = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
    const nx = -(b[1] - a[1]) / l, nz = (b[0] - a[0]) / l;
    pos.push(x + nx * HW - (x0 + x1) / 2, 0, z + nz * HW - (z0 + z1) / 2, x - nx * HW - (x0 + x1) / 2, 0, z - nz * HW - (z0 + z1) / 2);
    if (i) { const k = (i - 1) * 2; idx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2); }
  });
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  if (geo.attributes.normal.getY(0) < 0) { const ix = geo.index!; for (let i = 0; i < ix.count; i += 3) { const t = ix.getX(i + 1); ix.setX(i + 1, ix.getX(i + 2)); ix.setX(i + 2, t); } geo.computeVertexNormals(); }
  const nx = 512, nz = Math.max(16, Math.round((z1 - z0) / (x1 - x0) * 512));
  const depthTex = bakeDepth((x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, nx, z1 - z0, nz);
  const m = new THREE.Mesh(geo, waterMaterial(depthTex, new THREE.Vector4(x0, z0, x1 - x0, z1 - z0), (x0 + x1) / 2, (z0 + z1) / 2));
  m.name = 'river';
  m.position.set((x0 + x1) / 2, WORLD.waterY, (z0 + z1) / 2);
  m.receiveShadow = true;
  m.renderOrder = 1;
  return m;
}

/** r13-world: the creek: a ribbon down its bed from the spring to the pond, running water carried downstream */
export function makeCreek(): THREE.Mesh | null {
  if (CREEK.length < 2) return null;
  const pos: number[] = [], flow: number[] = [], idx: number[] = [];
  const cx = CREEK[Math.floor(CREEK.length / 2)].x, cz = CREEK[Math.floor(CREEK.length / 2)].z;
  CREEK.forEach((c, i) => {
    const hw = 3.6;
    pos.push(c.x - c.dz * hw - cx, c.h, c.z + c.dx * hw - cz, c.x + c.dz * hw - cx, c.h, c.z - c.dx * hw - cz);
    flow.push(c.dx, c.dz, c.dx, c.dz);
    if (i) { const k = (i - 1) * 2; idx.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); }
  });
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  geo.setAttribute('aFlow', new THREE.Float32BufferAttribute(flow, 2));
  geo.setIndex(idx);
  geo.computeVertexNormals();
  if (geo.attributes.normal.getY(0) < 0) { const ix = geo.index!; for (let i = 0; i < ix.count; i += 3) { const t = ix.getX(i + 1); ix.setX(i + 1, ix.getX(i + 2)); ix.setX(i + 2, t); } geo.computeVertexNormals(); }
  const mat = new THREE.MeshStandardMaterial({ color: 0x14110a, roughness: 0.12, metalness: 0, transparent: true, opacity: 0.86 });
  mat.name = 'creek';
  mat.envMapIntensity = 0.6;
  // colour blends by opacity; the buffer keeps the ground's alpha (the Renderer's lake mask is for the lake's level)
  mat.blending = THREE.CustomBlending;
  mat.blendEquation = THREE.AddEquation;
  mat.blendSrc = THREE.SrcAlphaFactor; mat.blendDst = THREE.OneMinusSrcAlphaFactor;
  mat.blendSrcAlpha = THREE.ZeroFactor; mat.blendDstAlpha = THREE.OneFactor;
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = G.uTime; sh.uniforms.uWind = G.uWindStrength; sh.uniforms.uWindDir = G.uWindDir;
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nattribute vec2 aFlow; varying vec2 vFlow; varying vec3 vWP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvFlow = aFlow; vWP = (modelMatrix * vec4(position, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform float uTime; uniform float uWind; uniform vec2 uWindDir; varying vec2 vFlow; varying vec3 vWP;
        ${WATER_GLSL}`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        // running water: the ripples carried downstream (two layers at different speeds), riffles where it is quick
        vec2 fl = normalize(vFlow + 1e-4), q1 = vWP.xz * 1.7 - fl * uTime * 0.9, q2 = vWP.xz * 3.1 - fl * uTime * 1.5;
        float riff = wN(q1 * 0.7) * wN(q2 * 0.9 + 4.0);
        diffuseColor.rgb = mix(vec3(0.07, 0.055, 0.03), vec3(0.16, 0.15, 0.12), smoothstep(0.35, 0.7, riff) * 0.6);
        // the sky in it at a low angle (it read as wet dirt from eye height), the riffles catching the light
        float frC = pow(1.0 - clamp(normalize(cameraPosition - vWP).y, 0.0, 1.0), 4.0);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.36, 0.42, 0.47), frC * 0.75 + smoothstep(0.55, 0.8, riff) * 0.25);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        {
          vec2 fl2 = normalize(vFlow + 1e-4);
          vec3 g1 = wNd(vWP.xz * 1.7 - fl2 * uTime * 0.9), g2 = wNd(vWP.xz * 4.2 - fl2 * uTime * 1.6 + 3.0);
          vec2 gg = g1.xy * 0.22 + g2.xy * 0.12;
          normal = normalize((viewMatrix * vec4(normalize(vec3(-gg.x, 1.0, -gg.y)), 0.0)).xyz);
        }`);
  };
  mat.customProgramCacheKey = () => 'creek-v2';
  const m = new THREE.Mesh(geo, mat);
  m.name = 'creek';
  m.position.set(cx, 0.03, cz);
  m.receiveShadow = true;
  m.renderOrder = 1;
  return m;
}

/** the lake's water material over a depth map baked over box (x0, z0, size x, size z) */
function waterMaterial(depthTex: THREE.DataTexture, box: THREE.Vector4, _cx: number, _cz: number): THREE.MeshStandardMaterial {
  const mat = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.06, metalness: 0.0, transparent: true });
  mat.name = 'water';
  // the sky's image-based light would reflect twice: the Renderer's composite does the lake's reflections
  mat.envMapIntensity = 0;
  // alpha out = the water's own opacity (< 1), the Renderer's water mask
  mat.blending = THREE.CustomBlending;
  mat.blendEquation = THREE.AddEquation;
  mat.blendSrc = THREE.SrcAlphaFactor; mat.blendDst = THREE.OneMinusSrcAlphaFactor;
  mat.blendSrcAlpha = THREE.OneFactor; mat.blendDstAlpha = THREE.ZeroFactor;
  mat.onBeforeCompile = (sh) => {
    sh.uniforms.uTime = G.uTime;
    sh.uniforms.uWind = G.uWindStrength;
    sh.uniforms.uWindDir = G.uWindDir;
    sh.uniforms.uSunDirW = G.uSunDir;
    sh.uniforms.uSunColW = G.uSunCol;
    sh.uniforms.tLakeDepth = { value: depthTex };
    sh.uniforms.uLakeBox = { value: box }; // r13-world: (x0, z0, size x, size z)
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP = (modelMatrix * vec4(position, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform float uTime; uniform float uWind; uniform vec2 uWindDir; uniform vec3 uSunDirW; uniform vec3 uSunColW;
        uniform sampler2D tLakeDepth; uniform vec4 uLakeBox;
        varying vec3 vWP;
        ${WATER_GLSL}
        float lakeDepth(vec2 xz) { return texture2D(tLakeDepth, (xz - uLakeBox.xy) / uLakeBox.zw).r; }`)
      .replace('#include <map_fragment>', `#include <map_fragment>
        vec2 wxz = vWP.xz;
        float wdep = lakeDepth(vWP.xz);
        float wpat = wPatch(vWP.xz);
        // body: deep tannin-teal in the deep, tea-brown in the shallows, clear at the very edge
        vec3 deep = vec3(0.008, 0.02, 0.022), shal = vec3(0.075, 0.062, 0.036);
        diffuseColor.rgb = mix(shal, deep, smoothstep(0.1, 2.6, wdep)) * (1.0 - 0.2 * wpat);
        diffuseColor.a = mix(0.45, 0.97, smoothstep(0.02, 1.6, wdep));
        // shore: a still northern lake does not foam; only a thin, broken line of dark scum (pollen, needles) lies
        // right at the waterline. (The shallow bars out in the lake stay clear water over the bed: the old foam
        // there read as white blots from the shore)
        float lap = 0.02 + 0.012 * sin(uTime * 1.1 + wN(wxz * 0.7) * 6.0);
        float foam = 0.0;
        float scum = (1.0 - smoothstep(0.0, lap, wdep)) * smoothstep(0.55, 0.75, wN(wxz * 1.3 + 11.0)) * 0.35;
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.1, 0.09, 0.06), scum);
        diffuseColor.a = max(diffuseColor.a, scum * 0.7);
        diffuseColor.a = min(diffuseColor.a, 0.99);`)
      .replace('#include <roughnessmap_fragment>', `#include <roughnessmap_fragment>
        roughnessFactor = mix(${pixelPresentation() ? '0.15 + 0.05 * wpat' : '0.34 + 0.12 * wpat'}, 0.8, foam);`)
      // r9-look (pixel art): the glossier lake above narrows the sun's and the moon's highlight from a broad soft
      // column into a tight run that the ripples break into glints; its energy is held back so it does not bloom out
      .replace('#include <lights_fragment_end>', `#include <lights_fragment_end>
        ${pixelPresentation() ? 'reflectedLight.directSpecular *= 0.55;' : ''}`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        vec3 wnW = waterNormal(vWP.xz, 1.0 - foam);
        normal = normalize((viewMatrix * vec4(wnW, 0.0)).xyz);`)
      .replace('#include <emissivemap_fragment>', `#include <emissivemap_fragment>
        {
          // sun glitter: a soft path of glints where ripple facets mirror the sun (fine sparkle twinkles in it)
          vec3 vd = normalize(vWP - cameraPosition);
          vec3 rr = reflect(vd, wnW);
          float s = max(dot(rr, uSunDirW), 0.0);
          float tw = wN(wxz * 9.0 + uTime * vec2(1.3, -0.9)) * wN(wxz * 23.0 - uTime * vec2(0.7, 1.1));
          // (r9-look, pixel art: a crisp disc and a narrow run of sparkles, no broad soft column)
          float sp = ${pixelPresentation() ? 'pow(s, 2400.0) * 2.5 + pow(s, 1100.0) * smoothstep(0.5, 0.7, tw) * 0.7' : 'pow(s, 1600.0) * 2.5 + pow(s, 400.0) * smoothstep(0.45, 0.65, tw) * 0.9 + pow(s, 40.0) * 0.008'};
          float camD = distance(vWP, cameraPosition);
          totalEmissiveRadiance += uSunColW * sp * (1.0 - foam) * smoothstep(0.05, 0.4, wdep) * smoothstep(0.0, 0.06, uSunDirW.y) * (0.6 + 0.4 * smoothstep(200.0, 20.0, camD));
        }`);
  };
  mat.customProgramCacheKey = () => 'lake-v5'; // r13-world: v5 = the depth box has two sizes
  return mat;
}
