// game.phone: always in your pocket. Tab raises it (in your hand on foot; off the dash dock and up in front of you
// in the truck) and puts it away. No wifi, no service: Boogle Maps works offline over GPS, the camera works, the
// photos are on the phone; every other app says "No connection".
//
//   phone.raise('maps') / phone.lower() / phone.isUp / phone.toggle()
//   phone.mountTo(vehicle.mounts.phone)       dock it on the dash (null takes it back to the pocket)
//   phone.apps.maps.setRoute(points, opts)    -> Promise (arrival)     phone.apps.maps.say(text)
//   phone.apps.camera.shoot()                 -> a Photo in game.photos (saved)
//   phone.wake()                              the screen lights up (a notification), e.g. on the dash in the opening
//
// Controls while it's up: wheel or arrow keys move / zoom / browse, left click opens / takes the photo, right click
// or Backspace goes back, Tab puts it away. The hands hold it through game.hands.holdPhone(obj) when the hands
// module offers it, else through the arms' 'read' grip (both hands on its edges, where we put it).
import * as THREE from 'three';
import { input } from '../core/input';
import { audio } from '../audio/audio';
import { buildPhoneMesh, PHONE, type PhoneMesh } from './model';
import { MapsApp, smallPlaceName, type MapHost } from './maps'; // r13-world: + smallPlaceName
import { CameraApp, GalleryApp, viewfinderMaterial } from './camera';
import { loadPhotos, type Photo } from './photos';
import { BOOG, paintBoogleIcon, paintBoogleWordmark, boogSprite, boogleWordmarkWidth } from './boog';
import { SPOTS } from '../world/layout';
import { fillType, measureType } from '../ui/typeset'; // r13-fonts: pixel type (src/ui/typeset.ts)
import { FONT } from '../ui/type'; // r13-fonts: the pixel font tokens

export type AppId = 'home' | 'maps' | 'camera' | 'gallery' | 'messages' | 'web' | 'weather' | 'music' | 'mail';
const APPS: { id: AppId; name: string; col: string; glyph: string }[] = [
  { id: 'maps', name: 'Boogle Maps', col: '#e8b440', glyph: '' },
  { id: 'camera', name: 'Caméra', col: '#3a3a3c', glyph: '◉' },
  { id: 'gallery', name: 'Photos', col: '#f2ead6', glyph: '✿' },
  { id: 'messages', name: 'Messages', col: '#5a8a5a', glyph: '✉' },
  { id: 'web', name: 'Web', col: '#4a6a8a', glyph: '◍' },
  { id: 'weather', name: 'Météo', col: '#6a8aa8', glyph: '☁' },
  { id: 'music', name: 'Musique', col: '#a8443a', glyph: '♪' },
  { id: 'mail', name: 'Courriel', col: '#8a7a5a', glyph: '@' },
];

/** what the phone needs from the game (src/game/game.ts) */
export interface PhoneGame {
  scene: THREE.Scene; view: THREE.Scene; camera: THREE.PerspectiveCamera; viewCam: THREE.Camera;
  R: { gl: THREE.WebGLRenderer };
  player: { pos: THREE.Vector3; yaw: number; enabled: boolean };
  mode: string; hour: number; day: number;
  hands?: unknown; arms?: unknown;
  jeep?: unknown; critters?: unknown;
  updaters: ((dt: number) => void)[];
  events: { emit(e: string, d?: unknown): void; on(e: string, f: (d: any) => void): void };
  photos?: Photo[];
  flags: Set<string>;
}

const W = 480, H = 1024;
const STATUS = 46;
const _v = new THREE.Vector3(), _q = new THREE.Quaternion(), _q2 = new THREE.Quaternion(), _m = new THREE.Matrix4(), _e = new THREE.Euler();
const HAND_POS = new THREE.Vector3(0.034, -0.05, -0.235);
const HAND_ROT = new THREE.Euler(0.12, -0.16, 0.035, 'YXZ');
const POCKET_POS = new THREE.Vector3(0.16, -0.42, -0.24);
/** held a little higher and closer for the camera (framing) */
const CAM_OFF = new THREE.Vector3(-0.01, 0.01, 0.01);

export class Phone {
  isUp = false;
  app: AppId = 'home';
  readonly mesh: PhoneMesh;
  readonly apps: { maps: MapsApp; camera: CameraApp; gallery: GalleryApp };
  readonly canvas: HTMLCanvasElement;
  private readonly g: CanvasRenderingContext2D;
  private readonly tex: THREE.CanvasTexture;
  private sel = 0;
  private dock: THREE.Object3D | null = null;
  private dockQ = new THREE.Quaternion();
  /** 0 pocket/dock .. 1 up */
  private k = 0;
  private drawT = 0;
  private t = 0;
  private screenOn = 0;
  private notice: { title: string; text: string; t: number } | null = null;
  private battery = 64;
  private heldVia: 'hands' | 'arms' | null = null;
  private prevHeld: string | null = null;
  private startPose = { p: new THREE.Vector3(), q: new THREE.Quaternion() };
  private where: 'none' | 'view' | 'dock' = 'none';
  /** docks it in the current vehicle (set by installPhone) */
  autoDock: (() => void) | null = null;
  /** set by the tutorial: the phone doesn't go down by itself and the maps app is pinned */
  pinned = false;

  constructor(private game: PhoneGame) {
    this.canvas = document.createElement('canvas');
    this.canvas.width = W; this.canvas.height = H;
    this.g = this.canvas.getContext('2d')!;
    this.tex = new THREE.CanvasTexture(this.canvas);
    this.tex.colorSpace = THREE.SRGBColorSpace;
    this.tex.anisotropy = 4;
    // r13-fonts: the screen's words in pixel type (Pixel Operator, src/ui/typeset.ts); nearest up close
    this.tex.magFilter = THREE.NearestFilter; this.tex.minFilter = THREE.LinearMipmapLinearFilter; // r13-fonts
    if (!game.photos || !game.photos.length) game.photos = loadPhotos();
    const self = this;
    const host: MapHost = {
      pos: () => self.gpsPos(),
      heading: () => self.gpsHeading(),
      speed: () => Math.abs(self.vehicle()?.speed ?? 0) * 3.6,
      driving: () => game.mode === 'drive',
      speak: (text) => self.speak(text),
      subtitle: (text, dur) => game.events.emit('boogle_line', { text, dur }),
    };
    const maps = new MapsApp(host);
    const camera = new CameraApp({
      renderer: game.R.gl, scene: game.scene,
      eye: (cam) => { cam.position.copy(game.camera.position); cam.quaternion.copy(game.camera.quaternion); cam.updateMatrixWorld(); },
      photos: game.photos, day: () => game.day, hour: () => game.hour, where: () => self.placeName(),
      cryptidsInView: (cam) => self.cryptidsInView(cam),
      sound: (id) => self.beep(id === 'camera_shutter' ? 'shutter' : 'tap'),
      onPhoto: (p) => game.events.emit('photo', p),
    });
    this.apps = { maps, camera, gallery: new GalleryApp(() => game.photos ?? []) };
    this.mesh = buildPhoneMesh(this.tex, camera.rt.texture);
    // the viewfinder plane gets its tone-mapping shader
    this.mesh.view.material = viewfinderMaterial(camera.rt.texture, false);
    this.mesh.root.visible = false;
    this.mesh.root.scale.setScalar(1);
  }

  // ---------------------------------------------------------------------------------------------- the vehicle
  vehicle(): { root: THREE.Object3D; speed: number; occupied?: boolean; mounts?: Record<string, THREE.Object3D>; eye?(o?: THREE.Vector3): THREE.Vector3; seat?: THREE.Object3D } | null {
    const g = this.game as unknown as { truck?: unknown; jeep?: unknown };
    return (g.truck ?? g.jeep ?? null) as never;
  }

  /** where the GPS says you are: the truck when driving, else you */
  gpsPos(): THREE.Vector3 {
    const v = this.vehicle();
    return this.game.mode === 'drive' && v ? v.root.position : this.game.player.pos;
  }
  gpsHeading(): number {
    const v = this.vehicle();
    if (this.game.mode === 'drive' && v) { _v.set(0, 0, 1).applyQuaternion(v.root.quaternion); return Math.atan2(_v.x, _v.z); }
    // the camera looks down -Z: its heading is the opposite of +Z
    _v.set(0, 0, -1).applyQuaternion(this.game.camera.quaternion);
    return Math.atan2(_v.x, _v.z);
  }

  placeName(): string {
    const p = this.gpsPos();
    const small = smallPlaceName(p.x, p.z); // r13-world: the small map's names (null on ?bigworld=1)
    if (small !== null) return small;
    const near = (s: { x: number; z: number; r: number }, k = 1.6) => Math.hypot(p.x - s.x, p.z - s.z) < s.r * k;
    if (near(SPOTS.town, 1.3)) return 'Grosnez';
    if (near(SPOTS.store, 1.5)) return 'Pruneau\'s';
    if (near(SPOTS.cabin, 2.5)) return 'Lot 14';
    if (near(SPOTS.lake, 1.3)) return 'Kettle Lake';
    if (near(SPOTS.hollow)) return '?';
    return 'Hwy 11';
  }

  // ---------------------------------------------------------------------------------------------- raise / lower / dock
  raise(app?: AppId): void {
    if (app) this.open(app);
    if (this.isUp) return;
    this.isUp = true;
    this.screenOn = 1;
    // start the animation from where it is now (the dock in view space, or the pocket)
    this.startPose.p.copy(POCKET_POS); this.startPose.q.setFromEuler(_e.set(-1.1, 0.4, 0.6));
    if (this.dock) {
      this.game.camera.updateMatrixWorld();
      this.mesh.root.getWorldPosition(_v);
      this.startPose.p.copy(_v.applyMatrix4(this.game.camera.matrixWorldInverse));
      this.mesh.root.getWorldQuaternion(_q);
      this.game.camera.getWorldQuaternion(_q2).invert();
      this.startPose.q.copy(_q2.multiply(_q));
    }
    this.k = 0;
    this.toView();
    this.grip(true);
    this.beep('up');
    this.game.events.emit('phone_up', { app: this.app });
  }

  lower(): void {
    if (!this.isUp) return;
    this.isUp = false;
    this.grip(false);
    this.beep('down');
    this.game.events.emit('phone_down', { app: this.app });
  }

  toggle(app?: AppId): void { if (this.isUp) this.lower(); else this.raise(app); }

  /** dock it (a dash mount), or null for the pocket */
  mountTo(obj: THREE.Object3D | null): void {
    this.dock = obj;
    if (!obj) { if (!this.isUp) this.hide(); return; }
    // face the driver: the screen's +Z toward the eye, its top up
    const v = this.vehicle();
    obj.updateWorldMatrix(true, false);
    const eye = v?.eye ? v.eye(new THREE.Vector3()) : this.game.camera.position.clone();
    const at = obj.getWorldPosition(new THREE.Vector3());
    const look = new THREE.Matrix4().lookAt(eye, at, new THREE.Vector3(0, 1, 0));   // +Z of this basis points from at to eye
    const wq = new THREE.Quaternion().setFromRotationMatrix(look);
    // tilt it back a little, like a dash cradle
    wq.multiply(_q.setFromAxisAngle(new THREE.Vector3(1, 0, 0), -0.12));
    obj.getWorldQuaternion(_q2);
    this.dockQ.copy(_q2.invert().multiply(wq));
    if (!this.isUp) this.toDock();
  }

  /** light the screen with a notification */
  wake(title = 'Boogle Maps', text = 'Prêt à partir? Ready when you are!'): void {
    this.screenOn = 1;
    this.notice = { title, text, t: 0 };
    if (this.app === 'maps') this.splashT = 3.2;
    this.drawT = 0;
    this.beep('chime');
  }
  /** the app's launch screen (Boog cheering on mustard) for a few seconds after a wake */
  private splashT = 0;

  private hide(): void {
    this.mesh.root.removeFromParent();
    this.mesh.root.visible = false;
    this.where = 'none';
  }
  private toView(): void {
    if (this.where !== 'view') { this.game.view.add(this.mesh.root); this.where = 'view'; }
    this.mesh.root.visible = true;
  }
  private toDock(): void {
    if (!this.dock) return this.hide();
    if (this.where !== 'dock' || this.mesh.root.parent !== this.dock) { this.dock.add(this.mesh.root); this.where = 'dock'; }
    this.mesh.root.position.set(0, 0, 0);
    this.mesh.root.quaternion.copy(this.dockQ);
    this.mesh.root.visible = true;
  }

  /** the hands hold it (on foot only: in the truck one hand is on the wheel and the arms are hidden) */
  private grip(on: boolean): void {
    const g = this.game as unknown as {
      hands?: { holdPhone?(o: THREE.Object3D | null): void; heldItem?: string; equip?(id: string | null): void };
      arms?: { setHeld?(k: string, o?: THREE.Object3D, opts?: unknown): void; object?: THREE.Object3D };
    };
    if (on) {
      if (this.game.mode !== 'walk') return;
      if (g.hands?.holdPhone) { g.hands.holdPhone(this.mesh.root); this.heldVia = 'hands'; return; }
      if (g.arms?.setHeld) {
        this.prevHeld = g.hands?.heldItem ?? null;
        g.arms.setHeld('read', this.mesh.root, { own: false });
        this.heldVia = 'arms';
      }
      return;
    }
    if (this.heldVia === 'hands') g.hands?.holdPhone?.(null);
    else if (this.heldVia === 'arms') {
      g.arms?.setHeld?.('none');
      g.hands?.equip?.(null);
      if (this.prevHeld) g.hands?.equip?.(this.prevHeld);
    }
    this.heldVia = null;
  }

  open(app: AppId): void {
    if (app === this.app) return;
    this.app = app;
    this.beep('tap');
    if (app === 'gallery') this.apps.gallery.sel = -1;
    this.game.events.emit('phone_app', { app });
  }

  // ---------------------------------------------------------------------------------------------- per frame
  update(dt: number): void {
    this.t += dt;
    const g = this.game;
    // Tab (the game routes it here) and the controls while it's up
    const usable = g.mode === 'walk' || g.mode === 'drive';
    if (!usable && this.isUp && !this.pinned) this.lower();
    if (this.isUp) this.controls();
    // in the truck the phone sits in the dash cradle; out of it, it's in your pocket
    const v = this.vehicle() as { occupied?: boolean } | null;
    const inTruck = g.mode === 'drive' && !!v && v.occupied !== false;
    if (inTruck && !this.dock) this.autoDock?.();
    else if (!inTruck && this.dock && g.mode === 'walk') { this.dock = null; if (!this.isUp) this.hide(); }
    // the animation between pocket / dock and the hand
    const target = this.isUp ? 1 : 0;
    this.k += (target - this.k) * Math.min(1, dt * 9);
    if (Math.abs(this.k - target) < 0.002) this.k = target;
    const root = this.mesh.root;
    if (this.isUp || this.k > 0.01) {
      this.toView();
      const e = this.k * this.k * (3 - 2 * this.k);
      const sway = g.mode === 'walk' ? 1 : 0.4;
      _q.setFromEuler(HAND_ROT);
      _q.multiply(_q2.setFromEuler(_e.set(Math.sin(this.t * 1.3) * 0.006 * sway, Math.sin(this.t * 0.9) * 0.008 * sway, 0)));
      const end = this.app === 'camera' ? _v.copy(HAND_POS).add(CAM_OFF) : _v.copy(HAND_POS);
      root.position.lerpVectors(this.isUp ? this.startPose.p : (this.dock ? this.startPose.p : POCKET_POS), end, e);
      root.quaternion.slerpQuaternions(this.startPose.q, _q, e);
      if (!this.isUp && this.k <= 0.01) { if (this.dock) this.toDock(); else this.hide(); }
    } else if (this.dock) this.toDock();
    else if (this.where !== 'none') this.hide();
    // the screen
    this.battery = Math.max(9, this.battery - dt * 0.0012);
    const visible = this.where !== 'none';
    if (this.notice) { this.notice.t += dt; if (this.notice.t > 6) this.notice = null; }
    this.splashT = Math.max(0, this.splashT - dt);
    const awake = this.isUp || this.screenOn > 0 || (this.where === 'dock' && (this.apps.maps.route || this.apps.maps.bubble));
    this.screenOn = Math.max(0, this.screenOn - dt / 14);
    const bright = awake ? (g.mode === 'drive' && !this.isUp ? 1.0 : 1.12) : 0.02;
    this.mesh.setBrightness(bright);
    (this.mesh.view.material as THREE.ShaderMaterial).uniforms.uBright.value = 0.9;
    this.apps.maps.update(dt);
    this.apps.camera.update(dt);
    const cam = this.isUp && this.app === 'camera';
    this.mesh.view.visible = cam;
    if (cam) this.apps.camera.renderView();
    this.drawT -= dt;
    if (visible && awake && this.drawT <= 0) {
      this.drawT = this.isUp ? 1 / 30 : 1 / 12;
      this.draw();
    }
  }

  private controls(): void {
    const wheel = input.wheel, left = input.pressed('ArrowLeft') || input.pressed('ArrowUp'), right = input.pressed('ArrowRight') || input.pressed('ArrowDown');
    const step = (wheel > 0 || right ? 1 : 0) - (wheel < 0 || left ? 1 : 0);
    const click = input.pressed('Mouse0') && this.game.mode === 'walk' || input.pressed('Enter');
    const back = input.pressed('Mouse2') || input.pressed('Backspace');
    switch (this.app) {
      case 'home':
        if (step) { this.sel = (this.sel + step + APPS.length) % APPS.length; this.beep('tick'); }
        if (click) this.open(APPS[this.sel].id);
        break;
      case 'maps':
        if (step) this.apps.maps.zoom = THREE.MathUtils.clamp(this.apps.maps.zoom * (step > 0 ? 0.8 : 1.25), 0.12, 3);
        if (back && !this.pinned) this.open('home');
        break;
      case 'camera':
        if (step) { this.apps.camera.zoom = THREE.MathUtils.clamp(this.apps.camera.zoom + (step > 0 ? -1 : 1), 1, 3); this.beep('tick'); }
        if (input.pressed('Mouse0') || input.pressed('Enter') || input.pressed('Space') && this.game.mode === 'walk') this.apps.camera.shoot();
        if (back) this.open('home');
        break;
      case 'gallery':
        if (step) { this.apps.gallery.step(step); this.beep('tick'); }
        if (click && this.apps.gallery.sel < 0) this.apps.gallery.step(0);
        if (back) { if (this.apps.gallery.sel >= 0) this.apps.gallery.sel = -1; else this.open('home'); }
        break;
      default:
        if (back || click) this.open('home');
    }
  }

  // ---------------------------------------------------------------------------------------------- drawing
  private draw(): void {
    const g = this.g;
    g.save();
    g.clearRect(0, 0, W, H);
    // rounded screen corners
    g.beginPath(); g.roundRect(0, 0, W, H, 38); g.clip();
    const top = STATUS;
    switch (this.app) {
      case 'home': this.drawHome(g); break;
      case 'maps': {
        if (this.splashT > 0) { this.drawSplash(g); break; }
        const m = this.apps.maps;
        g.fillStyle = '#c9c4a2'; g.fillRect(0, 0, W, H);
        let y = m.drawHeader(g, W, top);
        m.draw(g, W, H, y);
        if (this.game.mode === 'drive') y = m.drawBanner(g, W, y);
        m.drawBottom(g, W, H);
        m.drawBoog(g, W, H, 190, m.route ? H - 118 : H - 12);
        break;
      }
      case 'camera': this.apps.camera.draw(g, W, H, top); break;
      case 'gallery': this.apps.gallery.draw(g, W, H, top); break;
      default: this.drawNoConnection(g, this.app); break;
    }
    this.drawStatus(g);
    if (this.notice && this.splashT <= 0) this.drawNotice(g);
    // a hairline crack across the bottom-right corner of the glass
    g.strokeStyle = 'rgba(255,255,255,0.35)'; g.lineWidth = 1.2;
    g.beginPath(); g.moveTo(W, H - 210); g.lineTo(W - 46, H - 150); g.lineTo(W - 70, H - 140); g.lineTo(W - 118, H - 60); g.lineTo(W - 140, H); g.stroke();
    g.beginPath(); g.moveTo(W - 46, H - 150); g.lineTo(W - 20, H - 96); g.stroke();
    g.restore();
    this.tex.needsUpdate = true;
  }

  private drawStatus(g: CanvasRenderingContext2D): void {
    const dark = this.app === 'camera' || this.app === 'gallery';
    g.fillStyle = dark ? 'rgba(8,8,8,0.9)' : this.app === 'maps' ? '#e9b648' : 'rgba(20,16,12,0.35)';
    g.fillRect(0, 0, W, STATUS);
    const hr = this.game.hour, hh = Math.floor(hr), mm = Math.floor((hr % 1) * 60);
    g.fillStyle = dark || this.app === 'home' ? '#f6ecd2' : BOOG.ink;
    g.font = `600 26px ${FONT.ui}`; g.textBaseline = 'middle'; // r13-fonts
    fillType(g, `${hh}:${String(mm).padStart(2, '0')}`, 40, STATUS / 2 + 2);
    // no service: empty bars with a cross; wifi off; GPS on; battery
    const x0 = W - 196;
    g.font = `500 18px ${FONT.ui}`; // r13-fonts
    fillType(g, 'Aucun service', x0 - 128, STATUS / 2 + 2);
    for (let k = 0; k < 4; k++) { g.globalAlpha = 0.35; g.fillRect(x0 + k * 8, STATUS / 2 + 8 - (k + 1) * 4, 5, (k + 1) * 4); }
    g.globalAlpha = 1;
    g.lineWidth = 2.5; g.strokeStyle = g.fillStyle as string;
    g.beginPath(); g.moveTo(x0 + 22, STATUS / 2 - 8); g.lineTo(x0 + 34, STATUS / 2 + 4); g.moveTo(x0 + 34, STATUS / 2 - 8); g.lineTo(x0 + 22, STATUS / 2 + 4); g.stroke();
    // wifi (crossed)
    g.globalAlpha = 0.4;
    for (let k = 0; k < 3; k++) { g.beginPath(); g.arc(x0 + 58, STATUS / 2 + 8, 5 + k * 5, -2.4, -0.74); g.stroke(); }
    g.globalAlpha = 1;
    g.beginPath(); g.moveTo(x0 + 46, STATUS / 2 - 8); g.lineTo(x0 + 70, STATUS / 2 + 10); g.stroke();
    // GPS arrow
    g.beginPath(); g.moveTo(x0 + 82, STATUS / 2 + 2); g.lineTo(x0 + 98, STATUS / 2 - 8); g.lineTo(x0 + 92, STATUS / 2 + 9); g.lineTo(x0 + 89, STATUS / 2 + 2); g.closePath(); g.fill();
    // battery
    g.strokeRect(x0 + 112, STATUS / 2 - 9, 40, 18); g.fillRect(x0 + 152, STATUS / 2 - 4, 3, 8);
    g.fillRect(x0 + 115, STATUS / 2 - 6, 34 * this.battery / 100, 12);
    g.textBaseline = 'alphabetic';
  }

  private wallpaper: HTMLCanvasElement | null = null;
  private drawHome(g: CanvasRenderingContext2D): void {
    if (!this.wallpaper) {
      // the stock wallpaper: soft overlapping blurred light, like the phone shipped with (or your last photo)
      const c = document.createElement('canvas'); c.width = W; c.height = H;
      const w = c.getContext('2d')!;
      const base = w.createLinearGradient(0, 0, W, H);
      base.addColorStop(0, '#0f2a36'); base.addColorStop(0.55, '#2c3c4a'); base.addColorStop(1, '#4a2e28');
      w.fillStyle = base; w.fillRect(0, 0, W, H);
      w.filter = 'blur(60px)';
      for (const [x, y, r, col] of [[W * 0.2, H * 0.3, 260, 'rgba(240,160,80,0.55)'], [W * 0.85, H * 0.55, 300, 'rgba(60,140,150,0.6)'], [W * 0.4, H * 0.85, 280, 'rgba(200,90,70,0.45)']] as const) {
        w.fillStyle = col; w.beginPath(); w.arc(x, y, r, 0, Math.PI * 2); w.fill();
      }
      w.filter = 'none';
      const roll = this.game.photos ?? [];
      const last = roll.length ? roll[roll.length - 1] : null;
      if (last && !last.cryptids.length) {
        const im = new Image();
        im.onload = () => { const cw = this.wallpaper!.getContext('2d')!; cw.drawImage(im, 0, 0, W, H); cw.fillStyle = 'rgba(0,0,0,0.25)'; cw.fillRect(0, 0, W, H); };
        im.src = last.data;
      }
      this.wallpaper = c;
    }
    g.drawImage(this.wallpaper, 0, 0);
    // the clock
    const hr = this.game.hour, hh = Math.floor(hr), mm = Math.floor((hr % 1) * 60);
    g.fillStyle = '#f6ecd2'; g.textAlign = 'center';
    g.font = `300 110px ${FONT.ui}`; fillType(g, `${hh}:${String(mm).padStart(2, '0')}`, W / 2, 200); // r13-fonts
    g.font = `400 26px ${FONT.ui}`; fillType(g, `Septembre · jour ${this.game.day + 1}`, W / 2, 244); // r13-fonts
    // the apps
    const cols = 4, cell = W / cols;
    APPS.forEach((a, i) => {
      const x = (i % cols) * cell + cell / 2, y = 420 + Math.floor(i / cols) * 170;
      const s = 92;
      if (i === this.sel) { g.fillStyle = 'rgba(246,236,210,0.28)'; g.beginPath(); g.roundRect(x - s / 2 - 10, y - s / 2 - 10, s + 20, s + 58, 24); g.fill(); }
      if (a.id === 'maps') paintBoogleIcon(g, x - s / 2, y - s / 2, s);
      else {
        g.fillStyle = a.col; g.beginPath(); g.roundRect(x - s / 2, y - s / 2, s, s, 22); g.fill();
        g.fillStyle = a.id === 'gallery' ? '#d86a4a' : '#f6ecd2'; g.font = `${a.id === 'camera' ? 58 : 50}px ${FONT.ui}`; g.textBaseline = 'middle'; // r13-fonts
        fillType(g, a.glyph, x, y + 3); g.textBaseline = 'alphabetic';
        if (!['camera', 'gallery'].includes(a.id)) { g.fillStyle = 'rgba(20,20,20,0.35)'; g.beginPath(); g.roundRect(x - s / 2, y - s / 2, s, s, 22); g.fill(); }
      }
      g.fillStyle = '#f6ecd2'; g.font = `500 21px ${FONT.ui}`; // r13-fonts
      fillType(g, a.name, x, y + s / 2 + 30, cell - 10); // r13-fonts: the pixel label stays under its own icon (a smaller step when long)
    });
    // r8-story: the hints at 28 canvas px (about 11 CSS px on a 768p screen), on two lines
    g.font = `500 28px ${FONT.ui}`; g.fillStyle = 'rgba(246,236,210,0.9)'; // r13-fonts
    fillType(g, 'molette / ← → choisir', W / 2, H - 80, W - 48); // r11-fonts: split so the pixel line fits the screen
    fillType(g, 'clic ouvrir · Tab ranger', W / 2, H - 42, W - 48);
    g.textAlign = 'left';
  }

  private drawNoConnection(g: CanvasRenderingContext2D, app: AppId): void {
    const a = APPS.find((x) => x.id === app)!;
    g.fillStyle = '#efe6d0'; g.fillRect(0, 0, W, H);
    g.fillStyle = a.col; g.fillRect(0, STATUS, W, 90);
    g.fillStyle = '#f6ecd2'; g.font = `600 36px ${FONT.ui}`; fillType(g, a.name, 28, STATUS + 60); // r13-fonts
    g.textAlign = 'center';
    // a sad little cloud with a cross
    g.fillStyle = '#c8bca4';
    for (const [cx, cy, r] of [[W / 2 - 52, 400, 40], [W / 2 + 2, 372, 58], [W / 2 + 60, 404, 38]]) { g.beginPath(); g.arc(cx, cy, r, 0, Math.PI * 2); g.fill(); }
    g.beginPath(); g.roundRect(W / 2 - 92, 396, 190, 46, 23); g.fill();
    g.strokeStyle = '#8a3a2a'; g.lineWidth = 9; g.lineCap = 'round';
    g.beginPath(); g.moveTo(W / 2 - 16, 360); g.lineTo(W / 2 + 34, 410); g.moveTo(W / 2 + 34, 360); g.lineTo(W / 2 - 16, 410); g.stroke();
    g.fillStyle = BOOG.ink; g.font = `600 40px ${FONT.ui}`; // r13-fonts
    fillType(g, 'Pas de connexion', W / 2, 540);
    g.font = `400 30px ${FONT.ui}`; g.fillStyle = '#5a4a3a'; // r13-fonts
    fillType(g, 'No connection', W / 2, 584);
    g.font = `400 24px ${FONT.ui}`; g.fillStyle = '#7a6a56'; // r13-fonts
    const extra: Partial<Record<AppId, string[]>> = {
      messages: ['Dernière synchro: 3 sept.', '1 nouveau message (impossible à charger)', 'De: Pépère'],
      web: ['Vérifiez votre connexion', 'Check your connection.'],
      weather: ['Dernière prévision: il y a 19 jours', '"Ensoleillé" ☼'],
      music: ['Les chansons hors ligne: 1', '"Kettle Lake Waltz" (aucun son)'],
      mail: ['Boîte de réception: 0', 'Envoi en attente: 1'],
    };
    (extra[app] ?? []).forEach((l, i) => fillType(g, l, W / 2, 660 + i * 36));
    g.font = `500 28px ${FONT.ui}`; // r8-story: the hint at 28 canvas px (about 11 CSS px at 768p) // r13-fonts
    fillType(g, 'clic droit · retour', W / 2, H - 50);
    g.textAlign = 'left';
  }

  private drawSplash(g: CanvasRenderingContext2D): void {
    const t = 3.2 - this.splashT;
    const bg = g.createLinearGradient(0, 0, 0, H);
    bg.addColorStop(0, '#f6cf62'); bg.addColorStop(1, '#d99a34');
    g.fillStyle = bg; g.fillRect(0, 0, W, H);
    // a winding road behind him
    g.strokeStyle = 'rgba(90,58,30,0.35)'; g.lineWidth = 70; g.lineCap = 'round';
    g.beginPath(); g.moveTo(-40, H * 0.95); g.bezierCurveTo(W * 0.3, H * 0.62, W * 0.8, H * 0.98, W + 40, H * 0.66); g.stroke();
    g.strokeStyle = 'rgba(246,236,210,0.6)'; g.lineWidth = 5; g.setLineDash([22, 20]);
    g.beginPath(); g.moveTo(-40, H * 0.95); g.bezierCurveTo(W * 0.3, H * 0.62, W * 0.8, H * 0.98, W + 40, H * 0.66); g.stroke();
    g.setLineDash([]);
    const pose = t < 1.4 ? 'cheer' : 'point';
    const ph = Math.sin(t * 7) > 0 ? 1 : 0;
    const bob = -Math.abs(Math.sin(t * 5)) * 16 * Math.max(0, 1 - t / 2.5);
    const size = 340;
    g.drawImage(boogSprite({ pose, mouth: t < 1.4 ? 2 : 1, phase: ph }), (W - size) / 2, 268 + bob, size, size);
    g.font = `600 96px ${FONT.ui}`; // r13-fonts
    paintBoogleWordmark(g, (W - boogleWordmarkWidth(96)) / 2, 170, 96); // r11-fonts
    g.textAlign = 'center'; g.fillStyle = BOOG.ink;
    g.font = `600 40px ${FONT.ui}`; fillType(g, 'M A P S', W / 2, 226); // r13-fonts
    g.font = `500 30px ${FONT.ui}`; fillType(g, 'Bonjour, friend!', W / 2, 660); // r13-fonts
    g.font = `400 24px ${FONT.ui}`; g.fillStyle = 'rgba(58,36,20,0.75)'; // r13-fonts
    fillType(g, 'cartes hors ligne prêtes · offline maps ready', W / 2, 700);
    g.textAlign = 'left';
  }

  private drawNotice(g: CanvasRenderingContext2D): void {
    const n = this.notice!;
    const k = Math.min(1, n.t * 4) * Math.min(1, (6 - n.t) * 2);
    const y = STATUS + 14 - (1 - k) * 160;
    g.fillStyle = 'rgba(246,236,210,0.97)'; g.beginPath(); g.roundRect(14, y, W - 28, 132, 26); g.fill();
    paintBoogleIcon(g, 30, y + 22, 88);
    g.fillStyle = BOOG.ink; g.font = `600 28px ${FONT.ui}`; fillType(g, n.title, 136, y + 50); // r13-fonts
    g.font = `400 24px ${FONT.ui}`; g.fillStyle = '#4a3a2a'; // r13-fonts
    fillType(g, n.text.length > 32 ? n.text.slice(0, 31) + '…' : n.text, 136, y + 92);
  }

  // ---------------------------------------------------------------------------------------------- voice, sounds
  /** Boog's voice (the 'boogle' preset through src/audio/voice), from the phone (2D when it's in your hand) */
  private voiceMod: { voice?: { say?(who: string, text: string, o?: unknown): unknown } } | null = null;
  private speak(text: string): ReturnType<MapHost['speak']> {
    if (!this.voiceMod) {
      void import('../audio/voice').then((m) => { this.voiceMod = m as never; }).catch(() => {});
      return null;
    }
    try {
      const at = this.where === 'dock' ? this.mesh.root : null;
      return (this.voiceMod.voice?.say?.('boogle', text, at ? { at, volume: 1.1 } : { close: true, volume: 0.95 }) as ReturnType<MapHost['speak']>) ?? null;
    } catch { return null; }
  }
  /** load the voice module now (so the first line isn't silent) */
  primeVoice(): Promise<void> {
    return import('../audio/voice').then((m) => { this.voiceMod = m as never; }).catch(() => {});
  }

  /** tiny synthesized phone sounds */
  beep(kind: 'tap' | 'tick' | 'up' | 'down' | 'chime' | 'shutter'): void {
    const ctx = audio.ctx, bus = audio.buses.ui ?? audio.master;
    if (!ctx || !bus) return;
    const t = ctx.currentTime;
    const tone = (f: number, at: number, dur: number, vol: number, type: OscillatorType = 'sine') => {
      const o = ctx.createOscillator(), gn = ctx.createGain();
      o.type = type; o.frequency.setValueAtTime(f, t + at);
      gn.gain.setValueAtTime(0, t + at); gn.gain.linearRampToValueAtTime(vol, t + at + 0.008); gn.gain.exponentialRampToValueAtTime(0.0001, t + at + dur);
      o.connect(gn).connect(bus); o.start(t + at); o.stop(t + at + dur + 0.02);
    };
    const noise = (at: number, dur: number, vol: number, f: number) => {
      const n = Math.floor(ctx.sampleRate * dur), b = ctx.createBuffer(1, n, ctx.sampleRate), d = b.getChannelData(0);
      for (let i = 0; i < n; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / n, 3);
      const s = ctx.createBufferSource(), bp = ctx.createBiquadFilter(), gn = ctx.createGain();
      s.buffer = b; bp.type = 'bandpass'; bp.frequency.value = f; bp.Q.value = 1.2; gn.gain.value = vol;
      s.connect(bp).connect(gn).connect(bus); s.start(t + at);
    };
    switch (kind) {
      case 'tap': tone(1320, 0, 0.05, 0.05); break;
      case 'tick': tone(2200, 0, 0.025, 0.03); break;
      case 'up': noise(0, 0.12, 0.08, 1800); tone(880, 0.05, 0.08, 0.03); break;
      case 'down': noise(0, 0.14, 0.07, 1200); break;
      case 'chime': tone(784, 0, 0.35, 0.06, 'triangle'); tone(1046, 0.12, 0.45, 0.06, 'triangle'); tone(1318, 0.24, 0.6, 0.05, 'triangle'); break;
      case 'shutter': noise(0, 0.05, 0.35, 3200); noise(0.07, 0.06, 0.28, 2400); break;
    }
  }

  // ---------------------------------------------------------------------------------------------- cryptids
  /** what from the bush is in front of the lens (the critters registry; anything tagged userData.cryptid) */
  private cryptidsInView(cam: THREE.Camera): { id: string; pos: THREE.Vector3 }[] {
    const c = this.game.critters as unknown as Record<string, unknown> | null;
    const out: { id: string; pos: THREE.Vector3 }[] = [];
    if (!c) return out;
    const fr = new THREE.Frustum().setFromProjectionMatrix(_m.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse));
    const cands: [string, unknown][] = [['hound', c.hound], ['bigfoot', c.bigfoot], ['granny', c.granny], ['gumberoo', c.gumberoo]];
    const extra = c.extra as { id: string; object?: THREE.Object3D }[] | undefined;
    for (const e of extra ?? []) cands.push([e.id, e]);
    const dings = c.dingbats as { object?: THREE.Object3D }[] | { object?: THREE.Object3D } | undefined;
    if (Array.isArray(dings)) dings.forEach((d) => cands.push(['dingbat', d])); else if (dings) cands.push(['dingbat', dings]);
    const camPos = cam.getWorldPosition(new THREE.Vector3());
    for (const [id, cr] of cands) {
      const o = (cr as { object?: THREE.Object3D } | null)?.object;
      if (!o || !o.visible || !o.parent) continue;
      const p = o.getWorldPosition(new THREE.Vector3()); p.y += 0.8;
      if (p.distanceTo(camPos) > 70) continue;
      if (fr.containsPoint(p)) out.push({ id, pos: p });
    }
    this.game.scene.traverseVisible((o) => {
      if (!o.userData.cryptid || out.length > 3) return;
      const p = o.getWorldPosition(new THREE.Vector3());
      if (p.distanceTo(camPos) < 70 && fr.containsPoint(p)) out.push({ id: String(o.userData.cryptid), pos: p });
    });
    return out;
  }

  /** the chibi for other UIs (the cab shot, the contact sheet) */
  static boog = boogSprite;
}

export { PHONE };
