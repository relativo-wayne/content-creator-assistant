// Ukiyo-e: a Japanese woodblock print. Washi paper, flat colour blocks with soft-printed edges, a black key line,
// bokashi (graded) skies, wave patterns, mist bands, title cartouches and a red seal. Each piece is "printed":
// it lands with a small registration settle. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "ukiyo-e", fonts: ["800 60px 'Shippori Mincho'", "500 60px 'Shippori Mincho'"] };
  K.look = {
    washi: "#EFE3C8", sumi: "#1C1B1A", bero: "#1F3F73", indigo: "#5E7FA8", pale: "#A9BCD0",
    vermilion: "#C8452D", rose: "#E3B4A0", moss: "#6F7F45", ochre: "#C99A4B", snow: "#F7F1E2", cream: "#F3E7B8",
    font: "'Shippori Mincho', serif",
  };
  const L = K.look;

  // washi: warm paper, grain, a few long fibres, and the print's double border
  K.washi = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.paper(g, L.washi, { freq: 0.6, amount: 0.14, seed: 8 });
    const r = K.rand(21);
    for (let k = 0; k < 26; k++) {
      const x = r() * K.W, y = r() * K.H, a = r() * Math.PI, l = 30 + r() * 90;
      K.svg("path", { d: K.wobble([[x, y], [x + Math.cos(a) * l, y + Math.sin(a) * l]], 4, 50 + k), stroke: "#D9C9A6",
        "stroke-width": 1.2, fill: "none", opacity: 0.7 }, g);
    }
    K.print = K.layer({ pass: false });
    K.print.setAttribute("filter", K.roughFilter(K.print, 2.4, 0.05, 6));   // the soft edge of a printed block
    if (opt.border !== false) {
      const m = 22;
      K.svg("rect", { x: m, y: m, width: K.W - 2 * m, height: K.H - 2 * m, fill: "none", stroke: L.sumi, "stroke-width": 4 }, g);
      K.svg("rect", { x: m + 9, y: m + 9, width: K.W - 2 * m - 18, height: K.H - 2 * m - 18, fill: "none", stroke: L.sumi, "stroke-width": 1.5 }, g);
    }
    return g;
  };

  // a colour block (no outline) and a key line, each in their own group so they can be printed in turn
  K.block = (d, color, opt) => { opt = opt || {}; const g = K.group(opt.layer || K.print, opt);
    K.svg("path", { d, fill: color, opacity: opt.opacity == null ? 1 : opt.opacity }, g); return g; };
  K.key = (d, opt) => { opt = opt || {}; const g = K.group(opt.layer || K.print, opt);
    K.svg("path", { d, fill: "none", stroke: L.sumi, "stroke-width": opt.width || 4.5, "stroke-linejoin": "round", "stroke-linecap": "round" }, g); return g; };
  // bokashi: a colour that fades out, printed with a wiped block (a sky darkest at the top)
  K.bokashi = (x, y, w, h, color, opt) => { opt = opt || {}; const g = K.group(opt.layer || K.print, opt);
    const f = K.gradient(K.print, opt.up ? [[0, color, 0], [1, color, 1]] : [[0, color, 1], [0.75, color, 0.15], [1, color, 0]]);
    K.svg("rect", { x, y, width: w, height: h, fill: f }, g); return g; };

  // a volcanic mountain: graded body, a snow cap with a ragged foot, the key line
  K.mountain = function (cx, base, w, h, opt) {
    opt = opt || {};
    const g = K.group(K.print, opt);
    const L0 = cx - w / 2, R0 = cx + w / 2, top = base - h, tw = w * 0.1;
    const body = `M${L0} ${base} C${L0 + w * 0.22} ${base - h * 0.18} ${cx - tw * 1.8} ${top + h * 0.2} ${cx - tw} ${top}
      L${cx + tw} ${top} C${cx + tw * 1.8} ${top + h * 0.2} ${R0 - w * 0.22} ${base - h * 0.18} ${R0} ${base} Z`;
    const grad = K.gradient(K.print, [[0, opt.color || L.bero], [1, opt.foot || L.indigo]]);
    K.svg("path", { d: body, fill: grad }, g);
    const sy = top + h * 0.33, pts = [];
    const r = K.rand(opt.seed || 3), n = 9;
    for (let k = 0; k <= n; k++) {
      const f = k / n, x = cx - tw * 2.6 + f * tw * 5.2;
      pts.push([x, sy + (k % 2 ? 14 + r() * 26 : -6 + r() * 10)]);
    }
    const cap = `M${cx - tw} ${top} L${cx + tw} ${top} C${cx + tw * 1.5} ${top + h * 0.12} ${cx + tw * 2.2} ${top + h * 0.24} ${pts[n][0]} ${pts[n][1]} `
      + pts.slice().reverse().map(p => `L${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join(" ")
      + ` C${cx - tw * 2.2} ${top + h * 0.24} ${cx - tw * 1.5} ${top + h * 0.12} ${cx - tw} ${top} Z`;
    const clip = K.uid("mt");
    K.svg("path", { d: body }, K.svg("clipPath", { id: clip }, K.defs(K.print)));
    K.svg("path", { d: cap, fill: L.snow, "clip-path": `url(#${clip})` }, g);   // the snow stays on the slopes
    K.svg("path", { d: body, fill: "none", stroke: L.sumi, "stroke-width": 4.5, "stroke-linejoin": "round" }, g);
    g.peak = [cx, top]; g.base = base;
    return g;
  };
  // seigaiha: rows of overlapping wave scales, for the sea
  K.waves = function (x, y, w, h, opt) {
    opt = opt || {};
    const defs = K.defs(K.print), id = K.uid("sea"), s = opt.size || 44;
    const p = K.svg("pattern", { id, width: s, height: s / 2, patternUnits: "userSpaceOnUse" }, defs);
    K.svg("rect", { width: s, height: s / 2, fill: opt.color || L.bero }, p);
    [[0, s / 2], [s, s / 2], [s / 2, 0]].forEach(c => [0.48, 0.34, 0.2].forEach((rr, k) =>
      K.svg("circle", { cx: c[0], cy: c[1], r: s * rr, fill: k % 2 ? (opt.color || L.bero) : (opt.line || L.indigo),
        stroke: opt.ink || "#EAE3D0", "stroke-width": 1.4 }, p)));
    const g = K.group(K.print, opt);
    K.svg("rect", { x, y, width: w, height: h, fill: `url(#${id})` }, g);
    K.svg("path", { d: K.wobble([[x, y], [x + w, y]], 3, 4), stroke: L.sumi, "stroke-width": 4, fill: "none" }, g);
    return g;
  };
  // kasumi: a mist band with squared, stepped ends, drifting across the view
  K.mist = function (cx, cy, w, h, opt) {
    opt = opt || {};
    const g = K.group(K.print, { pass: true, ...opt });
    const x = cx - w / 2, st = h * 0.6;
    K.svg("path", { d: `M${x + st} ${cy - h / 2} H${x + w - st} V${cy - h / 2 + h * 0.35} H${x + w} V${cy + h / 2} H${x} V${cy - h / 2 + h * 0.5} H${x + st} Z`,
      fill: opt.color || L.rose, opacity: opt.opacity || 1 }, g);
    return g;
  };
  // a small town on the horizon: a row of roofs as flat blocks with a key line
  K.town = function (cx, base, w, opt) {
    opt = opt || {};
    const g = K.group(K.print, opt), r = K.rand(opt.seed || 9), n = Math.max(4, Math.round(w / 34));
    let x = cx - w / 2;
    for (let k = 0; k < n; k++) {
      const bw = w / n, bh = 20 + r() * 46;
      K.svg("rect", { x: x + 2, y: base - bh, width: bw - 4, height: bh, fill: k % 3 === 1 ? L.ochre : L.indigo, stroke: L.sumi, "stroke-width": 2.5 }, g);
      K.svg("path", { d: `M${x - 2} ${base - bh} L${x + bw / 2} ${base - bh - 12} L${x + bw + 2} ${base - bh} Z`, fill: L.sumi }, g);
      x += bw;
    }
    g.top = [cx, base - 70];
    return g;
  };
  // a Lucide icon cut as a key block on a round fan of colour
  K.fan = function (svg, x, y, r, opt) {
    opt = opt || {};
    const g = K.group(K.print, opt);
    K.svg("circle", { cx: x, cy: y, r, fill: opt.fill || L.cream, stroke: L.sumi, "stroke-width": 4.5 }, g);
    K.icon(svg, x, y, r * 1.15, { layer: g, color: L.sumi, width: 2.3 });
    return g;
  };

  // a title cartouche: a framed block of colour with the text in it (vertical for a short title)
  K.cartouche = function (text, x, y, opt) {
    opt = opt || {};
    const size = opt.size || 46, v = opt.vertical;
    const html = `<div style="background:${opt.fill || L.cream};border:4px solid ${L.sumi};outline:1.5px solid ${L.sumi};outline-offset:-10px;
      padding:${v ? "18px 14px" : "12px 26px"};font:800 ${size}px/1.15 ${L.font};color:${L.sumi};white-space:nowrap;
      ${v ? "writing-mode:vertical-rl;text-orientation:upright;letter-spacing:0.05em;" : ""}">${text}</div>`;
    return K.el(html, x, y, { ink: true, ...opt });
  };
  K.seal = (text, x, y, opt) => K.el(`<div style="background:${L.vermilion};color:#F7EDE0;font:800 ${(opt || {}).size || 26}px/1 ${L.font};
    padding:8px 8px;border-radius:5px;transform:rotate(-3deg)">${text}</div>`, x, y, { ink: true, ...(opt || {}) });

  // printing: a block lands on the paper, its registration settling a few px into place
  K.press = function (el, t, opt) {
    opt = opt || {};
    K.hide(el);
    const isSvg = el instanceof SVGElement, x = isSvg ? 0 : gsap.getProperty(el, "x"), y = isSvg ? 0 : gsap.getProperty(el, "y");
    K.tl.fromTo(el, { autoAlpha: 0, x: x + 5, y: y - 4 }, { autoAlpha: 1, x, y, duration: opt.d || 0.35, ease: "power2.out", immediateRender: false }, t);
  };
  // a block wiped on from one side (a sky graded down, a sea rolling in)
  K.pull = (el, t, opt) => K.wipe(el, t, { d: 0.7, ...(opt || {}) });
})();
