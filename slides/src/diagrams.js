// Diagrams for final_presentation.js, drawn as SVG and rasterized with sharp.
// Each entry of the returned map is { data, w, h }: a PNG data URI and its size in SVG units (for the aspect ratio).
// The drawings are schematic: they show how each structure finds a key, not measured data.
const sharp = require('sharp');

const NIGHT2 = '#1B2840', INK = '#162033', BODY = '#2A3447', MUTED = '#5E6B80', FAINT = '#98A3B5';
const LINE = '#C9D3E3', WHITE = '#FFFFFF', HOT = '#E4572E', HOTSOFT = '#F7C6B6', AMBER = '#F2A541';
const COOL = '#3B6EA8', COOL2 = '#8FA9C9', COOLSOFT = '#E8EEF6', ONDARK = '#C9D3E3';
const BF = 'Calibri', HF = 'Tw Cen MT';

const svg = (w, h, body) => ({ w, h, svg: `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">
<defs>
<marker id="aG" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" refX="9" refY="5.5" orient="auto"><path d="M0,0 L11,5.5 L0,11 z" fill="${FAINT}"/></marker>
<marker id="aH" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" refX="9" refY="5.5" orient="auto"><path d="M0,0 L11,5.5 L0,11 z" fill="${HOT}"/></marker>
<marker id="aC" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" refX="9" refY="5.5" orient="auto"><path d="M0,0 L11,5.5 L0,11 z" fill="${COOL}"/></marker>
<marker id="aW" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" refX="9" refY="5.5" orient="auto"><path d="M0,0 L11,5.5 L0,11 z" fill="${ONDARK}"/></marker>
</defs>${body}</svg>` });
const txt = (x, y, s, o = {}) => `<text x="${x}" y="${y}" font-family="${o.font || BF}" font-size="${o.size || 13}" font-weight="${o.bold ? 700 : 400}"` +
  ` fill="${o.fill || BODY}" text-anchor="${o.anchor || 'start'}"${o.italic ? ' font-style="italic"' : ''}${o.rot ? ` transform="rotate(${o.rot} ${x} ${y})"` : ''}>${s}</text>`;
const box = (x, y, w, h, fill, stroke, r = 6, sw = 1.5) => `<rect x="${x}" y="${y}" width="${w}" height="${h}" rx="${r}" fill="${fill}" stroke="${stroke || fill}" stroke-width="${sw}"/>`;
const line = (x1, y1, x2, y2, color, w = 1.5, extra = '') => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="${color}" stroke-width="${w}" ${extra}/>`;

// A smooth, slightly uneven cumulative distribution on [0, 1]: what the keys of a real dataset look like.
const cdf = (t) => {
  const s = (x) => 1 / (1 + Math.exp(-x));
  const raw = (x) => 0.55 * s((x - 0.3) * 9) + 0.45 * s((x - 0.75) * 12) + 0.12 * x;
  return (raw(t) - raw(0)) / (raw(1) - raw(0));
};
const rng = (seed) => () => (seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296;
// n points of the distribution inside the plot rectangle (x0, y0, w, h), y grows downward in SVG
const points = (n, x0, y0, w, h, seed = 7) => {
  const r = rng(seed), out = [];
  for (let i = 0; i < n; i++) { const t = (i + 0.3 + 0.4 * r()) / n; out.push([x0 + t * w, y0 + h - cdf(t) * h]); }
  return out;
};
const dots = (pts, color, rad = 2.6) => pts.map(([x, y]) => `<circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${rad}" fill="${color}"/>`).join('');
// a row of array cells; cells in [w0, w1] are the search window, `hit` is the answer
const strip = (x, y, n, cw, gap, w0, w1, hit, base, win, stroke) => Array.from({ length: n }, (_, i) =>
  `<rect x="${x + i * (cw + gap)}" y="${y}" width="${cw}" height="${cw}" rx="2.5" fill="${i === hit ? HOT : i >= w0 && i <= w1 ? win : base}" stroke="${i === hit ? HOT : stroke || base}" stroke-width="1"/>`).join('');

// ---- title slide: the idea in one picture (on the dark background)
function hero() {
  const X0 = 46, Y0 = 16, W = 350, H = 236, pts = points(46, X0, Y0, W, H, 11);
  const px = X0 + 0.42 * W, py = Y0 + H - cdf(0.42) * H;
  const a = [X0 + 0.2 * W, Y0 + H - (cdf(0.42) - 0.30) * H], b = [X0 + 0.66 * W, Y0 + H - (cdf(0.42) + 0.33) * H];
  return svg(420, 300, `
    <rect x="${X0}" y="${py - 20}" width="${W}" height="40" fill="${HOT}" opacity="0.2"/>
    ${line(X0, Y0 - 4, X0, Y0 + H, '#33415C', 2)}${line(X0, Y0 + H, X0 + W + 6, Y0 + H, '#33415C', 2)}
    ${dots(pts, COOL2, 3)}
    ${line(a[0], a[1], b[0], b[1], HOT, 3.5, 'stroke-linecap="round"')}
    ${line(px, Y0 + H, px, py, AMBER, 1.6, 'stroke-dasharray="5 4"')}${line(X0, py, px, py, AMBER, 1.6, 'stroke-dasharray="5 4"')}
    <circle cx="${px}" cy="${py}" r="7" fill="${HOT}" stroke="${WHITE}" stroke-width="2.5"/>
    ${txt(px, Y0 + H + 20, 'key', { fill: AMBER, anchor: 'middle', size: 14, bold: true })}
    ${txt(X0 - 14, py, 'predicted position', { fill: AMBER, anchor: 'middle', size: 14, bold: true, rot: -90 })}
    ${txt(b[0] - 16, b[1] - 4, 'model', { fill: HOT, size: 15, bold: true, anchor: 'end' })}
    ${txt(X0 + W - 4, py - 26, 'search window', { fill: ONDARK, anchor: 'end', size: 13, italic: true })}
    ${txt(X0 + W + 4, Y0 + H + 20, 'keys', { fill: FAINT, anchor: 'end', size: 12 })}`);
}

// ---- background: a B+tree follows pointers level by level
function btree() {
  const node = (cx, y, w, on, keys) => {
    const x = cx - w / 2, f = on ? COOL : WHITE, st = on ? COOL : LINE;
    let s = box(x, y, w, 30, f, st, 6);
    for (let k = 1; k < keys; k++) s += line(x + (w * k) / keys, y + 5, x + (w * k) / keys, y + 25, on ? '#9DB9DC' : LINE, 1.2);
    return s;
  };
  const inner = [110, 280, 450], leaves = [55, 145, 235, 325, 415, 505], cells = 28, cw = 15, gap = 3.5, sx = (560 - cells * (cw + gap) + gap) / 2;
  let e = '';
  inner.forEach((cx, i) => { e += line(280, 50, cx, 100, i === 1 ? COOL : LINE, i === 1 ? 2.5 : 1.5); });
  leaves.forEach((cx, i) => { const p = inner[Math.floor(i / 2)]; e += line(p, 130, cx, 180, i === 3 ? COOL : LINE, i === 3 ? 2.5 : 1.5); });
  const hit = 16, hx = sx + hit * (cw + gap) + cw / 2;
  e += line(325, 210, hx, 250, COOL, 2.5, 'marker-end="url(#aC)"');
  const hop = (x, y, n) => `<circle cx="${x}" cy="${y}" r="12.5" fill="${WHITE}" stroke="${COOL}" stroke-width="2"/>${txt(x, y + 5.5, n, { anchor: 'middle', bold: true, fill: COOL, size: 16 })}`;
  return svg(560, 290, `${e}
    ${node(280, 20, 150, true, 4)}
    ${inner.map((cx, i) => node(cx, 100, 130, i === 1, 4)).join('')}
    ${leaves.map((cx, i) => node(cx, 180, 74, i === 3, 3)).join('')}
    ${strip(sx, 255, cells, cw, gap, -1, -2, -1, WHITE, WHITE, LINE)}
    <rect x="${sx + hit * (cw + gap)}" y="255" width="${cw}" height="${cw}" rx="2.5" fill="${COOL}"/>
    ${hop(280, 75, 1)}${hop(302, 155, 2)}${hop((325 + hx) / 2, 230, 3)}
    ${txt(10, 41, 'root', { fill: MUTED, size: 16 })}${txt(10, 152, 'inner', { fill: MUTED, size: 16 })}${txt(10, 232, 'leaves', { fill: MUTED, size: 16 })}`);
}

// ---- background: a learned index predicts the position, then searches a small window
function learned() {
  const X0 = 34, Y0 = 14, W = 492, H = 188, pts = points(54, X0, Y0, W, H, 5);
  const q = 0.5, px = X0 + q * W, py = Y0 + H - cdf(q) * H;
  const a = [X0 + 0.16 * W, Y0 + H - (cdf(q) - 0.44) * H], b = [X0 + 0.84 * W, Y0 + H - (cdf(q) + 0.44) * H];
  const cells = 28, cw = 15, gap = 3.5, hit = 14, sx = px - hit * (cw + gap) - cw / 2, hx = px;
  return svg(560, 290, `
    ${line(X0, Y0 - 4, X0, Y0 + H, LINE, 2)}${line(X0, Y0 + H, X0 + W + 6, Y0 + H, LINE, 2)}
    ${dots(pts, COOL2)}
    ${line(a[0], a[1], b[0], b[1], HOT, 3.2, 'stroke-linecap="round"')}
    ${line(px, py, px, 244, HOT, 1.6, 'stroke-dasharray="5 4" marker-end="url(#aH)"')}${line(X0, py, px, py, HOT, 1.5, 'stroke-dasharray="5 4"')}
    <circle cx="${px}" cy="${py}" r="6.5" fill="${HOT}" stroke="${WHITE}" stroke-width="2.5"/>
    ${txt(px - 9, Y0 + H + 21, 'key', { fill: HOT, anchor: 'end', bold: true, size: 17 })}
    ${txt(X0 + 8, py - 9, 'position', { fill: HOT, bold: true, size: 17 })}
    ${txt(b[0] - 12, b[1] + 2, 'model  f(key)', { fill: HOT, anchor: 'end', bold: true, size: 17 })}
    ${txt(X0 + W, Y0 + H - 9, 'sorted keys', { fill: MUTED, anchor: 'end', size: 15 })}
    ${strip(sx, 252, cells, cw, gap, hit - 3, hit + 3, hit, WHITE, HOTSOFT, LINE)}
    ${txt(hx, 288, 'search only this window (± ε)', { fill: HOT, anchor: 'middle', bold: true, size: 16 })}`);
}

// ---- index structures: one small drawing per learned index
function rmi() {
  const leaves = [34, 80, 126, 172, 218], on = 2, cells = 18, cw = 10, gap = 2.5, sx = (252 - cells * (cw + gap) + gap) / 2, hit = 9;
  let e = leaves.map((cx, i) => line(126, 38, cx, 72, i === on ? HOT : LINE, i === on ? 2.2 : 1.3)).join('');
  e += line(leaves[on], 96, sx + hit * (cw + gap) + cw / 2, 132, HOT, 2, 'marker-end="url(#aH)"');
  return svg(252, 160, `${e}
    ${box(78, 12, 96, 26, NIGHT2, NIGHT2, 6)}${txt(126, 30.5, 'root model', { anchor: 'middle', fill: WHITE, bold: true, size: 14 })}
    ${leaves.map((cx, i) => box(cx - 19, 72, 38, 24, i === on ? HOT : WHITE, i === on ? HOT : LINE, 5)).join('')}
    ${leaves.map((cx, i) => line(cx - 11, 90, cx + 11, 78, i === on ? WHITE : COOL2, 1.6)).join('')}
    ${strip(sx, 138, cells, cw, gap, hit - 2, hit + 2, hit, WHITE, HOTSOFT, LINE)}`);
}
function pgm() {
  const X0 = 16, Y0 = 10, W = 220, H = 128, pts = points(34, X0, Y0, W, H, 3), knots = [0, 0.2, 0.36, 0.66, 0.84, 1];
  const P = (t) => [X0 + t * W, Y0 + H - cdf(t) * H];
  let band = '', segs = '';
  for (let i = 0; i < knots.length - 1; i++) {
    const [x1, y1] = P(knots[i]), [x2, y2] = P(knots[i + 1]);
    band += `<polygon points="${x1},${y1 - 9} ${x2},${y2 - 9} ${x2},${y2 + 9} ${x1},${y1 + 9}" fill="${HOTSOFT}" opacity="0.75"/>`;
    segs += line(x1, y1, x2, y2, HOT, 2.4, 'stroke-linecap="round"');
  }
  return svg(252, 160, `${line(X0, Y0 + H + 6, X0 + W, Y0 + H + 6, LINE, 1.5)}${band}${dots(pts, COOL2, 2.2)}${segs}
    ${knots.map((t) => `<circle cx="${P(t)[0]}" cy="${P(t)[1]}" r="3.6" fill="${WHITE}" stroke="${HOT}" stroke-width="2"/>`).join('')}
    ${txt(P(0.5)[0] + 12, P(0.5)[1] + 26, '± ε', { fill: HOT, bold: true, size: 15 })}`);
}
function radixspline() {
  const X0 = 16, Y0 = 44, W = 220, H = 96, knots = [0, 0.14, 0.27, 0.4, 0.55, 0.7, 0.85, 1], P = (t) => [X0 + t * W, Y0 + H - cdf(t) * H];
  const cw = 27.5, bits = ['000', '001', '010', '011', '100', '101', '110', '111'], on = 3;
  let e = bits.map((b, i) => box(X0 + i * cw, 8, cw - 2, 20, i === on ? HOT : WHITE, i === on ? HOT : LINE, 3, 1.2) +
    txt(X0 + i * cw + (cw - 2) / 2, 22, b, { anchor: 'middle', size: 10.5, bold: true, fill: i === on ? WHITE : MUTED })).join('');
  const k1 = P(knots[3]), k2 = P(knots[4]);
  e += line(X0 + on * cw + 4, 28, k1[0], k1[1] - 6, HOT, 1.4, 'stroke-dasharray="3 3"') + line(X0 + (on + 1) * cw - 6, 28, k2[0], k2[1] - 6, HOT, 1.4, 'stroke-dasharray="3 3"');
  let segs = '';
  for (let i = 0; i < knots.length - 1; i++) { const a = P(knots[i]), b = P(knots[i + 1]); segs += line(a[0], a[1], b[0], b[1], i === 3 ? HOT : COOL2, i === 3 ? 3 : 1.8, 'stroke-linecap="round"'); }
  return svg(252, 160, `${line(X0, Y0 + H + 8, X0 + W, Y0 + H + 8, LINE, 1.5)}${e}${segs}
    ${knots.map((t, i) => `<circle cx="${P(t)[0]}" cy="${P(t)[1]}" r="3.6" fill="${WHITE}" stroke="${i === 3 || i === 4 ? HOT : COOL}" stroke-width="2"/>`).join('')}`);
}
function alex() {
  const nodes = [44, 126, 208], cw = 9, gap = 2, n = 7, wN = n * (cw + gap) - gap;
  const filled = [[1, 1, 0, 1, 1, 0, 1], [1, 0, 1, 2, 1, 0, 1], [1, 1, 0, 1, 0, 1, 1]];
  let e = nodes.map((cx, i) => line(126, 38, cx, 74, i === 1 ? HOT : LINE, i === 1 ? 2.2 : 1.3)).join('');
  nodes.forEach((cx, i) => {
    const x = cx - wN / 2;
    e += box(x - 5, 74, wN + 10, 40, WHITE, i === 1 ? HOT : LINE, 6);
    filled[i].forEach((f, k) => {
      e += `<rect x="${x + k * (cw + gap)}" y="84" width="${cw}" height="20" rx="2" fill="${f === 2 ? HOT : f ? COOL2 : WHITE}" stroke="${f === 2 ? HOT : f ? COOL2 : LINE}" stroke-width="1" ${f ? '' : 'stroke-dasharray="2 2"'}/>`;
    });
  });
  const ix = nodes[1] - wN / 2 + 3 * (cw + gap) + cw / 2;
  e += line(ix, 146, ix, 108, HOT, 1.8, 'marker-end="url(#aH)"') + txt(ix + 8, 151, 'new key fills a gap', { fill: HOT, bold: true, size: 13.5 });
  return svg(252, 160, `${e}${box(84, 12, 84, 26, NIGHT2, NIGHT2, 6)}${txt(126, 30.5, 'model', { anchor: 'middle', fill: WHITE, bold: true, size: 14 })}`);
}

// ---- why it works: where the keys live, and how many fetches a lookup waits for
function memoryPath() {
  const lvl = (x, y, w, h, fill, t1, t2, dark) => box(x, y, w, h, fill, fill, 10) +
    txt(x + w / 2, y + h / 2 - 2, t1, { anchor: 'middle', bold: true, size: 17, fill: dark ? WHITE : INK }) +
    txt(x + w / 2, y + h / 2 + 18, t2, { anchor: 'middle', size: 14, fill: dark ? ONDARK : MUTED });
  let s = txt(0, 16, 'WHERE THE KEYS LIVE', { bold: true, size: 14, fill: MUTED }) +
    lvl(60, 34, 120, 60, COOLSOFT, 'L2 cache', '1 MB per core') + lvl(30, 106, 180, 62, '#CFDCEC', 'L3 cache', '16 MB') + lvl(0, 180, 240, 100, NIGHT2, 'Main memory (DRAM)', '16 GB, slowest to reach', true);
  s += line(266, 60, 188, 60, HOT, 2, 'marker-end="url(#aH)"') + txt(272, 58, '100K keys', { bold: true, fill: HOT, size: 15.5 }) + txt(272, 76, '0.8 MB: fits', { fill: MUTED, size: 14 });
  s += line(266, 228, 248, 228, HOT, 2, 'marker-end="url(#aH)"') + txt(272, 226, '100M keys', { bold: true, fill: HOT, size: 15.5 }) + txt(272, 244, '800 MB: only here', { fill: MUTED, size: 14 });
  const X = 408, lane = (y, title, sub, color) => txt(X, y, title, { bold: true, size: 20, fill: color, font: HF }) + txt(X, y + 21, sub, { size: 15, fill: MUTED });
  const blk = (x, y, w, fill, label) => box(x, y, w, 46, fill, fill, 7) + txt(x + w / 2, y + 29, label, { anchor: 'middle', bold: true, size: 15, fill: WHITE });
  s += lane(22, 'B+tree or branchless search', 'each address comes from the previous fetch, so the waits add up', COOL);
  for (let i = 0; i < 8; i++) { const x = X + i * 59; s += blk(x, 58, 47, COOL, 'wait'); if (i < 7) s += line(x + 47, 81, x + 57, 81, COOL, 2, 'marker-end="url(#aC)"'); }
  s += line(X, 124, X + 462, 124, FAINT, 1.4, 'marker-end="url(#aG)"') + txt(X + 462, 144, 'time', { anchor: 'end', size: 13, fill: FAINT }) +
    txt(X, 144, '8 to 10 DRAM waits, one after another', { bold: true, size: 15.5, fill: COOL });
  s += lane(202, 'Learned index', 'the model computes where to look, then reads a small window', HOT);
  s += blk(X, 238, 96, NIGHT2, 'model') + line(X + 96, 261, X + 108, 261, HOT, 2, 'marker-end="url(#aH)"');
  for (let i = 0; i < 3; i++) { const x = X + 112 + i * 59; s += blk(x, 238, 47, HOT, 'wait'); if (i < 2) s += line(x + 47, 261, x + 57, 261, HOT, 2, 'marker-end="url(#aH)"'); }
  s += line(X, 304, X + 462, 304, FAINT, 1.4, 'marker-end="url(#aG)"') + txt(X + 462, 324, 'time', { anchor: 'end', size: 13, fill: FAINT }) +
    txt(X, 324, '2 to 6 DRAM waits', { bold: true, size: 15.5, fill: HOT });
  return svg(880, 332, s);
}

async function makeDiagrams() {
  const all = { hero: hero(), btree: btree(), learned: learned(), rmi: rmi(), pgm: pgm(), radixspline: radixspline(), alex: alex(), memoryPath: memoryPath() };
  const out = {};
  for (const [k, d] of Object.entries(all)) {
    const buf = await sharp(Buffer.from(d.svg), { density: 288 }).png().toBuffer(); // 4x the SVG size, sharp on a projector
    out[k] = { data: 'image/png;base64,' + buf.toString('base64'), w: d.w, h: d.h };
  }
  return out;
}

module.exports = { makeDiagrams };
if (require.main === module) { // node diagrams.js OUTDIR writes the PNGs, to check the drawings on their own
  const fs = require('fs'), dir = process.argv[2] || '.';
  makeDiagrams().then((d) => Object.entries(d).forEach(([k, v]) => fs.writeFileSync(`${dir}/diagram_${k}.png`, Buffer.from(v.data.split(',')[1], 'base64'))));
}
