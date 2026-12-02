// The flock birds' test page (src/world/fauna/flock.html): every species perched and in flight, for contact sheets.
//   window.__flock.grid({ tile, poses })   a PNG data URL: one row per species, a tile per pose
import * as THREE from 'three';
import { FlockMesh } from '../../creatures/birds/flockmesh';
import { FLOCK_SPECIES } from '../../creatures/birds/flockspecies';

const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.shadowMap.enabled = true;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene(); scene.background = new THREE.Color(0x7d8a7a);
scene.add(new THREE.HemisphereLight(0xd8e4f0, 0x50483a, 1.2));
const sun = new THREE.DirectionalLight(0xfff0d8, 2.4); sun.position.set(2, 5, 3); scene.add(sun);
const cam = new THREE.PerspectiveCamera(30, 1, 0.005, 50);
const meshes = new Map<string, FlockMesh>();
for (const [id, s] of Object.entries(FLOCK_SPECIES)) { const m = new FlockMesh(s, 4); meshes.set(id, m); }

type Pose = 'perch' | 'up' | 'down' | 'glide' | 'look';
function pose(fm: FlockMesh, p: Pose) {
  fm.begin();
  const fold = p === 'perch' || p === 'look' ? 1 : 0;
  const phase = p === 'up' ? Math.PI / 2 : p === 'down' ? -Math.PI / 2 : 0;
  const amp = p === 'glide' ? 0 : 0.9;
  fm.add(0, 0, 0, 0.6, 0, 0, 1, phase, fold, p === 'look' ? 0.9 : 0, p === 'look' ? 0.4 : 0, amp, p === 'glide' ? 0.08 : 0);
  fm.end();
}
async function grid(o: { tile?: number; poses?: Pose[]; only?: string[] } = {}): Promise<string> {
  const tile = o.tile ?? 200, poses = o.poses ?? ['perch', 'look', 'up', 'down', 'glide'], ids = o.only ?? [...meshes.keys()];
  renderer.setSize(tile * poses.length, tile * ids.length, false);
  renderer.setScissorTest(true);
  for (let r = 0; r < ids.length; r++) {
    const fm = meshes.get(ids[r])!; scene.add(fm.mesh);
    const b = fm.bird;
    for (let c = 0; c < poses.length; c++) {
      pose(fm, poses[c]);
      const fly = poses[c] !== 'perch' && poses[c] !== 'look';
      const size = fly ? Math.max(b.length, fm.species.shape.span * 2.2) : Math.max(b.length * 0.8, (b.yb + fm.species.shape.neck * 0.8 + fm.species.shape.head) * 1.1);
      const tgt = new THREE.Vector3(0, fly ? b.yb : (b.yb + fm.species.shape.neck * 0.8 + fm.species.shape.head) * 0.55, 0.0);
      const dir = fly ? new THREE.Vector3(0.5, 0.75, 0.6).normalize() : new THREE.Vector3(1, 0.25, 0.55).normalize();
      const d = size * 0.6 / Math.sin(THREE.MathUtils.degToRad(15));
      cam.position.copy(tgt).addScaledVector(dir, d); cam.near = d * 0.05; cam.far = d * 5; cam.aspect = 1; cam.updateProjectionMatrix(); cam.lookAt(tgt);
      const x = c * tile, y = (ids.length - 1 - r) * tile;
      renderer.setViewport(x, y, tile, tile); renderer.setScissor(x, y, tile, tile);
      renderer.render(scene, cam);
    }
    scene.remove(fm.mesh);
  }
  renderer.setScissorTest(false);
  return renderer.domElement.toDataURL('image/png');
}
const api = { ready: true, grid, meshes, scene, renderer };
(window as unknown as { __flock: typeof api }).__flock = api;
