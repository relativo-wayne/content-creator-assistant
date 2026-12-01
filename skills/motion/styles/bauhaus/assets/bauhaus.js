// Bauhaus shapes: primary colours and pure geometry on a grid. Circles, squares, triangles, quarter circles and
// bars carry the meaning (a quantity is a shape's size); type is a geometric sans in capitals. Shapes snap, turn
// and glide into place along the grid. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "bauhaus", fonts: ["700 60px Jost", "400 60px Jost"] };
  K.look = { paper: "#EFE9DC", red: "#D13F2A", yellow: "#F0B323", blue: "#1F4E9C", black: "#1A1A1A", grey: "#BDB6A8",
             font: "Jost, Futura, sans-serif" };
  const L = K.look, col = (c) => L[c] || c;

  // the sheet: warm off-white with a faint 12-column grid (the grid everything snaps to)
  K.sheet = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.paper(g, L.paper, { freq: 0.8, amount: 0.06, seed: 2 });
    if (opt.grid !== false) for (let k = 1; k < 12; k++)
      K.svg("line", { x1: k * K.W / 12, y1: 0, x2: k * K.W / 12, y2: K.H, stroke: "#E2DACB", "stroke-width": 1.5 }, g);
    K.art = K.layer({ pass: false });
    return g;
  };
  const shape = (name, attrs, opt) => { opt = opt || {}; const g = K.group(K.art, opt); K.svg(name, attrs, g); return g; };
  K.circle = (cx, cy, r, c, opt) => shape("circle", { cx, cy, r, fill: col(c) }, opt);
  K.square = (cx, cy, s, c, opt) => shape("rect", { x: cx - s / 2, y: cy - s / 2, width: s, height: s, fill: col(c) }, opt);
  K.bar = (x, y, w, h, c, opt) => shape("rect", { x, y, width: w, height: h, fill: col(c) }, opt);
  // a triangle standing on its base (opt.rot turns it about its centre)
  K.triangle = (cx, cy, s, c, opt) => { opt = opt || {}; const h = s * 0.866;
    const g = shape("path", { d: `M${cx - s / 2} ${cy + h / 2} L${cx} ${cy - h / 2} L${cx + s / 2} ${cy + h / 2} Z`, fill: col(c) }, opt);
    if (opt.rot) g.firstChild.setAttribute("transform", `rotate(${opt.rot} ${cx} ${cy})`); return g; };
  // a quarter circle with its corner at (x, y), opening toward corner "tl" (down-right) | "tr" | "bl" | "br"
  K.quarter = (x, y, r, c, corner, opt) => { const sx = corner && corner[1] === "r" ? -1 : 1, sy = corner && corner[0] === "b" ? -1 : 1;
    return shape("path", { d: `M${x} ${y} L${x + sx * r} ${y} A${r} ${r} 0 0 ${sx * sy > 0 ? 1 : 0} ${x} ${y + sy * r} Z`, fill: col(c) }, opt); };
  K.ring = (cx, cy, r, c, w, opt) => shape("circle", { cx, cy, r, fill: "none", stroke: col(c), "stroke-width": w || 16 }, opt);

  // type: geometric capitals, tracked out a little; numbers big and bold
  K.label = (text, x, y, opt) => K.text(text, x, y, { font: L.font, weight: 700, size: 44, color: L.black, ls: 0.06, ...(opt || {}) });
  K.num = (text, x, y, opt) => K.text(text, x, y, { font: L.font, weight: 700, size: 110, color: L.black, lh: 0.9, ...(opt || {}) });

  // motion: geometry snaps in from nothing, turns a quarter into place, or glides along the grid
  K.snap = (el, t, opt) => { opt = opt || {}; K.hide(el);
    K.tl.fromTo(el, { scale: 0, autoAlpha: 1, transformOrigin: "50% 50%" },
      { scale: 1, autoAlpha: 1, duration: opt.d || 0.5, ease: "power4.out", immediateRender: false }, t); };
  K.turn = (el, t, opt) => { opt = opt || {}; K.hide(el);
    K.tl.fromTo(el, { rotation: opt.from || -90, scale: 0.6, autoAlpha: 0, transformOrigin: "50% 50%" },
      { rotation: 0, scale: 1, autoAlpha: 1, duration: opt.d || 0.55, ease: "power3.out", immediateRender: false }, t); };
  K.glide = (el, t, dx, dy, opt) => K.slide(el, t, dx, dy, { d: 0.55, ease: "power4.out", ...(opt || {}) });
})();
