// Red paper-cut: festive designs cut from one sheet of red paper and laid on cream, the way window cuttings are
// made. Shapes are symmetrical (cut folded), with scalloped edges and small cut-out holes, and each cut-out casts a
// soft shadow on the card behind. Things unfold open from their fold line or drift down and settle. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "paper-cut", fonts: ["400 60px 'DM Serif Display'"] };
  K.look = { cream: "#F6ECD9", red: "#C8102E", deep: "#9E0B22", gold: "#D9A441", ink: "#5A0F18", font: "'DM Serif Display', Georgia, serif" };
  const L = K.look, col = (c) => L[c] || c;

  // the card: cream with fibre; K.cuts is the layer every cut-out goes on (it casts the shadow)
  K.card = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.paper(g, L.cream, { freq: 0.6, amount: 0.07, seed: 12 });
    K.cuts = K.layer({ pass: false });
    const defs = K.defs(K.cuts), f = K.svg("filter", { id: "lift", x: "-10%", y: "-10%", width: "130%", height: "130%" }, defs);
    K.svg("feDropShadow", { dx: 3, dy: 6, stdDeviation: 3.5, "flood-color": "#3A1A10", "flood-opacity": 0.3 }, f);
    return g;
  };
  const cut = (d, c, opt) => { opt = opt || {}; const g = K.group(K.cuts, opt); g.setAttribute("filter", "url(#lift)");
    K.svg("path", { d, fill: col(c || "red"), "fill-rule": "evenodd" }, g); return g; };
  K.cut = cut;
  const circ = (cx, cy, r, rev) => `M${cx - r} ${cy} a${r} ${r} 0 1 ${rev ? 0 : 1} ${2 * r} 0 a${r} ${r} 0 1 ${rev ? 0 : 1} ${-2 * r} 0 Z`;
  // a scalloped circle (n bumps) as a path
  const scallop = (cx, cy, r, n, depth) => { let d = ""; for (let k = 0; k <= n; k++) {
    const a = k / n * Math.PI * 2, p = [cx + r * Math.cos(a), cy + r * Math.sin(a)];
    if (!k) { d = `M${p[0].toFixed(1)} ${p[1].toFixed(1)}`; continue; }
    const am = (k - 0.5) / n * Math.PI * 2, q = [cx + (r + depth) * Math.cos(am), cy + (r + depth) * Math.sin(am)];
    d += ` Q${q[0].toFixed(1)} ${q[1].toFixed(1)} ${p[0].toFixed(1)} ${p[1].toFixed(1)}`; } return d + " Z"; };
  // a rosette: a scalloped medallion with a ring of small holes and an open centre (where an icon goes)
  K.rosette = function (cx, cy, r, opt) {
    opt = opt || {};
    let d = scallop(cx, cy, r * 0.9, opt.bumps || 16, r * 0.12);
    const n = opt.holes || 16;
    for (let k = 0; k < n; k++) { const a = (k + 0.5) / n * Math.PI * 2, rr = r * 0.74;
      d += " " + circ(cx + rr * Math.cos(a), cy + rr * Math.sin(a), r * 0.055); }
    // the centre is cut out (the card shows through, for an icon) with a thin ring left standing inside it
    d += " " + circ(cx, cy, r * 0.62) + " " + circ(cx, cy, r * 0.56) + " " + circ(cx, cy, r * 0.5);
    return cut(d, opt.color || "red", opt);
  };
  // a small cloud-scroll ornament (mirrored), w wide
  K.scroll = function (cx, cy, w, opt) {
    opt = opt || {};
    const s = w / 200, P = (x, y) => `${(cx + x * s).toFixed(1)} ${(cy + y * s).toFixed(1)}`;
    const half = (m) => `M${P(0, 30)} C${P(m * 40, 30)} ${P(m * 60, 10)} ${P(m * 60, -10)} C${P(m * 60, -40)} ${P(m * 20, -45)} ${P(m * 15, -20)} C${P(m * 10, 0)} ${P(m * 40, 0)} ${P(m * 40, -15)}`;
    const g = K.group(K.cuts, opt); g.setAttribute("filter", "url(#lift)");
    [half(1), half(-1), `M${P(-100, 30)} L${P(100, 30)}`].forEach(d => K.svg("path", { d, fill: "none", stroke: col(opt.color || "red"), "stroke-width": 9 * s + 3, "stroke-linecap": "round" }, g));
    return g;
  };
  // an icon cut as paper strips (thick red line)
  K.cutIcon = (svg, x, y, size, opt) => { opt = opt || {}; const g = K.icon(svg, x, y, size, { layer: K.cuts, color: col(opt.color || "red"), width: opt.width || 2.2, ...opt, color: col(opt.color || "red") });
    g.setAttribute("filter", "url(#lift)"); return g; };
  // a banner: a red strip with swallowtail ends and the words cut through it (cream text)
  K.banner = function (text, cx, cy, opt) {
    opt = opt || {};
    const t = K.text(text, cx, cy, { font: L.font, weight: 400, size: opt.size || 58, color: L.cream, ls: 0.01 });
    const r = t.getBoundingClientRect(), w = r.width + 90, h = r.height + 26, x = cx - w / 2, y = cy - h / 2, tail = 46;
    const g = cut(`M${x - tail} ${y + 8} L${x} ${y + 8} L${x} ${y + h + 8} L${x - tail} ${y + h + 8} L${x - tail + 22} ${y + h / 2 + 8} Z
      M${x + w + tail} ${y + 8} L${x + w} ${y + 8} L${x + w} ${y + h + 8} L${x + w + tail} ${y + h + 8} L${x + w + tail - 22} ${y + h / 2 + 8} Z`, "deep", { pass: true });
    const main = cut(`M${x} ${y} L${x + w} ${y} L${x + w} ${y + h} L${x} ${y + h} Z`, opt.color || "red", opt);
    K.root.appendChild(t);
    return { ends: g, main, t };
  };
  K.caption = (text, x, y, opt) => K.text(text, x, y, { font: L.font, weight: 400, size: 48, color: L.ink, ...(opt || {}) });

  // motion: a cut-out unfolds from its fold line (scaleX from 0), or drifts down and settles with a little swing
  K.unfold = (el, t, opt) => { opt = opt || {}; K.hide(el);
    K.tl.fromTo(el, { scaleX: 0.02, autoAlpha: 0, transformOrigin: "50% 50%" }, { scaleX: 1, autoAlpha: 1, duration: opt.d || 0.6, ease: "back.out(1.4)", immediateRender: false }, t); };
  K.drift = (el, t, opt) => { opt = opt || {}; K.hide(el); const y = gsap.getProperty(el, "y");
    K.tl.fromTo(el, { y: y - 60, rotation: opt.rot || -10, autoAlpha: 0, transformOrigin: "50% 0%" },
      { y, rotation: 0, autoAlpha: 1, duration: opt.d || 0.8, ease: "elastic.out(1, 0.6)", immediateRender: false }, t); };
})();
