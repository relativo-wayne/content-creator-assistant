// Pop art: a comic-book panel blown up big. Flat primaries with Ben-Day dots, heavy black outlines, speed lines,
// a jagged burst for the shock, a yellow caption box for the narrator and a balloon for the voice, all in tall
// comic capitals. Everything lands with a punch. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "pop-art", fonts: ["400 60px Bangers"] };
  K.look = { red: "#E8202A", blue: "#1C6DD0", yellow: "#FFD400", pink: "#FF8FB1", cyan: "#3FC8F2", white: "#FFFFFF",
             black: "#111111", paper: "#FFF6E0", font: "Bangers, 'Impact', sans-serif" };
  const L = K.look, col = (c) => L[c] || c;

  // the panel: a flat colour with Ben-Day dots and a black frame; opt.lines: speed lines from a point
  K.panel = function (bg, opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: col(bg || "blue") }, g);
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: K.halftone(g, "#000", 18, 4.2, 20), opacity: 0.16 }, g);
    if (opt.lines) {
      const [cx, cy] = opt.lines, R = K.rand(5);
      for (let k = 0; k < 44; k++) {
        const a = k / 44 * Math.PI * 2 + R() * 0.05, w = 0.012 + R() * 0.02, r0 = 220 + R() * 120, r1 = 1600;
        K.svg("path", { d: `M${cx + r0 * Math.cos(a)} ${cy + r0 * Math.sin(a)} L${cx + r1 * Math.cos(a - w)} ${cy + r1 * Math.sin(a - w)} L${cx + r1 * Math.cos(a + w)} ${cy + r1 * Math.sin(a + w)} Z`,
          fill: "#FFFFFF", opacity: 0.22 }, g);
      }
    }
    K.svg("rect", { x: 7, y: 7, width: K.W - 14, height: K.H - 14, fill: "none", stroke: L.black, "stroke-width": 14 }, g);
    K.art = K.layer({ pass: false });
    return g;
  };
  // a jagged burst (n points) with a black outline and a drop shadow, its words inside
  K.burst = function (text, cx, cy, r, opt) {
    opt = opt || {};
    const g = K.group(K.art, opt), n = opt.points || 14, R = K.rand(opt.seed || 3), pts = [];
    for (let k = 0; k < n * 2; k++) { const a = k / (n * 2) * Math.PI * 2 - Math.PI / 2, rr = k % 2 ? r * (0.68 + R() * 0.08) : r * (0.98 + R() * 0.12);
      pts.push([cx + rr * Math.cos(a) * 1.18, cy + rr * Math.sin(a)]); }
    const d = "M" + pts.map(p => p[0].toFixed(1) + " " + p[1].toFixed(1)).join(" L") + " Z";
    K.svg("path", { d, fill: L.black, transform: "translate(12 12)" }, g);
    K.svg("path", { d, fill: col(opt.fill || "yellow"), stroke: L.black, "stroke-width": 10, "stroke-linejoin": "miter" }, g);
    const t = K.comicText(text, cx, cy, { size: opt.size || r * 0.62, color: col(opt.color || "red"), stroke: 8 });
    return { g, t };
  };
  // comic capitals with a black outline (and a shadow when opt.shadow)
  K.comicText = (text, x, y, opt) => { opt = opt || {}; const s = opt.stroke == null ? 6 : opt.stroke;
    return K.text(text, x, y, { font: L.font, weight: 400, size: 80, color: L.white, ls: 0.02, lh: 1,
      tcss: `-webkit-text-stroke:${s}px ${L.black};paint-order:stroke fill;text-shadow:${s * 0.8}px ${s * 0.8}px 0 ${L.black};`, ...opt }); };
  // the narrator's caption: a yellow box with a black border, top left by default
  K.caption = function (text, x, y, opt) {
    opt = opt || {};
    return K.el(`<div style="background:${col(opt.bg || "yellow")};border:7px solid ${L.black};box-shadow:9px 9px 0 ${L.black};padding:10px 22px 6px;
      font:400 ${opt.size || 50}px/1.05 ${L.font};color:${L.black};letter-spacing:0.03em;white-space:nowrap">${text}</div>`, x, y, { anchor: "tl", ...opt });
  };
  // a speech balloon (white, black outline) with its tail toward (tx, ty)
  K.balloon = function (text, x, y, tx, ty, opt) {
    opt = opt || {};
    const t = K.comicText(text, x, y, { size: opt.size || 60, color: L.black, stroke: 0, tcss: "", ...opt });
    t.firstChild.style.webkitTextStroke = "0"; t.firstChild.style.textShadow = "none";
    const r = t.getBoundingClientRect(), rx = r.width / 2 + 54, ry = r.height / 2 + 40;
    const g = K.group(K.art, { pass: true });
    const a = Math.atan2(ty - y, tx - x), s = 0.3;
    const tail = `M${x + rx * 0.8 * Math.cos(a - s)} ${y + ry * 0.8 * Math.sin(a - s)} L${tx} ${ty} L${x + rx * 0.8 * Math.cos(a + s)} ${y + ry * 0.8 * Math.sin(a + s)} Z`;
    [["#000", 10], [L.white, 0]].forEach(([fill, off]) => {
      K.svg("ellipse", { cx: x + off, cy: y + off, rx, ry, fill: off ? L.black : L.white, stroke: L.black, "stroke-width": off ? 0 : 8 }, g);
      K.svg("path", { d: tail, fill: off ? L.black : L.white, stroke: L.black, "stroke-width": off ? 0 : 8, "stroke-linejoin": "round",
        transform: off ? `translate(${off} ${off})` : "" }, g);
    });
    K.svg("ellipse", { cx: x, cy: y, rx: rx - 4, ry: ry - 4, fill: L.white }, g);   // covers the tail's seam
    K.art.parentNode.appendChild(t);
    return { el: t, box: g };
  };
  // an icon in a thick black line on a colour disc
  K.badge = (svg, x, y, size, opt) => { opt = opt || {}; const g = K.group(K.art, opt);
    K.svg("circle", { cx: x + 8, cy: y + 8, r: size * 0.62, fill: L.black }, g);
    K.svg("circle", { cx: x, cy: y, r: size * 0.62, fill: col(opt.bg || "white"), stroke: L.black, "stroke-width": 8 }, g);
    K.icon(svg, x, y, size * 0.8, { layer: g, color: L.black, width: 2.4 }); return g; };

  // motion: a punch (overshoot and a little shake), a slam from the side, the balloon pops from its tail
  K.punch = (el, t, opt) => { opt = opt || {}; K.hide(el);
    K.tl.fromTo(el, { scale: opt.from || 2.2, rotation: opt.rot || -8, autoAlpha: 0, transformOrigin: "50% 50%" },
      { scale: 1, rotation: 0, autoAlpha: 1, duration: 0.32, ease: "back.out(2.4)", immediateRender: false }, t);
    K.tl.to(el, { x: "+=6", duration: 0.04, yoyo: true, repeat: 5, ease: "none" }, t + 0.32); };
  K.slam = (el, t, opt) => K.slide(el, t, (opt || {}).dx || -50, 0, { d: 0.25, ease: "back.out(2.2)" });   // short: it starts inside the panel
  K.speak = (b, t) => { K.pop(b.box, t, { from: 0.2, d: 0.3, ease: "back.out(2.2)" }); K.pop(b.el, t + 0.06, { from: 0.4, d: 0.25 }); };
})();
