// Odile's orange cat, asleep in a curl on the counter: a fat curved body, head tucked on the forepaws, ears, the
// tail wrapped round the nose; slow breathing and the odd ear twitch. A pixel tabby coat on a tiny canvas.
import * as THREE from 'three';
import { Mesher, V, tube, lathe, defineMat, hasMat } from '../kit';
import { canvasTex } from '../../gfx/tex';

function ensureCatMat(): void {
  if (hasMat('cat_fur')) return;
  // r9-props: a soft photo-like coat (the 32x16 pixel coat with a 1.45x wrap read as a woven bagel): 128x64, the
  // pale belly along the bottom of the "around" axis, blurred mackerel bands across the length, fine hair streaks;
  // the wrap is exactly once round the body so the bands close
  const c = document.createElement('canvas');
  c.width = 128; c.height = 64;
  const g = c.getContext('2d')!;
  const bg = g.createLinearGradient(0, 0, 0, 64);
  bg.addColorStop(0, '#a85a22'); bg.addColorStop(0.6, '#b8692c'); bg.addColorStop(0.82, '#c98140'); bg.addColorStop(1, '#d9a468');
  g.fillStyle = bg; g.fillRect(0, 0, 128, 64);
  g.filter = 'blur(2.5px)';
  g.fillStyle = 'rgba(92,40,12,0.75)';
  for (let k = 0; k < 4; k++) {
    const x0 = k * 32 + 6;
    g.beginPath();
    g.moveTo(x0, -4);
    for (let y = 0; y <= 46; y += 6) g.lineTo(x0 + Math.sin(y * 0.21 + k) * 4, y);
    for (let y = 46; y >= 0; y -= 6) g.lineTo(x0 + 9 - (y / 46) * 5 + Math.sin(y * 0.17 + k * 2) * 3, y);
    g.closePath(); g.fill();
  }
  g.filter = 'none';
  let sd = 7;
  const rn = (): number => { sd = (sd * 16807) % 2147483647; return sd / 2147483647; };
  for (let i = 0; i < 900; i++) {
    const x = rn() * 128, y = rn() * 64, l = rn() < 0.5;
    g.fillStyle = l ? `rgba(240,200,150,${0.08 + rn() * 0.1})` : `rgba(90,40,12,${0.08 + rn() * 0.12})`;
    g.fillRect(x, y, 3 + rn() * 3, 1);
  }
  const t = canvasTex(c, { repeat: true, srgb: true });
  t.repeat.set(1 / 0.13, 1 / (2 * Math.PI * 0.074));
  defineMat('cat_fur', new THREE.MeshStandardMaterial({ name: 'place_cat_fur', map: t, roughness: 1 }));
}

/** the cat, origin on the surface it sleeps on, curled around +Y; returns the group and its tick */
export function sleepingCat(seed = 1): { group: THREE.Group; tick(dt: number): void } {
  ensureCatMat();
  const ms = new Mesher();
  const R = 0.105, y0 = 0.068;
  // body: an arc of ~260 degrees, hips (start) fatter than the shoulders (end)
  const a0 = -0.5, a1 = 4.0;
  const pts: THREE.Vector3[] = [];
  for (let i = 0; i <= 10; i++) {
    const a = a0 + (a1 - a0) * (i / 10);
    const rr = R * (1 - 0.12 * (i / 10));
    pts.push(V(Math.cos(a) * rr, y0 - 0.012 * (i / 10), Math.sin(a) * rr));
  }
  tube(ms, 'cat_fur', pts, 0.074, 10, { rEnd: 0.058, samples: 16 });
  // round off the hips
  const hips = new THREE.SphereGeometry(0.074, 10, 8);
  ms.geom('cat_fur', hips, new THREE.Matrix4().makeTranslation(pts[0].x, pts[0].y, pts[0].z), 0.26);
  // r9-props: the legs and belly tucked into the middle of the curl, so it is a cat and not a ring
  const mid = new THREE.SphereGeometry(0.08, 12, 8);
  ms.geom('cat_fur', mid, new THREE.Matrix4().makeTranslation(0, y0 - 0.008, 0).multiply(new THREE.Matrix4().makeScale(1.15, 0.72, 1.15)), 0.26);
  mid.dispose();
  hips.dispose();
  // head tucked down at the end of the arc, chin on the paws
  const end = pts[pts.length - 1];
  const ha = a1 + 0.35;
  const head = new THREE.Vector3(Math.cos(ha) * R * 0.9, y0 + 0.004, Math.sin(ha) * R * 0.9); // r9-props: head up on the hips
  const hg = new THREE.SphereGeometry(0.062, 12, 9);
  hg.scale(1.08, 0.86, 1);
  ms.geom('cat_fur', hg, new THREE.Matrix4().makeTranslation(head.x, head.y, head.z), 0.26);
  hg.dispose();
  // muzzle
  const mz = new THREE.SphereGeometry(0.026, 8, 6);
  const md = new THREE.Vector3(-Math.sin(ha), 0, Math.cos(ha));
  ms.geom('cat_fur', mz, new THREE.Matrix4().makeTranslation(head.x + md.x * 0.05, head.y - 0.014, head.z + md.z * 0.05), 0.26);
  mz.dispose();
  // ears: little cones leaning back from the top of the head
  const side = new THREE.Vector3(Math.cos(ha), 0, Math.sin(ha));
  const ears = new THREE.Group();
  for (const s of [-1, 1]) {
    const em = new Mesher();
    em.pushT(0, 0, 0);
    lathe(em, 'cat_fur', [[0.024, 0], [0.014, 0.026], [0.001, 0.044]], 5); // r9-props: bigger ears read at a glance
    em.pop();
    const ear = em.build({ name: 'cat_ear' });
    ear.position.set(head.x + side.x * s * 0.032 - md.x * 0.01, head.y + 0.04, head.z + side.z * s * 0.03 - md.z * 0.01);
    ear.rotation.set(-0.35 * Math.sign(md.z || 1), 0, s * 0.3);
    ears.add(ear);
  }
  // tail: from under the hips round the outside to the nose
  const tp: THREE.Vector3[] = [];
  for (let i = 0; i <= 8; i++) {
    const a = a0 - 0.2 - (i / 8) * 2.3;
    const rr = R + 0.06 + 0.01 * Math.sin(i);
    tp.push(V(Math.cos(a) * rr, 0.02, Math.sin(a) * rr));
  }
  tube(ms, 'cat_fur', tp, 0.022, 7, { rEnd: 0.016, samples: 14 });
  void end;
  const body = ms.build({ name: 'cat_body' });
  const group = new THREE.Group();
  group.name = 'cat';
  const breathe = new THREE.Group();
  breathe.add(body, ears);
  group.add(breathe);
  group.traverse((o) => { const m = o as THREE.Mesh; if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
  let t = seed * 3.1, twitch = 4 + seed;
  return {
    group,
    tick(dt: number) {
      t += dt;
      const b = Math.sin(t * 1.6);
      breathe.scale.set(1 + 0.012 * b, 1 + 0.035 * b, 1 + 0.012 * b);
      twitch -= dt;
      const ear = ears.children[0];
      if (twitch < 0) { twitch = 5 + ((t * 37) % 9); }
      if (ear) ear.rotation.y = twitch < 0.25 ? Math.sin(twitch * 60) * 0.4 : 0;
    },
  };
}
