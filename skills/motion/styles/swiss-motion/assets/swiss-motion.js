// Swiss motion: the International Typographic Style, moving. A strict grid, flush-left grotesque type in black,
// one signal red, thin rules, big numbers, lots of white. Text rises out of masks along the grid lines, rules
// draw across, blocks of red slide in. Nothing decorative: hierarchy and alignment do the work. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "swiss-motion", fonts: ["800 60px 'Inter Tight'", "500 60px 'Inter Tight'"] };
  K.look = { paper: "#F4F3EF", black: "#111111", red: "#E4251B", grey: "#8C8C88", rule: "#111111", font: "'Inter Tight', 'Helvetica Neue', Arial, sans-serif",
             margin: 80, cols: 12 };
  const L = K.look, col = (c) => L[c] || c;

  // the sheet, and the grid every left edge snaps to: K.col(k) is the x of column k (0-12)
  K.sheet = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: col(opt.bg || "paper") }, g);
    if (opt.showGrid) for (let k = 0; k <= L.cols; k++) K.svg("line", { x1: K.col(k), y1: 0, x2: K.col(k), y2: K.H, stroke: "#E2E0DA", "stroke-width": 1 }, g);
    K.art = K.layer({ pass: false });
    return g;
  };
  K.col = (k) => L.margin + k * (K.W - 2 * L.margin) / L.cols;
  // a line of type in a mask: it rises from below its own baseline (K.reveal). opt.size, weight, color, maxW
  K.line = function (text, x, y, opt) {
    opt = opt || {};
    const size = opt.size || 64;
    const el = K.el(`<div style="overflow:hidden;padding-bottom:${size * 0.08}px"><div style="font:${opt.weight || 800} ${size}px/1 ${L.font};color:${col(opt.color || "black")};
      letter-spacing:${opt.ls == null ? -0.02 : opt.ls}em;${opt.maxW ? `width:${opt.maxW}px;white-space:normal;line-height:1.02` : "white-space:nowrap"}">${text}</div></div>`, x, y, { anchor: "tl", ...opt });
    return el;
  };
  // a rule (thin black line) across, h px thick
  K.rule = (x, y, w, opt) => K.el(`<div style="width:${w}px;height:${(opt || {}).h || 3}px;background:${col((opt || {}).color || "rule")}"></div>`, x, y, { anchor: "tl", ink: true, ...(opt || {}) });   // rules are the layout: they count as ink
  K.block = (x, y, w, h, c, opt) => K.el(`<div style="width:${w}px;height:${h}px;background:${col(c || "red")}"></div>`, x, y, { anchor: "tl", ...(opt || {}) });

  // motion: type rises out of its mask, rules draw from the left, blocks slide on the grid
  K.reveal = (el, t, opt) => { opt = opt || {}; const inner = el.firstChild.firstChild; K.tl.set(el, { autoAlpha: 1 }, t); K.hide(el);
    K.tl.fromTo(inner, { yPercent: 105 }, { yPercent: 0, duration: opt.d || 0.55, ease: opt.ease || "power4.out", immediateRender: false }, t);
    gsap.set(inner, { yPercent: 105 }); };
  K.drawRule = (el, t, d) => K.grow(el, t, { axis: "x", d: d || 0.6, ease: "power3.inOut" });
  K.shift = (el, t, dx, dy, opt) => K.slide(el, t, dx, dy, { d: 0.6, ease: "power4.out", ...(opt || {}) });
})();
