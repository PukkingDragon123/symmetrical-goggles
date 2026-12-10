// The camera app: a live viewfinder (the world rendered from the phone's lens into a small target and tone mapped
// on the screen), a shutter with a white flash and a click, and the photo saved to the camera roll (game.photos,
// localStorage). Anything from the bush that was in frame spoils the picture (photos.ts glitchPhoto).
// The gallery app shows the roll: a grid, then one photo at a time.
import * as THREE from 'three';
import { type Photo, glitchPhoto, savePhotos } from './photos';
import { BOOG } from './boog';
import { fillType } from '../ui/typeset'; // r13-fonts: pixel type (src/ui/typeset.ts)
import { FONT } from '../ui/type'; // r13-fonts: the pixel font tokens

/**
 * the viewfinder's shader. On the phone's screen (tonemap = false) it passes the world's linear HDR through (the
 * game's post chain tone maps the whole picture, phone included); for a saved photo (tonemap = true) it applies
 * exposure, a filmic curve, a phone's extra punch and sRGB
 */
export function viewfinderMaterial(tex: THREE.Texture, tonemap = true): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    defines: tonemap ? { TONEMAP: 1 } : {},
    uniforms: { map: { value: tex }, uExp: { value: 1.0 }, uBright: { value: 1.0 } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }',
    fragmentShader: `uniform sampler2D map; uniform float uExp; uniform float uBright; varying vec2 vUv;
vec3 aces(vec3 x){ return clamp((x*(2.51*x+0.03))/(x*(2.43*x+0.59)+0.14), 0.0, 1.0); }
void main(){
  vec3 c = texture2D(map, vUv).rgb * uExp;
#ifndef TONEMAP
  gl_FragColor = vec4(c * uBright, 1.0); return;
#endif
  c = aces(c);
  c = pow(c, vec3(1.0/2.2));
  // a phone's punchy look: a little extra contrast and saturation
  float l = dot(c, vec3(0.299,0.587,0.114));
  c = mix(vec3(l), c, 1.12);
  c = (c - 0.5) * 1.06 + 0.5;
  gl_FragColor = vec4(c * uBright, 1.0);
}`,
    toneMapped: false,
  });
}

export interface CameraHost {
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  /** where the photo is taken from (world): the player's eye and look */
  eye(cam: THREE.PerspectiveCamera): void;
  photos: Photo[];
  day(): number; hour(): number; where(): string;
  /** cryptids in front of the lens: id and world position */
  cryptidsInView(cam: THREE.Camera): { id: string; pos: THREE.Vector3 }[];
  sound(id: string, vol?: number): void;
  onPhoto?(p: Photo): void;
}

export class CameraApp {
  readonly rt: THREE.WebGLRenderTarget;
  readonly cam = new THREE.PerspectiveCamera(62, 9 / 16, 0.08, 1200);
  /** zoom steps (field of view divisors) */
  zoom = 1;
  flash = 0;
  private frame = 0;
  private lastThumb: HTMLCanvasElement | null = null;
  private toast = 0;
  private toastText = '';

  constructor(private host: CameraHost, w = 270, h = 480) {
    this.rt = new THREE.WebGLRenderTarget(w, h, { type: THREE.HalfFloatType, colorSpace: THREE.LinearSRGBColorSpace, depthBuffer: true, samples: 0 });
  }

  /** render the viewfinder (every other frame) */
  renderView(force = false): void {
    if (!force && this.frame++ % 2) return;
    this.host.eye(this.cam);
    this.cam.fov = 62 / this.zoom;
    this.cam.updateProjectionMatrix();
    const gl = this.host.renderer;
    const prev = gl.getRenderTarget();
    const sh = gl.shadowMap.autoUpdate, needs = gl.shadowMap.needsUpdate;
    gl.shadowMap.autoUpdate = false; gl.shadowMap.needsUpdate = false;
    gl.setRenderTarget(this.rt);
    gl.clear();
    gl.render(this.host.scene, this.cam);
    gl.setRenderTarget(prev);
    gl.shadowMap.autoUpdate = sh; gl.shadowMap.needsUpdate = needs;
  }

  /** take a photo: a bigger render, read back, flipped, glitched if something was looking back, saved */
  shoot(): Photo | null {
    const W = 540, H = 960;
    const gl = this.host.renderer;
    this.host.eye(this.cam);
    this.cam.fov = 62 / this.zoom;
    this.cam.aspect = W / H;
    this.cam.updateProjectionMatrix();
    const rt = new THREE.WebGLRenderTarget(W, H, { type: THREE.UnsignedByteType, colorSpace: THREE.SRGBColorSpace, depthBuffer: true });
    // render linear into a float target, then tone map into the byte target with the viewfinder's shader
    const hdr = new THREE.WebGLRenderTarget(W, H, { type: THREE.HalfFloatType, depthBuffer: true });
    const prev = gl.getRenderTarget();
    gl.setRenderTarget(hdr); gl.clear(); gl.render(this.host.scene, this.cam);
    const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), viewfinderMaterial(hdr.texture));
    (q.material as THREE.ShaderMaterial).uniforms.uExp.value = 0.62;   // the phone meters a little under the eye
    (q.material as THREE.ShaderMaterial).vertexShader = 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }';
    const sc = new THREE.Scene(); sc.add(q);
    gl.setRenderTarget(rt); gl.clear(); gl.render(sc, new THREE.Camera());
    const px = new Uint8Array(W * H * 4);
    gl.readRenderTargetPixels(rt, 0, 0, W, H, px);
    gl.setRenderTarget(prev);
    rt.dispose(); hdr.dispose(); q.geometry.dispose(); (q.material as THREE.Material).dispose();
    this.cam.aspect = 9 / 16; this.cam.updateProjectionMatrix();
    // flip into a canvas
    const c = document.createElement('canvas');
    c.width = W; c.height = H;
    const g = c.getContext('2d')!;
    const img = g.createImageData(W, H);
    for (let y = 0; y < H; y++) img.data.set(px.subarray((H - 1 - y) * W * 4, (H - y) * W * 4), y * W * 4);
    g.putImageData(img, 0, 0);
    const seen = this.host.cryptidsInView(this.cam);
    if (seen.length) {
      const p = seen[0].pos.clone().project(this.cam);
      glitchPhoto(c, Date.now() & 0xffff, { x: p.x * 0.5 + 0.5, y: 0.5 - p.y * 0.5 });
    }
    // the date stamp
    g.font = `600 22px ${FONT.type}`; g.fillStyle = 'rgba(255,170,80,0.85)'; // r13-fonts
    const hr = this.host.hour();
    if (!seen.length) fillType(g, `J${this.host.day() + 1}  ${String(Math.floor(hr)).padStart(2, '0')}:${String(Math.floor((hr % 1) * 60)).padStart(2, '0')}`, W - 170, H - 28);
    const photo: Photo = {
      id: Date.now(), at: Date.now(), day: this.host.day(), hour: hr, where: this.host.where(), cryptids: seen.map((s) => s.id),
      data: c.toDataURL('image/jpeg', 0.82), w: W, h: H,
    };
    this.host.photos.push(photo);
    savePhotos(this.host.photos);
    this.lastThumb = c;
    this.flash = 1;
    this.toast = 2.2;
    this.toastText = seen.length ? 'Enregistré… ?' : 'Enregistré · Saved';
    this.host.sound('camera_shutter', 0.8);
    this.host.onPhoto?.(photo);
    return photo;
  }

  update(dt: number): void { this.flash = Math.max(0, this.flash - dt * 4); this.toast = Math.max(0, this.toast - dt); }

  /** the camera UI over the viewfinder (the canvas is transparent where the viewfinder shows) */
  draw(g: CanvasRenderingContext2D, w: number, h: number, top: number): void {
    g.clearRect(0, top, w, h - top);
    // top and bottom bars
    g.fillStyle = 'rgba(10,10,10,0.82)';
    g.fillRect(0, top, w, 70);
    g.fillRect(0, h - 210, w, 210);
    g.fillStyle = '#f2ead6'; g.font = `500 24px ${FONT.ui}`; g.textAlign = 'center'; // r13-fonts
    fillType(g, 'PHOTO', w / 2, h - 176);
    // zoom chips
    for (const [i, z] of [[0, 1], [1, 2], [2, 3]] as const) {
      const x = w / 2 - 70 + i * 70, on = this.zoom === z;
      g.fillStyle = on ? 'rgba(242,198,82,0.95)' : 'rgba(40,40,40,0.7)'; g.beginPath(); g.arc(x, h - 250, 24, 0, Math.PI * 2); g.fill();
      g.fillStyle = on ? BOOG.ink : '#f2ead6'; g.font = `600 20px ${FONT.ui}`; fillType(g, `${z}×`, x, h - 243); // r13-fonts
    }
    // the rule-of-thirds grid
    g.strokeStyle = 'rgba(255,255,255,0.22)'; g.lineWidth = 1.5;
    for (let k = 1; k < 3; k++) {
      g.beginPath(); g.moveTo((w * k) / 3, top + 70); g.lineTo((w * k) / 3, h - 210); g.stroke();
      const y = top + 70 + ((h - 280 - top) * k) / 3;
      g.beginPath(); g.moveTo(0, y); g.lineTo(w, y); g.stroke();
    }
    // the shutter
    g.fillStyle = '#f6f2ea'; g.beginPath(); g.arc(w / 2, h - 100, 50, 0, Math.PI * 2); g.fill();
    g.strokeStyle = 'rgba(10,10,10,0.9)'; g.lineWidth = 5; g.beginPath(); g.arc(w / 2, h - 100, 42, 0, Math.PI * 2); g.stroke();
    // the last photo's thumbnail
    if (this.lastThumb) {
      g.save(); g.beginPath(); g.roundRect(40, h - 136, 66, 72, 12); g.clip();
      g.drawImage(this.lastThumb, 0, this.lastThumb.height * 0.2, this.lastThumb.width, this.lastThumb.width * 1.1, 40, h - 136, 66, 72);
      g.restore();
    }
    g.fillStyle = '#f2ead6'; g.font = `500 28px ${FONT.ui}`; // r8-story: hints at 28 canvas px (about 11 CSS px at 768p) // r13-fonts
    fillType(g, 'Clic · photo    Molette · zoom', w / 2, top + 46);
    g.textAlign = 'left';
    if (this.toast > 0) {
      g.globalAlpha = Math.min(1, this.toast);
      g.fillStyle = 'rgba(20,20,20,0.8)'; g.beginPath(); g.roundRect(w / 2 - 130, top + 90, 260, 52, 26); g.fill();
      g.fillStyle = '#f2ead6'; g.textAlign = 'center'; g.font = `500 24px ${FONT.ui}`; fillType(g, this.toastText, w / 2, top + 124); // r13-fonts
      g.textAlign = 'left'; g.globalAlpha = 1;
    }
    if (this.flash > 0) { g.fillStyle = `rgba(255,255,255,${this.flash})`; g.fillRect(0, top, w, h - top); }
  }
}

/** the camera roll on the phone */
export class GalleryApp {
  sel = -1;
  private imgs = new Map<number, HTMLImageElement>();
  constructor(private photos: () => Photo[]) {}

  private img(p: Photo): HTMLImageElement | null {
    let i = this.imgs.get(p.id);
    if (!i) { i = new Image(); i.src = p.data; this.imgs.set(p.id, i); }
    return i.complete && i.naturalWidth ? i : null;
  }

  step(d: number): void {
    const n = this.photos().length;
    if (!n) return;
    if (this.sel < 0) this.sel = n - 1;
    else this.sel = (this.sel + d + n) % n;
  }

  draw(g: CanvasRenderingContext2D, w: number, h: number, top: number): void {
    g.fillStyle = '#16130f'; g.fillRect(0, top, w, h - top);
    const list = this.photos();
    g.fillStyle = '#f2ead6'; g.font = `600 34px ${FONT.ui}`; // r13-fonts
    fillType(g, 'Photos', 26, top + 52);
    g.font = `400 22px ${FONT.ui}`; g.fillStyle = '#a89c84'; // r13-fonts
    fillType(g, `${list.length} · sur l'appareil`, 26, top + 84);
    if (!list.length) {
      g.textAlign = 'center'; g.fillStyle = '#a89c84'; g.font = `400 26px ${FONT.ui}`; // r13-fonts
      fillType(g, 'Pas encore de photos.', w / 2, h / 2); fillType(g, 'No photos yet.', w / 2, h / 2 + 36);
      g.textAlign = 'left';
      return;
    }
    if (this.sel >= 0 && this.sel < list.length) {
      const p = list[this.sel], i = this.img(p);
      const aw = w - 30, ah = aw * (p.h / p.w), y = top + 110;
      if (i) g.drawImage(i, 15, y, aw, Math.min(ah, h - y - 120));
      g.fillStyle = '#f2ead6'; g.font = `500 24px ${FONT.ui}`; // r13-fonts
      const hr = p.hour;
      fillType(g, `${p.where} · jour ${p.day + 1}, ${String(Math.floor(hr)).padStart(2, '0')}:${String(Math.floor((hr % 1) * 60)).padStart(2, '0')}`, 20, h - 70);
      g.fillStyle = '#b4a890'; g.font = `500 28px ${FONT.ui}`; // r8-story: the hint at 28 canvas px // r13-fonts
      fillType(g, `${this.sel + 1} / ${list.length}    ← →  ·  clic droit: grille`, 20, h - 36);
      return;
    }
    const cols = 3, gap = 6, cw = (w - gap * (cols + 1)) / cols, ch = cw * 1.33;
    const start = Math.max(0, list.length - 12);
    list.slice(start).reverse().forEach((p, k) => {
      const x = gap + (k % cols) * (cw + gap), y = top + 110 + Math.floor(k / cols) * (ch + gap);
      if (y > h) return;
      const i = this.img(p);
      g.fillStyle = '#2a251e'; g.fillRect(x, y, cw, ch);
      if (i) g.drawImage(i, 0, (p.h - p.w * 1.33) / 2, p.w, p.w * 1.33, x, y, cw, ch);
    });
  }
}
