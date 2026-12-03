// Assembles one person on the Gacha Garage human model: look -> Spec (spec.ts) -> GG Human (one rigidly skinned
// low-poly mesh, one painted 256 px atlas with a live-painted face: 1 draw call) -> the NPC animator.
import * as THREE from 'three';
import type { HumanLook, LookId } from './looks';
import { makeLook } from './looks';
import { lookToSpec } from './spec';
import { Human } from './gg/Human';
import { NpcAnimator } from './anim';
import { G } from '../gfx/globals';
import { headData, headsReady, headsFailed } from './head/data'; // r7-faces
import { HeadRig } from './head/rig'; // r7-faces
import { recipe } from './head/params'; // r7-faces
import { bodyData } from './body/data'; // r7-faces
import { prepareBody, buildBody } from './body/build'; // r7-faces

// r9-humans: MakeHuman heads / bodies only on request
const MH = typeof location !== 'undefined' && new URLSearchParams(location.search).has('mhheads');

/** the person's material, darkened and glossier when wet (G.uWet, rain) */
export function wetMaterial<M extends THREE.Material>(m: M): M {
  m.onBeforeCompile = (sh) => {
    sh.uniforms.uWet = G.uWet;
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uWet;')
      .replace('#include <map_fragment>', '#include <map_fragment>\ndiffuseColor.rgb *= 1.0 - 0.35 * uWet;')
      .replace('#include <roughnessmap_fragment>', '#include <roughnessmap_fragment>\nroughnessFactor = mix(roughnessFactor, 0.45, uWet * 0.6);');
  };
  m.customProgramCacheKey = () => 'bushedHuman';
  return m;
}

export interface HumanModel {
  look: HumanLook;
  /** add this to the scene; feet on y = 0, facing +z */
  root: THREE.Group;
  mesh: THREE.SkinnedMesh;
  /** the Gacha Garage human underneath (expressions, gestures, proportions) */
  human: Human;
  bones: Record<string, THREE.Bone>;
  anim: NpcAnimator;
  /** palm socket: parent held items here (origin in the fist, +Y along a gripped handle, +Z the knuckles) */
  socket(hand: 'L' | 'R'): THREE.Object3D;
  /** standing height (m) */
  height: number;
  dispose(): void;
}

/**
 * Build a person. lazy (default true): the detailed atlas is painted over the next few frames (a flat-coloured
 * placeholder shows meanwhile, GG's time-sliced painter) so spawning never hitches; human.finishPaint() forces it.
 */
export function buildHuman(look: HumanLook | LookId, opts: { lazy?: boolean; realHead?: boolean; realBody?: boolean } = {}): HumanModel {
  const L = typeof look === 'string' ? makeLook(look) : look;
  // r7-faces: a real 3D head (MakeHuman CC0, ./head) instead of GG's box head, as soon as the head library is in
  // r9-humans: ART DIRECTION v4 brings the Gacha Garage people back (box-modelled, pixel-painted); the MakeHuman
  // heads and bodies stay behind ?mhheads for comparison
  const real = opts.realHead ?? (MH && !headsFailed());
  const spec = lookToSpec(L);
  // r7-faces pass 2: and a real body (MakeHuman CC0, ./body) when both libraries are in: its proportions go into
  // GG's skeleton, then it is dressed and skinned to it
  const hd = headData(), bd = bodyData();
  const R = hd ? recipe(L, spec.skin, hd.man.skins || [], hd.man.eyes || []) : null;
  const fit = real && (opts.realBody ?? true) && hd && bd ? prepareBody(bd, L, spec) : null;
  const human = new Human(spec, { lazy: opts.lazy ?? true, noHead: real, noBody: !!fit, adjust: fit?.adjust });
  wetMaterial(human.mat);
  if (fit && R) human.bodyRig = buildBody(human, fit, R.skin, new THREE.Color(1, 1, 1));
  if (real) {
    const put = () => {
      if (human.faceRig || !human.root) return;
      const d = headData();
      if (!d) return;
      const hr = new HeadRig(human, L, d, R ?? undefined);
      human.faceRig = hr;
      if (human.bodyRig) hr.stitch((human.bodyRig as unknown as { mesh: THREE.SkinnedMesh }).mesh); // r8-humans: one skin at the neck
    };
    if (headData()) put(); else void headsReady.then(put);
  }
  human.root.name = 'human:' + L.name;
  const anim = new NpcAnimator(human);
  anim.update(0);
  const model: HumanModel = {
    look: L, root: human.root, mesh: human.mesh, human, bones: human.b, anim,
    socket: (h) => human.sockets[h], height: human.height, dispose: () => human.dispose(),
  };
  human.root.userData.humanModel = model;
  return model;
}
