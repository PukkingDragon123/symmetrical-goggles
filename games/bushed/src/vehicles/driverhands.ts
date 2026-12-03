// The driver's hands on the wheel: the player's own first-person arms (src/humans/fprig.ts: the sleeves cut from
// their painted human, the articulated hands; the same rig the viewmodel uses) seated in the cab, posed with the
// rig's two-bone arm IK onto the rim, the fingers closed round it (src/player/fp/grip.ts).
//   * 10 and 2; the hands ride round with the wheel and go hand over hand past their reach (one lets go, crosses
//     back to its place and grips again while the other holds); a wheel spinning back fast slides through them
//   * reaching: a hand leaves the wheel for the key, the lever, the stalk, the radio, the lights and comes back
//   * a little life: grip shifts on bumps, the fingers drum at idle
// Socket frames as in src/player/arms.ts: origin in the hollow of the fist, +Y out of the thumb side along the
// gripped bar, +Z the way the knuckles face.
import * as THREE from 'three';
import { FPRig } from '../humans/fprig';
import { makeLook } from '../humans/looks';
import { setGrip } from '../player/fp/grip';
import type { Truck } from './truck';

const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);
const ease = (t: number) => t * t * (3 - 2 * t);
const D2R = Math.PI / 180;
const HOME = { L: 62 * D2R, R: -62 * D2R };
const RANGE = { L: [-25 * D2R, 150 * D2R], R: [-150 * D2R, 25 * D2R] } as const;
const _p = new THREE.Vector3(), _x = new THREE.Vector3(), _y = new THREE.Vector3(), _z = new THREE.Vector3();
const _m = new THREE.Matrix4(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _w = new THREE.Vector3(), _t = new THREE.Vector3();

interface HandState {
  /** grip angle on the rim, in the wheel's own frame (rad, CCW from 12 seen by the driver) */
  a: number;
  mode: 'grip' | 'move';
  t: number; fromA: number; toA: number;
  reach: THREE.Vector3 | null; reachK: number; reachUntil: number;
  // the socket pose, springing toward its target (rig mesh space)
  pos: THREE.Vector3; vel: THREE.Vector3; q: THREE.Quaternion; first: boolean;
  curl: number;
}

export class DriverHands {
  readonly rig: FPRig;
  readonly root = new THREE.Group();
  private hub: THREE.Vector3;
  private A: THREE.Vector3;
  private U = new THREE.Vector3();
  private Rv = new THREE.Vector3();
  private r = 0.163;
  private hands: Record<'L' | 'R', HandState>;
  private lastPhi = 0;
  private time = 0;
  shown = false;

  constructor(readonly t: Truck) {
    // r9-fp: the GG hand, in the world's own light; r9-fp v5: under the cab roof the skin sits in cool sky shade and
    // read washed out (grey-white): a warmer, slightly deeper tone there, as skin keeps in the shade of a cab
    this.rig = new FPRig(makeLook('player'), { world: true, skinTone: [0.86, 0.72, 0.64] });
    const eye = new THREE.Vector3(...t.tmeta.anchors.driverEye);
    const de = this.rig.dims.eye;
    // the rig's eye on the seat's eye (sat a touch further back: the arms reach forward to the wheel)
    this.root.position.set(eye.x - de[0], eye.y - de[1], eye.z - de[2] - 0.03);
    this.root.add(this.rig.mesh);
    this.root.name = 'driver_hands';
    t.sprung.add(this.root);
    const pv = t.tmeta.pivots.steering_wheel;
    this.hub = new THREE.Vector3(...pv.pos);
    this.A = new THREE.Vector3(...pv.axis).normalize();
    this.r = (pv.radius ?? 0.172) - 0.011;
    this.U.set(0, 1, 0).addScaledVector(this.A, -this.A.y).normalize();
    this.Rv.crossVectors(this.U, this.A).normalize();   // the driver's right, in the wheel's plane
    const mk = (side: 'L' | 'R'): HandState => ({ a: HOME[side], mode: 'grip', t: 0, fromA: 0, toA: 0, reach: null, reachK: 0, reachUntil: 0, pos: new THREE.Vector3(), vel: new THREE.Vector3(), q: new THREE.Quaternion(), first: true, curl: 0.8 });
    this.hands = { L: mk('L'), R: mk('R') };
    this.root.visible = false;
  }

  /** take a hand off the wheel to a point in the cab (truck frame) for `hold` seconds (99: until release) */
  reach(side: 'L' | 'R', at: THREE.Vector3, hold = 0.6): void {
    const H = this.hands[side];
    H.reach = (H.reach ?? new THREE.Vector3()).copy(at);
    H.reachUntil = this.time + hold + 0.25;
  }
  release(side: 'L' | 'R'): void { const H = this.hands[side]; H.reachUntil = Math.min(H.reachUntil, this.time); }
  get busy(): boolean { return !!(this.hands.L.reach || this.hands.R.reach); }

  /** a point on the rim at world-wheel angle a (truck frame) and the socket frame there */
  private rimFrame(side: 'L' | 'R', a: number, pos: THREE.Vector3, q: THREE.Quaternion, lift = 0): void {
    const c = Math.cos(a), s = Math.sin(a);
    // radial outward and the tangent (CCW)
    _w.copy(this.U).multiplyScalar(c).addScaledVector(this.Rv, -s);
    _t.copy(this.U).multiplyScalar(-s).addScaledVector(this.Rv, -c);
    pos.copy(this.hub).addScaledVector(_w, this.r).addScaledVector(this.A, lift);
    // thumb side toward 12 o'clock: the left hand's thumb points clockwise, the right's counter-clockwise
    _y.copy(_t).multiplyScalar(side === 'L' ? -1 : 1);
    _z.copy(this.A).multiplyScalar(-0.7).addScaledVector(_w, 0.72).normalize();
    _z.addScaledVector(_y, -_z.dot(_y)).normalize();
    _x.crossVectors(_y, _z).normalize();
    _m.makeBasis(_x, _y, _z);
    q.setFromRotationMatrix(_m);
  }

  update(dt: number, show: boolean): void {
    this.shown = show;
    this.root.visible = show;
    if (!show) { this.hands.L.first = this.hands.R.first = true; return; }
    this.time += dt;
    const T = this.t, P = T.phys;
    const phi = T.steeringWheelAngle();
    const dphi = (phi - this.lastPhi) / Math.max(dt, 1e-3);
    this.lastPhi = phi;
    const sliding = Math.abs(dphi) > 7;
    const off = this.root.position;
    const rig = this.rig, b = rig.bones;
    for (const n of ['hips', 'spine', 'chest', 'neck', 'head']) b[n].quaternion.identity();
    rig.mesh.updateMatrixWorld(true);
    for (const side of ['L', 'R'] as const) {
      const H = this.hands[side], O = this.hands[side === 'L' ? 'R' : 'L'];
      const tp = _p, tq = _q;
      // reaching for a control?
      if (H.reach && this.time > H.reachUntil) { H.reachK = Math.max(0, H.reachK - dt / 0.28); if (H.reachK <= 0) { H.reach = null; H.a = HOME[side] - phi; H.mode = 'grip'; } }
      else if (H.reach) H.reachK = Math.min(1, H.reachK + dt / 0.22);
      // on the wheel
      if (H.mode === 'grip') {
        let wa = H.a + phi;
        const [lo, hi] = RANGE[side];
        if (sliding) { H.a = HOME[side] - phi; wa = HOME[side]; }
        else if ((wa < lo || wa > hi) && O.mode === 'grip' && !O.reach) { H.mode = 'move'; H.t = 0; H.fromA = wa; H.toA = HOME[side]; }
        this.rimFrame(side, clamp(wa, lo - 0.3, hi + 0.3), tp, tq);
      }
      if (H.mode === 'move') {
        H.t += dt / 0.24;
        const k = ease(clamp(H.t, 0, 1));
        this.rimFrame(side, H.fromA + (H.toA - H.fromA) * k, tp, tq, Math.sin(k * Math.PI) * 0.06);
        if (H.t >= 1) { H.mode = 'grip'; H.a = H.toA - phi; }
      }
      // blend toward the control: fingertips forward, thumb up
      let curl = H.mode === 'move' ? 0.25 : 0.82;
      if (H.reach && H.reachK > 0) {
        const k = ease(H.reachK);
        _z.set(side === 'L' ? 0.15 : -0.15, -0.25, 1).normalize();
        _y.set(0, 1, 0).addScaledVector(_z, -_z.y).normalize();
        _x.crossVectors(_y, _z).normalize();
        _m.makeBasis(_x, _y, _z);
        _q2.setFromRotationMatrix(_m);
        // the socket sits in the fist: pull it back so the fingertips land on the control
        _w.copy(H.reach).addScaledVector(_z, -0.055);
        tp.lerp(_w, k);
        tq.slerp(_q2, k);
        curl = curl + (0.42 - curl) * k;
      }
      // a little life: the wheel hand shifts on bumps, the fingers drum while idling
      if (!H.reach && H.mode === 'grip') {
        tp.addScaledVector(this.A, Math.sin(this.time * 1.3 + (side === 'L' ? 0 : 2)) * 0.002 + T.bump() * 0.006);
        if (side === 'R' && Math.abs(P.v) < 0.3 && T.running) curl -= Math.max(0, Math.sin(this.time * 9)) * 0.12 * (Math.sin(this.time * 0.7) > 0.6 ? 1 : 0);
      }
      // into rig mesh space (the rig root only translates)
      tp.sub(off);
      if (H.first) { H.pos.copy(tp); H.q.copy(tq); H.vel.set(0, 0, 0); H.first = false; }
      else {
        const om = H.reach ? 26 : H.mode === 'move' ? 30 : 40, z = 0.9;
        const n = Math.max(1, Math.ceil(dt / 0.008)), h = dt / n;
        for (let i = 0; i < n; i++) {
          _w.copy(tp).sub(H.pos).multiplyScalar(om * om).addScaledVector(H.vel, -2 * z * om);
          H.vel.addScaledVector(_w, h);
          H.pos.addScaledVector(H.vel, h);
        }
        H.q.slerp(tq, 1 - Math.exp(-dt * 30));
      }
      H.curl += (curl - H.curl) * Math.min(1, dt * 14);
      // socket -> hand bone and wrist, then the arm
      const sock = rig.socket(side);
      const hq = _q2.copy(H.q).multiply(_q.copy(sock.quaternion).invert());
      const wrist = _w.copy(H.pos).sub(_t.copy(sock.position).applyQuaternion(hq));
      rig.armIK(side, wrist, hq, 1);
      setGrip(b, side, H.curl, H.curl * 0.92, 0.55 + H.curl * 0.3, 0.06, 0.2);
    }
    rig.mesh.updateMatrixWorld(true);
  }
}
