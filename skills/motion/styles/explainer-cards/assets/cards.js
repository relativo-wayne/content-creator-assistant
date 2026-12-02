// Explainer cards: small drawing and timing helpers shared by this style's templates and bespoke clips.
// Everything is placed in canvas pixels and animated on one paused GSAP timeline (deterministic, seekable).
(function () {
  const C = {};
  C.look = { ink: "#171614", muted: "#6B6862", paper: "#FDF8EC", grey: "#E9E4DA", accent: "#F15A22",
             ok: "#3DDC84", stop: "#FF3040", font: "'TikTok Sans', sans-serif" };

  C.init = function (id, words, build, dur) {
    C.id = id; C.words = words; C.build = build; C.dur = dur;
    C.root = document.getElementById("root");
    C.W = +C.root.dataset.width; C.H = +C.root.dataset.height;
    C.tl = gsap.timeline({ paused: true });
    return C;
  };
  // build once the font is in, so every label measures true; the timeline is registered at once
  C.ready = (fn) => document.fonts.load("800 60px 'TikTok Sans'").then(fn, fn);
  // when word i lands (clip seconds); a piece arrives 0.1 s before its word
  C.at = (i) => Math.max(0, (C.words[i] ? C.words[i].t : 0) - 0.1);
  // the last call of a clip: holds to the end, then registers the finished timeline (after the font-ready build)
  C.end = () => {
    C.tl.to({}, { duration: 0.01 }, C.dur - 0.01);
    window.__timelines = window.__timelines || {};
    window.__timelines[C.id] = C.tl;
    if (window.__hfForceTimelineRebind) window.__hfForceTimelineRebind();
  };

  // an absolutely placed element; (x, y) is its centre
  C.el = function (html, x, y, opt) {
    opt = opt || {};
    const d = document.createElement("div");
    d.style.cssText = "position:absolute;left:0;top:0;" + (opt.css || "");
    d.innerHTML = html;
    if (opt.word != null) d.setAttribute("data-word", opt.word);
    if (opt.id) d.setAttribute("data-id", opt.id);
    if (opt.ink) d.setAttribute("data-ink", "");
    if (opt.pass) d.setAttribute("data-pass", "");
    (opt.parent || C.root).appendChild(d);
    const r = d.getBoundingClientRect();
    gsap.set(d, { x: x - r.width / 2, y: y - r.height / 2 });
    return d;
  };
  C.label = function (text, x, y, opt) {
    opt = opt || {};
    const size = opt.size || 60;
    return C.el(`<div style="font:800 ${size}px/1.05 ${C.look.font};color:${opt.color || C.look.ink};text-align:center;white-space:nowrap">${text}</div>`,
      x, y, opt);
  };
  // a Lucide icon (24x24 stroke SVG) inside a white circle with an ink outline
  C.badge = function (svg, x, y, opt) {
    opt = opt || {};
    const r = opt.r || 90, fill = opt.fill || "#FFFFFF", color = opt.color || C.look.ink;
    const iz = Math.round(r * 1.15);
    const inner = (svg || "").replace(/width="\d+"/, `width="${iz}"`).replace(/height="\d+"/, `height="${iz}"`)
      .replace(/stroke="currentColor"/g, `stroke="${color}"`).replace(/stroke-width="[\d.]+"/, 'stroke-width="2.2"');
    return C.el(`<div style="width:${2 * r}px;height:${2 * r}px;border-radius:50%;background:${fill};border:6px solid ${C.look.ink};
      display:flex;align-items:center;justify-content:center;filter:drop-shadow(0 12px 16px rgba(60,45,20,.16))">${inner}</div>`,
      x, y, { ...opt, ink: true });
  };
  // a rounded pill: icon on the left, text on the right
  C.pill = function (svg, text, x, y, w, opt) {
    opt = opt || {};
    const h = opt.h || 120, size = opt.size || 56;
    const icon = svg ? (svg.replace(/width="\d+"/, 'width="64"').replace(/height="\d+"/, 'height="64"')
      .replace(/stroke="currentColor"/g, `stroke="${opt.iconColor || C.look.ink}"`)) : "";
    return C.el(`<div style="width:${w}px;height:${h}px;border-radius:28px;background:${opt.fill || "#FFFFFF"};border:6px solid ${opt.edge || C.look.ink};
      display:flex;align-items:center;gap:28px;padding:0 36px;filter:drop-shadow(0 12px 16px rgba(60,45,20,.16))">
      ${icon}<div style="font:800 ${size}px/1.05 ${C.look.font};color:${C.look.ink};white-space:nowrap">${text}</div></div>`,
      x, y, { ...opt, ink: true });
  };
  C.bar = function (x, bottom, w, h, opt) {
    opt = opt || {};
    const d = C.el(`<div style="width:${w}px;height:${h}px;border-radius:24px;background:${opt.fill || "#FFFFFF"};border:6px solid ${C.look.ink};
      filter:drop-shadow(0 12px 16px rgba(60,45,20,.16))"></div>`, x, bottom - h / 2, { ...opt, ink: true });
    gsap.set(d, { transformOrigin: "50% 100%" });
    return d;
  };

  // motion
  // every arrival starts hidden, so a seek to before its word shows nothing
  C.pop = (el, t) => gsap.set(el, { autoAlpha: 0 }) && C.tl.fromTo(el, { scale: 0.3, autoAlpha: 0 }, { scale: 1, autoAlpha: 1, duration: 0.45, ease: "back.out(1.6)", immediateRender: false }, t);
  C.rise = (el, t) => { gsap.set(el, { autoAlpha: 0 }); const y = gsap.getProperty(el, "y"); C.tl.fromTo(el, { y: y + 30, autoAlpha: 0 }, { y: y, autoAlpha: 1, duration: 0.5, ease: "power2.out", immediateRender: false }, t); };
  C.grow = (el, t, d) => gsap.set(el, { autoAlpha: 0 }) && C.tl.fromTo(el, { scaleY: 0.05, autoAlpha: 0 }, { scaleY: 1, autoAlpha: 1, duration: d || 1.0, ease: "power2.out", immediateRender: false }, t);
  C.hide = (els) => gsap.set(els, { autoAlpha: 0 });
  // a number that counts to its value on its word
  C.count = function (el, to, t, opt) {
    opt = opt || {};
    const node = el.querySelector("[data-n]") || el, o = { v: opt.from || 0 };
    node.setAttribute("data-id", "count-" + (C.counts = (C.counts || 0) + 1));   // one text while it counts
    const fmt = (v) => (opt.prefix || "") + v.toFixed(opt.decimals || 0).replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (opt.suffix || "");
    node.textContent = fmt(o.v);
    C.tl.to(o, { v: to, duration: opt.dur || 1.0, ease: "power1.out", onUpdate: () => { node.textContent = fmt(o.v); } }, t);
    C.tl.call(() => { node.textContent = fmt(to); }, null, t + (opt.dur || 1.0));
  };
  // an SVG path that draws itself between t and t + d
  C.line = function (pts, opt) {
    opt = opt || {};
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("width", C.W); svg.setAttribute("height", C.H);
    svg.style.cssText = "position:absolute;left:0;top:0;overflow:visible";
    svg.setAttribute("data-pass", "");
    const p = document.createElementNS(ns, "path");
    p.setAttribute("d", "M" + pts.map(q => q.join(" ")).join(" L"));
    p.setAttribute("fill", "none");
    p.setAttribute("stroke", opt.color || C.look.ink);
    p.setAttribute("stroke-width", opt.width || 14);
    p.setAttribute("stroke-linecap", "round");
    if (opt.dots) p.setAttribute("stroke-dasharray", "0.1 30");
    svg.appendChild(p);
    (opt.under ? C.root.prepend(svg) : C.root.appendChild(svg));
    return { svg, p };
  };
  C.draw = function (line, t, d) {
    const L = line.p.getTotalLength();
    const mask = line.p.cloneNode();
    // draw through a clip: the dashed look of the path stays while it grows
    const ns = "http://www.w3.org/2000/svg", id = "m" + (C.masks = (C.masks || 0) + 1);
    const m = document.createElementNS(ns, "mask"); m.setAttribute("id", id);
    m.setAttribute("maskUnits", "userSpaceOnUse");
    mask.setAttribute("stroke", "#FFFFFF"); mask.removeAttribute("stroke-dasharray");
    mask.setAttribute("stroke-width", (+line.p.getAttribute("stroke-width") || 14) + 30);
    m.appendChild(mask); line.svg.prepend(m);
    line.p.setAttribute("mask", `url(#${id})`);
    mask.style.strokeDasharray = L + " " + (2 * L);
    C.tl.fromTo(mask, { strokeDashoffset: L }, { strokeDashoffset: 0, duration: d, ease: "sine.inOut", immediateRender: false }, t);
    gsap.set(mask, { strokeDashoffset: L });
  };
  window.Cards = C;
})();
