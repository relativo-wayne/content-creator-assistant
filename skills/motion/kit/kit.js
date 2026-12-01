// The motion kit: timing, placement, drawing and texture helpers every animation style builds on.
// One paused GSAP timeline per clip; everything is placed in canvas pixels and is deterministic (seeded noise only),
// so any frame can be seeked and rendered on its own. A style adds its own materials on top (assets/<style>.js).
(function () {
  const K = {};
  const NS = "http://www.w3.org/2000/svg";
  K.NS = NS;

  // ---------------------------------------------------------------- set up and timing
  // opt.fonts: CSS font strings to load before building, e.g. ["700 60px Kalam"]
  K.init = function (id, words, build, dur, opt) {
    opt = opt || {};
    K.id = id; K.words = words; K.build = build; K.dur = dur;
    K.fonts = opt.fonts || (K.style && K.style.fonts) || [];   // a style file sets K.style
    K.root = document.getElementById("root");
    K.W = +K.root.dataset.width; K.H = +K.root.dataset.height;
    K.tl = gsap.timeline({ paused: true });
    K.n = 0;
    K.frames = [];
    return K;
  };
  // build once every font is in, so text measures true
  K.ready = (fn) => Promise.all(K.fonts.map(f => document.fonts.load(f))).then(fn, fn);
  // when word i lands, in clip seconds; a piece arrives 0.1 s before its word
  K.at = (i) => Math.max(0, (K.words[i] ? K.words[i].t : 0) - 0.1);
  // build step k (clamped), and its time
  K.step = (k) => K.build[Math.max(0, Math.min(k, K.build.length - 1))];
  K.when = (k) => K.at(K.step(k).i);
  // the last call of a clip: hold to the end, then register the finished timeline
  K.end = function () {
    K.tl.to({}, { duration: 0.01 }, K.dur - 0.01);
    window.__timelines = window.__timelines || {};
    window.__timelines[K.id] = K.tl;
    // state that is a function of time (typed text, a counter, a 3D scene) is set on every frame from the time
    if (K.onFrame || K.frames.length) {
      const f = () => { const t = K.tl.time(); if (K.onFrame) K.onFrame(t); K.frames.forEach(fn => fn(t)); };
      K.tl.eventCallback("onUpdate", f); f();
    }
    if (window.__hfForceTimelineRebind) window.__hfForceTimelineRebind();
  };
  K.uid = (p) => (p || "k") + (++K.n);
  // run fn(t) on every frame (t = clip seconds); for state that is a function of time
  K.frame = (fn) => K.frames.push(fn);

  // ---------------------------------------------------------------- seeded noise
  K.rand = function (seed) {
    let a = (seed >>> 0) || 1;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  };

  // ---------------------------------------------------------------- placement
  function tag(d, opt) {
    if (opt.word != null) d.setAttribute("data-word", opt.word);
    if (opt.id) d.setAttribute("data-id", opt.id);
    if (opt.ink) d.setAttribute("data-ink", "");
    if (opt.pass) d.setAttribute("data-pass", "");
    if (opt.ground) d.setAttribute("data-ground", "");
  }
  K.tag = tag;
  // an absolutely placed element; (x, y) is its centre (opt.anchor "tl" places its top-left there)
  K.el = function (html, x, y, opt) {
    opt = opt || {};
    const d = document.createElement("div");
    d.style.cssText = "position:absolute;left:0;top:0;" + (opt.css || "");
    d.innerHTML = html;
    tag(d, opt);
    (opt.parent || K.root).appendChild(d);
    const r = d.getBoundingClientRect();
    if (opt.anchor === "tl") gsap.set(d, { x: x, y: y });
    else gsap.set(d, { x: x - r.width / 2, y: y - r.height / 2 });
    return d;
  };
  // text: opt.font (CSS family), weight, size, color, align, maxW (wraps), lh, ls (letter spacing), css
  K.text = function (text, x, y, opt) {
    opt = opt || {};
    const size = opt.size || 56;
    const wrap = opt.maxW ? `width:${opt.maxW}px;white-space:normal` : "white-space:nowrap";
    return K.el(`<div style="font:${opt.weight || 700} ${size}px/${opt.lh || 1.05} ${opt.font || "sans-serif"};color:${opt.color || "#111"};
      text-align:${opt.align || "center"};letter-spacing:${opt.ls || 0}em;${wrap};${opt.tcss || ""}">${text}</div>`, x, y, opt);
  };
  // a full-canvas SVG layer (opt.under puts it below everything drawn so far)
  K.layer = function (opt) {
    opt = opt || {};
    const s = document.createElementNS(NS, "svg");
    s.setAttribute("width", K.W); s.setAttribute("height", K.H);
    s.setAttribute("viewBox", `0 0 ${K.W} ${K.H}`);
    s.style.cssText = "position:absolute;left:0;top:0;overflow:visible;" + (opt.css || "");
    tag(s, { pass: opt.pass !== false, ground: opt.ground });
    (opt.under ? K.root.prepend(s) : (opt.parent || K.root).appendChild(s));
    return s;
  };
  // an SVG element: K.svg("path", {d: ..., fill: ...}, parent)
  K.svg = function (name, attrs, parent) {
    const e = document.createElementNS(NS, name);
    for (const k in attrs || {}) if (attrs[k] != null) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  };
  // a group in a layer, tagged like an element (word, id, ink) so the checks can see it
  K.group = function (layer, opt) {
    opt = opt || {};
    const g = K.svg("g", {}, layer);
    tag(g, opt);
    return g;
  };
  K.defs = function (layer) {
    return layer.querySelector("defs") || layer.insertBefore(K.svg("defs"), layer.firstChild);
  };

  // ---------------------------------------------------------------- hand-drawn geometry
  // a wobbly path through points: amp is the hand's wobble in px, seed keeps it the same every frame
  K.wobble = function (pts, amp, seed, closed) {
    const r = K.rand(seed || 7), out = [];
    const jitter = () => (r() - 0.5) * 2 * (amp || 2);
    for (let k = 0; k < pts.length - (closed ? 0 : 1); k++) {
      const a = pts[k], b = pts[(k + 1) % pts.length];
      const L = Math.hypot(b[0] - a[0], b[1] - a[1]), n = Math.max(2, Math.round(L / 40));
      for (let j = 0; j < n; j++) {
        const f = j / n;
        out.push([a[0] + (b[0] - a[0]) * f + (j ? jitter() : 0), a[1] + (b[1] - a[1]) * f + (j ? jitter() : 0)]);
      }
    }
    if (!closed) out.push(pts[pts.length - 1]);
    return K.smooth(out, closed);
  };
  // a smooth path (Catmull-Rom as cubic Béziers) through points
  K.smooth = function (p, closed) {
    if (p.length < 3) return "M" + p.map(q => q.join(" ")).join(" L");
    const P = (i) => closed ? p[(i + p.length) % p.length] : p[Math.max(0, Math.min(p.length - 1, i))];
    let d = `M${p[0][0].toFixed(1)} ${p[0][1].toFixed(1)}`;
    const n = closed ? p.length : p.length - 1;
    for (let i = 0; i < n; i++) {
      const p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2);
      const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
      const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
      d += ` C${c1[0].toFixed(1)} ${c1[1].toFixed(1)} ${c2[0].toFixed(1)} ${c2[1].toFixed(1)} ${p2[0].toFixed(1)} ${p2[1].toFixed(1)}`;
    }
    return d + (closed ? " Z" : "");
  };
  K.ellipsePts = function (cx, cy, rx, ry, n, start) {
    const out = [];
    for (let k = 0; k < n; k++) {
      const a = (start || 0) + k / n * Math.PI * 2;
      out.push([cx + Math.cos(a) * rx, cy + Math.sin(a) * ry]);
    }
    return out;
  };
  K.rectPts = (x, y, w, h) => [[x, y], [x + w, y], [x + w, y + h], [x, y + h]];
  // an isometric point: (gx, gy) on the ground grid, z up; origin (ox, oy), u = one grid unit in px
  K.iso = (gx, gy, z, ox, oy, u) => [ox + (gx - gy) * u * 0.866, oy + (gx + gy) * u * 0.5 - (z || 0) * u];

  // ---------------------------------------------------------------- icons
  // a Lucide icon (24x24 stroke SVG string, from `motion.py icon <name>`) as a group of paths in a layer,
  // centred on (x, y) at size px, so each stroke can be drawn on
  K.icon = function (svgText, x, y, size, opt) {
    opt = opt || {};
    const holder = document.createElement("div");
    holder.innerHTML = svgText || "";
    const src = holder.querySelector("svg");
    const layer = opt.layer || K.layer();
    // the returned group is plain, so a tween may scale or move it; the scale to size lives on the group inside
    const outer = K.group(layer, opt), g = K.svg("g", {}, outer);
    const s = size / 24;
    g.setAttribute("transform", `translate(${x - size / 2} ${y - size / 2}) scale(${s})`);
    g.setAttribute("fill", "none");
    g.setAttribute("stroke", opt.color || "#111");
    g.setAttribute("stroke-width", opt.width || 2);   // in icon units: 2 at size 120 is a 10 px line
    g.setAttribute("stroke-linecap", "round");
    g.setAttribute("stroke-linejoin", "round");
    if (src) Array.from(src.children).forEach(c => g.appendChild(c.cloneNode(true)));
    g.querySelectorAll("*").forEach(c => c.removeAttribute("stroke"));
    return outer;
  };

  // ---------------------------------------------------------------- textures (SVG filters)
  // paper grain: a fine noise that darkens the ground a little (multiply)
  K.paper = function (layer, color, opt) {
    opt = opt || {};
    const defs = K.defs(layer), id = K.uid("paper");
    const f = K.svg("filter", { id, x: 0, y: 0, width: "100%", height: "100%" }, defs);
    K.svg("feTurbulence", { type: "fractalNoise", baseFrequency: opt.freq || 0.9, numOctaves: 3, seed: opt.seed || 3, result: "n" }, f);
    K.svg("feColorMatrix", { in: "n", type: "matrix", values: `0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 ${opt.amount || 0.09} 0`, result: "g" }, f);
    K.svg("feComposite", { in: "g", in2: "SourceGraphic", operator: "over" }, f);
    const r = K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: color, filter: `url(#${id})` }, layer);
    return r;
  };
  // rough edges: displaces a shape's outline with noise (watercolour, print, paper cut)
  K.roughFilter = function (layer, scale, freq, seed) {
    const defs = K.defs(layer), id = K.uid("rough");
    const f = K.svg("filter", { id, x: "-10%", y: "-10%", width: "120%", height: "120%" }, defs);
    K.svg("feTurbulence", { type: "fractalNoise", baseFrequency: freq || 0.03, numOctaves: 3, seed: seed || 5, result: "n" }, f);
    K.svg("feDisplacementMap", { in: "SourceGraphic", in2: "n", scale: scale || 12, xChannelSelector: "R", yChannelSelector: "G" }, f);
    return `url(#${id})`;
  };
  // a halftone dot pattern fill (print styles): dot colour, cell size in px, dot radius
  K.halftone = function (layer, color, cell, r, angle) {
    const defs = K.defs(layer), id = K.uid("dots");
    const p = K.svg("pattern", { id, width: cell, height: cell, patternUnits: "userSpaceOnUse",
      patternTransform: `rotate(${angle == null ? 45 : angle})` }, defs);
    K.svg("circle", { cx: cell / 2, cy: cell / 2, r: r, fill: color }, p);
    return `url(#${id})`;
  };
  // a linear gradient (bokashi in prints, skies): stops [[0, "#..."], [1, "#..."]], vertical by default
  K.gradient = function (layer, stops, horizontal) {
    const defs = K.defs(layer), id = K.uid("grad");
    const g = K.svg("linearGradient", { id, x1: 0, y1: 0, x2: horizontal ? 1 : 0, y2: horizontal ? 0 : 1 }, defs);
    stops.forEach(s => K.svg("stop", { offset: s[0], "stop-color": s[1], "stop-opacity": s[2] == null ? 1 : s[2] }, g));
    return `url(#${id})`;
  };

  // ---------------------------------------------------------------- motion
  // every arrival starts hidden, so a seek to before its word shows nothing
  const hide = (el) => gsap.set(el, { autoAlpha: 0 });
  K.hide = hide;
  K.pop = (el, t, opt) => { opt = opt || {}; hide(el); K.tl.fromTo(el, { scale: opt.from || 0.3, autoAlpha: 0, transformOrigin: opt.origin || "50% 50%" },
    { scale: 1, autoAlpha: 1, duration: opt.d || 0.45, ease: opt.ease || "back.out(1.6)", immediateRender: false }, t); };
  K.fade = (el, t, d) => { hide(el); K.tl.fromTo(el, { autoAlpha: 0 }, { autoAlpha: 1, duration: d || 0.4, ease: "none", immediateRender: false }, t); };
  K.rise = (el, t, opt) => { opt = opt || {}; hide(el); const y = gsap.getProperty(el, "y");
    K.tl.fromTo(el, { y: y + (opt.dy || 30), autoAlpha: 0 }, { y: y, autoAlpha: 1, duration: opt.d || 0.5, ease: opt.ease || "power2.out", immediateRender: false }, t); };
  K.slide = (el, t, dx, dy, opt) => { opt = opt || {}; hide(el); const x = gsap.getProperty(el, "x"), y = gsap.getProperty(el, "y");
    K.tl.fromTo(el, { x: x + (dx || 0), y: y + (dy || 0), autoAlpha: 0 }, { x, y, autoAlpha: 1, duration: opt.d || 0.5, ease: opt.ease || "power3.out", immediateRender: false }, t); };
  // grow from an edge: axis "y" from the bottom (bars), "x" from the left
  K.grow = (el, t, opt) => { opt = opt || {}; hide(el); const ax = opt.axis === "x" ? "scaleX" : "scaleY";
    gsap.set(el, { transformOrigin: opt.origin || (ax === "scaleX" ? "0% 50%" : "50% 100%") });
    K.tl.fromTo(el, { [ax]: 0.02, autoAlpha: 0 }, { [ax]: 1, autoAlpha: 1, duration: opt.d || 0.9, ease: opt.ease || "power2.out", immediateRender: false }, t); };
  // reveal through a moving edge (a squeegee pull, a wipe): dir "right" | "left" | "down" | "up"
  K.wipe = (el, t, opt) => { opt = opt || {}; hide(el);
    // every value carries %: GSAP tweens the numbers in order with the end value's units, and a bare 0 in the end
    // value would make the frames in between invalid CSS (the element then stays clipped until the end)
    const from = { right: "inset(0% 100% 0% 0%)", left: "inset(0% 0% 0% 100%)", down: "inset(0% 0% 100% 0%)", up: "inset(100% 0% 0% 0%)" }[opt.dir || "right"];
    K.tl.fromTo(el, { clipPath: from, autoAlpha: 1 }, { clipPath: "inset(0% 0% 0% 0%)", autoAlpha: 1, duration: opt.d || 0.6, ease: opt.ease || "power2.inOut", immediateRender: false }, t);
    K.tl.set(el, { autoAlpha: 1 }, t); };
  // text that writes itself letter by letter (stepped, like a hand or a keyboard)
  K.type = (el, t, opt) => { opt = opt || {}; const node = el.querySelector("div") || el, full = node.textContent;
    node.setAttribute("data-full", full); node.setAttribute("data-id", full);   // one text while it types, for the reading check
    hide(el); K.tl.set(el, { autoAlpha: 1 }, t);
    const o = { n: 0 }, cps = opt.cps || 22;
    K.tl.fromTo(o, { n: 0 }, { n: full.length, duration: full.length / cps, ease: "none", immediateRender: false,
      onUpdate: () => { node.textContent = full.slice(0, Math.round(o.n)); } }, t);
    K.tl.call(() => { node.textContent = full; }, null, t + full.length / cps); };
  // a stroke that draws itself between t and t + d (paths, lines, circles, polylines; a group draws its children in turn)
  K.draw = function (el, t, d, opt) {
    opt = opt || {};
    const parts = el.tagName && el.tagName.toLowerCase() === "g" ? Array.from(el.querySelectorAll("path,line,circle,rect,polyline,polygon,ellipse")) : [el];
    hide(el); K.tl.set(el, { autoAlpha: 1 }, t);
    const lens = parts.map(p => { try { return p.getTotalLength(); } catch (e) { return 100; } });
    const total = lens.reduce((a, b) => a + b, 0) || 1;
    let at = t;
    parts.forEach((p, k) => {
      const L = lens[k] + 1, share = opt.even ? d / parts.length : d * lens[k] / total;
      gsap.set(p, { strokeDasharray: `${L} ${L}`, strokeDashoffset: L });
      K.tl.fromTo(p, { strokeDashoffset: L }, { strokeDashoffset: 0, duration: Math.max(0.05, share), ease: opt.ease || "sine.inOut", immediateRender: false }, at);
      if (opt.each) opt.each(p, at, share);   // e.g. a pen riding each stroke as it is drawn
      at += share;
    });
    return at;
  };
  // a number that counts to its value (one text while it counts, for the reading check)
  K.count = function (el, to, t, opt) {
    opt = opt || {};
    const node = el.querySelector("[data-n]") || el.querySelector("div") || el, o = { v: opt.from || 0 };
    node.setAttribute("data-id", "count-" + K.uid(""));
    const fmt = (v) => (opt.prefix || "") + v.toFixed(opt.decimals || 0).replace(/\B(?=(\d{3})+(?!\d))/g, ",") + (opt.suffix || "");
    node.textContent = fmt(o.v);
    K.tl.to(o, { v: to, duration: opt.d || 1.0, ease: "power1.out", onUpdate: () => { node.textContent = fmt(o.v); } }, t);
    K.tl.call(() => { node.textContent = fmt(to); }, null, t + (opt.d || 1.0));
  };
  // an element that rides a path (a train on its line, a coin along an arrow) between t and t + d
  K.follow = function (el, path, t, d, opt) {
    opt = opt || {};
    const L = path.getTotalLength(), o = { f: 0 };
    const place = () => { const p = path.getPointAtLength(L * o.f); const r = el.getBoundingClientRect();
      gsap.set(el, { x: p.x - (opt.w || r.width) / 2, y: p.y - (opt.h || r.height) / 2 }); };
    place();
    K.tl.fromTo(o, { f: 0 }, { f: 1, duration: d, ease: opt.ease || "sine.inOut", onUpdate: place, immediateRender: false }, t);
  };
  // a small idle after the last piece lands (at most a couple of px), so the hold is not a frozen frame
  K.idle = (el, t, opt) => { opt = opt || {}; const y = gsap.getProperty(el, "y");
    K.tl.to(el, { y: y - (opt.amp || 2), duration: opt.d || 1.2, ease: "sine.inOut", yoyo: true, repeat: Math.max(1, Math.floor((K.dur - t) / (opt.d || 1.2)) - 1) }, t); };

  window.K = K;
})();
