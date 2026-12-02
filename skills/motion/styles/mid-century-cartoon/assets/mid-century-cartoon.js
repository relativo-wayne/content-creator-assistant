// Mid-century cartoon: the 1950s modern cartoon look. Flat period colours printed a little off the ink line, a
// line that "boils" (redrawn a few times a second, like hand-drawn animation), starbursts, boomerangs and kidney
// shapes, and a geometric character that snaps between poses. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "mid-century-cartoon", fonts: ["700 60px Fredoka", "500 60px Fredoka"] };
  K.look = {
    cream: "#F4E9D2", ink: "#2B2321", turquoise: "#3FA7A3", mustard: "#E3A72F", coral: "#E66B4F", olive: "#8A9A3B",
    pink: "#F2B5A0", white: "#FFF8EC", skin: "#F2C9A0", font: "Fredoka, sans-serif",
  };
  const L = K.look, col = (c) => L[c] || c;
  const boils = [];

  // the backdrop: cream stock with grain and a big pale period shape behind everything
  K.backdrop = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.paper(g, L.cream, { freq: 0.8, amount: 0.12, seed: 5 });
    if (opt.shape !== false) {
      K.svg("path", { d: K.wobble(K.ellipsePts(K.W * 0.5, K.H * 0.52, K.W * 0.4, K.H * 0.36, 10, 0.4), 40, 17, true),
        fill: "#E9DCC0" }, g);
    }
    K.art = K.layer({ pass: false });
    // the boil: every ink line shares three wobble filters; the shown one changes 8 times a second
    K.boilIds = [0, 1, 2].map(k => K.roughFilter(K.art, 2.6, 0.045, 30 + k));
    K.onFrame = () => {
      const f = Math.floor(K.tl.time() * 8) % 3;
      boils.forEach(p => p.setAttribute("filter", K.boilIds[f]));
    };
    return g;
  };
  // any shape as a cartoon: a flat fill shifted off the line, and the boiling ink line on top
  K.toon = function (d, fill, opt) {
    opt = opt || {};
    const g = K.group(opt.layer || K.art, opt);
    if (fill) K.svg("path", { d, fill: col(fill), transform: `translate(${opt.ox == null ? 7 : opt.ox} ${opt.oy == null ? -5 : opt.oy})` }, g);
    if (opt.line !== false) {
      const p = K.svg("path", { d, fill: "none", stroke: L.ink, "stroke-width": opt.width || 5, "stroke-linejoin": "round", "stroke-linecap": "round" }, g);
      boils.push(p);
    }
    return g;
  };
  const star = (cx, cy, r, ri, n, rot) => "M" + Array.from({ length: 2 * n }, (_, k) => {
    const a = (rot || -Math.PI / 2) + k * Math.PI / n, rr = k % 2 ? ri : r;
    return (cx + Math.cos(a) * rr).toFixed(1) + " " + (cy + Math.sin(a) * rr).toFixed(1); }).join(" L") + " Z";
  K.burst = (cx, cy, r, c, opt) => K.toon(star(cx, cy, r, r * ((opt || {}).inner || 0.74), (opt || {}).points || 14), c || "mustard", opt);
  K.sparkle = (cx, cy, r, c, opt) => K.toon(star(cx, cy, r, r * 0.22, 4), c || "white", { width: 3.5, ox: 0, oy: 0, ...(opt || {}) });
  K.kidney = (cx, cy, w, h, c, opt) => K.toon(K.smooth([[cx - w / 2, cy], [cx - w * 0.2, cy - h / 2], [cx + w * 0.1, cy - h * 0.15],
    [cx + w / 2, cy - h * 0.35], [cx + w * 0.35, cy + h / 2], [cx - w * 0.3, cy + h * 0.45]], true), c || "turquoise", opt);
  K.boomerang = (cx, cy, s, c, opt) => K.toon(`M${cx - s} ${cy + s * 0.3} Q${cx} ${cy - s * 0.9} ${cx + s} ${cy + s * 0.3}
    Q${cx} ${cy - s * 0.35} ${cx - s} ${cy + s * 0.3} Z`, c || "coral", opt);

  // a 1950s character: an oval head, a trapezoid body, thin limbs. Poses: stand, point, cheer, shrug.
  // K.pose(p, name, t) snaps to another pose (pose to pose, no in-betweens)
  K.person = function (x, y, opt) {
    opt = opt || {};
    const s = opt.size || 1, g = K.group(K.art, opt);
    const T = (d) => d.replace(/(-?\d+\.?\d*),(-?\d+\.?\d*)/g, (m, a, b) => `${(x + a * s).toFixed(1)} ${(y + b * s).toFixed(1)}`);
    const shirt = opt.shirt || "turquoise";
    K.toon(T("M-12,140 L-16,230 M12,140 L16,230"), null, { layer: g, width: 6 });                              // legs
    K.toon(T("M-30,228 Q-16,214 -6,230 Z M30,228 Q16,214 6,230 Z"), "ink", { layer: g, width: 4, ox: 0, oy: 0 }); // shoes
    K.toon(T("M-24,28 L24,28 L52,150 L-52,150 Z"), shirt, { layer: g });                                       // body
    K.toon(K.smooth(K.ellipsePts(x, y - 40 * s, 44 * s, 54 * s, 12, 0).map(p => [p[0], p[1]]), true), opt.skin || "skin", { layer: g });
    K.toon(T("M-46,-50 Q-50,-104 0,-108 Q50,-104 46,-50 Q34,-80 6,-72 Q-30,-84 -46,-50 Z"), opt.hair || "ink", { layer: g, width: 4, ox: 0, oy: 0 }); // hair
    K.toon(T("M-14,-44 L-14,-36 M14,-44 L14,-36"), null, { layer: g, width: 6 });                              // eyes
    const mouth = { stand: "M-12,-12 Q0,-4 12,-12", point: "M-12,-14 Q0,-2 12,-14", cheer: "M-14,-16 Q0,4 14,-16 Z", shrug: "M-12,-8 Q0,-14 12,-8" };
    const arms = { stand: "M-30,50 L-48,130 M30,50 L48,130", point: "M-30,50 L-48,130 M30,50 L96,-6",
      cheer: "M-30,50 L-78,-30 M30,50 L78,-30", shrug: "M-30,50 L-80,60 L-96,20 M30,50 L80,60 L96,20" };
    g.poses = {};
    Object.keys(arms).forEach(k => {
      const pg = K.svg("g", {}, g);
      K.toon(T(arms[k]), null, { layer: pg, width: 7 });
      K.toon(T(mouth[k]), k === "cheer" ? "coral" : null, { layer: pg, width: 4, ox: 0, oy: 0 });
      gsap.set(pg, { autoAlpha: k === (opt.pose || "stand") ? 1 : 0 });
      g.poses[k] = pg;
    });
    g.head = [x, y - 100 * s];
    return g;
  };
  K.pose = (p, name, t) => Object.keys(p.poses).forEach(k => K.tl.set(p.poses[k], { autoAlpha: k === name ? 1 : 0 }, t));

  // words: a chunky title with a coral drop, and a ribbon banner
  K.say = (text, x, y, opt) => K.text(text, x, y, { font: L.font, weight: 700, size: 72, color: L.ink,
    tcss: `text-shadow:5px 5px 0 ${L.coral};`, ...(opt || {}) });
  K.banner = function (text, x, y, opt) {
    opt = opt || {};
    const size = opt.size || 52, c = col(opt.color || "coral");
    return K.el(`<div style="position:relative;display:inline-block;padding:14px 48px;background:${c};border:5px solid ${L.ink};
      font:700 ${size}px/1 ${L.font};color:${L.white};white-space:nowrap;clip-path:polygon(0 0,100% 0,96% 50%,100% 100%,0 100%,4% 50%)">${text}</div>`,
      x, y, { ink: true, ...opt });
  };
  // a speech bubble with a tail toward (tx, ty)
  K.bubble = (text, x, y, opt) => K.el(`<div style="background:${L.white};border:5px solid ${L.ink};border-radius:40px;padding:16px 30px;
    font:700 ${(opt || {}).size || 46}px/1.05 ${L.font};color:${L.ink};white-space:nowrap;box-shadow:7px 6px 0 ${L.turquoise}">${text}</div>`,
    x, y, { ink: true, ...(opt || {}) });

  // motion: arrivals with squash and stretch, a hop from below
  K.boing = (el, t, opt) => { opt = opt || {}; K.hide(el); K.tl.set(el, { autoAlpha: 1, transformOrigin: opt.origin || "50% 100%" }, t);
    K.tl.fromTo(el, { scaleX: 0.2, scaleY: 0.2 }, { keyframes: [{ scaleX: 0.85, scaleY: 1.25, duration: 0.16 }, { scaleX: 1.12, scaleY: 0.88, duration: 0.12 },
      { scaleX: 1, scaleY: 1, duration: 0.14 }], ease: "power2.out", immediateRender: false }, t); };
  K.hop = (el, t, opt) => { opt = opt || {}; K.hide(el); const y = gsap.getProperty(el, "y") || 0;
    K.tl.set(el, { autoAlpha: 1 }, t);
    K.tl.fromTo(el, { y: y + (opt.dy || 140) }, { keyframes: [{ y: y - 30, duration: 0.22, ease: "power2.out" }, { y: y, duration: 0.16, ease: "power2.in" }],
      immediateRender: false }, t); };
})();
