// Drop marks for the kitchen's drag and drop: while something is carried (an ingredient, food off the board, an egg,
// the board itself, a pan), every place that would take it gets a faint warm halo on the work surface, and the one
// under the cursor glows green and pulses: you can read where things go before you let go.
import * as THREE from 'three';

const ringGeo = new THREE.RingGeometry(0.86, 1, 56, 1);
ringGeo.rotateX(-Math.PI / 2);
const softGeo = new THREE.CircleGeometry(1, 48);
softGeo.rotateX(-Math.PI / 2);

function mat(color: number, opacity: number): THREE.MeshBasicMaterial {
  const m = new THREE.MeshBasicMaterial({ color, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 });
  m.name = 'cook_mark';
  return m;
}

interface Mark { ring: THREE.Mesh; fill: THREE.Mesh; k: number; want: number; hot: boolean }

export class DropMarks {
  readonly group = new THREE.Group();
  private marks: Mark[] = [];
  private used = 0;
  private t = 0;
  private hotRing = mat(0xa8f08c, 0.75);
  private coldRing = mat(0xffe2b0, 0.3);
  private hotFill = mat(0x6cc050, 0.12);
  private coldFill = mat(0xffd8a0, 0.04);

  constructor() { this.group.name = 'cook_drop_marks'; this.group.renderOrder = 3; }

  begin(): void { this.used = 0; }

  /** a halo at a station-local point: r = radius (x, z scale for ellipses), hot = the one under the cursor */
  add(at: THREE.Vector3, rx: number, rz: number, hot: boolean): void {
    let m = this.marks[this.used];
    if (!m) {
      const ring = new THREE.Mesh(ringGeo, this.coldRing), fill = new THREE.Mesh(softGeo, this.coldFill);
      ring.raycast = () => {}; fill.raycast = () => {};
      ring.renderOrder = fill.renderOrder = 3;
      this.group.add(ring, fill);
      m = { ring, fill, k: 0, want: 0, hot: false };
      this.marks.push(m);
    }
    this.used++;
    m.ring.position.copy(at); m.fill.position.copy(at);
    m.ring.position.y += 0.003; m.fill.position.y += 0.002;
    m.ring.scale.set(rx, 1, rz); m.fill.scale.set(rx * 0.92, 1, rz * 0.92);
    m.hot = hot; m.want = 1;
  }

  end(dt: number): void {
    this.t += dt;
    const pulse = 0.75 + 0.25 * Math.sin(this.t * 6);
    for (let i = 0; i < this.marks.length; i++) {
      const m = this.marks[i];
      if (i >= this.used) m.want = 0;
      m.k += (m.want - m.k) * Math.min(1, dt * 12);
      const vis = m.k > 0.02;
      m.ring.visible = m.fill.visible = vis;
      if (!vis) continue;
      m.ring.material = m.hot ? this.hotRing : this.coldRing;
      m.fill.material = m.hot ? this.hotFill : this.coldFill;
      const s = 0.9 + 0.1 * m.k + (m.hot ? 0.04 * pulse : 0);
      m.ring.scale.multiplyScalar(s / Math.max(1e-3, m.ring.userData.s ?? 1));
      m.ring.userData.s = s;
    }
    this.hotRing.opacity = 0.55 + 0.3 * pulse;
  }

  clear(): void { this.used = 0; for (const m of this.marks) { m.want = 0; m.k = 0; m.ring.visible = m.fill.visible = false; } }
}
