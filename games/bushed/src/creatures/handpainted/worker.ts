// The hand-paint worker: runs core.ts's handPaint off the main thread. Message in: { id, job: PaintIn } (the arrays
// transferred); message out: { id, out: PaintOut } (transferred back).
import { handPaint, type PaintIn } from './core';

self.onmessage = (e: MessageEvent<{ id: number; job: PaintIn }>) => {
  const { id, job } = e.data;
  try {
    const out = handPaint(job);
    const tr: Transferable[] = [out.col.buffer as ArrayBuffer];
    if (out.sd) tr.push(out.sd.buffer as ArrayBuffer);
    (self as unknown as Worker).postMessage({ id, out }, tr);
  } catch (err) {
    (self as unknown as Worker).postMessage({ id, error: String((err as Error)?.stack ?? err) });
  }
};
