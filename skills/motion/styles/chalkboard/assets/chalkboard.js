// Chalkboard: a classroom slate in dark green, chalk lines with a dry grainy edge, hand lettering, a wooden frame,
// faint smudges where it was wiped. Things are written and drawn as the words come, like a teacher at the board.
// Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "chalkboard", fonts: ["700 60px Caveat", "500 60px Caveat"] };
  K.look = { slate: "#24382F", slate2: "#1C2D25", frame: "#8A5A35", white: "#F2F0E6", yellow: "#F4D35E", pink: "#F29CB0",
             blue: "#9CCBEA", green: "#B8E0A0", font: "Caveat, cursive" };
  const L = K.look, col = (c) => L[c] || c;

  // the slate: a dark green board, wiped smudges, a wooden frame; makes K.chalkLayer (every chalk line goes there)
  K.slate = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: K.gradient(g, [[0, L.slate], [1, L.slate2]]) }, g);
    // wipe marks: wide pale arcs left by an eraser, blurred soft (the filter region is wide so no edge is cut)
    const sid = K.uid("smear"), sf = K.svg("filter", { id: sid, x: "-40%", y: "-150%", width: "180%", height: "400%" }, K.defs(g));
    K.svg("feGaussianBlur", { stdDeviation: 22 }, sf);
    const smear = `url(#${sid})`, R = K.rand(11);
    for (let k = 0; k < 5; k++) {
      const x = 80 + R() * (K.W - 160), y = 80 + R() * (K.H - 160), w = 260 + R() * 320;
      K.svg("path", { d: `M${x - w / 2} ${y} Q${x} ${y - 60 - R() * 40} ${x + w / 2} ${y}`, fill: "none", stroke: "#FFFFFF",
        "stroke-opacity": 0.05, "stroke-width": 80, "stroke-linecap": "round", filter: smear }, g);
    }
    K.paper(g, "transparent", { freq: 1.1, amount: 0.12, seed: 4 });
    if (opt.frame !== false) {
      const f = 18;
      K.svg("rect", { x: f / 2, y: f / 2, width: K.W - f, height: K.H - f, fill: "none", stroke: L.frame, "stroke-width": f }, g);
      K.svg("rect", { x: f, y: f, width: K.W - 2 * f, height: K.H - 2 * f, fill: "none", stroke: "#000", "stroke-opacity": 0.35, "stroke-width": 3 }, g);
    }
    // chalk: strokes keep only the grains where noise is high, and their edges wander a little
    K.chalkLayer = K.layer({ pass: false });
    const defs = K.defs(K.chalkLayer);
    const f = K.svg("filter", { id: "chalk", x: "-10%", y: "-15%", width: "120%", height: "130%" }, defs);
    K.svg("feTurbulence", { type: "fractalNoise", baseFrequency: 0.9, numOctaves: 2, seed: 3, result: "n" }, f);
    K.svg("feColorMatrix", { in: "n", type: "matrix", values: "0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -1.8 1.75", result: "grain" }, f);
    K.svg("feComposite", { in: "SourceGraphic", in2: "grain", operator: "in", result: "dry" }, f);
    K.svg("feDisplacementMap", { in: "dry", in2: "n", scale: 2.5, xChannelSelector: "R", yChannelSelector: "G" }, f);
    return g;
  };
  const chalky = "url(#chalk)";
  // a chalk stroke through points (a little wobble, like a hand): opt.color, width, closed, smooth
  K.chalkLine = function (pts, opt) {
    opt = opt || {};
    const g = K.group(K.chalkLayer, opt);
    const d = opt.smooth ? K.smooth(pts, opt.closed) : K.wobble(pts, opt.wobble == null ? 2.5 : opt.wobble, opt.seed || 5, opt.closed);
    K.svg("path", { d, fill: "none", stroke: col(opt.color || "white"), "stroke-width": opt.width || 7, "stroke-linecap": "round",
      "stroke-linejoin": "round", filter: chalky }, g);
    return g;
  };
  // an arrow in chalk from a to b, a little bowed
  K.chalkArrow = function (a, b, opt) {
    opt = opt || {};
    const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2 - (opt.bow == null ? 24 : opt.bow);
    const g = K.group(K.chalkLayer, opt), c = col(opt.color || "white"), w = opt.width || 6;
    K.svg("path", { d: `M${a[0]} ${a[1]} Q${mx} ${my} ${b[0]} ${b[1]}`, fill: "none", stroke: c, "stroke-width": w, "stroke-linecap": "round", filter: chalky }, g);
    const ang = Math.atan2(b[1] - my, b[0] - mx), h = 22;
    const p1 = [b[0] - h * Math.cos(ang - 0.5), b[1] - h * Math.sin(ang - 0.5)], p2 = [b[0] - h * Math.cos(ang + 0.5), b[1] - h * Math.sin(ang + 0.5)];
    K.svg("path", { d: `M${p1[0]} ${p1[1]} L${b[0]} ${b[1]} L${p2[0]} ${p2[1]}`, fill: "none", stroke: c, "stroke-width": w, "stroke-linecap": "round", "stroke-linejoin": "round", filter: chalky }, g);
    return g;
  };
  // a ring drawn round something (one and a bit turns, as a hand does)
  K.ringAround = function (cx, cy, rx, ry, opt) {
    opt = opt || {};
    const pts = K.ellipsePts(cx, cy, rx, ry, 30, -1.9).concat(K.ellipsePts(cx, cy, rx * 1.04, ry * 1.06, 8, -1.9).slice(0, 5));
    return K.chalkLine(pts, { smooth: true, color: opt.color || "yellow", width: opt.width || 6, ...opt });
  };
  K.underline = (x, y, w, opt) => K.chalkLine([[x, y], [x + w * 0.5, y + 4], [x + w, y - 2]], { color: "yellow", width: 6, ...(opt || {}) });
  // an icon drawn in chalk
  K.chalkIcon = (svg, x, y, size, opt) => { opt = opt || {}; const g = K.icon(svg, x, y, size, { layer: K.chalkLayer, color: col(opt.color || "white"), width: opt.width || 1.6, ...opt, color: col(opt.color || "white") });
    g.setAttribute("filter", chalky); return g; };
  // chalk lettering (Caveat): HTML text with the same dry grain
  K.chalkText = (text, x, y, opt) => { opt = opt || {};
    // padding: Caveat leans right, and the wipe's clip-path would cut the last letter's overhang
    const el = K.text(text, x, y, { font: L.font, weight: 700, size: 64, ...opt, color: col(opt.color || "white"), tcss: "padding:0 0.18em 0.06em 0.08em;" + (opt.tcss || "") });
    el.style.filter = chalky; return el; };

  // motion: lines are drawn (K.draw), words are written left to right at a hand's pace, a dab of dust when chalk lands
  K.write = (el, t, opt) => { opt = opt || {}; const w = el.getBoundingClientRect().width;
    K.wipe(el, t, { dir: "right", d: opt.d || Math.min(1.1, 0.25 + w / 900), ease: "none" }); };
  K.chalkDraw = (g, t, d, opt) => K.draw(g, t, d || 0.6, { ease: "none", ...(opt || {}) });
  K.tap = (el, t) => K.pop(el, t, { from: 0.8, d: 0.25, ease: "power2.out" });
})();
