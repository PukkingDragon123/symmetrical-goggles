// r13-arc: what the night leaves behind, painted small and placed by hand: wet boot prints on the porch boards and the
// floor (coming, never going), a long-fingered hand print on the outside of a window, four claw scores on the door.
// Each is a quad with a little canvas texture (painted once, shared), nearest-filtered like the rest of the world.
import * as THREE from 'three';
import type { Game } from '../game';
import { heightAt } from '../../world/layout';

let bootTex: THREE.CanvasTexture | null = null;
let handTex: THREE.CanvasTexture | null = null;
let clawTex: THREE.CanvasTexture | null = null;

function canvasTex(w: number, h: number, paint: (g: CanvasRenderingContext2D) => void): THREE.CanvasTexture {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  const g = c.getContext('2d')!;
  paint(g);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.magFilter = THREE.NearestFilter; t.minFilter = THREE.LinearMipmapLinearFilter;
  return t;
}
/** a dark, wet boot print (a man's work boot: lugged sole, heel apart), toe up the texture */
function boot(): THREE.CanvasTexture {
  return bootTex ??= canvasTex(16, 40, (g) => {
    g.fillStyle = 'rgba(20,14,10,0.85)';
    g.beginPath(); g.ellipse(8, 11, 6.2, 9, 0, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.ellipse(8, 31, 5, 6.5, 0, 0, Math.PI * 2); g.fill();
    g.fillRect(4, 18, 8, 6);
    // lugs (lighter gaps) and a wet sheen edge
    g.fillStyle = 'rgba(60,48,40,0.6)';
    for (let y = 5; y < 37; y += 4) for (let x = 4 + ((y / 4) % 2); x < 12; x += 3) if (y < 20 || y > 26) g.fillRect(x, y, 1, 2);
    g.fillStyle = 'rgba(140,150,160,0.35)';
    g.fillRect(2, 9, 1, 6); g.fillRect(12, 28, 1, 5);
  });
}
/** a long, thin hand smeared on glass: four too-long fingers and a narrow palm */
function hand(): THREE.CanvasTexture {
  return handTex ??= canvasTex(32, 64, (g) => {
    g.fillStyle = 'rgba(210,218,226,0.55)';
    g.beginPath(); g.ellipse(16, 48, 7, 10, 0, 0, Math.PI * 2); g.fill();
    const fingers: [number, number, number][] = [[9, 6, -0.18], [14, 2, -0.05], [19, 3, 0.06], [24, 9, 0.2]];
    for (const [x, top, a] of fingers) {
      g.save(); g.translate(x, 40); g.rotate(a);
      g.fillRect(-1.6, -(40 - top), 3.2, 40 - top);
      g.beginPath(); g.arc(0, -(40 - top), 1.6, 0, Math.PI * 2); g.fill();
      g.restore();
    }
    g.save(); g.translate(8, 48); g.rotate(-0.9); g.fillRect(-1.5, -14, 3, 14); g.restore();
    // drips
    g.fillStyle = 'rgba(210,218,226,0.4)';
    for (const x of [12, 17, 21]) g.fillRect(x, 56, 1, 6 + (x % 4));
  });
}
/** four parallel scores gouged into weathered wood (pale fresh wood in the dark grain) */
function claws(): THREE.CanvasTexture {
  return clawTex ??= canvasTex(32, 48, (g) => {
    for (let k = 0; k < 4; k++) {
      const x0 = 5 + k * 7, wob = (y: number) => Math.sin(y * 0.3 + k) * 0.8;
      for (let y = 2 + k * 2; y < 44 - (3 - k) * 2; y++) {
        g.fillStyle = 'rgba(214,190,150,0.95)'; g.fillRect(x0 + wob(y) + y * 0.06, y, 2, 1);
        g.fillStyle = 'rgba(40,28,18,0.8)'; g.fillRect(x0 + wob(y) + y * 0.06 + 2, y, 1, 1);
      }
    }
  });
}

function quad(tex: THREE.Texture, w: number, h: number, opacity = 1): THREE.Mesh {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({
    map: tex, transparent: true, opacity, depthWrite: false, roughness: 0.25, metalness: 0,
    polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
  }));
  m.renderOrder = 2;
  m.castShadow = false; m.receiveShadow = true;
  m.raycast = () => {};
  return m;
}

/** decals live in one group; each set has a name so a morning can wash it away */
export class Decals {
  readonly group = new THREE.Group();
  private sets = new Map<string, THREE.Object3D[]>();
  constructor(g: Game) { this.group.name = 'night_decals'; g.scene.add(this.group); }

  private add(set: string, o: THREE.Object3D): void {
    this.group.add(o);
    (this.sets.get(set) ?? this.sets.set(set, []).get(set)!).push(o);
  }
  clear(set: string): void {
    for (const o of this.sets.get(set) ?? []) { o.removeFromParent(); const m = o as THREE.Mesh; (m.material as THREE.Material)?.dispose?.(); m.geometry?.dispose(); }
    this.sets.delete(set);
  }
  has(set: string): boolean { return (this.sets.get(set)?.length ?? 0) > 0; }

  /**
   * boot prints walking from a to b (left, right, left...), on the ground or on a floor at `floorY` (from `floorFrom`
   * on: the porch boards). Returns the last print's position.
   */
  prints(set: string, a: THREE.Vector3, b: THREE.Vector3, o: { stride?: number; floorY?: number; floorFrom?: number; size?: number } = {}): THREE.Vector3 {
    const stride = o.stride ?? 0.78, size = o.size ?? 1.12;
    const dx = b.x - a.x, dz = b.z - a.z, L = Math.hypot(dx, dz) || 1;
    const yaw = Math.atan2(dx, dz), sx = dz / L, sz = -dx / L;
    const n = Math.max(1, Math.floor(L / stride));
    const last = new THREE.Vector3();
    for (let i = 0; i <= n; i++) {
      const k = i / n, side = i % 2 ? 1 : -1;
      const x = a.x + dx * k + sx * side * 0.13, z = a.z + dz * k + sz * side * 0.13;
      const onFloor = o.floorY !== undefined && k >= (o.floorFrom ?? 0);
      const y = onFloor ? o.floorY! + 0.006 : heightAt(x, z) + 0.03;
      const m = quad(boot(), 0.13 * size, 0.33 * size, onFloor ? 0.8 : 0.95);
      // flat on the ground (x -90 deg), the toe (texture top) along the walk (the plane's -Z after the tilt, so +PI)
      m.rotation.set(-Math.PI / 2, yaw + Math.PI + side * 0.08, 0, 'YXZ');
      m.position.set(x, y, z);
      this.add(set, m);
      last.set(x, y, z);
    }
    return last;
  }

  /** a hand print on a pane, at `at`, facing along `normal` (out of the glass, toward the viewer) */
  handprint(set: string, at: THREE.Vector3, normal: THREE.Vector3, size = 0.34): THREE.Mesh {
    const m = quad(hand(), size * 0.5, size, 0.9);
    m.position.copy(at).addScaledVector(normal, 0.012);
    m.lookAt(at.clone().add(normal));
    m.rotateZ((Math.random() - 0.5) * 0.3);
    this.add(set, m);
    return m;
  }

  /** claw scores on a wall or door, facing along normal */
  claws(set: string, at: THREE.Vector3, normal: THREE.Vector3, size = 0.5): THREE.Mesh {
    const m = quad(claws(), size * 0.66, size, 1);
    m.position.copy(at).addScaledVector(normal, 0.015);
    m.lookAt(at.clone().add(normal));
    m.rotateZ(0.25);
    this.add(set, m);
    return m;
  }
}
