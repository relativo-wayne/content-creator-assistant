// Whiteboard: dry-erase markers on a white board. Adds the board, marker strokes, hand lettering and the marker
// tip that follows whatever is being drawn. Load after kit.js.
(function () {
  const K = window.K;
  K.style = {
    name: "whiteboard",
    fonts: ["700 60px Kalam", "400 60px Kalam"],
  };
  K.look = {
    board: "#FBFBF8", ghost: "#E4E6E3",
    black: "#1E1F22", blue: "#1F5FBF", red: "#D7322B", green: "#2E8B57",
    font: "Kalam, cursive", line: 7,
  };
  const L = K.look;

  // the board: off-white with a few faint ghosts of old erased marks (decor, never read)
  K.board = function () {
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: L.board }, g);
    const r = K.rand(11);
    for (let k = 0; k < 5; k++) {
      const x = r() * K.W, y = r() * K.H, w = 120 + r() * 260;
      K.svg("path", { d: K.wobble([[x, y], [x + w, y + (r() - 0.5) * 60]], 6, 20 + k), stroke: L.ghost,
        "stroke-width": 10 + r() * 14, fill: "none", "stroke-linecap": "round", opacity: 0.45 }, g);
    }
    K.ink = K.layer({ pass: false });   // the layer every marker stroke goes on
    K.ink.setAttribute("filter", K.roughFilter(K.ink, 3.5, 0.035, 9));   // a hand's slight wobble on every line
    return g;
  };

  // a marker stroke through points (wobbly like a hand), returns the path to K.draw
  K.stroke = function (pts, opt) {
    opt = opt || {};
    const p = K.svg("path", { d: opt.d || K.wobble(pts, opt.wobble == null ? 1.6 : opt.wobble, opt.seed || pts.length * 13, opt.closed),
      stroke: opt.color || L.black, "stroke-width": opt.width || L.line, fill: opt.fill || "none",
      "stroke-linecap": "round", "stroke-linejoin": "round" }, opt.layer || K.ink);
    K.tag(p, opt);
    return p;
  };
  K.circleMark = (cx, cy, rx, ry, opt) => K.stroke(K.ellipsePts(cx, cy, rx * 1.04, ry, 18, -2.2).concat([[cx + rx * 0.9, cy - ry * 0.55]]),
    { wobble: 2.5, ...(opt || {}) });
  K.boxMark = (x, y, w, h, opt) => K.stroke(K.rectPts(x, y, w, h).concat([[x + 6, y - 3]]), { wobble: 2, ...(opt || {}) });
  K.underline = (x0, x1, y, opt) => K.stroke([[x0, y], [x1, y + 4]], { wobble: 1.2, ...(opt || {}) });
  // an arrow from a to b, bowed by bend px; the head is part of the same group, drawn last
  K.arrow = function (a, b, opt) {
    opt = opt || {};
    const g = K.group(K.ink, opt);
    const mx = (a[0] + b[0]) / 2, my = (a[1] + b[1]) / 2, dx = b[0] - a[0], dy = b[1] - a[1], L0 = Math.hypot(dx, dy) || 1;
    const bend = opt.bend == null ? -0.12 * L0 : opt.bend;
    const c = [mx - dy / L0 * bend, my + dx / L0 * bend];
    const shaft = K.stroke([a, c, b], { layer: g, color: opt.color, width: opt.width, wobble: 1.2, seed: opt.seed });
    const ang = Math.atan2(b[1] - c[1], b[0] - c[0]), h = opt.head || 26;
    K.stroke([[b[0] - h * Math.cos(ang - 0.5), b[1] - h * Math.sin(ang - 0.5)], b, [b[0] - h * Math.cos(ang + 0.5), b[1] - h * Math.sin(ang + 0.5)]],
      { layer: g, color: opt.color, width: opt.width, wobble: 0.6 });
    return g;
  };
  // a Lucide icon drawn as marker strokes; K.draw(group, t, d) draws it stroke by stroke
  K.sketchIcon = (svg, x, y, size, opt) => K.icon(svg, x, y, size, { layer: K.ink, color: (opt || {}).color || L.black,
    width: (opt || {}).width || 2.1, ...(opt || {}) });

  // hand lettering: written left to right at a hand's pace, with the marker tip riding the line
  K.letter = function (text, x, y, opt) {
    opt = opt || {};
    return K.text(text, x, y, { font: L.font, weight: opt.weight || 700, size: opt.size || 64, color: opt.color || L.black,
      lh: 1.0, ...opt });
  };
  K.write = function (el, t, opt) {
    opt = opt || {};
    const n = (el.textContent || "").trim().length, d = opt.d || Math.min(1.6, Math.max(0.45, n / 14));
    K.wipe(el, t, { dir: "right", d, ease: "none" });
    if (K.pen && opt.pen !== false) {
      const r = el.getBoundingClientRect(), x0 = gsap.getProperty(el, "x"), y0 = gsap.getProperty(el, "y");
      K.penRide(x0, x0 + r.width, y0 + r.height * 0.55, t, d);
    }
    return t + d;
  };

  // the marker tip: a small pen that appears while something is drawn and leaves when it is done
  K.penOn = function (color) {
    const s = K.layer({ pass: true });
    const g = K.svg("g", {}, s);
    g.innerHTML = `<g transform="rotate(35)"><rect x="-9" y="-4" width="18" height="16" rx="3" fill="${color || L.black}"/>
      <rect x="-14" y="10" width="28" height="120" rx="8" fill="#F4F4F2" stroke="#9EA1A6" stroke-width="3"/>
      <rect x="-14" y="44" width="28" height="30" fill="${color || L.black}"/></g>`;
    K.pen = g; K.penLayer = s;
    gsap.set(g, { autoAlpha: 0 });
    return g;
  };
  K.penAlong = function (path, t, d, keep) {
    if (!K.pen) return;
    const P = path.getTotalLength(), o = { f: 0 };
    const m = path.getCTM ? path.getCTM() : null;
    const place = () => { let p = path.getPointAtLength(P * o.f); if (m) p = p.matrixTransform(m); gsap.set(K.pen, { x: p.x, y: p.y }); };
    K.tl.set(K.pen, { autoAlpha: 1 }, t);
    K.tl.fromTo(o, { f: 0 }, { f: 1, duration: d, ease: "sine.inOut", onUpdate: place, immediateRender: false }, t);
    if (!keep) K.tl.set(K.pen, { autoAlpha: 0 }, t + d + 0.02);
  };
  K.penRide = function (x0, x1, y, t, d) {
    if (!K.pen) return;
    K.tl.set(K.pen, { autoAlpha: 1 }, t);
    K.tl.fromTo(K.pen, { x: x0, y: y }, { x: x1, y: y, duration: d, ease: "none", immediateRender: false }, t);
    K.tl.set(K.pen, { autoAlpha: 0 }, t + d + 0.02);
  };
  // draw a stroke or an icon with the pen riding each stroke in turn
  K.sketch = function (el, t, d, opt) {
    const end = K.draw(el, t, d, { ...(opt || {}), each: (p, at, share) => K.penAlong(p, at, share, true) });
    if (K.pen) K.tl.set(K.pen, { autoAlpha: 0 }, end + 0.02);
    return end;
  };
})();
