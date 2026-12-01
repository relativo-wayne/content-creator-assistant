// Risograph: two or three bright spot inks (fluoro pink, blue, yellow) printed one drum at a time on off-white
// paper. Inks overprint (multiply) into new colours where they overlap, every layer is a little off register,
// there is grain in the solids and halftone in the shading, and the type is big and heavy. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "risograph", fonts: ["800 60px Archivo", "500 60px Archivo"] };
  K.look = { paper: "#F5F0E6", pink: "#FF48B0", blue: "#0078BF", yellow: "#FFE800", green: "#00A95C", orange: "#FF6C2F",
             purple: "#765BA7", black: "#2B2B2B", font: "Archivo, sans-serif" };
  const L = K.look, col = (c) => L[c] || c;

  // the paper, and one drum (layer) per ink: each multiplies over the others and sits off register by a few px
  K.riso = function (inks, opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.paper(g, L.paper, { freq: 0.85, amount: 0.08, seed: 6 });
    K.drums = {};
    const R = K.rand(opt.seed || 21);
    (inks || ["blue", "pink"]).forEach((ink, k) => {
      const off = [Math.round((R() - 0.5) * 8), Math.round((R() - 0.5) * 8)];
      const d = K.layer({ pass: false, css: `mix-blend-mode:multiply;transform:translate(${off[0]}px,${off[1]}px);` });
      // grain: the ink skips where the paper is rough, as a drum print does
      const defs = K.defs(d), id = K.uid("grain");
      const f = K.svg("filter", { id, x: "-5%", y: "-5%", width: "110%", height: "110%" }, defs);
      K.svg("feTurbulence", { type: "fractalNoise", baseFrequency: 0.75, numOctaves: 2, seed: 7 + k, result: "n" }, f);
      K.svg("feColorMatrix", { in: "n", type: "matrix", values: "0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  0 0 0 -1.6 1.55", result: "m" }, f);
      K.svg("feComposite", { in: "SourceGraphic", in2: "m", operator: "in" }, f);
      d.drum = { ink, color: col(ink), filter: `url(#${id})`, dots: K.halftone(d, col(ink), 9, 2.6, 15 + 30 * k) };
      K.drums[ink] = d;
    });
    return g;
  };
  const drum = (ink) => K.drums[ink] || Object.values(K.drums)[0];
  // shapes on a drum: solid, or opt.halftone (dot shading in that ink)
  const put = (name, attrs, ink, opt) => { opt = opt || {}; const d = drum(ink), g = K.group(d, opt);
    K.svg(name, { ...attrs, fill: opt.halftone ? d.drum.dots : d.drum.color, filter: d.drum.filter }, g); return g; };
  K.dot = (cx, cy, r, ink, opt) => put("circle", { cx, cy, r }, ink, opt);
  K.slab = (x, y, w, h, ink, opt) => put("rect", { x, y, width: w, height: h }, ink, opt);
  K.blob = (pts, ink, opt) => put("path", { d: K.smooth(pts, true) }, ink, opt);
  // an icon printed as a fat line in one ink
  K.inkIcon = (svg, x, y, size, ink, opt) => { const d = drum(ink); const g = K.icon(svg, x, y, size, { layer: d, color: d.drum.color, width: (opt || {}).width || 2.6, ...(opt || {}) });
    g.setAttribute("filter", d.drum.filter); return g; };
  // heavy type in one ink (HTML on top of the drums, multiplied the same way)
  K.inkType = (text, x, y, ink, opt) => { opt = opt || {};
    const el = K.text(text, x, y, { font: L.font, weight: 800, size: 120, color: col(ink), lh: 0.92, ls: -0.02, ...opt });
    el.style.mixBlendMode = "multiply"; return el; };
  // a row of n people icons (a count), the first `on` in ink a, the rest in ink b
  K.people = function (svg, n, on, x, y, size, a, b, opt) {
    opt = opt || {}; const gap = opt.gap || size * 0.2, out = [];
    for (let k = 0; k < n; k++) out.push(K.inkIcon(svg, x + k * (size + gap) + size / 2, y, size, k < on ? a : b, { width: 2.4 }));
    return out;
  };

  // motion: each piece prints in: it drops onto the paper slightly off its mark and settles (a drum turning)
  K.print = (el, t, opt) => { opt = opt || {}; K.hide(el);
    const x = gsap.getProperty(el, "x"), y = gsap.getProperty(el, "y"), dx = opt.dx == null ? 14 : opt.dx, dy = opt.dy == null ? -10 : opt.dy;
    K.tl.fromTo(el, { autoAlpha: 0, x: x + dx, y: y + dy },
      { autoAlpha: 1, x, y, duration: opt.d || 0.35, ease: "power3.out", immediateRender: false }, t); };
  K.roll = (el, t, opt) => K.wipe(el, t, { dir: "down", d: 0.45, ease: "power2.inOut", ...(opt || {}) });
})();
