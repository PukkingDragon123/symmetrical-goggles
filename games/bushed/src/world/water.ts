// Lake water: a dark, cold, tannin-stained northern lake.
//   body     deep water near-black teal, shallows clear amber-brown over the stones (depth from a baked map)
//   surface  smooth wind ripples at several scales and drifting wind patches (cat's paws), shared with the Renderer
//   light    sun glitter: a soft glitter path where ripple facets catch the sun (bloom picks up the brightest)
//   shore    clear shallows over the bed and a thin broken line of dark scum at the waterline (no foam)
//   mirror   the Renderer reflects the treeline and sky in screen space (the material marks its pixels with
//            alpha = opacity through custom alpha blending, so the post pass knows where the water is)
import * as THREE from 'three';
import { WORLD, SPOTS, heightAt } from './layout';
import { G, WATER_GLSL } from '../gfx/globals';
import { pixelPresentation } from '../game/quality';

function bakeDepth(cx: number, cz: number, size: number, n: number): THREE.DataTexture {
  const data = new Uint16Array(n * n);
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
    const x = cx - size / 2 + ((i + 0.5) / n) * size, z = cz - size / 2 + ((j + 0.5) / n) * size;
    data[j * n + i] = THREE.DataUtils.toHalfFloat(WORLD.waterY - heightAt(x, z));
  }
  const t = new THREE.DataTexture(data, n, n, THREE.RedFormat, THREE.HalfFloatType);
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
    sh.uniforms.uLakeBox = { value: new THREE.Vector3(L.x - R, L.z - R, R * 2) };
    sh.vertexShader = sh.vertexShader
      .replace('#include <common>', '#include <common>\nvarying vec3 vWP;')
      .replace('#include <begin_vertex>', '#include <begin_vertex>\nvWP = (modelMatrix * vec4(position, 1.0)).xyz;');
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', `#include <common>
        uniform float uTime; uniform float uWind; uniform vec2 uWindDir; uniform vec3 uSunDirW; uniform vec3 uSunColW;
        uniform sampler2D tLakeDepth; uniform vec3 uLakeBox;
        varying vec3 vWP;
        ${WATER_GLSL}
        float lakeDepth(vec2 xz) { return texture2D(tLakeDepth, (xz - uLakeBox.xy) / uLakeBox.z).r; }`)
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
  mat.customProgramCacheKey = () => 'lake-v4';
  const m = new THREE.Mesh(geo, mat);
  m.position.set(L.x, WORLD.waterY, L.z);
  m.receiveShadow = true;
  m.renderOrder = 1;
  if (o.global ?? true) G.uLake.value.set(L.x, WORLD.waterY, L.z, R); // r11-world: the second lake leaves the global alone
  return m;
}
