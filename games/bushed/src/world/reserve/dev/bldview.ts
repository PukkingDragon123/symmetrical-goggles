// r12-buildings dev page (bldview.html): every realistic building model in a row on a grass plane, through the game's
// renderer, sky and shared building materials. window.__view(name, [eye], [look]) points the camera (building-local
// coordinates); window.__shot() renders and returns a JPEG data URL. ?hour=h, ?b=a,b,c to load only some.
import * as THREE from 'three';
import { Renderer } from '../../../gfx/renderer';
import { Sky } from '../../../gfx/sky';
import { G } from '../../../gfx/globals';
import { loadTex } from '../../../gfx/tex';
import { Site, windowMat } from '../kit';
import { BUILDINGS, preloadBuildings, placeBuilding, doorLeaf } from '../buildings';

const q = new URLSearchParams(location.search);
const W = window as unknown as Record<string, unknown>;
const canvas = document.getElementById('game') as HTMLCanvasElement;
const R = new Renderer(canvas);
R.pixel = 1;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(55, 16 / 9, 0.05, 900);
const sky = new Sky(scene);
sky.shadowSize = 40;
const hour = Number(q.get('hour') ?? 10.5);
const names = (q.get('b') ? q.get('b')!.split(',') : [...BUILDINGS]);
const SP = 45;
const origin: Record<string, THREE.Vector3> = {};

const gmat = new THREE.MeshStandardMaterial({ roughness: 1, map: loadTex('terrain/forest_floor_albedo.png', { repeat: true }), normalMap: loadTex('terrain/forest_floor_normal.png', { repeat: true, srgb: false }) });
const gg = new THREE.PlaneGeometry(SP * names.length + 60, 80); gg.rotateX(-Math.PI / 2);
const uv = gg.attributes.uv as THREE.BufferAttribute; for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) * (SP * names.length + 60) / 2, uv.getY(i) * 40);
const ground = new THREE.Mesh(gg, gmat); ground.receiveShadow = true; ground.position.set((SP * (names.length - 1)) / 2, 0, 0); scene.add(ground);

async function main(): Promise<void> {
  await preloadBuildings(names);
  names.forEach((n, i) => {
    const s = new Site(`v_${n}`, i * SP, 0).frame(i * SP, 0, 0, 0);
    const glass = n === 'tower' ? null : s.ms.extra.get(windowMat(s.ms, n === 'comfort' || n === 'outhouse' ? 'empty' : 'house', i)) ?? null;
    placeBuilding(s, n, 0, 0, 0, glass);
    // the leaves, shut, where the game hangs them
    const meta = (s.group.children[0]?.children.find((c) => c.userData.bld)?.userData.bld) as string | undefined;
    if (meta) {
      const m = JSON.parse(meta) as { doors: { x: number; y: number; z: number; ry: number }[] };
      m.doors.forEach((d, k) => { const l = doorLeaf(n, k, glass); if (l) s.put(l, d.x, d.y, d.z, d.ry); });
    }
    scene.add(s.group);
    origin[n] = new THREE.Vector3(i * SP, 0, 0);
  });
  W.__ready = true;
}
W.__view = (n: string, eye: number[], look: number[]) => {
  const o = origin[n] ?? new THREE.Vector3();
  camera.position.set(o.x + eye[0], eye[1], o.z + eye[2]);
  camera.lookAt(o.x + look[0], look[1], o.z + look[2]);
};
function draw(): void {
  G.uCamPos.value.copy(camera.position);
  sky.update(hour, camera.position, { cloud: 0.3, rain: 0, fog: 0.02, storm: 0 }, R.grade, G.uTime.value);
  R.sunDir.copy(sky.sunDir); R.sunColor.copy(sky.sun.color); R.fogColor.copy(sky.fogColor);
  R.render(scene, camera);
}
W.__shot = () => { draw(); draw(); return canvas.toDataURL('image/jpeg', 0.9); };
function onResize(): void { R.resize(); const [w, h] = R.internalSize; camera.aspect = w / h; camera.updateProjectionMatrix(); }
addEventListener('resize', onResize); onResize();
main().catch((e) => { console.error(e); W.__ready = true; });
