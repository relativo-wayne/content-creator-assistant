import sys; sys.path.insert(0, __file__.rsplit("\\", 1)[0].rsplit("/", 1)[0])
from starters import head, STYLES
BODY = """<!-- Fast template: a travel poster for one place. BUILD[0]: the scene panel (pulled plate by plate) and the
     title; each fact (an icon name and a few words) is stamped on the next step. scene: "mountains" | "sea" |
     "city". sub (optional): a line under the title, in coral. -->
<script id="props" type="application/json">
{"title": "HOKKAIDO", "sub": "IN WINTER", "scene": "mountains",
 "facts": [{"icon": "thermometer-snowflake", "text": "-10°C"}, {"icon": "snowflake", "text": "FRESH SNOW"},
           {"icon": "soup", "text": "BEST RAMEN"}]}
</script>
<script>
  const WORDS = {{WORDS}};
  const BUILD = {{BUILD}};
  const DURATION = {{DUR}};
  const P = JSON.parse(document.getElementById("props").textContent);
  K.init("{{ID}}", WORDS, BUILD, DURATION);
  K.ready(() => {
  K.stock();
  const t0 = K.when(0), x0 = 60, y0 = 60, pw = 600, ph = 600, base = y0 + ph * 0.72;
  const sky = K.rect("sky", x0, y0, pw, ph, { word: K.step(0).i });
  K.pull(sky, t0, { dir: "down", d: 0.45 });
  const sun = K.disc("sun", x0 + pw * 0.74, y0 + ph * 0.2, 78);
  K.pull(sun, t0 + 0.15);
  let land;
  if (P.scene === "sea") {
    land = K.stripes("teal", x0, base - 20, pw, ph - (base - 20 - y0), 6);
  } else if (P.scene === "city") {
    const r = K.rand(5), d = [];
    for (let k = 0; k < 9; k++) { const w = pw / 9, h = 90 + r() * 200; d.push(`M${x0 + k * w + 4} ${base} v${-h} h${w - 8} v${h} Z`); }
    land = K.ink("navy", d.join(" "));
  } else {
    land = K.peaks("teal", base, [[x0 + pw * 0.28, 320, 300], [x0 + pw * 0.6, 400, 240], [x0 + pw * 0.84, 180, 150]], { snow: "white" });
  }
  K.pull(land, t0 + 0.3);
  if (land.snow) K.pull(land.snow, t0 + 0.5);
  const ground = K.rect("coral", x0, base, pw, ph - (base - y0), { halftone: P.scene !== "sea", cell: 11, dot: 3.4 });
  K.pull(ground, t0 + 0.45);
  const tx = 970;
  const title = K.title(P.title, tx, 140, { size: P.title.length > 8 ? 132 : 158, word: K.step(0).i });
  K.pull(title, t0 + 0.2, { d: 0.55 });
  if (P.sub) { const sub = K.title(P.sub, tx, 245, { size: 64, color: K.look.coral }); K.pull(sub, t0 + 0.55); }
  P.facts.forEach((f, k) => {
    const s = K.step(k + 1), y = 310 + k * 98;
    const el = K.fact(f.icon, f.text, 740, y, { word: s.i, color: ["coral", "teal", "navy"][k % 3], size: 60, r: 38 });
    K.pull(el, K.at(s.i), { d: 0.4 });
  });
  K.end();
  });
</script>
</body>
</html>
"""
(STYLES / "travel-poster" / "templates" / "poster.html").write_text(head("travel-poster") + BODY, encoding="utf-8")
print("ok")
