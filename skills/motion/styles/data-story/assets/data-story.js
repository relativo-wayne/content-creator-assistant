// Data story: one clear editorial chart. A takeaway headline, light gridlines, a single highlighted series in
// the accent (others grey), a line that draws on as the numbers are said, and call-outs on the points that
// matter. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "data-story", fonts: ["700 40px 'IBM Plex Sans'", "400 40px 'IBM Plex Sans'"] };
  K.look = { bg: "#FFFFFF", ink: "#1A1A1A", muted: "#80868B", grid: "#E8EAED", accent: "#E4572E", second: "#2E86AB",
             grey: "#B8BDC2", font: "'IBM Plex Sans', Arial, sans-serif" };
  const L = K.look;

  K.page = function () {
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: L.bg }, g);
    K.art = K.layer({ pass: false });
    return g;
  };
  // a round top for a scale: 0 .. a nice number above max
  K.nice = function (max) {
    const p = Math.pow(10, Math.floor(Math.log10(max))), m = max / p;
    return ([1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10].find(x => m <= x + 1e-9)) * p;
  };
  K.fmt = (v) => v >= 1e6 ? (v / 1e6).toFixed(v % 1e6 ? 1 : 0) + "M" : v >= 1e3 ? (v / 1e3).toFixed(v % 1e3 ? 1 : 0) + "K" : String(v);
  // a plot area: x0, y0, w, h in px; opt.min/max (values), opt.xs (labels along x), opt.ticks (y values to mark)
  K.frame = function (x0, y0, w, h, opt) {
    opt = opt || {};
    const min = opt.min || 0, max = opt.max || 100, n = (opt.xs || []).length || opt.n || 2;
    const F = { x0, y0, w, h, min, max, n, g: K.group(K.art, { pass: true }) };
    F.sx = (i) => x0 + (n > 1 ? i / (n - 1) : 0.5) * w;
    F.sy = (v) => y0 + h - (v - min) / (max - min) * h;
    const ticks = opt.ticks || [min, (min + max) / 2, max];
    F.ticks = ticks.map(v => {
      const y = F.sy(v);
      const ln = K.svg("line", { x1: x0, y1: y, x2: x0 + w, y2: y, stroke: v === min ? "#C9CDD1" : L.grid, "stroke-width": v === min ? 2.5 : 1.5 }, F.g);
      const lab = K.text((opt.fmt || K.fmt)(v), x0 - 18, y, { font: L.font, weight: 400, size: 24, color: L.muted, align: "right" });
      gsap.set(lab, { x: x0 - 18 - lab.getBoundingClientRect().width });
      return { ln, lab };
    });
    F.xl = (opt.xs || []).map((s, i) => s ? K.text(s, F.sx(i), y0 + h + 30, { font: L.font, weight: 400, size: 24, color: L.muted }) : null);
    return F;
  };
  K.showFrame = (F, t) => { K.fade(F.g, t, 0.4); F.ticks.forEach(k => K.fade(k.lab, t, 0.4)); F.xl.forEach(x => x && K.fade(x, t + 0.1, 0.4)); };

  // a line series, revealed left to right: K.reveal(s, i, t, d) shows it up to point i
  K.series = function (F, values, opt) {
    opt = opt || {};
    const g = K.group(K.art, opt), id = K.uid("clip");
    const cp = K.svg("clipPath", { id }, K.defs(K.art));
    const rect = K.svg("rect", { x: F.x0 - 20, y: F.y0 - 60, width: 0, height: F.h + 120 }, cp);
    g.setAttribute("clip-path", `url(#${id})`);
    const pts = values.map((v, i) => [F.sx(i), F.sy(v)]);
    if (opt.area) K.svg("path", { d: `M${pts[0][0]} ${F.y0 + F.h} L` + pts.map(p => p.join(" ")).join(" L") + ` L${pts[pts.length - 1][0]} ${F.y0 + F.h} Z`,
      fill: opt.color || L.accent, opacity: 0.1 }, g);
    K.svg("path", { d: "M" + pts.map(p => p.join(" ")).join(" L"), fill: "none", stroke: opt.color || L.accent,
      "stroke-width": opt.width || 6, "stroke-linejoin": "round", "stroke-linecap": "round" }, g);
    g.rect = rect; g.F = F; g.pts = pts; g.shown = 0;
    K.hide(g);
    return g;
  };
  K.reveal = function (s, i, t, d) {
    const to = s.pts[Math.min(i, s.pts.length - 1)][0] - s.F.x0 + 24;
    if (!s.started) { K.tl.set(s, { autoAlpha: 1 }, t); s.started = true; }
    K.tl.to(s.rect, { attr: { width: to }, duration: d || 0.8, ease: "power1.inOut" }, t);
  };
  // vertical bars at each x (grow from the baseline)
  K.bars = function (F, values, opt) {
    opt = opt || {};
    const bw = opt.w || Math.min(90, F.w / values.length * 0.6);
    return values.map((v, i) => {
      const hl = opt.highlight === i;
      const r = K.svg("rect", { x: F.sx(i) - bw / 2, y: F.sy(v), width: bw, height: F.y0 + F.h - F.sy(v),
        fill: hl ? L.accent : (opt.color || L.grey) }, K.group(K.art, {}));
      return r.parentNode;
    });
  };
  // a point with its value and a note: a dot, a short leader, the number in bold and the note under it
  K.callout = function (F, i, v, text, note, opt) {
    opt = opt || {};
    const x = F.sx(i), y = F.sy(v), up = opt.below ? 1 : -1, dx = opt.dx == null ? 0 : opt.dx;
    const g = K.group(K.art, { pass: true });
    K.svg("circle", { cx: x, cy: y, r: 10, fill: opt.color || L.accent, stroke: "#FFFFFF", "stroke-width": 4 }, g);
    K.svg("line", { x1: x, y1: y + up * 14, x2: x + dx, y2: y + up * 52, stroke: L.ink, "stroke-width": 2 }, g);
    const html = `<div style="text-align:center;white-space:nowrap"><div style="font:700 ${opt.size || 44}px/1 ${L.font};color:${L.ink}">${text}</div>`
      + (note ? `<div style="font:400 22px/1.3 ${L.font};color:${L.muted};margin-top:2px">${note}</div>` : "") + "</div>";
    const lab = K.el(html, 0, 0, { word: opt.word, ink: true });
    const r = lab.getBoundingClientRect();
    let lx = x + dx - r.width / 2;
    lx = Math.max(F.x0 - 40, Math.min(lx, K.W - 30 - r.width));
    gsap.set(lab, { x: lx, y: up < 0 ? y - 58 - r.height : y + 58 });
    return { g, lab };
  };
  K.showCallout = (c, t) => { K.pop(c.g, t, { d: 0.3, from: 0.2 }); K.rise(c.lab, t + 0.1, { dy: 12, d: 0.35 }); };
  // the takeaway: a bold title and a grey line under it, top-left
  K.headline = function (text, sub, opt) {
    opt = opt || {};
    const h = K.text(text, opt.x || 80, opt.y || 42, { font: L.font, weight: 700, size: opt.size || 46, color: L.ink, anchor: "tl", align: "left", word: opt.word });
    const s = sub ? K.text(sub, opt.x || 80, (opt.y || 42) + (opt.size || 46) + 12, { font: L.font, weight: 400, size: 26, color: L.muted, anchor: "tl", align: "left" }) : null;
    return { h, s };
  };
  K.source = (text) => K.text(text, 80, K.H - 34, { font: L.font, weight: 400, size: 18, color: L.muted, anchor: "tl", align: "left", pass: true });
})();
