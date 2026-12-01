"""Writes each style's starter.html from one shape, so every starter loads the kit, the style file and its fonts
the same way. Run after changing a style's fonts:  py scripts/dev/starters.py"""
from pathlib import Path

STYLES = Path(__file__).resolve().parents[2] / "styles"

HEAD = """<!doctype html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<script src="assets/gsap.min.js"></script>
<script src="assets/kit.js"></script>
{extra}<script src="assets/{sid}.js"></script>
<style>
{faces}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{ width: {{{{W}}}}px; height: {{{{H}}}}px; overflow: hidden; background: {bg}; }}
  #root {{ position: relative; width: {{{{W}}}}px; height: {{{{H}}}}px; }}
</style>
</head>
<body>
<div id="root" data-composition-id="{{{{ID}}}}" data-start="0" data-duration="{{{{DUR}}}}" data-width="{{{{W}}}}" data-height="{{{{H}}}}"></div>
"""

STARTER = HEAD + """<script>
  const WORDS = {{{{WORDS}}}};   // when each word lands, in clip seconds
  const BUILD = {{{{BUILD}}}};   // what appears on which word (i = index in WORDS)
  const DURATION = {{{{DUR}}}};

  K.init("{{{{ID}}}}", WORDS, BUILD, DURATION);
  K.ready(() => {{
  {ground}
{comment}
  K.end();
  }});
</script>
</body>
</html>
"""

# id: (font family, [(file, weight)], background, ground call, extra scripts, the helpers comment)
SPEC = {
 "whiteboard": ("Kalam", [("kalam-400", 400), ("kalam-700", 700)], "#FBFBF8", "K.board(); K.penOn();", "",
  """  // Draw this line with the kit (K.*) and the whiteboard helpers: K.sketchIcon + K.sketch (an icon drawn
  // stroke by stroke with the pen), K.stroke / K.arrow / K.circleMark / K.boxMark / K.underline (marker strokes,
  // drawn with K.sketch), K.letter + K.write (hand lettering). Tag what each build step reveals with { word: BUILD[k].i }.
  // Example:  const a = K.sketchIcon(SVG, 320, 300, 170, { word: BUILD[0].i });  K.sketch(a, K.when(0), 0.9);"""),
 "ukiyo-e": ("Shippori Mincho", [("shippori-mincho-500", 500), ("shippori-mincho-800", 800)], "#EFE3C8", "K.washi();", "",
  """  // Print this line with the kit (K.*) and the woodblock helpers: K.bokashi (a graded sky), K.mountain, K.waves,
  // K.mist, K.town, K.block / K.key (your own colour blocks and key lines), K.fan (an icon cut as a key block),
  // K.cartouche / K.seal (titles), all printed with K.press or K.pull. Tag what each build step reveals with
  // { word: BUILD[k].i }.  Example:  const m = K.mountain(560, 600, 760, 380, { word: BUILD[0].i });  K.press(m, K.when(0));"""),
 "travel-poster": ("Bebas Neue", [("bebas-neue-400", 400)], "#F3EAD7", "K.stock();", "",
  """  // Print this line with the kit (K.*) and the silkscreen helpers: K.ink / K.rect / K.disc / K.peaks / K.stripes
  // (shapes on a colour's plate; opt.halftone for dot shading), K.title (tall capitals), K.fact (a stamp with an
  // icon and its words), each pulled on with K.pull. 3-5 inks per clip. Tag what each build step reveals with
  // { word: BUILD[k].i }.  Example:  const s = K.disc("sun", 400, 260, 120, { word: BUILD[0].i });  K.pull(s, K.when(0));"""),
 "watercolor": ("Fraunces", [("fraunces-400", 400), ("fraunces-700", 700)], "#F7F1E3", "K.sheet();", "",
  """  // Paint this line with the kit (K.*) and the watercolour helpers: K.blob / K.band / K.wash (transparent washes,
  // opened with K.bloom), K.penIcon / K.penLine (sepia pen over the washes, drawn with K.draw), K.caption + K.inkIn
  // (labels). Washes first, ink on top. Tag what each build step reveals with { word: BUILD[k].i }.
  // Example:  const w = K.blob(400, 300, 170, 140, "sky", { word: BUILD[0].i });  K.bloom(w, K.when(0));"""),
 "bauhaus": ("Jost", [("jost-400", 400), ("jost-700", 700)], "#EFE9DC", "K.sheet();", "",
  """  // Compose this line with the kit (K.*) and the Bauhaus helpers: K.circle / K.square / K.triangle / K.quarter /
  // K.bar / K.ring (pure shapes in red, yellow, blue, black), K.label / K.num (geometric capitals), moved with
  // K.snap / K.turn / K.glide. Size carries quantity. Tag what each build step reveals with { word: BUILD[k].i }.
  // Example:  const c = K.circle(400, 330, 180, "red", { word: BUILD[0].i });  K.snap(c, K.when(0));"""),
 "isometric-infographic": ("Space Grotesk", [("space-grotesk-500", 500), ("space-grotesk-700", 700)], "#F4F6F8",
  "K.plane();", "",
  """  // Build this line with the kit (K.*) and the isometric helpers: K.isoSetup (origin and unit), K.block (a box
  // that extrudes up with K.extrude), K.slab (a flat platform), K.flow (an arrow on the ground), K.tag3 (a label on a
  // leader line from a point), K.isoIcon (an icon standing on a block), all in true 30° isometric. Tag what each
  // build step reveals with { word: BUILD[k].i }.  Example:  const b = K.block(0, 0, 1, 1, 2, "blue", { word: BUILD[0].i });  K.extrude(b, K.when(0));"""),
 "mid-century-cartoon": ("Fredoka", [("fredoka-500", 500), ("fredoka-700", 700)], "#F4E9D2", "K.backdrop();", "",
  """  // Draw this line with the kit (K.*) and the cartoon helpers: K.person (a geometric 1950s character with poses),
  // K.burst (a starburst), K.boomerang / K.kidney / K.sparkle (period shapes), K.toon (any path with a boiling ink
  // line and an off-register fill), K.banner (a ribbon label), K.say (a title), moved with K.boing / K.hop / K.pose.
  // Tag what each build step reveals with { word: BUILD[k].i }.  Example:  const b = K.burst(640, 330, 200, "mustard", { word: BUILD[0].i });  K.boing(b, K.when(0));"""),
 "spreadsheet": ("Inter", [("inter-400", 400), ("inter-600", 600)], "#E9EBEE", "const S = K.sheetApp({ cols: 4, rows: 8, file: 'budget.xlsx' });", "",
  """  // Fill this line into the spreadsheet with the kit (K.*) and the sheet helpers: S.select(col, row, t) moves the
  // selection, S.type(col, row, text, t, opt) types into a cell (opt.bold, opt.color, opt.align, opt.formula shows in
  // the formula bar), S.fill(col, row, color, t), S.total(...), S.chart(...). Columns are 0-based (A = 0), rows
  // 1-based. Tag what each build step reveals with { word: BUILD[k].i }.  Example:  S.type(0, 2, "Rent", K.when(0), { word: BUILD[0].i });"""),
 "data-story": ("IBM Plex Sans", [("ibm-plex-sans-400", 400), ("ibm-plex-sans-700", 700)], "#FFFFFF", "K.page();", "",
  """  // Chart this line with the kit (K.*) and the chart helpers: K.frame (a plot area with scales), K.series (a line
  // that draws on), K.bars, K.callout (a point with its number and note), K.headline (the takeaway as a title),
  // K.source. One clear chart, one highlighted thing. Tag what each build step reveals with { word: BUILD[k].i }.
  // Example:  const f = K.frame(140, 170, 1000, 400, { min: 0, max: 100, xs: ["JAN", "JUN", "DEC"] });"""),
 "transit-map": ("Overpass", [("overpass-600", 600), ("overpass-800", 800)], "#FAFAF7", "K.mapGround();", "",
  """  // Map this line with the kit (K.*) and the metro helpers: K.track (a line through points, 0/45/90° bends, drawn
  // with K.draw), K.octi (a path between two stations with one 45° bend), K.station / K.interchange, K.name (a
  // station name), K.bullet (a line's badge), K.train (a car that rides a track with K.follow), K.time (a travel time
  // pill). Tag what each build step reveals with { word: BUILD[k].i }.  Example:  const s = K.station(200, 300, { word: BUILD[0].i });  K.pop(s, K.when(0));"""),
 "isometric-people": ("Nunito", [("nunito-600", 600), ("nunito-800", 800)], "#F3EFE6", "K.stage();",
  '<script src="assets/three.min.js"></script>\n',
  """  // Stage this line in 3D with the kit (K.*) and the scene helpers: K.tile (the ground), K.person (a small figure),
  // K.house / K.shop / K.bank / K.tower / K.prop (low-poly things), K.coin / K.parcel / K.note (things that move), each
  // brought in with K.arrive, moved with K.walk / K.toss, and K.label3 (a label pinned to a thing). Positions are
  // grid units on the ground (x right-down, z left-down). Tag what each build step reveals with { word: BUILD[k].i }.
  // Example:  const a = K.person(-3, 0, { shirt: "orange" });  K.arrive(a, K.when(0));  K.label3("you", a, { word: BUILD[0].i });"""),
}

BODIES = Path(__file__).resolve().parent / "bodies"   # bodies/<style>/<template>.html: a template below its head


def faces(family, files):
    return "\n".join(f"  @font-face {{ font-family: '{family}'; font-weight: {w}; src: url('assets/{f}.woff2') format('woff2'); }}"
                     for f, w in files)


def head(sid):
    fam, files, bg, ground, extra, comment = SPEC[sid]
    return HEAD.format(sid=sid, faces=faces(fam, files), bg=bg, extra=extra)


def main():
    for sid, (fam, files, bg, ground, extra, comment) in SPEC.items():
        html = STARTER.format(sid=sid, faces=faces(fam, files), bg=bg, ground=ground, extra=extra, comment=comment)
        (STYLES / sid / "templates" / "starter.html").write_text(html, encoding="utf-8")
        made = []
        for body in sorted((BODIES / sid).glob("*.html")):
            (STYLES / sid / "templates" / body.name).write_text(head(sid) + body.read_text(encoding="utf-8"), encoding="utf-8")
            made.append(body.stem)
        print("wrote", sid, *made)


if __name__ == "__main__":
    main()
