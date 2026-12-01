// Isometric infographic: clean blocks in true 30° isometric, three shades per colour (top light, left mid, right
// dark), on a platform, with thin leader lines to crisp labels. Blocks extrude up to their values, flows draw along
// the ground. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "isometric-infographic", fonts: ["700 60px 'Space Grotesk'", "500 60px 'Space Grotesk'"] };
  K.look = {
    ground: "#F4F6F8", grid: "#E3E8EE", ink: "#1F2937", muted: "#6B7280", font: "'Space Grotesk', sans-serif",
    blue: ["#A9C1FB", "#5B86F5", "#3557C4"], teal: ["#93E1D2", "#2BB39A", "#1C8572"], orange: ["#FFCB9E", "#F98A3D", "#D2661B"],
    red: ["#FBB1A9", "#EF5A4B", "#C23A2D"], grey: ["#EEF1F5", "#CDD4DE", "#A7B1BF"], slab: ["#FFFFFF", "#E4E9F0", "#CBD3DE"],
  };
  const L = K.look, shades = (c) => Array.isArray(c) ? c : (L[c] || L.blue);

  // the plane: a pale ground with a faint isometric grid
  K.plane = function () {
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: L.ground }, g);
    const s = 48;
    for (let k = -40; k < 60; k++) {
      K.svg("line", { x1: k * s * 1.732, y1: 0, x2: k * s * 1.732 - K.H * 1.732, y2: K.H, stroke: L.grid, "stroke-width": 1 }, g);
      K.svg("line", { x1: k * s * 1.732 - K.H * 1.732 * 0, y1: 0, x2: k * s * 1.732 + K.H * 1.732, y2: K.H, stroke: L.grid, "stroke-width": 1 }, g);
    }
    K.art = K.layer({ pass: false });
    K.isoSetup(K.W / 2, K.H * 0.6, 56);
    return g;
  };
  // the projection: origin (ox, oy) on screen, u px per grid unit
  K.isoSetup = (ox, oy, u) => { K.ox = ox; K.oy = oy; K.u = u; };
  K.P = (gx, gy, z) => K.iso(gx, gy, z || 0, K.ox, K.oy, K.u);
  // fit a set of grid points [[gx, gy, z], ...] into the canvas: sets the origin and unit so they fill frac of it
  K.isoFit = function (pts, frac, dy) {
    const pr = pts.map(p => K.iso(p[0], p[1], p[2] || 0, 0, 0, 1));
    const xs = pr.map(p => p[0]), ys = pr.map(p => p[1]);
    const w = Math.max(...xs) - Math.min(...xs), h = Math.max(...ys) - Math.min(...ys);
    const u = Math.min(K.W * (frac || 0.8) / w, K.H * (frac || 0.8) / h);
    K.isoSetup(K.W / 2 - u * (Math.max(...xs) + Math.min(...xs)) / 2, K.H / 2 + (dy || 0) - u * (Math.max(...ys) + Math.min(...ys)) / 2, u);
  };
  const poly = (pts) => "M" + pts.map(p => p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" L") + " Z";

  // a box from (gx, gy, z0) sized w x d x h; b.set(h) reshapes it (K.extrude animates that)
  K.block = function (gx, gy, w, d, h, c, opt) {
    opt = opt || {};
    const sh = shades(c), z0 = opt.z || 0;
    const g = K.group(K.art, opt);
    const top = K.svg("path", { fill: sh[0] }, g), left = K.svg("path", { fill: sh[1] }, g), right = K.svg("path", { fill: sh[2] }, g);
    const edge = K.svg("path", { fill: "none", stroke: "#FFFFFF", "stroke-width": 1.5, opacity: 0.6, "stroke-linejoin": "round" }, g);
    g.set = function (hh) {
      const z1 = z0 + Math.max(0.001, hh);
      const T = [K.P(gx, gy, z1), K.P(gx + w, gy, z1), K.P(gx + w, gy + d, z1), K.P(gx, gy + d, z1)];
      top.setAttribute("d", poly(T));
      left.setAttribute("d", poly([K.P(gx, gy + d, z0), K.P(gx + w, gy + d, z0), K.P(gx + w, gy + d, z1), K.P(gx, gy + d, z1)]));
      right.setAttribute("d", poly([K.P(gx + w, gy, z0), K.P(gx + w, gy + d, z0), K.P(gx + w, gy + d, z1), K.P(gx + w, gy, z1)]));
      edge.setAttribute("d", poly(T));
      g.h = hh; g.topAt = K.P(gx + w / 2, gy + d / 2, z1);
    };
    g.full = h; g.set(h);
    g.at = (fx, fy, fz) => K.P(gx + w * fx, gy + d * fy, z0 + h * fz);
    return g;
  };
  K.slab = (gx, gy, w, d, opt) => K.block(gx, gy, w, d, (opt || {}).h || 0.3, (opt || {}).color || "slab", opt);
  // grow a block from the ground to its height
  K.extrude = function (b, t, opt) {
    opt = opt || {};
    const o = { h: 0.001 };
    K.hide(b); K.tl.set(b, { autoAlpha: 1 }, t);
    b.set(0.001);
    K.tl.fromTo(o, { h: 0.001 }, { h: b.full, duration: opt.d || 0.9, ease: opt.ease || "power3.out", immediateRender: false,
      onUpdate: () => b.set(o.h) }, t);
    K.tl.call(() => b.set(b.full), null, t + (opt.d || 0.9));
  };
  // an arrow along the ground through grid points
  K.flow = function (pts, opt) {
    opt = opt || {};
    const g = K.group(K.art, opt), z = opt.z || 0.02, sc = pts.map(p => K.P(p[0], p[1], z));
    const line = K.svg("path", { d: "M" + sc.map(p => p.join(" ")).join(" L"), fill: "none", stroke: opt.color || L.ink,
      "stroke-width": opt.width || 5, "stroke-linecap": "round", "stroke-linejoin": "round" }, g);
    const a = sc[sc.length - 2], b = sc[sc.length - 1], ang = Math.atan2(b[1] - a[1], b[0] - a[0]), h = 20;
    K.svg("path", { d: `M${b[0] - h * Math.cos(ang - 0.45)} ${b[1] - h * Math.sin(ang - 0.45)} L${b[0]} ${b[1]} L${b[0] - h * Math.cos(ang + 0.45)} ${b[1] - h * Math.sin(ang + 0.45)}`,
      fill: "none", stroke: opt.color || L.ink, "stroke-width": opt.width || 5, "stroke-linecap": "round", "stroke-linejoin": "round" }, g);
    return g;
  };
  // a label on a leader line from a screen point (from K.P or a block's topAt): value in bold, a note under it
  K.tag3 = function (value, note, at, dx, dy, opt) {
    opt = opt || {};
    const g = K.group(K.art, { pass: true });
    const end = [at[0] + dx, at[1] + dy];
    K.svg("path", { d: `M${at[0]} ${at[1]} L${end[0]} ${end[1]}`, stroke: L.ink, "stroke-width": 2, fill: "none" }, g);
    K.svg("circle", { cx: at[0], cy: at[1], r: 5, fill: L.ink }, g);
    const left = dx >= 0;
    const html = `<div style="font:700 ${opt.size || 48}px/1 ${L.font};color:${opt.color || L.ink};text-align:${left ? "left" : "right"}">${value}</div>`
      + (note ? `<div style="font:500 ${Math.round((opt.size || 48) * 0.55)}px/1.2 ${L.font};color:${L.muted};text-align:${left ? "left" : "right"};margin-top:6px;letter-spacing:0.04em">${note}</div>` : "");
    const el = K.el(`<div style="white-space:nowrap">${html}</div>`, 0, 0, { word: opt.word, ink: true });
    const r = el.getBoundingClientRect();
    gsap.set(el, { x: left ? end[0] + 12 : end[0] - 12 - r.width, y: end[1] - r.height / 2 });
    return { line: g, label: el };
  };
  K.showTag = (tg, t) => { K.draw(tg.line.firstChild, t, 0.3); K.fade(tg.line, t, 0.01); K.rise(tg.label, t + 0.2, { dy: 12, d: 0.35 }); };
  // a flat label lying on the ground in front of a point (a category name)
  K.floor = (text, at, opt) => K.text(text, at[0], at[1], { font: L.font, weight: 700, size: 34, color: L.muted, ls: 0.08, ...(opt || {}) });
  // an icon standing above a point
  K.isoIcon = (svg, at, size, opt) => K.icon(svg, at[0], at[1] - size / 2, size, { layer: K.art, color: (opt || {}).color || L.ink, width: 1.8, ...(opt || {}) });
})();
