// The big map is drawn from its lines for exactly the part and the size you look at, one pixel of the picture for one pixel of the screen, so it is sharp at every size.
// That takes a moment, so it happens in small helpings on a canvas of its own, somewhat bigger than the view; until it is done the last picture stays, moved and stretched, with a picture of everything below it.
const PAD = .3, MOST = 13e6, CALM = 90; // how much more than the view is drawn on every side, the most pixels, and how long (ms) the size has to stay the same first
export class Sheet {
  // paint(g, x0, z0, s, view, rough): draws step by step what lies in view (x0, z0, x1, z1 in metres) on a canvas whose corner is at x0, z0; s: pixels per metre
  // ready(view, s): is everything there for that? It starts to load what is missing. Until then a rough picture is drawn. all: how far the map goes, in metres. back: the colour where there is nothing
  constructor({ paint, ready, all, back }) { this.paint = paint; this.ready = ready; this.all = all; this.back = back; this.whole = this.cur = this.job = null; this.ver = 0; this.s = 0; this.since = 0; }
  begin(l, t, w, h, s, rough, done) {
    const cv = this.spare || document.createElement('canvas'); this.spare = null; if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; } const g = cv.getContext('2d', { alpha: false, willReadFrequently: true }); g.setTransform(1, 0, 0, 1, 0, 0); g.fillStyle = this.back; g.fillRect(0, 0, w, h); const p = { cv, g, l, t, w, h, s, rough };
    return { p, done, run: this.paint(g, l / s, t / s, s, [l / s, t / s, (l + w) / s, (t + h) / s], rough) }; }
  has(p, s, l, t, w, h) { return p && p.s === s && p.l <= l && p.t <= t && p.l + p.w >= l + w && p.t + p.h >= t + h; }
  // V: the middle (x, z); s: pixels per metre; w, h: size of the view in pixels; ms: how long it may take now
  step(V, s, w, h, now, ms) {
    if (s !== this.s) { this.s = s; this.since = now; } const l = Math.round(V.x * s - w / 2), t = Math.round(V.z * s - h / 2), A = this.all;
    if (!this.whole && !this.job && this.ready([A[0], A[1], A[2], A[3]], 0)) { const k = Math.min(2400 / (A[2] - A[0]), 2400 / (A[3] - A[1])); this.job = this.begin(Math.floor(A[0] * k), Math.floor(A[1] * k), Math.ceil((A[2] - A[0]) * k), Math.ceil((A[3] - A[1]) * k), k, true, p => { this.whole = p; }); this.job.keep = 1; }
    if (this.job && !this.job.keep && !this.has(this.job.p, s, l, t, w, h)) { this.spare = this.job.p.cv; this.job = null; }
    if (!this.job && now - this.since > CALM) { const pad = Math.max(.04, Math.min(PAD, (Math.sqrt(MOST / (w * h)) - 1) / 2)), a = Math.round(w * pad), b = Math.round(h * pad), box = [l - a, t - b, w + 2 * a, h + 2 * b], c = this.cur, in_ = this.has(c, s, l, t, w, h), near = in_ && !this.has(c, s, l - a * .35, t - b * .35, w + a * .7, h + b * .7), full = this.ready([box[0] / s, box[1] / s, (box[0] + box[2]) / s, (box[1] + box[3]) / s], s); if (!in_ || full && (near || c.rough)) this.job = this.begin(...box, s, !full, p => { this.spare = this.cur?.cv; this.cur = p; }); }
    const J = this.job; if (J) { const t0 = performance.now(); let n; do { n = J.run.next(); J.p.g.getImageData(0, 0, 1, 1); /* now, not all at once later */ } while (!n.done && performance.now() - t0 < ms); if (n.done) { this.job = null; J.done(J.p); this.ver++; } }
  }
  draw(g, V, s, w, h) { const ox = Math.round(V.x * s - w / 2), oz = Math.round(V.z * s - h / 2); g.fillStyle = this.back; g.fillRect(0, 0, w, h); g.imageSmoothingQuality = 'high'; for (const p of [this.has(this.cur, s, ox, oz, w, h) ? null : this.whole, this.cur]) { if (!p) continue; if (p.s === s) g.drawImage(p.cv, p.l - ox, p.t - oz); else { const f = s / p.s; g.drawImage(p.cv, p.l * f - ox, p.t * f - oz, p.w * f, p.h * f); } } }
  // is the picture as sharp as it gets?
  get sharp() { return !!this.cur && this.cur.s === this.s && !this.cur.rough && !this.job; }
}
