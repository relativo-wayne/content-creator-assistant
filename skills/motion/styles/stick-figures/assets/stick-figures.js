// Stick figures: people as a circle and five lines on plain white paper, drawn in a felt pen, with one accent colour
// for what matters. They stand, point, cheer, slump and shrug; things they own or talk about float beside them as
// small line icons; speech goes in hand-drawn bubbles. Funny, fast and clear. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "stick-figures", fonts: ["400 60px 'Patrick Hand'"] };
  K.look = { paper: "#FFFFFF", ink: "#1D1D1F", red: "#E5484D", blue: "#2F80ED", green: "#27AE60", yellow: "#F2C94C",
             grey: "#B8B8B8", font: "'Patrick Hand', cursive" };
  const L = K.look, col = (c) => L[c] || c;

  K.page = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: L.paper }, g);
    if (opt.floor !== false) K.svg("path", { d: K.wobble([[60, opt.floor || 600], [K.W / 2, (opt.floor || 600) + 3], [K.W - 60, (opt.floor || 600) - 2]], 1.5, 3),
      fill: "none", stroke: L.grey, "stroke-width": 3, "stroke-linecap": "round" }, g);
    K.ink = K.layer({ pass: false });
    return g;
  };
  // where the limbs go in each pose, for a figure of height 1 (y down, origin at the feet's midpoint)
  // [shoulder L hand, shoulder R hand, hip L foot, hip R foot]
  const POSES = {
    stand: [[-0.17, 0.52], [0.17, 0.52], [-0.12, 0], [0.12, 0]],
    point: [[-0.17, 0.52], [0.36, 0.78], [-0.12, 0], [0.12, 0]],
    cheer: [[-0.26, 0.98], [0.26, 0.98], [-0.14, 0], [0.14, 0]],
    shrug: [[-0.3, 0.74], [0.3, 0.74], [-0.12, 0], [0.12, 0]],
    sad:   [[-0.1, 0.48], [0.1, 0.48], [-0.08, 0], [0.08, 0]],
    walk:  [[-0.22, 0.56], [0.22, 0.6], [-0.2, 0], [0.18, 0]],
    hold:  [[-0.17, 0.52], [0.3, 0.66], [-0.12, 0], [0.12, 0]],
  };
  // a stick figure standing at (x, y = feet), h tall: opt.pose, color (the body), accent (a shirt line), face
  // ("smile" | "frown" | "flat" | "wow"), flip (faces left). Returns the group; g.limbs for K.pose.
  K.stick = function (x, y, h, opt) {
    opt = opt || {};
    const g = K.group(K.ink, opt), c = col(opt.color || "ink"), w = Math.max(5, h * 0.028), f = opt.flip ? -1 : 1;
    const P = (px, py) => [x + f * px * h, y - py * h];
    const head = P(0, 0.88), r = h * 0.12, neck = P(0, 0.76), hip = P(0, 0.4), sh = P(0, 0.68);
    const line = (a, b) => K.svg("line", { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: c, "stroke-width": w, "stroke-linecap": "round" }, g);
    K.svg("circle", { cx: head[0], cy: head[1], r, fill: "#FFF", stroke: c, "stroke-width": w }, g);
    line(neck, hip);
    if (opt.accent) K.svg("line", { x1: neck[0], y1: neck[1] + w, x2: hip[0], y2: hip[1] - w, stroke: col(opt.accent), "stroke-width": w * 2.2, "stroke-linecap": "round" }, g);
    const pose = POSES[opt.pose || "stand"];
    const limbs = [line(sh, P(...pose[0])), line(sh, P(...pose[1])), line(hip, P(...pose[2])), line(hip, P(...pose[3]))];
    // the face: two dots and a mouth
    const ex = r * 0.38, ey = head[1] - r * 0.12;
    [-1, 1].forEach(s => K.svg("circle", { cx: head[0] + s * ex + f * r * 0.12, cy: ey, r: w * 0.45, fill: c }, g));
    const mx = head[0] + f * r * 0.12, my = head[1] + r * 0.38, mw = r * 0.42;
    const mouth = { smile: `M${mx - mw} ${my - 3} Q${mx} ${my + r * 0.3} ${mx + mw} ${my - 3}`, frown: `M${mx - mw} ${my + 4} Q${mx} ${my - r * 0.28} ${mx + mw} ${my + 4}`,
      flat: `M${mx - mw * 0.8} ${my} L${mx + mw * 0.8} ${my}`, wow: "" }[opt.face || "smile"];
    if (mouth) K.svg("path", { d: mouth, fill: "none", stroke: c, "stroke-width": w * 0.7, "stroke-linecap": "round" }, g);
    else K.svg("ellipse", { cx: mx, cy: my, rx: r * 0.16, ry: r * 0.22, fill: c }, g);
    g.limbs = limbs; g.P = P; g.sh = sh; g.hip = hip; g.head = head; g.h = h;
    return g;
  };
  // change pose at t (the limbs swing to the new pose in d s)
  K.pose = function (fig, t, pose, d) {
    const p = POSES[pose];
    fig.limbs.forEach((ln, k) => { const e = fig.P(...p[k]);
      K.tl.to(ln, { attr: { x2: e[0], y2: e[1] }, duration: d || 0.3, ease: "back.out(2)" }, t); });
  };
  // a hand-drawn icon (stroke) in ink or the accent, e.g. a thing a figure owns
  K.thing = (svg, x, y, size, opt) => K.icon(svg, x, y, size, { layer: K.ink, color: col((opt || {}).color || "ink"), width: (opt || {}).width || 1.9, ...(opt || {}), color: col((opt || {}).color || "ink") });
  // a speech bubble with its tail toward (tx, ty)
  K.bubble = function (text, x, y, tx, ty, opt) {
    opt = opt || {};
    const t = K.text(text, x, y, { font: L.font, weight: 400, size: opt.size || 44, maxW: opt.maxW, ...opt, color: col(opt.color || "ink") });
    const r = t.getBoundingClientRect(), pad = 26, bx = x - r.width / 2 - pad, by = y - r.height / 2 - pad * 0.7, bw = r.width + 2 * pad, bh = r.height + pad * 1.4;
    const g = K.group(K.ink, { pass: true });
    K.svg("path", { d: K.wobble([[bx + 14, by], [bx + bw - 14, by], [bx + bw, by + 14], [bx + bw, by + bh - 14], [bx + bw - 14, by + bh],
      [Math.min(Math.max(tx + 30, bx + 40), bx + bw - 20), by + bh], [tx, ty], [Math.min(Math.max(tx - 4, bx + 20), bx + bw - 50), by + bh],
      [bx + 14, by + bh], [bx, by + bh - 14], [bx, by + 14]], 1.2, 9, true), fill: "#FFF", stroke: L.ink, "stroke-width": 4, "stroke-linejoin": "round" }, g);
    K.ink.parentNode.appendChild(t);   // the words above the bubble
    return { el: t, box: g };
  };
  // a label in the hand (under a figure, beside a thing)
  K.note = (text, x, y, opt) => K.text(text, x, y, { font: L.font, weight: 400, size: 42, color: L.ink, ...(opt || {}) });

  // motion: figures are drawn on, things pop, bubbles pop from their tail, notes are written
  K.drawOn = (g, t, d) => K.draw(g, t, d || 0.6, { even: false, ease: "power1.inOut" });
  K.say = (b, t) => { K.pop(b.box, t, { from: 0.4, d: 0.35 }); K.fade(b.el, t + 0.12, 0.2); };
  K.jump = (fig, t, opt) => { opt = opt || {}; K.tl.to(fig, { y: -(opt.h || 40), duration: 0.18, ease: "power2.out", yoyo: true, repeat: (opt.times || 1) * 2 - 1 }, t); };
})();
