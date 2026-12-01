// Transit map: a metro diagram. Thick coloured lines that only run straight or at 45°, station ticks,
// interchange rings, line badges, station names in a signage face, a train that rides the line, and travel
// times in pills. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "transit-map", fonts: ["800 40px Overpass", "600 40px Overpass"] };
  K.look = { bg: "#FAFAF7", ink: "#1C1C1C", muted: "#8A8A85", water: "#DCEBF2", park: "#E5EEDC",
             red: "#E4002B", blue: "#0079C2", green: "#80C241", orange: "#F39700", purple: "#9B5BA5", brown: "#8F7E6E",
             navy: "#1E3A8A", font: "Overpass, Arial, sans-serif", width: 24 };
  const L = K.look, col = (c) => L[c] || c;

  K.mapGround = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: L.bg }, g);
    if (opt.river) K.svg("path", { d: opt.river, fill: "none", stroke: L.water, "stroke-width": 46, "stroke-linecap": "round", "stroke-linejoin": "round" }, g);
    K.net = K.layer({ pass: false });
    K.top = K.layer({ pass: false });
    return g;
  };
  // the points of a path from a to b with one 45° bend: straight first (opt.diagonalFirst for the other way)
  K.octi = function (a, b, opt) {
    opt = opt || {};
    const dx = b[0] - a[0], dy = b[1] - a[1], ax = Math.abs(dx), ay = Math.abs(dy), sx = Math.sign(dx), sy = Math.sign(dy);
    if (!ax || !ay || ax === ay) return [a, b];
    let m;
    if (ax > ay) m = opt.diagonalFirst ? [a[0] + sx * ay, b[1]] : [b[0] - sx * ay, a[1]];
    else m = opt.diagonalFirst ? [b[0], a[1] + sy * ax] : [a[0], b[1] - sy * ax];
    return [a, m, b];
  };
  // a line through points, corners rounded
  K.track = function (pts, c, opt) {
    opt = opt || {};
    const r = opt.r || 34;
    let d = `M${pts[0][0]} ${pts[0][1]}`;
    for (let k = 1; k < pts.length; k++) {
      const p = pts[k];
      if (k < pts.length - 1) {
        const a = pts[k - 1], b = pts[k + 1];
        const l1 = Math.hypot(p[0] - a[0], p[1] - a[1]), l2 = Math.hypot(b[0] - p[0], b[1] - p[1]), rr = Math.min(r, l1 / 2, l2 / 2);
        const p1 = [p[0] - (p[0] - a[0]) / l1 * rr, p[1] - (p[1] - a[1]) / l1 * rr], p2 = [p[0] + (b[0] - p[0]) / l2 * rr, p[1] + (b[1] - p[1]) / l2 * rr];
        d += ` L${p1[0].toFixed(1)} ${p1[1].toFixed(1)} Q${p[0]} ${p[1]} ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
      } else d += ` L${p[0]} ${p[1]}`;
    }
    const path = K.svg("path", { d, fill: "none", stroke: col(c), "stroke-width": opt.width || L.width, "stroke-linecap": "round", "stroke-linejoin": "round" }, K.net);
    K.tag(path, opt);
    return path;
  };
  // a station: a tick on its line (dir: the side it sticks out), or an interchange ring
  K.station = function (x, y, opt) {
    opt = opt || {};
    const g = K.group(K.top, opt);
    if (opt.interchange || !opt.color) {
      K.svg("circle", { cx: x, cy: y, r: opt.r || 21, fill: "#FFFFFF", stroke: L.ink, "stroke-width": 7 }, g);
    } else {
      const d = opt.dir || [0, -1], len = 22;
      K.svg("line", { x1: x, y1: y, x2: x + d[0] * len, y2: y + d[1] * len, stroke: col(opt.color), "stroke-width": 12, "stroke-linecap": "butt" }, g);
    }
    return g;
  };
  K.interchange = (x, y, opt) => K.station(x, y, { interchange: true, ...(opt || {}) });
  // a station name beside a point: side "above" | "below" | "left" | "right"
  K.name = function (text, x, y, opt) {
    opt = opt || {};
    const side = opt.side || "below", size = opt.size || 50, off = opt.off || 40;
    const el = K.text(text, 0, 0, { font: L.font, weight: 800, size, color: L.ink, ...opt });
    const r = el.getBoundingClientRect();
    const px = side === "left" ? x - off - r.width : side === "right" ? x + off : x - r.width / 2;
    const py = side === "above" ? y - off - r.height : side === "below" ? y + off - 6 : y - r.height / 2;
    gsap.set(el, { x: Math.max(16, Math.min(px, K.W - 16 - r.width)), y: py });
    return el;
  };
  // a line's badge: a coloured disc with its code or name
  K.bullet = (text, c, x, y, opt) => K.el(`<div style="min-width:${(opt || {}).d || 64}px;height:${(opt || {}).d || 64}px;border-radius:${(opt || {}).d || 64}px;padding:0 16px;
    background:${col(c)};color:#FFF;font:800 ${(opt || {}).size || 30}px/1 ${L.font};display:flex;align-items:center;justify-content:center;white-space:nowrap">${text}</div>`,
    x, y, { ink: true, ...(opt || {}) });
  // a travel time in a dark pill
  K.time = (text, x, y, opt) => K.el(`<div style="background:${L.ink};color:#FFF;border-radius:30px;padding:8px 22px;font:800 ${(opt || {}).size || 32}px/1.1 ${L.font};white-space:nowrap">${text}</div>`,
    x, y, { ink: true, ...(opt || {}) });
  // the train: a white-ringed dot in the line's colour that rides a track (K.ride)
  K.train = (c, opt) => K.el(`<div style="width:38px;height:38px;border-radius:50%;background:${col(c)};border:6px solid #FFF;box-shadow:0 0 0 3px ${L.ink}"></div>`,
    -100, -100, { pass: true, ...(opt || {}) });
  K.ride = function (train, path, t, d) {
    K.hide(train); K.tl.set(train, { autoAlpha: 1 }, t);
    K.follow(train, path, t, d, { w: 50, h: 50, ease: "power1.inOut" });
    K.tl.set(train, { autoAlpha: 0 }, t + d + 0.3);
  };
})();
