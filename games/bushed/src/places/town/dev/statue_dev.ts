// dev page: Boog's statue under a low golden sun, three views (3/4 front, the face, from the road below)
import * as THREE from 'three';
import { buildBoogStatue } from '../statue';
import { loadTownFonts } from '../signs';
const c = document.getElementById('c') as HTMLCanvasElement;
const W = 480, H = 640;
c.width = W * 3; c.height = H;
const r = new THREE.WebGLRenderer({ canvas: c, antialias: true });
r.toneMapping = THREE.ACESFilmicToneMapping; r.toneMappingExposure = 1.0;
r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
r.setScissorTest(true);
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x9ab4d0);
scene.fog = new THREE.Fog(0xc8b8a0, 40, 200);
scene.add(new THREE.HemisphereLight(0xa8c0e0, 0x5a4a30, 1.1));
const sun = new THREE.DirectionalLight(0xffc88a, 3.2);
sun.position.set(-30, 12, -6); sun.castShadow = true; sun.shadow.mapSize.set(2048, 2048);
Object.assign(sun.shadow.camera, { left: -8, right: 8, top: 10, bottom: -2, near: 1, far: 80 });
scene.add(sun);
const ground = new THREE.Mesh(new THREE.PlaneGeometry(80, 80), new THREE.MeshStandardMaterial({ color: 0x6a7a4a, roughness: 1 }));
ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
(async () => {
  await loadTownFonts();
  const s = await buildBoogStatue();
  scene.add(s.group);
  await new Promise((res) => setTimeout(res, 1200));
  const views: [THREE.Vector3, THREE.Vector3, number][] = [
    [new THREE.Vector3(6, 4.5, 10.5), new THREE.Vector3(0.4, 4.2, 0), 40],
    [new THREE.Vector3(1.2, 6.6, 4.2), new THREE.Vector3(0, 6.1, 0.6), 30],
    [new THREE.Vector3(-3, 1.6, 9), new THREE.Vector3(0.5, 5, 0), 50],
  ];
  views.forEach(([p, l, fov], i) => {
    const cam = new THREE.PerspectiveCamera(fov, W / H, 0.1, 300);
    cam.position.copy(p); cam.lookAt(l);
    r.setViewport(i * W, 0, W, H); r.setScissor(i * W, 0, W, H);
    r.render(scene, cam);
  });
  (window as any).__done = true;
})();
