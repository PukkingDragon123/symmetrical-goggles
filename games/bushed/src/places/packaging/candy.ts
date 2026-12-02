// Penny candy and chocolate bars for Pruneau's candy case (round 7 photoreal pass): glossy sugar-glazed
// jawbreakers, sugar-coated gumdrops, twisted licorice, and wrapped bars from the packaging atlas. Written straight
// into the dressing's Mesher; the candy materials are physical (clearcoat over a sugar-dusted base) with the
// store's reflection probe.
import * as THREE from 'three';
import { Mesher, V, lathe, tube, defineMat, hasMat } from '../kit';
import { envLit, ensurePackMats } from './mats';
import { pieceUV } from './forms';

const COLORS: [string, number][] = [['r', 0xc8202a], ['y', 0xf0be28], ['g', 0x38a048], ['p', 0xe0609a], ['o', 0xf07818], ['w', 0xf2eee2], ['b', 0x2848b0], ['k', 0x2a1612]];
let done = false;
let sugarN: THREE.Texture | null = null;

function sugarNormal(): THREE.Texture {
  if (sugarN) return sugarN;
  const N = 128, c = document.createElement('canvas');
  c.width = c.height = N;
  const g = c.getContext('2d')!;
  const img = g.createImageData(N, N);
  for (let i = 0; i < N * N; i++) {
    const r = Math.random(), s = Math.random();
    img.data[i * 4] = 128 + (r - 0.5) * 70; img.data[i * 4 + 1] = 128 + (s - 0.5) * 70; img.data[i * 4 + 2] = 255; img.data[i * 4 + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  sugarN = new THREE.CanvasTexture(c);
  sugarN.wrapS = sugarN.wrapT = THREE.RepeatWrapping;
  sugarN.repeat.set(40, 40);
  return sugarN;
}

/** candy_<c> (glazed, clearcoat) and sugar_<c> (sugar coated) for c in r y g p o w b k */
export function ensureCandyMats(): void {
  if (done) return;
  done = true;
  ensurePackMats();
  for (const [k, col] of COLORS) {
    if (!hasMat(`candy_${k}`)) defineMat(`candy_${k}`, envLit(new THREE.MeshPhysicalMaterial({ name: `candy_${k}`, color: col, roughness: 0.32, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.08 }), 0.4, 1.1));
    if (!hasMat(`sugar_${k}`)) defineMat(`sugar_${k}`, envLit(new THREE.MeshPhysicalMaterial({ name: `sugar_${k}`, color: col, roughness: 0.75, metalness: 0, sheen: 1, sheenRoughness: 0.4, sheenColor: new THREE.Color(0xffffff), normalMap: sugarNormal(), normalScale: new THREE.Vector2(0.6, 0.6) }), 0.4, 0.4));
  }
}

export const CANDY_KEYS = COLORS.map(([k]) => k);

/** a glazed jawbreaker / gumball of radius r (m) sitting at y */
export function jawbreaker(ms: Mesher, k: string, x: number, y: number, z: number, r: number): void {
  ms.pushT(x, y, z);
  const p: [number, number][] = [];
  for (let i = 0; i <= 8; i++) { const a = -Math.PI / 2 + (i / 8) * Math.PI; p.push([Math.max(0.0001, Math.cos(a) * r), r + Math.sin(a) * r]); }
  lathe(ms, `candy_${k}`, p, 12);
  ms.pop();
}

/** a sugar-coated gumdrop */
export function gumdrop(ms: Mesher, k: string, x: number, y: number, z: number, s: number, ry = 0): void {
  ms.pushT(x, y, z, ry);
  lathe(ms, `sugar_${k}`, [[0.0001, 0], [0.009 * s, 0], [0.0095 * s, 0.003 * s], [0.008 * s, 0.009 * s], [0.0045 * s, 0.0135 * s], [0.0001, 0.015 * s]], 10);
  ms.pop();
}

/** a twisted licorice stick lying along its yaw */
export function licorice(ms: Mesher, k: string, x: number, y: number, z: number, len: number, ry = 0): void {
  ms.pushT(x, y, z, ry);
  const pts: THREE.Vector3[] = [];
  for (let i = 0; i <= 10; i++) pts.push(V(-len / 2 + (i / 10) * len, 0.004 + Math.sin(i * 0.9) * 0.0008, Math.cos(i * 0.7) * 0.001));
  for (let s = 0; s < 3; s++) {
    const tw = pts.map((p, i) => V(p.x, p.y + Math.cos(i * 1.6 + s * 2.09) * 0.0018, p.z + Math.sin(i * 1.6 + s * 2.09) * 0.0018));
    tube(ms, `candy_${k}`, tw, 0.0022, 5, { samples: 20 });
  }
  ms.pop();
}

/** a wrapped chocolate bar (row 0..3 of the 'bars' piece) lying flat, front up, 90 x 36 x 9 mm, centred */
export function chocolateBar(ms: Mesher, row: number): void {
  ensurePackMats();
  const p = pieceUV('bars');
  const y0 = row * 36, y1 = y0 + 36;
  const W = 0.045, D = 0.018, H = 0.009;
  const f = (x: number, y: number) => p.uv(x, y);
  // front (top face), back (bottom), the long sides take the accent stripe, crimped ends
  ms.quad('pk', V(-W, H, D), V(W, H, D), V(W, H, -D), V(-W, H, -D), f(0, y1), f(90, y1), f(90, y0), f(0, y0));
  ms.quad('pk', V(-W, 0, -D), V(W, 0, -D), V(W, 0, D), V(-W, 0, D), f(90, y0), f(180, y0), f(180, y1), f(90, y1));
  ms.quad('pk', V(-W, 0, D), V(W, 0, D), V(W, H, D), V(-W, H, D), f(0, y1 - 0.5), f(90, y1 - 0.5), f(90, y1 - 3), f(0, y1 - 3));
  ms.quad('pk', V(W, 0, -D), V(-W, 0, -D), V(-W, H, -D), V(W, H, -D), f(0, y0 + 0.5), f(90, y0 + 0.5), f(90, y0 + 3), f(0, y0 + 3));
  for (const s of [-1, 1]) {
    const x = s * W, e = s * 0.006;
    ms.quad('pk_ds', V(x, H * 0.3, D), V(x + e, H * 0.5, D * 0.9), V(x + e, H * 0.5, -D * 0.9), V(x, H * 0.3, -D), f(1, y1), f(4, y1), f(4, y0), f(1, y0));
    ms.quad('pk_ds', V(x, 0, D), V(x, 0, -D), V(x, H, -D), V(x, H, D), f(1, y1), f(1, y0), f(3, y0), f(3, y1));
  }
}
