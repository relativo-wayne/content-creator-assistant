// Pictograms: picture statistics in the old museum-chart way, and signage. A quantity is shown by repeating one
// solid symbol (one figure = so many people), colour picks out the part being talked about, symbols sit in tidy
// rows, labels are short capitals in a signage face. Clean, flat, no outlines, no perspective. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "pictograms", fonts: ["800 60px Barlow", "600 60px Barlow"] };
  K.look = { bg: "#F2EFE8", ink: "#20242A", grey: "#C4C0B6", blue: "#2563A8", orange: "#E8742C", green: "#3C9A5F", red: "#C8372D",
             yellow: "#E9B824", font: "Barlow, 'Arial Narrow', sans-serif" };
  const L = K.look, col = (c) => L[c] || c;

  K.board = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: col(opt.bg || "bg") }, g);
    K.art = K.layer({ pass: false });
    return g;
  };
  // a solid standing figure, feet at (x, y), h tall (width about 0.42 h); one path so it recolours as one
  K.figure = function (x, y, h, c, opt) {
    opt = opt || {};
    const g = K.group(K.art, opt), u = h / 100;
    const P = (px, py) => `${(x + px * u).toFixed(1)} ${(y - py * u).toFixed(1)}`;
    K.svg("circle", { cx: x, cy: y - 88 * u, r: 11 * u, fill: col(c) }, g);
    // shoulders, arms down, the body, two legs with a gap
    K.svg("path", { d: `M${P(-18, 73)} Q${P(-21, 73)} ${P(-21, 69)} L${P(-21, 40)} Q${P(-21, 36)} ${P(-17, 36)} L${P(-15, 36)} L${P(-15, 0)} L${P(-2.5, 0)} L${P(-2.5, 33)} L${P(2.5, 33)} L${P(2.5, 0)} L${P(15, 0)} L${P(15, 36)} L${P(17, 36)} Q${P(21, 36)} ${P(21, 40)} L${P(21, 69)} Q${P(21, 73)} ${P(18, 73)} Z`,
      fill: col(c) }, g);
    return g;
  };
  // a row of n figures centred on cx (opt.gap between them); returns them in order
  K.row = function (n, cx, y, h, c, opt) {
    opt = opt || {};
    const w = h * 0.42, gap = opt.gap == null ? h * 0.12 : opt.gap, total = n * w + (n - 1) * gap, out = [];
    for (let k = 0; k < n; k++) out.push(K.figure(cx - total / 2 + w / 2 + k * (w + gap), y, h, c, opt.tag ? opt.tag(k) : {}));
    return out;
  };
  // a sign: a rounded square in a colour with a white symbol (a Lucide icon drawn bold)
  K.sign = function (svg, x, y, size, c, opt) {
    opt = opt || {};
    const g = K.group(K.art, opt);
    K.svg("rect", { x: x - size / 2, y: y - size / 2, width: size, height: size, rx: size * 0.16, fill: col(c || "ink") }, g);
    K.icon(svg, x, y, size * 0.66, { layer: g, color: "#FFFFFF", width: 2.6 });
    return g;
  };
  // a label in signage capitals; opt.chip puts a colour square before it (a legend entry)
  K.label = function (text, x, y, opt) {
    opt = opt || {};
    const chip = opt.chip ? `<span style="display:inline-block;width:${(opt.size || 40) * 0.7}px;height:${(opt.size || 40) * 0.7}px;background:${col(opt.chip)};margin-right:14px;vertical-align:-2px"></span>` : "";
    return K.el(`<div style="font:800 ${opt.size || 40}px/1 ${L.font};color:${col(opt.color || "ink")};letter-spacing:0.04em;white-space:nowrap">${chip}${text.toUpperCase()}</div>`, x, y, opt);
  };

  // motion: symbols stamp in one after another, then the part being talked about changes colour
  K.stamp = (els, t, opt) => { opt = opt || {}; [].concat(els).forEach((e, k) => K.pop(e, t + k * (opt.each == null ? 0.05 : opt.each), { from: 0.5, d: 0.25, ease: "back.out(2)" })); };
  K.recolor = (els, t, c, opt) => { opt = opt || {}; [].concat(els).forEach((e, k) =>
    e.querySelectorAll("path,circle").forEach(p => K.tl.to(p, { fill: col(c), duration: 0.25, ease: "none" }, t + k * (opt.each == null ? 0.05 : opt.each)))); };
})();
