// Drag and drop helpers for the hands (./hands.ts):
//   - viewToWorld / worldToView: the viewmodel camera has a narrower field of view than the world camera, so a
//     thing moving between the two scenes keeps its place on screen by scaling its camera-space depth (a view-space
//     point (x, y, z) looks exactly like the world camera-space point (x, y, z * r), r = tan(fovV/2) / tan(fovW/2))
//   - restPose: how a thing comes to rest on a surface: the orientation it has in your hands, settled onto whichever
//     face is most nearly down, keeping its heading; pushed out of walls it would poke into
//   - Ghost: a translucent copy of the carried thing where it would land (shared geometry, one material)
//   - flight: the short, eased arc from the hand to where it lands, with a soft settle at the end
import * as THREE from 'three';
import { physics, GROUP } from '../physics/physics';

const _m = new THREE.Matrix4(), _m2 = new THREE.Matrix4(), _p = new THREE.Vector3(), _s = new THREE.Vector3(), _q = new THREE.Quaternion();
const _v = new THREE.Vector3(), _v2 = new THREE.Vector3(), _dn = new THREE.Vector3(0, -1, 0), _up = new THREE.Vector3(0, 1, 0);

/** depth ratio between the viewmodel camera and the world camera */
export function fovRatio(world: THREE.PerspectiveCamera, view: THREE.PerspectiveCamera): number {
  return Math.tan(THREE.MathUtils.degToRad(view.fov) / 2) / Math.tan(THREE.MathUtils.degToRad(world.fov) / 2);
}

/** a viewmodel object's apparent world pose (position, rotation, scale) */
export function viewToWorld(obj: THREE.Object3D, world: THREE.PerspectiveCamera, view: THREE.PerspectiveCamera, outP: THREE.Vector3, outQ: THREE.Quaternion): void {
  obj.updateWorldMatrix(true, false);
  obj.matrixWorld.decompose(outP, outQ, _s);
  outP.z *= fovRatio(world, view);
  world.updateMatrixWorld();
  outP.applyMatrix4(world.matrixWorld);
  _q.setFromRotationMatrix(_m.extractRotation(world.matrixWorld));
  outQ.premultiply(_q);
}

/** a world object's matrix as the viewmodel camera would have to draw it to look the same (for the hand-off) */
export function worldToView(obj: THREE.Object3D, world: THREE.PerspectiveCamera, view: THREE.PerspectiveCamera, out: THREE.Matrix4): THREE.Matrix4 {
  obj.updateWorldMatrix(true, false);
  world.updateMatrixWorld();
  _m.copy(world.matrixWorld).invert().multiply(obj.matrixWorld);
  _m.decompose(_p, _q, _s);
  _p.z /= fovRatio(world, view);
  return out.compose(_p, _q, _s);
}

/** bounds of an object in its own frame (its children's geometry, scaled; its own transform ignored) */
export function localBounds(obj: THREE.Object3D, out = new THREE.Box3()): THREE.Box3 {
  out.makeEmpty();
  obj.updateWorldMatrix(true, true);
  const inv = _m2.copy(obj.matrixWorld).invert();
  obj.traverse((c) => {
    const m = c as THREE.Mesh;
    if (!m.isMesh || !m.geometry) return;
    if (!m.geometry.boundingBox) m.geometry.computeBoundingBox();
    const b = m.geometry.boundingBox!;
    _m.multiplyMatrices(inv, m.matrixWorld);
    for (let i = 0; i < 8; i++) {
      _v.set(i & 1 ? b.max.x : b.min.x, i & 2 ? b.max.y : b.min.y, i & 4 ? b.max.z : b.min.z).applyMatrix4(_m);
      out.expandByPoint(_v);
    }
  });
  if (out.isEmpty()) out.setFromCenterAndSize(new THREE.Vector3(), new THREE.Vector3(0.1, 0.1, 0.1));
  const s = obj.scale;
  out.min.multiply(s); out.max.multiply(s);
  if (out.min.x > out.max.x) [out.min.x, out.max.x] = [out.max.x, out.min.x];
  if (out.min.y > out.max.y) [out.min.y, out.max.y] = [out.max.y, out.min.y];
  if (out.min.z > out.max.z) [out.min.z, out.max.z] = [out.max.z, out.min.z];
  return out;
}

/** the orientation settled onto its most-down face (heading kept) */
export function settle(q: THREE.Quaternion, out: THREE.Quaternion): THREE.Quaternion {
  let best = -2;
  for (let i = 0; i < 6; i++) {
    _v.set(i === 0 ? 1 : i === 1 ? -1 : 0, i === 2 ? 1 : i === 3 ? -1 : 0, i === 4 ? 1 : i === 5 ? -1 : 0).applyQuaternion(q);
    const d = _v.dot(_dn);
    if (d > best) { best = d; _v2.copy(_v); }
  }
  _q.setFromUnitVectors(_v2, _dn);
  return out.copy(_q).multiply(q);
}

/** lowest point of the bounds under a rotation (relative to the object's origin) */
export function lowest(box: THREE.Box3, q: THREE.Quaternion): number {
  let lo = Infinity;
  for (let i = 0; i < 8; i++) {
    _v.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).applyQuaternion(q);
    lo = Math.min(lo, _v.y);
  }
  return lo;
}

/** horizontal half extent of the bounds under a rotation */
function halfXZ(box: THREE.Box3, q: THREE.Quaternion): number {
  let r = 0;
  for (let i = 0; i < 8; i++) {
    _v.set(i & 1 ? box.max.x : box.min.x, i & 2 ? box.max.y : box.min.y, i & 4 ? box.max.z : box.min.z).applyQuaternion(q);
    r = Math.max(r, Math.hypot(_v.x, _v.z));
  }
  return r;
}

const DIRS = [new THREE.Vector3(1, 0, 0), new THREE.Vector3(-1, 0, 0), new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, 0, -1)];
/**
 * Resting pose on a surface point: q settled, the bottom of the bounds on the surface, nudged out of anything solid
 * around it (walls, the stove, other props). Writes outP / outQ.
 */
export function restPose(at: THREE.Vector3, q: THREE.Quaternion, box: THREE.Box3, outP: THREE.Vector3, outQ: THREE.Quaternion, settleIt = true): void {
  if (settleIt) settle(q, outQ); else outQ.copy(q);
  outP.copy(at);
  outP.y += -lowest(box, outQ) + 0.004;
  // keep clear of walls: four short horizontal probes from the middle of the thing
  const r = Math.min(0.6, halfXZ(box, outQ) * 0.85);
  const mid = _p.copy(outP); mid.y += Math.max(0.02, (box.max.y - box.min.y) * 0.25);
  for (const d of DIRS) {
    const h = physics.ready ? physics.ray(mid, d, r + 0.01, 0xffff & ~GROUP.PLAYER & ~GROUP.HELD & ~GROUP.DEBRIS & ~GROUP.CREATURE) : null;
    if (h && h.normal.y < 0.5) { const push = r + 0.01 - h.toi; outP.addScaledVector(d, -push); mid.addScaledVector(d, -push); }
  }
}

/** a safe point along the eye ray: never inside or behind a wall (for drops and throws) */
export function clearOf(eye: THREE.Vector3, want: THREE.Vector3, radius: number, out: THREE.Vector3): THREE.Vector3 {
  out.copy(want);
  if (!physics.ready) return out;
  const d = _v.copy(want).sub(eye);
  const len = d.length();
  if (len < 1e-4) return out;
  d.multiplyScalar(1 / len);
  const h = physics.ray(eye, d, len + radius, 0xffff & ~GROUP.PLAYER & ~GROUP.HELD & ~GROUP.DEBRIS & ~GROUP.CREATURE);
  if (h && h.toi < len + radius) out.copy(eye).addScaledVector(d, Math.max(0.12, h.toi - radius - 0.03));
  return out;
}

// ------------------------------------------------------------------------------------------------ ghost
const ghostMat = new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, depthTest: true,
  uniforms: { uTime: { value: 0 }, uColor: { value: new THREE.Color(0xe8f2ff) }, uA: { value: 1 } },
  vertexShader: /* glsl */`
    #include <common>
    #include <skinning_pars_vertex>
    varying vec3 vN; varying vec3 vV;
    void main() {
      #include <beginnormal_vertex>
      #include <skinbase_vertex>
      #include <skinnormal_vertex>
      #include <begin_vertex>
      #include <skinning_vertex>
      vec4 mv = modelViewMatrix * vec4(transformed, 1.0);
      vN = normalize(normalMatrix * objectNormal); vV = normalize(-mv.xyz);
      gl_Position = projectionMatrix * mv;
    }`,
  fragmentShader: /* glsl */`
    uniform float uTime; uniform vec3 uColor; uniform float uA;
    varying vec3 vN; varying vec3 vV;
    void main() {
      float f = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 2.0);
      float pulse = 0.82 + 0.18 * sin(uTime * 4.0);
      gl_FragColor = vec4(uColor, (0.16 + f * 0.62) * pulse * uA);
    }`,
});
ghostMat.name = 'ghost_glass';

/** a translucent copy of the carried thing, shown where it would land */
export class Ghost {
  readonly root = new THREE.Group();
  private src: THREE.Object3D | null = null;
  private shown = 0;
  private want = false;
  private p = new THREE.Vector3();
  private q = new THREE.Quaternion();
  private sc = 1;
  private first = true;

  constructor() { this.root.name = 'drop_ghost'; this.root.visible = false; this.root.renderOrder = 4; }

  /** build the copy (shared geometry, no user data: game objects hold circular references) for a carried object */
  set(obj: THREE.Object3D | null): void {
    this.root.clear();
    this.src = obj;
    this.first = true;
    this.shown = 0;
    if (!obj) { this.root.visible = false; return; }
    const copy = (o: THREE.Object3D): THREE.Object3D => {
      const m = o as THREE.Mesh;
      const c: THREE.Object3D = m.isMesh && m.geometry ? new THREE.Mesh(m.geometry, ghostMat) : new THREE.Object3D();
      c.position.copy(o.position); c.quaternion.copy(o.quaternion); c.scale.copy(o.scale);
      c.raycast = () => {};
      c.renderOrder = 4;
      for (const ch of o.children) if ((ch as THREE.Mesh).isMesh || ch.children.length) c.add(copy(ch));
      return c;
    };
    const c = copy(obj);
    c.position.set(0, 0, 0); c.quaternion.identity(); c.scale.copy(obj.scale);
    this.root.add(c);
  }

  /** where it would land (null hides it); valid targets glow green, plain surfaces pale blue */
  show(p: THREE.Vector3 | null, q: THREE.Quaternion | null, kind: 'target' | 'surface' | 'into' = 'surface'): void {
    this.want = !!p && !!this.src;
    if (!p || !q) return;
    if (this.first || this.shown < 0.05) { this.p.copy(p); this.q.copy(q); this.first = false; }
    this.p.lerp(p, 0.45); this.q.slerp(q, 0.45);
    ghostMat.uniforms.uColor.value.set(kind === 'surface' ? 0xdfeaff : 0xc9f2b4);
    // a thing going into something (a firebox, a crate) is shown through the walls of it
    ghostMat.depthTest = kind !== 'into';
    this.sc = kind === 'into' ? 0.8 : 1;
  }

  update(dt: number, scene: THREE.Object3D): void {
    ghostMat.uniforms.uTime.value += dt;
    this.shown += ((this.want ? 1 : 0) - this.shown) * Math.min(1, dt * 14);
    const vis = this.shown > 0.03 && this.root.children.length > 0;
    if (vis && this.root.parent !== scene) scene.add(this.root);
    this.root.visible = vis;
    ghostMat.uniforms.uA.value = this.shown;
    if (!vis) return;
    this.root.position.copy(this.p);
    this.root.quaternion.copy(this.q);
    this.root.scale.setScalar(this.sc * (0.97 + 0.03 * this.shown));
  }

  hide(): void { this.want = false; }
}

// ------------------------------------------------------------------------------------------------ flight
export interface Flight {
  obj: THREE.Object3D;
  p0: THREE.Vector3; q0: THREE.Quaternion; p1: THREE.Vector3; q1: THREE.Quaternion;
  t: number; dur: number; arc: number;
  /** shrink into the target at the end (a firebox, a crate) */
  into: boolean;
  s0: THREE.Vector3;
  landed: boolean;
}

export function startFlight(obj: THREE.Object3D, p0: THREE.Vector3, q0: THREE.Quaternion, p1: THREE.Vector3, q1: THREE.Quaternion, into = false): Flight {
  const d = p0.distanceTo(p1);
  return {
    obj, p0: p0.clone(), q0: q0.clone(), p1: p1.clone(), q1: q1.clone(), t: 0,
    dur: THREE.MathUtils.clamp(0.24 + d * 0.22, 0.26, 0.6), arc: Math.min(0.12, 0.03 + d * 0.05) * (p1.y > p0.y + 0.2 ? 0.4 : 1),
    into, s0: obj.scale.clone(), landed: false,
  };
}

/** advance; returns true when it has arrived (the caller takes over: physics, the target's onDrop) */
export function stepFlight(f: Flight, dt: number): boolean {
  f.t += dt;
  const u = Math.min(1, f.t / f.dur);
  // ease in-out along the path, a little lift in the middle, and a soft settle: it arrives 4 mm high and sinks home
  const e = u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2;
  const o = f.obj;
  o.position.lerpVectors(f.p0, f.p1, e);
  o.position.y += f.arc * 4 * e * (1 - e) + (u > 0.8 ? 0.004 * Math.sin((u - 0.8) / 0.2 * Math.PI) : 0);
  o.quaternion.slerpQuaternions(f.q0, f.q1, Math.min(1, e * 1.15));
  if (f.into) o.scale.copy(f.s0).multiplyScalar(1 - 0.75 * THREE.MathUtils.smoothstep(u, 0.55, 1));
  return u >= 1;
}

export { _up as UP };
