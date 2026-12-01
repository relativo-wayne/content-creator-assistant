// Halftone dossier: an investigation file on a dark desk. A manila folder, a typed sheet with a file number,
// lines typed out on a typewriter, black redaction bars, a grainy halftone photo clipped to the page, red pen
// circles and a rubber stamp slammed at the end. For exposés, scandals, "what they don't tell you". Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "dossier", fonts: ["700 60px 'Courier Prime'", "400 60px 'Courier Prime'"] };
  K.look = { desk: "#2A2622", folder: "#D9B77A", folder2: "#C9A462", sheet: "#F3EEE2", ink: "#1E1C1A", red: "#C0392B", stamp: "#B3261E",
             font: "'Courier Prime', 'Courier New', monospace" };
  const L = K.look, col = (c) => L[c] || c;

  // the desk and the open folder; returns the sheet's box {x, y, w, h} (everything goes on it)
  K.desk = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.paper(g, L.desk, { freq: 0.5, amount: 0.25, seed: 14 });
    const fx = 70, fy = 40, fw = K.W - 140, fh = K.H - 60;
    K.svg("path", { d: `M${fx} ${fy + 30} L${fx + 240} ${fy + 30} L${fx + 270} ${fy} L${fx + 520} ${fy} L${fx + 550} ${fy + 30} L${fx + fw} ${fy + 30} L${fx + fw} ${fy + fh} L${fx} ${fy + fh} Z`,
      fill: L.folder2 }, g);
    K.svg("rect", { x: fx, y: fy + 44, width: fw, height: fh - 44, fill: L.folder }, g);
    const sx = fx + 40, sy = fy + 64, sw = fw - 80, sh = fh - 84;
    K.svg("rect", { x: sx + 6, y: sy + 8, width: sw, height: sh, fill: "#000", opacity: 0.25 }, g);
    K.svg("rect", { x: sx, y: sy, width: sw, height: sh, fill: L.sheet }, g);
    K.desk.box = { x: sx, y: sy, w: sw, h: sh };
    K.marks = K.layer({ pass: false });
    return K.desk.box;
  };
  // a typed line (Courier) at (x, y) top-left; opt.size, weight, color, maxW
  K.typed = (text, x, y, opt) => K.text(text, x, y, { font: L.font, weight: 400, size: 40, color: L.ink, align: "left", anchor: "tl", lh: 1.25, ...(opt || {}) });
  // a black redaction bar over w × h at (x, y)
  K.redact = (x, y, w, h, opt) => K.el(`<div style="width:${w}px;height:${h}px;background:${L.ink};transform:rotate(-0.4deg)"></div>`, x, y, { anchor: "tl", ...(opt || {}) });
  // a halftone "photo": a grey box with a dot screen and a subject drawn from an icon, clipped with a paperclip
  K.photo = function (svg, x, y, w, h, opt) {
    opt = opt || {};
    const g = K.group(K.marks, opt);
    const dots = K.halftone(K.marks, "#3a3733", 7, 2.3, 45);
    K.svg("rect", { x: x + 5, y: y + 6, width: w, height: h, fill: "#000", opacity: 0.25 }, g);
    K.svg("rect", { x, y, width: w, height: h, fill: "#BDB6A8", stroke: "#FFFFFF", "stroke-width": 10 }, g);
    K.svg("rect", { x: x + 5, y: y + 5, width: w - 10, height: h - 10, fill: dots }, g);
    if (svg) K.icon(svg, x + w / 2, y + h / 2 + 6, Math.min(w, h) * 0.62, { layer: g, color: "#1E1C1A", width: 2.6 });
    // the paperclip
    K.svg("path", { d: `M${x + w * 0.62} ${y + 30} L${x + w * 0.62} ${y - 26} Q${x + w * 0.62} ${y - 40} ${x + w * 0.7} ${y - 40} Q${x + w * 0.78} ${y - 40} ${x + w * 0.78} ${y - 26} L${x + w * 0.78} ${y + 40}
      Q${x + w * 0.78} ${y + 52} ${x + w * 0.71} ${y + 52} Q${x + w * 0.66} ${y + 52} ${x + w * 0.66} ${y + 40} L${x + w * 0.66} ${y - 10}`, fill: "none", stroke: "#8E9196", "stroke-width": 5, "stroke-linecap": "round" }, g);
    return g;
  };
  // a red pen circle round a box (x, y, w, h)
  K.penCircle = (x, y, w, h, opt) => { opt = opt || {}; const g = K.group(K.marks, opt);
    const pts = K.ellipsePts(x + w / 2, y + h / 2, w / 2 + 26, h / 2 + 18, 28, -2.2); pts.push(...K.ellipsePts(x + w / 2, y + h / 2, w / 2 + 30, h / 2 + 22, 6, -2.2).slice(0, 4));
    K.svg("path", { d: K.smooth(pts), fill: "none", stroke: L.red, "stroke-width": 5, "stroke-linecap": "round" }, g); return g; };
  // a rubber stamp: a red box of capitals, a little rotated, with worn ink
  K.stamp = function (text, x, y, opt) {
    opt = opt || {};
    const el = K.el(`<div style="border:7px solid ${L.stamp};border-radius:6px;padding:8px 22px 4px;color:${L.stamp};font:700 ${opt.size || 64}px/1 ${L.font};
      letter-spacing:0.08em;white-space:nowrap;transform:rotate(${opt.rot == null ? -8 : opt.rot}deg);mix-blend-mode:multiply;
      -webkit-mask-image:radial-gradient(circle at 30% 40%, #000 55%, rgba(0,0,0,0.55) 75%, #000 90%)">${text}</div>`, x, y, opt);
    return el;
  };

  // motion: typing (K.type), bars wiped across, the photo dropped on, pen circles drawn, the stamp slammed
  K.typeOut = (el, t, opt) => K.type(el, t, { cps: 28, ...(opt || {}) });
  K.bar = (el, t) => K.wipe(el, t, { dir: "right", d: 0.35, ease: "power1.in" });
  K.drop = (el, t) => { K.hide(el); K.tl.fromTo(el, { autoAlpha: 0, rotation: 6, y: -40, transformOrigin: "50% 50%" },
    { autoAlpha: 1, rotation: -2, y: 0, duration: 0.45, ease: "power3.out", immediateRender: false }, t); };
  K.slam = (el, t) => { K.hide(el); K.tl.fromTo(el, { autoAlpha: 0, scale: 2.4 }, { autoAlpha: 1, scale: 1, duration: 0.16, ease: "power4.in", immediateRender: false }, t);
    const x = gsap.getProperty(el, "x");
    K.tl.to(el, { x: x + 5, duration: 0.04, yoyo: true, repeat: 3, ease: "none" }, t + 0.16); };
})();
