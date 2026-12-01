// Tech keynote: a launch-event slide. Near-black stage, soft coloured glows behind, one huge number or claim in a
// clean geometric sans with a gradient fill, a small eyebrow line above it, quiet grey support text, glassy chips
// with icons. Things fade up out of a blur, numbers count, colour shimmers through the hero. Calm and expensive. Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "tech-keynote", fonts: ["800 60px Manrope", "500 60px Manrope"] };
  K.look = { bg: "#07080C", text: "#F5F7FA", muted: "#8B93A1", violet: "#8B5CF6", blue: "#3B82F6", cyan: "#22D3EE", pink: "#EC4899",
             green: "#34D399", orange: "#FB923C", font: "Manrope, 'Segoe UI', sans-serif" };
  const L = K.look, col = (c) => L[c] || c;
  const GRADS = { cool: [L.cyan, L.blue, L.violet], warm: [L.orange, L.pink, L.violet], green: [L.green, L.cyan, L.blue] };

  // the stage: black with two soft glows (opt.glow: "cool" | "warm" | "green") and a faint floor line
  K.dark = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: L.bg }, g);
    const defs = K.defs(g), c = GRADS[opt.glow || "cool"];
    [[0.28, 0.72, c[2], 0.5], [0.78, 0.3, c[0], 0.35]].forEach(([fx, fy, cc, a], k) => {
      const id = K.uid("glow"), rg = K.svg("radialGradient", { id }, defs);
      K.svg("stop", { offset: 0, "stop-color": cc, "stop-opacity": a }, rg); K.svg("stop", { offset: 1, "stop-color": cc, "stop-opacity": 0 }, rg);
      K.svg("ellipse", { cx: K.W * fx, cy: K.H * fy, rx: 560, ry: 380, fill: `url(#${id})` }, g);
    });
    K.grad = c;
    return g;
  };
  // the hero: huge text with the stage's gradient running through it
  K.hero = (text, x, y, opt) => { opt = opt || {}; const c = opt.colors || K.grad || GRADS.cool;
    return K.text(text, x, y, { font: L.font, weight: 800, size: 200, lh: 1, ls: -0.04, color: L.text,
      tcss: `background:linear-gradient(100deg,${c[0]},${c[1]} 30%,${c[2]} 50%,${c[1]} 70%,${c[0]});-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent;padding:0 0.04em;`, ...opt }); };
  K.eyebrow = (text, x, y, opt) => K.text(text.toUpperCase(), x, y, { font: L.font, weight: 800, size: 30, color: L.muted, ls: 0.22, ...(opt || {}) });
  K.sub = (text, x, y, opt) => K.text(text, x, y, { font: L.font, weight: 500, size: 46, color: L.text, ls: -0.01, ...(opt || {}) });
  // a glass chip: an icon and a few words in a pill with a hairline border
  K.chip = (svg, text, x, y, opt) => { opt = opt || {};
    const ic = svg ? svg.replace("<svg", `<svg width="34" height="34" stroke="${col(opt.color || "cyan")}" style="vertical-align:-7px;margin-right:12px"`) : "";
    return K.el(`<div style="display:inline-block;padding:14px 28px;border-radius:60px;background:rgba(255,255,255,0.06);border:1.5px solid rgba(255,255,255,0.16);
      font:600 34px/1 ${L.font};color:${L.text};white-space:nowrap;backdrop-filter:blur(8px)">${ic}${text}</div>`, x, y, opt); };

  // motion: up out of a blur, counting, and a shimmer through the hero
  K.blurIn = (el, t, opt) => { opt = opt || {}; K.hide(el); const y = gsap.getProperty(el, "y");
    K.tl.fromTo(el, { autoAlpha: 0, y: y + (opt.dy == null ? 24 : opt.dy), filter: "blur(18px)" },
      { autoAlpha: 1, y, filter: "blur(0px)", duration: opt.d || 0.8, ease: "power3.out", immediateRender: false }, t); };
  // a shimmer: the gradient inside the hero slides through once (no box of light over the dark stage)
  K.shimmer = (el, t, opt) => { const node = el.firstChild;
    gsap.set(node, { backgroundSize: "220% 100%", backgroundPosition: "0% 50%" });
    K.tl.to(node, { backgroundPosition: "100% 50%", duration: (opt || {}).d || 1.4, ease: "sine.inOut" }, t); };
})();
