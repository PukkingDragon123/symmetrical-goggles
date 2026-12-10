// r13-fonts: whole-pixel DOM text. Chrome places glyphs at sub-pixel x (and so do Firefox and Safari): a line of
// pixel-font text that starts half a device pixel off (a centred line in a box with an odd leftover, a
// translate(-50%), a fractional left from a percentage) comes out with every stem smeared over two pixels. Measured
// in headless Chromium: Pixel Operator at x = 10 px is pure black and white; at x = 10.5 or 10.25 px, or under
// translateX(.5px), nearly every inked pixel is grey. Vertical offsets are already snapped by the browser.
// snapText() finds the first glyph of each visible text block, measures where it landed, and moves the block by the
// remainder with the individual `translate` property (it composes with any `transform` the element already has, and
// a running animation still wins). It runs a few times a second and after DOM changes; it only writes when a block
// is off by more than 1/64 px. Lines after the first in a centred paragraph can still sit half a pixel off when their
// widths differ in parity (only at 1 device px per font px); captions and choices are single lines or left aligned.
// Opt out with class `ui-nosnap` on a container.

const SKIP = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEXTAREA', 'INPUT', 'SELECT', 'OPTION', 'CANVAS', 'SVG', 'svg', 'TEMPLATE', 'IFRAME']);
/** current snap offset per block (CSS px), so a re-measure can find where the block sits without it */
const OFF = new WeakMap<HTMLElement, number>();
const range = typeof document !== 'undefined' ? document.createRange() : null;

/** the nearest ancestor a transform applies to (inline boxes ignore `translate`); cached, refreshed every few seconds */
let BLK = new WeakMap<HTMLElement, HTMLElement | null>(), pass = 0;
function blockOf(el: HTMLElement): HTMLElement | null {
  const c = BLK.get(el);
  if (c !== undefined) return c;
  let e: HTMLElement | null = el, out: HTMLElement | null = null;
  while (e && e !== document.body) {
    if (SKIP.has(e.tagName)) break;
    const d = getComputedStyle(e).display;
    // display: none blocks stay candidates (the measure skips them while hidden); contents boxes pass through
    if (d !== 'contents' && (!d.startsWith('inline') || d === 'inline-block' || d === 'inline-flex' || d === 'inline-grid' || d === 'inline-table')) { out = e; break; }
    e = e.parentElement;
  }
  BLK.set(el, out);
  return out;
}

/** one pass over the page: every visible text block's first glyph onto a whole device pixel */
export function snapText(root: ParentNode = document.body): number {
  if (!range || !root) return 0;
  const dpr = typeof devicePixelRatio === 'number' && devicePixelRatio > 0 ? devicePixelRatio : 1;
  if (++pass % 16 === 0) BLK = new WeakMap();
  const seen = new Set<HTMLElement>();
  const firsts: [HTMLElement, Text, number][] = [];
  const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  for (let n = w.nextNode() as Text | null; n; n = w.nextNode() as Text | null) {
    const s = n.data, i = s.search(/\S/);
    if (i < 0) continue;
    const p = n.parentElement;
    if (!p || SKIP.has(p.tagName) || p.closest('.ui-nosnap')) continue;
    const b = blockOf(p);
    if (!b || seen.has(b)) continue;
    seen.add(b);
    firsts.push([b, n, i]);
  }
  let moved = 0;
  // in document order, measuring after each write: a block inside a block that just moved sees the move
  for (const [b, n, i] of firsts) {
    range.setStart(n, i); range.setEnd(n, i + 1);
    const r = range.getBoundingClientRect();
    if (!r.width && !r.height) continue; // not laid out (hidden)
    const cur = OFF.get(b) ?? 0;
    const x0 = (r.left - cur) * dpr;
    const want = (Math.round(x0) - x0) / dpr;
    if (Math.abs(want - cur) * dpr < 1 / 64) continue;
    b.style.setProperty('translate', Math.abs(want) * dpr < 1 / 64 ? '' : `${+want.toFixed(4)}px 0`);
    OFF.set(b, Math.abs(want) * dpr < 1 / 64 ? 0 : want);
    moved++;
  }
  return moved;
}

let installed = false;
/** run snapText after DOM changes (next frame) and four times a second (layout that moved without a mutation) */
export function installSnap(): void {
  if (installed || typeof document === 'undefined' || typeof MutationObserver === 'undefined') return;
  installed = true;
  // at most ten passes a second, however busy the DOM (a HUD number rewritten every frame)
  let queued = false, last = -1e9;
  const run = (): void => { queued = false; last = performance.now(); try { snapText(); } catch { /* never break the UI over a nudge */ } };
  const later = (): void => {
    if (queued) return;
    queued = true;
    setTimeout(() => requestAnimationFrame(run), Math.max(0, 100 - (performance.now() - last)));
  };
  const start = (): void => {
    new MutationObserver((ms) => {
      // our own translate writes are attribute changes on style: ignore those, or we'd chase ourselves
      for (const m of ms) if (m.type !== 'attributes') { later(); return; }
    }).observe(document.body, { childList: true, subtree: true, characterData: true });
    addEventListener('resize', later);
    setInterval(later, 250);
    later();
  };
  if (document.body) start(); else addEventListener('DOMContentLoaded', start, { once: true });
}
