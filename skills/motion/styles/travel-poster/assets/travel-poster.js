// Travel poster: a silkscreen print. Few flat spot colours, each on its own plate, overprinting where they cross,
// slightly out of register, grainy ink, halftone dots for shade, a tall condensed title. Each plate is pulled
// on with a squeegee wipe. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "travel-poster", fonts: ["400 60px 'Bebas Neue'"] };
  K.look = {
    paper: "#F3EAD7", navy: "#1B2A4A", teal: "#0F5C66", coral: "#E8603C", sun: "#F2B33D", sky: "#8CC7D8",
    cream: "#FBF3E2", white: "#FFFFFF", font: "'Bebas Neue', Impact, sans-serif",
  };
  const L = K.look;
  const col = (c) => L[c] || c;

  // the stock: warm poster paper with grain
  K.stock = function () {
    const g = K.layer({ under: true, ground: true });
    K.paper(g, L.paper, { freq: 0.85, amount: 0.12, seed: 12 });
    K.plates = {};
    K.inkFilter = null;
    return g;
  };
  // a plate: one ink colour, printed with multiply (overprint), a little out of register, with a grainy ink texture
  K.plate = function (c, opt) {
    opt = opt || {};
    const key = (c + (opt.key || "")).toLowerCase();
    if (K.plates[key]) return K.plates[key];
    // light inks (white, cream) are opaque, printed last; the rest overprint (multiply)
    const light = ["white", "cream", L.white.toLowerCase(), L.cream.toLowerCase()].includes(c.toLowerCase());
    const s = K.layer({ pass: false, css: light ? "" : "mix-blend-mode:multiply;" });
    const r = K.rand(key.split("").reduce((a, ch) => a + ch.charCodeAt(0), 0));
    s.style.transform = `translate(${((r() - 0.5) * 6).toFixed(1)}px, ${((r() - 0.5) * 6).toFixed(1)}px)`;
    const id = K.uid("grain");
    const f = K.svg("filter", { id, x: 0, y: 0, width: "100%", height: "100%" }, K.defs(s));
    K.svg("feTurbulence", { type: "fractalNoise", baseFrequency: 0.95, numOctaves: 2, seed: 7, result: "n" }, f);
    K.svg("feColorMatrix", { in: "n", type: "matrix", values: "0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.2 2.05", result: "a" }, f);
    K.svg("feComposite", { in: "SourceGraphic", in2: "a", operator: "in" }, f);
    s.setAttribute("filter", `url(#${id})`);
    s.dataset.color = col(c);
    K.plates[key] = s;
    return s;
  };
  // a shape on a colour's plate (a group, so a whole plate's worth can be pulled together)
  K.ink = function (c, d, opt) {
    opt = opt || {};
    const g = K.group(K.plate(c, opt), opt);
    K.svg("path", { d, fill: opt.halftone ? K.halftone(K.plate(c, opt), col(c), opt.cell || 12, opt.dot || 3.2) : col(c) }, g);
    return g;
  };
  K.rect = (c, x, y, w, h, opt) => K.ink(c, `M${x} ${y} h${w} v${h} h${-w} Z`, opt);
  K.disc = (c, cx, cy, r, opt) => K.ink(c, `M${cx - r} ${cy} a${r} ${r} 0 1 0 ${2 * r} 0 a${r} ${r} 0 1 0 ${-2 * r} 0 Z`, opt);
  // a mountain range: peaks [[x, width, height], ...] standing on base, with snow caps on another plate
  K.peaks = function (c, base, peaks, opt) {
    opt = opt || {};
    const d = peaks.map(([x, w, h]) => `M${x - w / 2} ${base} L${x} ${base - h} L${x + w / 2} ${base} Z`).join(" ");
    const g = K.ink(c, d, opt);
    if (opt.snow) {
      const s = peaks.map(([x, w, h]) => { const f = 0.3, sx = w / 2 * f, sy = h * f;
        return `M${x - sx} ${base - h + sy} L${x} ${base - h} L${x + sx} ${base - h + sy} L${x + sx * 0.4} ${base - h + sy * 0.75} L${x} ${base - h + sy * 1.05} L${x - sx * 0.45} ${base - h + sy * 0.78} Z`; }).join(" ");
      g.snow = K.ink(opt.snow, s, { key: "-snow" });
    }
    return g;
  };
  // stripes of water or fields
  K.stripes = (c, x, y, w, h, n, opt) => K.ink(c, Array.from({ length: n }, (_, k) =>
    `M${x} ${y + k * h / n} h${w} v${h / n * 0.45} h${-w} Z`).join(" "), opt);

  // type: tall condensed capitals, inked like a plate (multiply)
  K.title = (text, x, y, opt) => K.text(text, x, y, { font: L.font, weight: 400, size: 150, color: L.navy, lh: 0.9, ls: 0.02,
    css: "mix-blend-mode:multiply;", ...(opt || {}) });
  // a fact: a round stamp with an icon, and its words beside it
  K.fact = function (svg, text, x, y, opt) {
    opt = opt || {};
    const r = opt.r || 40, c = col(opt.color || "coral");
    const html = `<div style="display:flex;align-items:center;gap:22px;mix-blend-mode:multiply">
      <div style="width:${2 * r}px;height:${2 * r}px;border-radius:50%;background:${c};display:flex;align-items:center;justify-content:center">
      ${(svg || "").replace(/width="\d+"/, `width="${r * 1.2}"`).replace(/height="\d+"/, `height="${r * 1.2}"`).replace(/stroke="currentColor"/g, `stroke="${L.cream}"`)}</div>
      <div style="font:400 ${opt.size || 62}px/1 ${L.font};color:${L.navy};letter-spacing:0.02em;white-space:nowrap">${text}</div></div>`;
    return K.el(html, x, y, { anchor: "tl", ink: true, ...opt });
  };

  // the pull: a squeegee drags the ink across the screen (left to right by default)
  K.pull = (el, t, opt) => K.wipe(el, t, { d: 0.5, ease: "power1.inOut", ...(opt || {}) });
})();
