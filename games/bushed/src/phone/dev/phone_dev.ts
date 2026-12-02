// dev page: the phone's screens side by side (home, maps on foot, maps driving with the turn banner and Boog talking,
// camera, gallery, a "No connection" app), drawn with a stand-in game around the real layout
import * as THREE from 'three';
import { Phone } from '../phone';
import { routeToStore } from '../../game/cinematic/tutorial';
import { loadTownFonts } from '../../places/town/signs';
const c = document.getElementById('c') as HTMLCanvasElement;
const W = 480, H = 1024, S = 0.5;
c.width = W * S * 7 + 80; c.height = H * S + 20;
const g2 = c.getContext('2d')!;
const gl = new THREE.WebGLRenderer({ canvas: document.createElement('canvas') });
const scene = new THREE.Scene();
scene.background = new THREE.Color(0x88a0b8);
scene.add(new THREE.HemisphereLight(0xffeedd, 0x334422, 2));
const m = new THREE.Mesh(new THREE.TorusKnotGeometry(1, 0.3), new THREE.MeshStandardMaterial({ color: 0xc08040 }));
m.position.set(0, 1.5, -5); scene.add(m);
const camera = new THREE.PerspectiveCamera(60, 16 / 9, 0.1, 1000);
camera.position.set(0, 1.6, 0);
const truckRoot = new THREE.Object3D();
truckRoot.position.set(-664, 18, -612); truckRoot.rotation.y = 0;
const events = { m: new Map(), on(e: string, f: (d: unknown) => void) { (this.m.get(e) ?? this.m.set(e, []).get(e)).push(f); }, emit(e: string, d?: unknown) { for (const f of this.m.get(e) ?? []) f(d); } };
const game: any = { scene, view: new THREE.Scene(), camera, viewCam: camera, R: { gl }, player: { pos: new THREE.Vector3(-664, 18, -612), yaw: 0, enabled: true },
  mode: 'walk', hour: 18.2, day: 0, updaters: [], events, flags: new Set(), truck: { root: truckRoot, speed: 9, occupied: true }, photos: [] };
(async () => {
  await loadTownFonts();
  const phone = new Phone(game);
  const draw = (phone as any).draw.bind(phone);
  const frames: HTMLCanvasElement[] = [];
  const grab = () => { const f = document.createElement('canvas'); f.width = W; f.height = H; f.getContext('2d')!.drawImage(phone.canvas, 0, 0); frames.push(f); };
  // build the relief fully
  for (let i = 0; i < 20; i++) phone.apps.maps.update(0.05);
  phone.app = 'home'; (phone as any).sel = 0; draw(); grab();
  phone.app = 'maps'; phone.wake(); (phone as any).splashT = 1.2; draw(); grab(); (phone as any).splashT = 0; (phone as any).notice = null;
  phone.app = 'maps'; game.mode = 'walk'; phone.apps.maps.zoom = 0.32; draw(); grab();
  game.mode = 'drive';
  void phone.apps.maps.setRoute(routeToStore(game, { x: -668.25, z: -622.5 }), { name: 'Pruneau\'s · Kettle Lake' });
  void phone.apps.maps.say('Now left onto Highway Eleven. Left is the hand that makes an L. Mostly.', { pose: 'point' });
  for (let i = 0; i < 60; i++) { phone.apps.maps.update(1 / 30); }
  draw(); grab();
  // camera: render the stand-in scene into the viewfinder, then draw the UI over it
  phone.app = 'camera'; phone.apps.camera.renderView(true); draw();
  const cf = document.createElement('canvas'); cf.width = W; cf.height = H;
  { const px = new Uint8Array(270 * 480 * 4); const rt = new THREE.WebGLRenderTarget(270, 480); gl.setRenderTarget(rt); gl.render(scene, phone.apps.camera.cam); gl.readRenderTargetPixels(rt, 0, 0, 270, 480, px); gl.setRenderTarget(null);
    const tc = document.createElement('canvas'); tc.width = 270; tc.height = 480; const im = tc.getContext('2d')!.createImageData(270, 480);
    for (let y = 0; y < 480; y++) im.data.set(px.subarray((479 - y) * 270 * 4, (480 - y) * 270 * 4), y * 270 * 4); tc.getContext('2d')!.putImageData(im, 0, 0);
    cf.getContext('2d')!.drawImage(tc, 0, 0, W, H); cf.getContext('2d')!.drawImage(phone.canvas, 0, 0); frames.push(cf); }
  phone.app = 'gallery'; draw(); grab();
  phone.app = 'messages'; draw(); grab();
  g2.fillStyle = '#2a2622'; g2.fillRect(0, 0, c.width, c.height);
  frames.forEach((f, i) => g2.drawImage(f, 10 + i * (W * S + 10), 10, W * S, H * S));
  (window as any).__done = true;
})();
