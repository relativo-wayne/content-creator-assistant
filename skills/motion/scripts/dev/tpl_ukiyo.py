import sys; sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from starters import head, STYLES
BODY = """<!-- Fast template: a landmark printed as a woodblock view, with its facts as cartouches. BUILD[0]: the sky,
     the mountain (or the sea) and the title cartouche. Each fact after it lands on the next step:
     kind "height" marks the height beside the peak; kind "place" prints a small town on the horizon with a sight
     line to the peak; anything else is a cartouche with an optional icon on a round fan. scene: "mountain" | "sea". -->
<script id="props" type="application/json">
{"title": "Mt. Fuji", "scene": "mountain",
 "facts": [{"text": "3,776 m", "kind": "height"}, {"text": "Tokyo", "kind": "place"}]}
</script>
<script>
  const WORDS = {{WORDS}};
  const BUILD = {{BUILD}};
  const DURATION = {{DUR}};
  const P = JSON.parse(document.getElementById("props").textContent);
  K.init("{{ID}}", WORDS, BUILD, DURATION);
  K.ready(() => {
  K.washi();
  const L = K.look, t0 = K.when(0);
  const sky = K.bokashi(31, 31, K.W - 62, 300, L.indigo);
  K.pull(sky, t0, { dir: "down", d: 0.6 });
  const cx = 560, base = 600;
  const m = K.mountain(cx, base, 820, 400, { word: K.step(0).i });
  K.press(m, t0 + 0.15);
  const sea = K.waves(31, base - 6, K.W - 62, K.H - 31 - base + 6);
  K.pull(sea, t0 + 0.35, { dir: "right", d: 0.7 });
  const mist = K.mist(cx - 40, base - 120, 640, 46);
  K.press(mist, t0 + 0.5);
  const title = K.cartouche(P.title, 250, 110, { vertical: P.title.length <= 4, size: 46, word: K.step(0).i });
  K.press(title, t0 + 0.3);
  const seal = K.seal(P.seal || "印", 250 + title.getBoundingClientRect().width / 2 + 34, 118);
  K.press(seal, t0 + 0.6);
  P.facts.forEach((f, k) => {
    const s = K.step(k + 1), t = K.at(s.i);
    if (f.kind === "height") {
      const x = cx + 240, top = m.peak[1];
      const g = K.group(K.print, { word: s.i });
      K.svg("path", { d: `M${x} ${base - 8} V${top} M${x - 16} ${top} H${x + 16} M${x - 16} ${base - 8} H${x + 16}`,
        stroke: L.vermilion, "stroke-width": 5, fill: "none" }, g);
      K.press(g, t);
      const c = K.cartouche(f.text, x + 150, top + 70, { fill: "#FFFFFF", size: 50 });
      K.press(c, t + 0.2);
    } else if (f.kind === "place") {
      const tx = 1080, tb = base - 12;
      const town = K.town(tx, tb, 190, { word: s.i });
      K.press(town, t);
      const sight = K.svg("path", { d: `M${tx - 60} ${tb - 64} L${m.peak[0] + 70} ${m.peak[1] + 60}`, stroke: L.sumi,
        "stroke-width": 3, "stroke-dasharray": "3 12", fill: "none", "stroke-linecap": "round" }, K.print);
      K.pull(sight, t + 0.3, { dir: "left", d: 0.6 });
      const c = K.cartouche(f.text, tx, tb - 150, { size: 44 });
      K.press(c, t + 0.25);
    } else {
      const y = 200 + k * 130, g = f.icon ? K.fan(f.icon, 1000, y, 52, { word: s.i }) : null;
      if (g) K.press(g, t);
      const c = K.cartouche(f.text, f.icon ? 1130 : 1060, y, { size: 40, word: g ? null : s.i });
      K.press(c, t + 0.15);
    }
  });
  K.end();
  });
</script>
</body>
</html>
"""
(STYLES / "ukiyo-e" / "templates" / "landmark.html").write_text(head("ukiyo-e") + BODY, encoding="utf-8")
print("ok")
