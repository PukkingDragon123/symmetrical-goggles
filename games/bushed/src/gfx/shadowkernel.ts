// r10-look: the Gacha Garage soft-shadow kernel (gg-latest src/gfx/sunMask.js softKernel + ggEdgeFade), ported as a
// patch of three's shared shader chunks, applied before anything compiles (src/gfx/renderer.ts imports this file).
//   1. PCF over a rotated Vogel disc with the preset's tap count (QUALITY.shadowTaps, up to 16) instead of three's 5
//      taps, which read as dither noise across a wide penumbra. The four outermost taps go first: where they agree
//      (fully lit or fully shadowed, most of the frame) the rest are skipped, so only the penumbra pays for them.
//   2. The sun's shadow fades out over the last 6 % of its box (the box follows you), so its far edge never draws a
//      line across the ground.
// setShadowTaps(n) rewrites the chunk (programs compiled after it take the new count; the Renderer calls it with the
// preset's value every frame, a no-op unless it changed).
import * as THREE from 'three';

const PCF5 = /shadow = \(\s*texture\( shadowMap, vec3\( shadowCoord\.xy \+ vogelDiskSample\( 0, 5, phi \) \* radius, shadowCoord\.z \) \) \+[\s\S]*?\) \* 0\.2;/;
const SHADOW = /directLight\.color \*= \( directLight\.visible && receiveShadow \) \? (getShadow\( directionalShadowMap\[ i \][^;]*\)) : 1\.0;/;
const EDGE = /* glsl */`
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
float bshEdgeFade( float s, vec4 sc ) {
	vec2 p = sc.xy / sc.w;
	float e = min( min( p.x, 1.0 - p.x ), min( p.y, 1.0 - p.y ) );
	return mix( 1.0, s, smoothstep( 0.0, 0.06, e ) );
}
#endif
`;

const C = THREE.ShaderChunk as unknown as Record<string, string>;
const base = C.shadowmap_pars_fragment;
let taps = -1;

function kernel(n: number): string {
  return `shadow = 0.0;
				int bshN = ${n};
				int bshK = min( 4, bshN );
				for ( int bshI = 0; bshI < 4; bshI ++ ) {
					if ( bshI >= bshK ) break;
					shadow += texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( bshN - 1 - bshI, bshN, phi ) * radius, shadowCoord.z ) );
				}
				if ( bshN > bshK && shadow > 0.001 && shadow < float( bshK ) - 0.001 ) {
					for ( int bshI = 0; bshI < 12; bshI ++ ) {
						if ( bshI >= bshN - bshK ) break;
						shadow += texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( bshI, bshN, phi ) * radius, shadowCoord.z ) );
					}
					shadow /= float( bshN );
				} else {
					shadow /= float( bshK );
				}`;
}

/** the PCF tap count of shaders compiled from now on (5..16) */
export function setShadowTaps(n: number): void {
  n = Math.max(4, Math.min(16, Math.round(n || 5)));
  if (n === taps || !base || !PCF5.test(base)) return;
  taps = n;
  C.shadowmap_pars_fragment = base.replace(PCF5, kernel(n)) + EDGE;
}

// the directional shadows fade out at their box's edge
{
  const lb = C.lights_fragment_begin;
  if (lb && SHADOW.test(lb)) C.lights_fragment_begin = lb.replace(SHADOW, 'directLight.color *= ( directLight.visible && receiveShadow ) ? bshEdgeFade( $1, vDirectionalShadowCoord[ i ] ) : 1.0;');
  // (bshEdgeFade lives in the patched shadowmap chunk: install it with the default count now)
  setShadowTaps(12);
  if (!C.shadowmap_pars_fragment.includes('bshEdgeFade')) C.shadowmap_pars_fragment += EDGE;
}
