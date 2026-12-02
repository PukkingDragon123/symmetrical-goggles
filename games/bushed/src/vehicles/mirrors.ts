// Mirrors that reflect: one small rear-facing render (the road behind, the load in the bed, whatever is following)
// shared by the three mirrors. The rear-view mirror shows its middle, each door mirror its own side, all flipped the
// way a mirror flips. It renders only while you sit in the cab, every Nth frame by quality (low: off; the glass
// shows a dim sky tint instead), at a few hundred pixels, with the sun's shadow map left alone.
import * as THREE from 'three';
import type { Truck } from './truck';

const _v = new THREE.Vector3();

export class Mirrors {
  readonly rt: THREE.WebGLRenderTarget | null;
  readonly cam = new THREE.PerspectiveCamera(30, 3, 0.4, 170);
  private meshes: THREE.Mesh[] = [];
  private frame = 0;
  private mat: THREE.MeshBasicMaterial | THREE.MeshStandardMaterial;
  enabled: boolean;

  constructor(private t: Truck, private gl: THREE.WebGLRenderer, private scene: THREE.Scene, private every: number, res: number) {
    this.enabled = every > 0;
    this.rt = this.enabled ? new THREE.WebGLRenderTarget(res * 3, res, { type: THREE.HalfFloatType, depthBuffer: true, generateMipmaps: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }) : null;
    // off (low quality): a real mirror finish that reflects the sky (the world's environment), not a grey card
    this.mat = this.enabled
      ? new THREE.MeshBasicMaterial({ color: 0xc8ccd0, map: this.rt!.texture, name: 'mirror_glass', fog: false })
      : new THREE.MeshStandardMaterial({ color: 0x5c6266, metalness: 1, roughness: 0.18, name: 'mirror_glass' });
    this.mat.userData.noMatte = true; this.mat.userData.keepGloss = true;
    // the camera sits on the cab's roof at the back, looking down the bed and the road
    this.cam.position.set(0, 1.78, -0.62);
    this.cam.rotation.set(-0.06, Math.PI, 0);
    t.sprung.add(this.cam);
    const a = t.tmeta.anchors;
    // door mirrors: their glass on the back face of each head; the rear-view on the housing at the windscreen top
    // u0..u1 of the shared picture across the glass from its outer (+x truck) edge: the camera looks backwards, so the
    // driver's side is the right of its picture; the glass's own -x edge is the truck's +x once it faces back
    const quad = (w: number, h: number, u0: number, u1: number, v0: number, v1: number) => {
      const g = new THREE.PlaneGeometry(w, h);
      const uv = g.attributes.uv as THREE.BufferAttribute;
      for (let i = 0; i < uv.count; i++) uv.setXY(i, uv.getX(i) < 0.5 ? u0 : u1, uv.getY(i) < 0.5 ? v0 : v1);
      return g;
    };
    if (a.mirrorL) {
      const m = new THREE.Mesh(quad(a.mirrorL.size[0] * 0.86, a.mirrorL.size[1] * 0.86, 1.0, 0.66, 0.05, 0.95), this.mat);
      m.position.set(a.mirrorL.c[0] + 0.004, a.mirrorL.c[1], a.mirrorL.back - 0.004);
      m.rotation.y = Math.PI + 0.12;    // faces back, toed in toward the driver
      t.sprung.add(m); this.meshes.push(m);
    }
    if (a.mirrorR) {
      const m = new THREE.Mesh(quad(a.mirrorR.size[0] * 0.86, a.mirrorR.size[1] * 0.86, 0.34, 0.0, 0.05, 0.95), this.mat);
      m.position.set(a.mirrorR.c[0] - 0.004, a.mirrorR.c[1], a.mirrorR.back - 0.004);
      m.rotation.y = Math.PI - 0.22;
      t.sprung.add(m); this.meshes.push(m);
    }
    const mi = (a as unknown as { mirrorIn?: [number, number, number] }).mirrorIn;
    if (mi) {
      const m = new THREE.Mesh(quad(0.215, 0.062, 0.62, 0.38, 0.12, 0.88), this.mat);
      m.position.set(mi[0], mi[1] - 0.003, mi[2] + 0.004);
      m.rotation.set(0.12, Math.PI + 0.12, 0);   // tipped down and toward the driver
      t.sprung.add(m); this.meshes.push(m);
    }
    for (const m of this.meshes) { m.castShadow = false; m.receiveShadow = false; m.raycast = () => {}; }
  }

  /** call once per frame before the main render (an updater) */
  update(seated: boolean): void {
    if (!this.rt || !this.enabled) return;
    this.frame++;
    if (!seated || this.frame % this.every) return;
    const gl = this.gl;
    const prev = gl.getRenderTarget();
    const sm = gl.shadowMap.autoUpdate, smN = gl.shadowMap.needsUpdate;
    gl.shadowMap.autoUpdate = false; gl.shadowMap.needsUpdate = false;
    // don't see the cab's own glass and mirrors from behind them
    for (const m of this.meshes) m.visible = false;
    this.cam.updateMatrixWorld();
    this.cam.getWorldPosition(_v);
    gl.setRenderTarget(this.rt);
    gl.setClearColor(0x8a96a0, 1);
    gl.clear(true, true, false);
    gl.render(this.scene, this.cam);
    gl.setRenderTarget(prev);
    for (const m of this.meshes) m.visible = true;
    gl.shadowMap.autoUpdate = sm; gl.shadowMap.needsUpdate = smN;
  }

  dispose(): void { this.rt?.dispose(); }
}
