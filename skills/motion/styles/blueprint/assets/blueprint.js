// Blueprint: a technical drawing in white line on deep blue paper with a fine grid. Objects are drawn as clean
// outlines, measured with dimension lines (arrows, extension lines, the measure in the middle), explained with
// callouts on leader lines, and signed off in a title block. Lettering is a draughtsman's hand. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "blueprint", fonts: ["400 60px 'Architects Daughter'"] };
  K.look = { paper: "#1B4F8A", paper2: "#174475", line: "#EAF2FF", faint: "#5E8FC6", grid: "#2C64A3", red: "#FF8A80",
             yellow: "#FFE08A", font: "'Architects Daughter', cursive" };
  const L = K.look, col = (c) => L[c] || c;

  // the sheet: blue paper, a fine and a major grid, a double border; opt.title adds the title block (bottom right)
  K.blueprint = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: K.gradient(g, [[0, L.paper], [1, L.paper2]]) }, g);
    for (let x = 0; x <= K.W; x += 20) K.svg("line", { x1: x, y1: 0, x2: x, y2: K.H, stroke: L.grid, "stroke-width": x % 100 ? 0.8 : 1.6, opacity: x % 100 ? 0.5 : 0.9 }, g);
    for (let y = 0; y <= K.H; y += 20) K.svg("line", { x1: 0, y1: y, x2: K.W, y2: y, stroke: L.grid, "stroke-width": y % 100 ? 0.8 : 1.6, opacity: y % 100 ? 0.5 : 0.9 }, g);
    K.paper(g, "transparent", { freq: 0.9, amount: 0.07, seed: 8 });
    K.svg("rect", { x: 24, y: 24, width: K.W - 48, height: K.H - 48, fill: "none", stroke: L.line, "stroke-width": 3, opacity: 0.85 }, g);
    K.svg("rect", { x: 34, y: 34, width: K.W - 68, height: K.H - 68, fill: "none", stroke: L.line, "stroke-width": 1.2, opacity: 0.6 }, g);
    K.ink = K.layer({ pass: false });
    return g;
  };
  const stroke = (opt) => ({ fill: "none", stroke: col(opt.color || "line"), "stroke-width": opt.width || 3.5, "stroke-linecap": "round", "stroke-linejoin": "round",
    "stroke-dasharray": opt.dash ? "14 9" : null });
  K.bpLine = (pts, opt) => { opt = opt || {}; const g = K.group(K.ink, opt);
    K.svg("path", { d: "M" + pts.map(p => p.join(" ")).join(" L") + (opt.closed ? " Z" : ""), ...stroke(opt) }, g); return g; };
  K.bpRect = (x, y, w, h, opt) => K.bpLine(K.rectPts(x, y, w, h), { closed: true, ...(opt || {}) });
  K.bpCircle = (cx, cy, r, opt) => { opt = opt || {}; const g = K.group(K.ink, opt); K.svg("circle", { cx, cy, r, ...stroke(opt) }, g); return g; };
  // an object drawn in outline: a Lucide icon in white line (thin, as drafted)
  K.part = (svg, x, y, size, opt) => K.icon(svg, x, y, size, { layer: K.ink, color: col((opt || {}).color || "line"), width: (opt || {}).width || 0.9, ...(opt || {}), color: col((opt || {}).color || "line") });
  // a dimension between a and b, offset off px to one side: extension lines, a line with arrowheads, the measure
  K.dim = function (a, b, label, off, opt) {
    opt = opt || {};
    const g = K.group(K.ink, opt), dx = b[0] - a[0], dy = b[1] - a[1], len = Math.hypot(dx, dy), nx = -dy / len, ny = dx / len;
    const A = [a[0] + nx * off, a[1] + ny * off], B = [b[0] + nx * off, b[1] + ny * off], s = Math.sign(off) || 1, c = col(opt.color || "yellow");
    [[a, A], [b, B]].forEach(([p, q]) => K.svg("line", { x1: p[0] + nx * 8 * s, y1: p[1] + ny * 8 * s, x2: q[0] + nx * 14 * s, y2: q[1] + ny * 14 * s, stroke: c, "stroke-width": 1.8 }, g));
    K.svg("line", { x1: A[0], y1: A[1], x2: B[0], y2: B[1], stroke: c, "stroke-width": 2.4 }, g);
    const ux = dx / len, uy = dy / len, h = 18, w = 7;
    [[A, 1], [B, -1]].forEach(([p, d]) => K.svg("path", { d: `M${p[0]} ${p[1]} L${p[0] + d * ux * h + nx * w} ${p[1] + d * uy * h + ny * w} L${p[0] + d * ux * h - nx * w} ${p[1] + d * uy * h - ny * w} Z`, fill: c }, g));
    const t = K.note(label, (A[0] + B[0]) / 2 + nx * 30 * s, (A[1] + B[1]) / 2 + ny * 30 * s, { color: opt.color || "yellow", size: opt.size || 38 });
    return { g, t };
  };
  // a callout: a dot on the thing, a leader line out to the side, the words at its end
  K.callout = function (text, at, to, opt) {
    opt = opt || {};
    const g = K.group(K.ink, opt), c = col(opt.color || "line");
    K.svg("circle", { cx: at[0], cy: at[1], r: 7, fill: c }, g);
    const elbow = [to[0] - Math.sign(to[0] - at[0]) * 30, to[1]];
    K.svg("path", { d: `M${at[0]} ${at[1]} L${elbow[0]} ${elbow[1]} L${to[0]} ${to[1]}`, fill: "none", stroke: c, "stroke-width": 2.2 }, g);
    const left = to[0] < at[0];
    const t = K.note(text, 0, 0, { size: opt.size || 40, anchor: "tl", color: opt.color || "line" });
    const r = t.getBoundingClientRect();
    gsap.set(t, { x: left ? to[0] - r.width - 12 : to[0] + 12, y: to[1] - r.height / 2 - 2 });
    return { g, t };
  };
  K.note = (text, x, y, opt) => K.text(text, x, y, { font: L.font, weight: 400, size: 40, color: col((opt || {}).color || "line"), ...(opt || {}), color: col((opt || {}).color || "line") });
  // the title block: a boxed name, a scale, a sheet number
  K.titleBlock = function (title, opt) {
    opt = opt || {};
    const w = 330, h = 96, x = K.W - 34 - w, y = K.H - 34 - h, g = K.group(K.ink, { pass: true });
    K.svg("rect", { x, y, width: w, height: h, fill: L.paper2, stroke: L.line, "stroke-width": 2 }, g);
    K.svg("line", { x1: x, y1: y + 58, x2: x + w, y2: y + 58, stroke: L.line, "stroke-width": 1.4 }, g);
    K.svg("line", { x1: x + 200, y1: y + 58, x2: x + 200, y2: y + h, stroke: L.line, "stroke-width": 1.4 }, g);
    const t = K.note(title.toUpperCase(), x + w / 2, y + 30, { size: 34 });
    const s = K.note(opt.scale || "SCALE 1:10", x + 100, y + 78, { size: 20 });
    const n = K.note(opt.sheet || "SHEET 1", x + 265, y + 78, { size: 20 });
    return { g, els: [t, s, n] };
  };

  // motion: lines are drafted (K.draw, steady), words are lettered left to right
  K.draft = (el, t, d) => K.draw(el, t, d || 0.8, { ease: "none" });
  K.letter = (el, t) => K.wipe(el, t, { dir: "right", d: Math.min(0.9, 0.2 + el.getBoundingClientRect().width / 900), ease: "none" });
  K.mark = (m, t) => { K.draft(m.g, t, 0.45); K.letter(m.t, t + 0.35); };
})();
