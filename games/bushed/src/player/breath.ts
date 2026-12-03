// r8-qa: breath condensation in cold air. A faint, short-lived, unlit soft puff tinted like the sky / fog, drawn in the
// viewmodel scene (camera at the origin looking down -Z), so it scales with the eye, the sun never lights it orange,
// and the world's texel crunch never turns it into a big white pixel disc (it used to be a world particle 35 cm in
// front of the eye, lit and crunched).
import * as THREE from 'three';

let soft: THREE.Texture | null = null;
function softTexture(): THREE.Texture {
  if (soft) return soft;
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d')!;
  const gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, 'rgba(255,255,255,0.9)');
  gr.addColorStop(0.4, 'rgba(255,255,255,0.4)');
  gr.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = gr;
  g.fillRect(0, 0, 64, 64);
  soft = new THREE.CanvasTexture(c);
  soft.colorSpace = THREE.SRGBColorSpace;
  return soft;
}

const WHITE = new THREE.Color(1, 1, 1);

interface Puff { s: THREE.Sprite; m: THREE.SpriteMaterial; t: number; life: number; v: THREE.Vector3; a: number; r0: number; r1: number }

export class Breath {
  private puffs: Puff[] = [];
  readonly group = new THREE.Group();

  constructor(view: THREE.Scene) {
    this.group.name = 'breath';
    view.add(this.group);
  }

  /** one breath out: strength 0..1 (how cold the air is), tint: the fog / sky colour where you are */
  puff(strength: number, tint: THREE.Color, winded = 0): void {
    if (strength <= 0.02 || this.puffs.length > 8) return;
    const col = tint.clone().lerp(WHITE, 0.45);
    const n = winded > 0.3 ? 2 : 1;
    for (let i = 0; i < n; i++) {
      const m = new THREE.SpriteMaterial({ map: softTexture(), color: col, transparent: true, opacity: 0, depthWrite: false, fog: false });
      const s = new THREE.Sprite(m);
      s.renderOrder = 5;
      s.position.set((Math.random() - 0.5) * 0.02, -0.085 - Math.random() * 0.01, -0.26 - i * 0.03);
      s.scale.setScalar(0.04);
      this.group.add(s);
      this.puffs.push({
        s, m, t: 0, life: 0.8 + Math.random() * 0.35,
        v: new THREE.Vector3((Math.random() - 0.5) * 0.03, -0.02, -0.2 - Math.random() * 0.06),
        a: 0.03 + 0.07 * Math.min(1, strength), r0: 0.04, r1: 0.16 + Math.random() * 0.05,
      });
    }
  }

  update(dt: number): void {
    for (let i = this.puffs.length - 1; i >= 0; i--) {
      const p = this.puffs[i];
      p.t += dt;
      const k = p.t / p.life;
      if (k >= 1) { p.s.removeFromParent(); p.m.dispose(); this.puffs.splice(i, 1); continue; }
      p.s.position.addScaledVector(p.v, dt);
      p.v.multiplyScalar(Math.max(0, 1 - dt * 1.5));
      p.v.y += dt * 0.03;
      p.s.scale.setScalar(p.r0 + (p.r1 - p.r0) * Math.sqrt(k));
      p.m.opacity = p.a * (k < 0.15 ? k / 0.15 : 1 - (k - 0.15) / 0.85);
    }
  }
}
