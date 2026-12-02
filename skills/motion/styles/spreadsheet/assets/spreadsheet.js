// Spreadsheet: the numbers of the line typed into a plain spreadsheet window, cell by cell, with the selection
// moving, the formula bar showing what is typed, totals summed and cells coloured. No brand: a neutral app.
// Load after kit.js.
(function () {
  const K = window.K;
  K.style = { name: "spreadsheet", fonts: ["400 30px Inter", "600 30px Inter"] };
  K.look = {
    desk: "#E9EBEE", window: "#FFFFFF", bar: "#F6F7F9", grid: "#E1E4E8", head: "#F1F3F5", headText: "#5F6368",
    text: "#202124", select: "#2F6FEB", selectFill: "rgba(47,111,235,0.08)", green: "#188038", greenFill: "#E6F4EA",
    red: "#D93025", redFill: "#FCE8E6", yellowFill: "#FEF7E0", font: "Inter, Arial, sans-serif",
  };
  const L = K.look;
  const colName = (c) => String.fromCharCode(65 + c);

  // the app: a window with a title bar, a formula bar, column letters, row numbers and the grid.
  // opt: cols, rows, widths (px per column), file (the file name shown), top (y of the window)
  K.sheetApp = function (opt) {
    opt = opt || {};
    const g = K.layer({ under: true, ground: true });
    K.svg("rect", { x: 0, y: 0, width: K.W, height: K.H, fill: L.desk }, g);
    const x0 = 40, y0 = opt.top || 28, w = K.W - 80, h = K.H - y0 - 28;
    const cols = opt.cols || 4, rows = opt.rows || 8, rowNo = 60, titleH = 46, fxH = 50, headH = 38;
    const widths = opt.widths || [380, 300].concat(Array(Math.max(0, cols - 2)).fill(0));
    const free = w - rowNo - widths.reduce((a, b) => a + b, 0), zeros = widths.filter(v => !v).length;
    const ws = widths.map(v => v || Math.max(120, free / Math.max(1, zeros)));
    const gx = x0 + rowNo, gy = y0 + titleH + fxH + headH, rh = (h - titleH - fxH - headH) / rows;
    const S = { x0, y0, w, h, ws, rh, gx, gy, cols, rows, events: [] };

    const win = K.el(`<div style="width:${w}px;height:${h}px;background:${L.window};border-radius:14px;
      box-shadow:0 18px 40px rgba(30,35,45,.18);overflow:hidden"></div>`, x0, y0, { anchor: "tl", ink: true });
    const frag = [];
    frag.push(`<div style="position:absolute;left:0;top:0;width:${w}px;height:${titleH}px;background:${L.bar};border-bottom:1px solid ${L.grid};
      display:flex;align-items:center;justify-content:center;font:600 22px ${L.font};color:${L.headText}">
      <div style="position:absolute;left:18px;top:16px;display:flex;gap:8px">${["#FF5F57", "#FEBC2E", "#28C840"].map(c => `<div style="width:14px;height:14px;border-radius:50%;background:${c}"></div>`).join("")}</div>
      ${opt.file || "budget.xlsx"}</div>`);
    frag.push(`<div style="position:absolute;left:0;top:${titleH}px;width:${w}px;height:${fxH}px;border-bottom:1px solid ${L.grid};display:flex;align-items:center">
      <div data-namebox style="width:${rowNo + 40}px;text-align:center;font:600 22px ${L.font};color:${L.text};border-right:1px solid ${L.grid}">A1</div>
      <div style="width:56px;text-align:center;font:italic 600 22px Georgia,serif;color:${L.headText}">fx</div>
      <div data-fx style="font:400 24px ${L.font};color:${L.text};white-space:nowrap"></div></div>`);
    let cx = rowNo;
    ws.forEach((cw, c) => {
      frag.push(`<div style="position:absolute;left:${cx}px;top:${titleH + fxH}px;width:${cw}px;height:${headH}px;background:${L.head};
        border-right:1px solid ${L.grid};border-bottom:1px solid ${L.grid};font:600 20px ${L.font};color:${L.headText};
        display:flex;align-items:center;justify-content:center">${colName(c)}</div>`);
      cx += cw;
    });
    frag.push(`<div style="position:absolute;left:0;top:${titleH + fxH}px;width:${rowNo}px;height:${headH}px;background:${L.head};border-bottom:1px solid ${L.grid};border-right:1px solid ${L.grid}"></div>`);
    for (let r = 0; r < rows; r++) {
      frag.push(`<div style="position:absolute;left:0;top:${titleH + fxH + headH + r * rh}px;width:${rowNo}px;height:${rh}px;background:${L.head};
        border-right:1px solid ${L.grid};border-bottom:1px solid ${L.grid};font:600 20px ${L.font};color:${L.headText};
        display:flex;align-items:center;justify-content:center">${r + 1}</div>`);
      let xx = rowNo;
      ws.forEach(cw => { frag.push(`<div style="position:absolute;left:${xx}px;top:${titleH + fxH + headH + r * rh}px;width:${cw}px;height:${rh}px;
        border-right:1px solid ${L.grid};border-bottom:1px solid ${L.grid}"></div>`); xx += cw; });
    }
    win.firstChild.innerHTML = frag.join("");
    S.win = win;
    S.nameBox = win.querySelector("[data-namebox]");
    S.fx = win.querySelector("[data-fx]");
    S.fx.setAttribute("data-id", "formula-bar");
    S.fx.parentNode.setAttribute("data-pass", "");   // the formula bar echoes the cells: not read on its own

    // a cell's box on the canvas (col 0-based, row 1-based)
    S.cell = (c, r) => { let x = gx; for (let k = 0; k < c; k++) x += ws[k]; return { x, y: gy + (r - 1) * rh, w: ws[c], h: rh }; };
    S.ref = (c, r) => colName(c) + r;

    // the selection: a blue frame that moves from cell to cell
    const sel = K.el(`<div style="position:relative;width:100%;height:100%;border:4px solid ${L.select};background:${L.selectFill};box-sizing:border-box">
      <div style="position:absolute;right:-6px;bottom:-6px;width:10px;height:10px;background:${L.select};border:2px solid #fff"></div></div>`,
      0, 0, { anchor: "tl", pass: true, css: "width:10px;height:10px;" });
    K.hide(sel);
    let first = true;
    S.select = function (c, r, t, opt2) {
      opt2 = opt2 || {};
      const a = S.cell(c, r), b = opt2.to ? S.cell(opt2.to[0], opt2.to[1]) : a;
      const box = { x: a.x - 1, y: a.y - 1, width: b.x + b.w - a.x + 2, height: b.y + b.h - a.y + 2 };
      if (first) { K.tl.set(sel, { autoAlpha: 1, ...box }, t); first = false; }
      else K.tl.to(sel, { ...box, duration: 0.18, ease: "power2.out" }, t);
      S.events.push({ t, ref: S.ref(c, r) + (opt2.to ? ":" + S.ref(opt2.to[0], opt2.to[1]) : ""), fx: opt2.fx || "" });
    };
    // type into a cell: the text appears letter by letter (and in the formula bar); opt.formula shows instead
    S.type = function (c, r, text, t, opt2) {
      opt2 = opt2 || {};
      const a = S.cell(c, r), right = opt2.align === "right" || (opt2.align == null && /^[-₱$€¥%\d.,\s]+$/.test(text));
      const el = K.el(`<div style="width:${a.w - 28}px;font:${opt2.bold ? 600 : 400} ${opt2.size || 36}px/1 ${L.font};color:${opt2.color || L.text};
        text-align:${right ? "right" : "left"};white-space:nowrap;overflow:hidden">${text}</div>`, a.x + 14, a.y + (a.h - (opt2.size || 36)) / 2,
        { anchor: "tl", word: opt2.word, id: K.uid("cell") });
      const node = el.firstChild, cps = opt2.cps || 24, d = text.length / cps;
      if (!opt2.noSelect) S.select(c, r, Math.max(0, t - 0.25));   // the 0.18 s move ends before the first letter
      K.frame(tt => {
        const n = tt < t ? 0 : Math.min(text.length, Math.ceil((tt - t) * cps));
        node.textContent = text.slice(0, n);
        el.style.visibility = n ? "visible" : "hidden";
      });
      S.events.push({ t, ref: S.ref(c, r), fx: opt2.formula || text, typing: { t, cps, text: opt2.formula || text } });
      return t + d;
    };
    // colour a cell (or a range with opt.to)
    S.fill = function (c, r, color, t, opt2) {
      opt2 = opt2 || {};
      const a = S.cell(c, r), b = opt2.to ? S.cell(opt2.to[0], opt2.to[1]) : a;
      const el = K.el(`<div style="width:${b.x + b.w - a.x - 1}px;height:${b.y + b.h - a.y - 1}px;background:${L[color] || color}"></div>`,
        a.x + 1, a.y + 1, { anchor: "tl", pass: true });
      S.win.after(el);
      K.fade(el, t, 0.25);
      return el;
    };
    // the name box and formula bar follow the latest selection or typing
    K.frame(tt => {
      let e = null;
      for (const ev of S.events) if (ev.t <= tt + 1e-6 && (!e || ev.t >= e.t)) e = ev;
      S.nameBox.textContent = e ? e.ref.split(":")[0] : "A1";
      if (!e) { S.fx.textContent = ""; return; }
      if (e.typing) { const n = Math.min(e.typing.text.length, Math.ceil((tt - e.typing.t) * e.typing.cps)); S.fx.textContent = e.typing.text.slice(0, n); }
      else S.fx.textContent = e.fx;
    });
    // a slow push-in on the whole window over the clip (screen recordings are edited like this); stays inside
    S.push = (from, t, d, origin) => K.tl.fromTo(K.root, { scale: from || 0.93, transformOrigin: origin || "50% 55%" },
      { scale: 1, duration: d || K.dur, ease: "sine.inOut", immediateRender: true }, t || 0);
    K.sheet = S;
    return S;
  };
})();
