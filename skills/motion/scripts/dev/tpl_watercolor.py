import sys; sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from starters import head, STYLES
BODY = """<!-- Fast template: 1-3 painted vignettes (places, things, moments), each a round wash with a pen drawing in it
     and a caption under it, on BUILD[k]. route (optional): a dotted pen path joins them as they arrive (a walk, a
     day's route). title (optional): a line written across the top on the step after the last vignette. colors:
     blue, sky, green, sienna, ochre, rose, grey. -->
<script id="props" type="application/json">
{"items": [{"icon": "train-front", "label": "the station", "color": "ochre"},
           {"icon": "waves", "label": "the river", "color": "sky"},
           {"icon": "coffee", "label": "matcha", "color": "green"}],
 "route": true, "title": "first morning in Kyoto"}
</script>
<script>
  const WORDS = {{WORDS}};
  const BUILD = {{BUILD}};
  const DURATION = {{DUR}};
  const P = JSON.parse(document.getElementById("props").textContent);
  K.init("{{ID}}", WORDS, BUILD, DURATION);
  K.ready(() => {
  K.sheet();
  const n = P.items.length, top = P.title ? 50 : 0;
  const xs = P.items.map((_, k) => n === 1 ? K.W / 2 : 230 + k * (K.W - 460) / (n - 1));
  const ys = P.items.map((_, k) => 300 + top + (n === 3 && k === 1 ? -30 : 0));
  const rx = n > 2 ? 170 : 200, ry = rx * 0.86;
  P.items.forEach((it, k) => {
    const t = K.when(k);
    if (P.route && k > 0) {
      const a = [xs[k - 1] + rx * 0.75, ys[k - 1] + 40], b = [xs[k] - rx * 0.75, ys[k] + 40];
      const path = K.penLine([a, [(a[0] + b[0]) / 2, Math.max(a[1], b[1]) + 60], b], { dots: true, seed: 30 + k, width: 4 });
      K.wipe(path, t - 0.05, { dir: "right", d: 0.5 });
    }
    const w = K.blob(xs[k], ys[k], rx, ry, it.color || "sky", { word: K.step(k).i, seed: 11 + 9 * k });
    K.bloom(w, t, { cx: 0.4, cy: 0.45 });
    const ic = K.penIcon(it.icon, xs[k], ys[k], rx * 0.95);
    K.draw(ic, t + 0.35, 0.9);
    const cap = K.caption(it.label, xs[k], ys[k] + ry + 52, { size: n > 2 ? 50 : 58 });
    K.inkIn(cap, t + 0.3);
  });
  if (P.title) {
    const k = Math.min(n, BUILD.length - 1), t = K.when(k) + (k === n - 1 ? 1.0 : 0);
    const ti = K.caption(P.title, K.W / 2, 92, { size: 64, weight: 400, word: k >= n ? K.step(k).i : null });
    K.inkIn(ti, t, 0.9);
  }
  K.end();
  });
</script>
</body>
</html>
"""
(STYLES / "watercolor" / "templates" / "vignettes.html").write_text(head("watercolor") + BODY, encoding="utf-8")
print("ok")
