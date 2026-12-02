// Watercolor: transparent washes on cold-press paper with a fine sepia pen line on top. Adds the paper, washes
// that bloom outward like wet paint, ink drawings and handwritten-serif labels. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "watercolor", fonts: ["700 60px Fraunces", "400 60px Fraunces"] };
  K.look = {
    paper: "#F7F1E3", ink: "#4A3426",
    pigment: { blue: "#3B5BA9", sky: "#5C9CC4", green: "#6E8B3D", sienna: "#B5562B", ochre: "#D9A441",
               rose: "#B23A48", grey: "#56616E" },
    font: "Fraunces, Georgia, serif",
  };
  const L = K.look;
  const color = (c) => L.pigment[c] || c || L.pigment.blue;

  // cold-press paper: a warm white with grain and a soft vignette of handling
  K.sheet = function () {
    const g = K.layer({ under: true, ground: true });
    K.paper(g, L.paper, { freq: 0.75, amount: 0.13, seed: 4 });
    const v = K.svg("radialGradient", { id: "vig", cx: "50%", cy: "50%", r: "75%" }, K.defs(g));
    K.svg("stop", { offset: 0.6, "stop-color": "#000", "stop-opacity": 0 }, v);
    K.svg("stop", { offset: 1, "stop-color": "#6B4E2E", "stop-opacity": 0.10 }, v);
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: "url(#vig)" }, g);
    K.inkLayer = K.layer({ pass: false });
    K.inkLayer.setAttribute("filter", K.roughFilter(K.inkLayer, 2.2, 0.06, 3));   // a dip pen's unevenness
    return g;
  };

  // a wash: a shape of transparent pigment with a ragged edge, a darker rim where the paint pooled, and mottling.
  // Its own small SVG inside a div, so K.bloom can open it from the centre like wet paint spreading.
  K.wash = function (d, box, c, opt) {
    opt = opt || {};
    const m = 50, w = box.w + 2 * m, h = box.h + 2 * m, id = K.uid("wc");
    const seed = opt.seed || (K.n * 7 + 3);
    const svg = `<svg width="${w}" height="${h}" viewBox="${box.x - m} ${box.y - m} ${w} ${h}" style="overflow:visible;display:block">
      <defs><filter id="${id}" x="-20%" y="-20%" width="140%" height="140%">
        <feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves="3" seed="${seed}" result="n1"/>
        <feDisplacementMap in="SourceGraphic" in2="n1" scale="${opt.rag || 26}" xChannelSelector="R" yChannelSelector="G" result="d"/>
        <feGaussianBlur in="d" stdDeviation="1.1" result="b"/>
        <feTurbulence type="fractalNoise" baseFrequency="0.035" numOctaves="2" seed="${seed + 1}" result="n2"/>
        <feColorMatrix in="n2" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -0.55 1.12" result="m"/>
        <feComposite in="b" in2="m" operator="in"/>
      </filter></defs>
      <g filter="url(#${id})">
        <path d="${d}" fill="${color(c)}" opacity="${opt.opacity || 0.62}"/>
        <path d="${d}" fill="none" stroke="${color(c)}" stroke-width="7" opacity="0.7"/>
      </g></svg>`;
    const el = K.el(svg, box.x - m, box.y - m, { anchor: "tl", ink: true, word: opt.word, id: opt.id,
      css: "mix-blend-mode:multiply;" });
    return el;
  };
  // round and soft washes, and a band (a sky, a river, a field)
  K.blob = (cx, cy, rx, ry, c, opt) => K.wash(K.wobble(K.ellipsePts(cx, cy, rx, ry, 14, 0.3), Math.min(rx, ry) * 0.06,
    (opt || {}).seed || Math.round(cx + cy), true), { x: cx - rx, y: cy - ry, w: 2 * rx, h: 2 * ry }, c, opt);
  K.band = (x, y, w, h, c, opt) => K.wash(K.wobble(K.rectPts(x, y, w, h), 6, (opt || {}).seed || Math.round(x + y), true),
    { x, y, w, h }, c, { rag: 34, ...(opt || {}) });

  // paint spreading from where the brush touched (cx, cy as fractions of the wash)
  K.bloom = function (el, t, opt) {
    opt = opt || {};
    const at = `${(opt.cx == null ? 0.5 : opt.cx) * 100}% ${(opt.cy == null ? 0.5 : opt.cy) * 100}%`;
    K.hide(el);
    K.tl.fromTo(el, { clipPath: `circle(0% at ${at})`, autoAlpha: 1 },
      { clipPath: `circle(80% at ${at})`, autoAlpha: 1, duration: opt.d || 0.9, ease: "power2.out", immediateRender: false }, t);
    K.tl.fromTo(el, { opacity: 0.4 }, { opacity: 1, duration: (opt.d || 0.9) + 0.4, ease: "sine.out", immediateRender: false }, t);
  };

  // pen and ink over the washes: an icon drawn in sepia, stroke by stroke (K.draw)
  K.penIcon = (svg, x, y, size, opt) => K.icon(svg, x, y, size, { layer: K.inkLayer, color: (opt || {}).color || L.ink,
    width: (opt || {}).width || 1.5, ...(opt || {}) });
  K.penLine = (pts, opt) => { opt = opt || {};
    const p = K.svg("path", { d: K.wobble(pts, opt.wobble || 1.5, opt.seed || 5), fill: "none", stroke: opt.color || L.ink,
      "stroke-width": opt.width || 3, "stroke-linecap": "round", "stroke-dasharray": opt.dots ? "2 12" : null }, K.inkLayer);
    K.tag(p, opt); return p; };

  // labels: a soft serif in sepia ink, written in with a short fade
  K.caption = (text, x, y, opt) => K.text(text, x, y, { font: L.font, weight: 700, size: 58, color: L.ink, ...(opt || {}) });
  K.inkIn = (el, t, d) => K.wipe(el, t, { dir: "right", d: d || 0.7, ease: "power1.inOut" });
})();
