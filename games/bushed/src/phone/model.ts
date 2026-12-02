// The phone itself: a mid-range handset in a scuffed tan rubber rugged case, toughened glass over the screen (a clear
// coat that catches the light, a faint fingerprint-smudged sheen), a hairline crack across one corner, a two-lens
// camera bump with glass lenses in metal rings and a flash, side buttons. Real size (71.5 x 150 x 9 mm in the case). The screen is
// two planes: the viewfinder (a render target, behind) and the UI canvas (in front, transparent where the
// viewfinder shows through). Origin at the centre of the screen; the screen faces +Z; +Y is the top of the phone.
import * as THREE from 'three';
import { crunchTexture } from '../gfx/crunch';

export const PHONE = { w: 0.0715, h: 0.15, d: 0.0095, sw: 0.0645, sh: 0.1375, r: 0.0095 };

function roundedRect(w: number, h: number, r: number): THREE.Shape {
  const s = new THREE.Shape();
  const x = -w / 2, y = -h / 2;
  s.moveTo(x + r, y);
  s.lineTo(x + w - r, y); s.quadraticCurveTo(x + w, y, x + w, y + r);
  s.lineTo(x + w, y + h - r); s.quadraticCurveTo(x + w, y + h, x + w - r, y + h);
  s.lineTo(x + r, y + h); s.quadraticCurveTo(x, y + h, x, y + h - r);
  s.lineTo(x, y + r); s.quadraticCurveTo(x, y, x + r, y);
  return s;
}

/** the case's surface: a tan rubber with grip texture, worn shiny at the corners, scratches (painted to a canvas) */
function caseTexture(): THREE.Texture {
  const c = document.createElement('canvas');
  c.width = 256; c.height = 512;
  const g = c.getContext('2d')!;
  g.fillStyle = '#8a7658'; g.fillRect(0, 0, 256, 512);
  let s = 7;
  const R = () => { s = (s * 16807) % 2147483647; return s / 2147483647; };
  for (let i = 0; i < 5000; i++) { g.fillStyle = R() < 0.5 ? 'rgba(255,240,210,0.06)' : 'rgba(40,28,14,0.08)'; g.fillRect(R() * 256, R() * 512, 1 + R() * 2, 1 + R() * 2); }
  // diagonal grip ribs on the back
  g.strokeStyle = 'rgba(40,28,14,0.18)'; g.lineWidth = 2;
  for (let k = -512; k < 512; k += 9) { g.beginPath(); g.moveTo(k, 512); g.lineTo(k + 512, 0); g.stroke(); }
  // scuffs
  for (let i = 0; i < 40; i++) { g.strokeStyle = `rgba(230,220,200,${0.1 + R() * 0.2})`; g.lineWidth = 0.6 + R(); g.beginPath(); const x = R() * 256, y = R() * 512; g.moveTo(x, y); g.lineTo(x + (R() - 0.5) * 40, y + (R() - 0.5) * 12); g.stroke(); }
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 4;
  return crunchTexture(t);   // the case's texels like the world's (the screen stays crisp: keepSmooth below)
}

export interface PhoneMesh {
  root: THREE.Group;
  /** the UI canvas plane (front) and the viewfinder plane (behind it) */
  ui: THREE.Mesh;
  view: THREE.Mesh;
  /** where the camera lens is (local), looking out of the back (-Z) */
  lens: THREE.Object3D;
  setBrightness(b: number): void;
}

export function buildPhoneMesh(uiTex: THREE.Texture, viewTex: THREE.Texture): PhoneMesh {
  // the screen (the app UI, the chibi Boog, the viewfinder) is never crunched
  uiTex.userData.keepSmooth = true;
  viewTex.userData.keepSmooth = true;
  const root = new THREE.Group();
  root.name = 'phone';
  const caseMat = new THREE.MeshPhysicalMaterial({ map: caseTexture(), roughness: 0.82, metalness: 0, sheen: 0.4, sheenRoughness: 0.8, sheenColor: new THREE.Color(0x8a7a60) });
  const bezelMat = new THREE.MeshPhysicalMaterial({ color: 0x08080a, roughness: 0.2, metalness: 0.1, clearcoat: 1, clearcoatRoughness: 0.04 });
  const lensMat = new THREE.MeshPhysicalMaterial({ color: 0x030406, roughness: 0.04, metalness: 0.2, clearcoat: 1, clearcoatRoughness: 0.02, iridescence: 0.6, iridescenceIOR: 1.4 });
  const ringMat = new THREE.MeshStandardMaterial({ color: 0xa8a49c, roughness: 0.28, metalness: 0.9 });
  // the case: an extruded rounded slab with soft bevelled edges
  const shape = roundedRect(PHONE.w - 0.003, PHONE.h - 0.003, PHONE.r);
  const caseGeo = new THREE.ExtrudeGeometry(shape, { depth: PHONE.d - 0.003, bevelEnabled: true, bevelThickness: 0.0015, bevelSize: 0.0015, bevelSegments: 4, curveSegments: 8 });
  caseGeo.translate(0, 0, -(PHONE.d - 0.003) - 0.0012);
  // planar uvs over the back
  const pos = caseGeo.getAttribute('position') as THREE.BufferAttribute, uv = caseGeo.getAttribute('uv') as THREE.BufferAttribute;
  for (let i = 0; i < pos.count; i++) uv.setXY(i, pos.getX(i) / PHONE.w + 0.5, pos.getY(i) / PHONE.h + 0.5);
  const body = new THREE.Mesh(caseGeo, caseMat);
  body.castShadow = true;
  root.add(body);
  // the black glass face inside the case lip
  const face = new THREE.Mesh(new THREE.ShapeGeometry(roundedRect(PHONE.w - 0.0055, PHONE.h - 0.0055, PHONE.r * 0.8), 6), bezelMat);
  face.position.z = 0.0004;
  root.add(face);
  // the viewfinder (behind) and the UI (in front): the screen
  const sGeo = new THREE.PlaneGeometry(PHONE.sw, PHONE.sh);
  const viewMat = new THREE.MeshBasicMaterial({ map: viewTex, toneMapped: false });
  const view = new THREE.Mesh(sGeo, viewMat);
  view.position.z = 0.0007;
  view.visible = false;
  const uiMat = new THREE.MeshBasicMaterial({ map: uiTex, transparent: true, toneMapped: false, depthWrite: false });
  const ui = new THREE.Mesh(sGeo, uiMat);
  ui.position.z = 0.0009;
  ui.renderOrder = 2;
  // the cover glass: a smooth clear layer over the screen that picks up the key light and a smudged sheen
  const sheen = document.createElement('canvas'); sheen.width = 128; sheen.height = 256;
  const sg = sheen.getContext('2d')!;
  const lg = sg.createLinearGradient(0, 0, 128, 256);
  lg.addColorStop(0, 'rgba(255,255,255,0.10)'); lg.addColorStop(0.35, 'rgba(255,255,255,0.02)'); lg.addColorStop(0.5, 'rgba(255,255,255,0.06)'); lg.addColorStop(1, 'rgba(255,255,255,0.0)');
  sg.fillStyle = lg; sg.fillRect(0, 0, 128, 256);
  for (let i = 0; i < 40; i++) { sg.strokeStyle = 'rgba(255,255,255,0.035)'; sg.lineWidth = 6 + Math.random() * 8; sg.beginPath(); const x = Math.random() * 128, y = 120 + Math.random() * 130; sg.arc(x, y, 8 + Math.random() * 10, 0, 2.5); sg.stroke(); }
  const sheenTex = new THREE.CanvasTexture(sheen); sheenTex.colorSpace = THREE.SRGBColorSpace; sheenTex.userData.keepSmooth = true;
  const glass = new THREE.Mesh(sGeo, new THREE.MeshPhysicalMaterial({ color: 0x000000, transparent: true, opacity: 1, roughness: 0.04, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.03,
    emissiveMap: sheenTex, emissive: new THREE.Color(1, 1, 1), alphaMap: sheenTex, depthWrite: false, blending: THREE.AdditiveBlending }));
  glass.position.z = 0.0011;
  glass.renderOrder = 3;
  root.add(view, ui, glass);
  // the camera bump: two lenses and a flash, top left of the back
  const bump = new THREE.Mesh(new THREE.ExtrudeGeometry(roundedRect(0.026, 0.042, 0.007), { depth: 0.0015, bevelEnabled: true, bevelThickness: 0.0006, bevelSize: 0.0006, bevelSegments: 2 }), bezelMat);
  bump.position.set(-PHONE.w / 2 + 0.019, PHONE.h / 2 - 0.027, -PHONE.d - 0.0003);
  bump.rotation.y = Math.PI;
  root.add(bump);
  const lens = new THREE.Object3D();
  for (const [dy, r] of [[0.009, 0.0062], [-0.009, 0.0062]] as const) {
    const ring = new THREE.Mesh(new THREE.CylinderGeometry(r, r, 0.0016, 24), ringMat);
    ring.rotation.x = Math.PI / 2;
    ring.position.set(-PHONE.w / 2 + 0.019, PHONE.h / 2 - 0.027 + dy, -PHONE.d - 0.0022);
    const glass = new THREE.Mesh(new THREE.CircleGeometry(r * 0.72, 24), lensMat);
    glass.position.set(ring.position.x, ring.position.y, -PHONE.d - 0.0031);
    glass.rotation.y = Math.PI;
    root.add(ring, glass);
  }
  lens.position.set(-PHONE.w / 2 + 0.019, PHONE.h / 2 - 0.018, -PHONE.d - 0.004);
  lens.rotation.y = Math.PI;   // looks out of the back
  root.add(lens);
  const flash = new THREE.Mesh(new THREE.CircleGeometry(0.0024, 12), new THREE.MeshStandardMaterial({ color: 0xf2e8c8, emissive: 0x302818, roughness: 0.3 }));
  flash.position.set(-PHONE.w / 2 + 0.031, PHONE.h / 2 - 0.02, -PHONE.d - 0.0026);
  flash.rotation.y = Math.PI;
  root.add(flash);
  // side buttons (power, volume)
  for (const [y, l] of [[0.03, 0.012], [0.052, 0.018]] as const) {
    const b = new THREE.Mesh(new THREE.BoxGeometry(0.0016, l, 0.003), caseMat);
    b.position.set(PHONE.w / 2 + 0.0004, y - 0.01, -PHONE.d / 2);
    root.add(b);
  }
  root.traverse((o) => { o.frustumCulled = false; });
  return {
    root, ui, view, lens,
    setBrightness(b: number) { uiMat.color.setScalar(b); viewMat.color.setScalar(b); },
  };
}
