// r12-buildings: the shared materials of the realistic buildings (tools/blender/buildings). Every building .glb names
// its materials bld_* and carries world-metre UVs and per-board vertex colours (paint colour, weathering); here each
// name becomes ONE shared MeshStandardMaterial over CC0 scans (public/assets/textures/bld, 1024 px, Poly Haven and
// ambientCG: see its index.json and CREDITS.md), so all the buildings in the world share one set of textures and one
// shader each. The town patch (patchTown: large-scale variation, sky reflections) keeps them in the same light as
// Grosnez's streets.
import * as THREE from 'three';
import { loadTex } from '../../gfx/tex';
import { patchTown } from '../../places/town/mats';
import { G } from '../../gfx/globals';

interface BDef { tex?: string; rough: number; metal?: number; ns?: number; mottle?: number; spec?: number; color?: number; side?: THREE.Side }
const DEFS: Record<string, BDef> = {
  bld_paint: { tex: 'paint', rough: 0.72, ns: 0.6, mottle: 0.25, spec: 0.8 },
  bld_shingle: { tex: 'shingle', rough: 0.95, ns: 1.2, mottle: 0.45 },
  bld_shake: { tex: 'shake', rough: 0.95, ns: 1.2, mottle: 0.45 },
  bld_corr: { tex: 'corr', rough: 0.55, metal: 0.45, ns: 1.0, mottle: 0.35, spec: 1.2 },
  bld_corr_rust: { tex: 'corr_rust', rough: 0.8, metal: 0.25, ns: 1.0, mottle: 0.4 },
  bld_log: { tex: 'log', rough: 0.92, ns: 1.0, mottle: 0.3 },
  bld_endgrain: { tex: 'endgrain', rough: 0.9, ns: 0.8, mottle: 0.1 },
  bld_block: { tex: 'block', rough: 0.95, ns: 1.0, mottle: 0.35 },
  bld_concrete: { tex: 'concrete', rough: 0.95, ns: 0.8, mottle: 0.45 },
  bld_stone: { tex: 'stone', rough: 0.95, ns: 1.2, mottle: 0.3 },
  bld_brick: { tex: 'brick', rough: 0.92, ns: 1.0, mottle: 0.3 },
  bld_deck: { tex: 'deck', rough: 0.9, ns: 0.9, mottle: 0.3 },
  bld_board: { tex: 'board', rough: 0.92, ns: 1.1, mottle: 0.35 },
  bld_door: { tex: 'door', rough: 0.8, ns: 1.0, mottle: 0.1 },
  bld_metal: { tex: 'metal', rough: 0.5, metal: 0.6, ns: 0.6, mottle: 0.2, spec: 1.2 },
  bld_stain: { tex: 'stain', rough: 0.85, ns: 0.9, mottle: 0.3 },
  bld_chink: { tex: 'concrete', rough: 0.98, ns: 0.6, mottle: 0.2 },
  bld_dark: { rough: 1, color: 0x6a625a, mottle: 0 },
  bld_black: { rough: 0.6, color: 0x161412, mottle: 0 },
};

const cache = new Map<string, THREE.Material>();
const tex = (name: string, srgb: boolean) => loadTex(`bld/${name}`, { repeat: true, srgb });

/** the shared material for a building material name (null: not a bld_* name) */
export function bldMat(name: string): THREE.Material | null {
  const hit = cache.get(name);
  if (hit) return hit;
  if (name === 'bld_glass') {
    const m = new THREE.MeshStandardMaterial({ name, color: 0x1c2228, roughness: 0.06, metalness: 0.1, vertexColors: false });
    patchTown(m, 0, 0, 1.8);
    cache.set(name, m);
    return m;
  }
  const d = DEFS[name];
  if (!d) return null;
  const m = new THREE.MeshStandardMaterial({
    name, vertexColors: true, roughness: d.rough, metalness: d.metal ?? 0, color: d.color ?? 0xffffff, side: d.side ?? THREE.FrontSide,
    map: d.tex ? tex(`${d.tex}_d.jpg`, true) : null,
    normalMap: d.tex ? tex(`${d.tex}_n.jpg`, false) : null,
  });
  if (d.ns) m.normalScale.set(d.ns, d.ns);
  patchTown(m, d.mottle ?? 0.3, 0, d.spec ?? 1);
  cache.set(name, m);
  return m;
}

/** the porch-light glass: warm, glowing after dusk (driven by the sky's darkness through the town patch's glow) */
let lampMat: THREE.MeshStandardMaterial | null = null;
export function bldLampMat(): THREE.MeshStandardMaterial {
  if (lampMat) return lampMat;
  lampMat = new THREE.MeshStandardMaterial({ name: 'bld_lamp', color: 0xfff1d6, emissive: 0xffc070, emissiveIntensity: 1.8, roughness: 0.3 });
  lampMat.onBeforeCompile = (sh) => {
    sh.uniforms.uDark = G.uDarkness;
    sh.fragmentShader = sh.fragmentShader
      .replace('#include <common>', '#include <common>\nuniform float uDark;')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\ntotalEmissiveRadiance *= mix(0.03, 1.0, smoothstep(0.08, 0.5, uDark));');
  };
  lampMat.customProgramCacheKey = () => 'bld_lamp';
  return lampMat;
}
