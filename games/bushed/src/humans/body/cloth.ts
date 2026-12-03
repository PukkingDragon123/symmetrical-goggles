// r7-faces pass 2: what clothes are made of. Poly Haven fabric scans (CC0) made into grey 256 px detail tiles
// (tools/blender/heads/make_cloth_textures.py: ~27 cm of cloth each) that a garment's colour tints, and plaids woven
// on a canvas from the look's sett (warp x weft with a 2/2 twill), multiplied with the poplin scan and a touch of
// brushing. Materials are shared per (fabric, colour).
import * as THREE from 'three';
import type { Check, RGB } from '../gg/types';
import { crunchTexture } from '../../gfx/crunch';
import { G } from '../../gfx/globals';

/** metres of cloth one texture tile covers */
export const TILE = 0.27;
export type Fabric = 'denim' | 'denimlight' | 'knit' | 'jersey' | 'waffle' | 'linen' | 'canvas' | 'leather' | 'wool' | 'poplin' | 'herringbone' | 'hide';

const loader = new THREE.TextureLoader();
const tiles = new Map<string, THREE.Texture>();
/** a fabric's grey detail tile (shared) */
export function clothTile(f: Fabric): THREE.Texture { return tile(f); }
function tile(f: Fabric): THREE.Texture {
  let t = tiles.get(f);
  if (!t) {
    t = loader.load('assets/humans/cloth_' + f + '.jpg');
    t.colorSpace = THREE.SRGBColorSpace;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    crunchTexture(t);
    tiles.set(f, t);
  }
  return t;
}

const imgs = new Map<string, Promise<HTMLImageElement>>();
function img(f: string): Promise<HTMLImageElement> {
  let p = imgs.get(f);
  if (!p) { p = new Promise((res, rej) => { const i = new Image(); i.onload = () => res(i); i.onerror = rej; i.src = 'assets/humans/' + f; }); imgs.set(f, p); }
  return p;
}

const plaids = new Map<string, THREE.Texture>();
/** a woven check (the look's sett), one tile = TILE metres, a whole number of repeats so it tiles */
export function plaid(c: Check, detail: Fabric = 'poplin'): THREE.Texture {
  const key = JSON.stringify(c) + detail;
  let t = plaids.get(key);
  if (t) return t;
  const S = 256;
  const cv = document.createElement('canvas'); cv.width = S; cv.height = S;
  const g = cv.getContext('2d')!;
  const rep = c.stripes.reduce((a, s) => a + s[1], 0);
  const n = Math.max(1, Math.round(TILE / Math.max(rep, 1e-3)));
  const k = S / (n * rep);   // px per metre of sett
  // thread colour along one axis
  const line: RGB[] = [];
  for (let x = 0; x < S; x++) {
    let u = (x / k) % rep, i = 0;
    while (i < c.stripes.length - 1 && u >= c.stripes[i][1]) { u -= c.stripes[i][1]; i++; }
    line.push(c.stripes[i][0]);
  }
  const im = g.createImageData(S, S), d = im.data;
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    const warp = line[x], weft = line[y];
    // 2/2 twill: the warp floats over two wefts, shifting one each row (diagonal wales); flat weave mixes evenly
    const top = c.twill ? ((x + y) >> 1) & 1 : (x + y) & 1;
    const a = top ? warp : weft, b = top ? weft : warp;
    const o = (y * S + x) * 4;
    d[o] = a[0] * 0.78 + b[0] * 0.22; d[o + 1] = a[1] * 0.78 + b[1] * 0.22; d[o + 2] = a[2] * 0.78 + b[2] * 0.22; d[o + 3] = 255;
  }
  g.putImageData(im, 0, 0);
  if (c.brushed) { g.filter = `blur(${(0.35 + c.brushed * 0.5).toFixed(2)}px)`; g.drawImage(cv, 0, 0); g.filter = 'none'; }
  t = new THREE.CanvasTexture(cv);
  t.colorSpace = THREE.SRGBColorSpace;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  crunchTexture(t);
  const tex = t;
  // the photographed weave on top (same canvas size: the GPU storage stays valid)
  img('cloth_' + detail + '.jpg').then((im2) => {
    g.globalCompositeOperation = 'multiply';
    g.globalAlpha = 0.85;
    g.drawImage(im2, 0, 0, S, S);
    g.globalAlpha = 1; g.globalCompositeOperation = 'source-over';
    // multiply darkens by the tile's mean (~0.78): lift back
    g.globalCompositeOperation = 'screen'; g.fillStyle = 'rgb(38,38,38)'; g.fillRect(0, 0, S, S); g.globalCompositeOperation = 'source-over';
    tex.needsUpdate = true;
  }).catch(() => { /* plain weave */ });
  plaids.set(key, t);
  return t;
}

const mats = new Map<string, THREE.MeshStandardMaterial>();
const css = (c: number[]) => new THREE.Color().setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace);
/** a garment material: a fabric tinted with a colour, or a plaid; vertex colours carry creases and soles */
export function clothMat(fabric: Fabric, col: RGB | null, check?: Check | null, o: { rough?: number; side?: THREE.Side } = {}): THREE.MeshStandardMaterial {
  const key = fabric + '|' + (col ? col.map((v) => v | 0).join(',') : '') + '|' + (check ? JSON.stringify(check) : '') + '|' + (o.rough ?? '') + '|' + (o.side ?? '');
  let m = mats.get(key);
  if (!m) {
    const leather = fabric === 'leather' || fabric === 'hide';
    m = new THREE.MeshStandardMaterial({
      map: check ? plaid(check, fabric) : tile(fabric),
      color: check ? 0xffffff : css(col ?? [200, 200, 200]),
      roughness: o.rough ?? (leather ? 0.55 : 0.93), metalness: 0, vertexColors: true, side: o.side ?? THREE.FrontSide,
    });
    m.name = 'cloth:' + fabric;
    m.onBeforeCompile = (sh) => {
      sh.uniforms.uWet = G.uWet;
      // r8-humans: wrinkles where the body bends (the 'fold' attribute, body/build.ts): a bump from the fold's
      // height, its valleys a shade darker. Meshes without the attribute read (0, 0, 0): no folds
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nattribute vec3 fold;\nvarying vec3 vFold;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvFold = fold;');
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vFold;')
        .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
          if (vFold.z > 0.002) {
            float fph = vFold.x + 1.3 * sin(vFold.y * 2.0 + vFold.x * 0.21);
            float fh = vFold.z * (0.5 + 0.5 * sin(fph)) * 0.0018;
            vec3 fsp = -vViewPosition, fsx = dFdx(fsp), fsy = dFdy(fsp);
            vec2 fdh = vec2(dFdx(fh), dFdy(fh));
            vec3 fr1 = cross(fsy, normal), fr2 = cross(normal, fsx);
            float fdet = dot(fsx, fr1) * faceDirection;
            normal = normalize(abs(fdet) * normal - sign(fdet) * (fdh.x * fr1 + fdh.y * fr2));
            diffuseColor.rgb *= 1.0 - 0.18 * vFold.z * (0.5 - 0.5 * sin(fph));
          }`)
        .replace('#include <common>', '#include <common>\nuniform float uWet;')
        .replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb *= 1.0 - 0.35 * uWet;')
        .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.5, uWet * 0.6);');
    };
    m.customProgramCacheKey = () => 'bushedCloth';
    mats.set(key, m);
  }
  return m;
}
