// Isometric people scene: a small 3D world seen in true isometric (an orthographic camera at 35.26° down, 45°
// around), rendered with three.js on the GPU. Low-poly people, houses, shops and banks on a tile, soft shadows,
// things that pop up, people who walk, coins and parcels tossed between them, and labels pinned to things.
// Load after kit.js and three.min.js.
(function () {
  const K = window.K;
  K.style = { name: "isometric-people", fonts: ["800 40px Nunito", "600 40px Nunito"] };
  K.look = {
    bg: "#F3EFE6", tile: "#EADFC8", tileSide: "#D6C7A6", ink: "#2A2622", font: "Nunito, sans-serif",
    orange: "#F15A22", blue: "#3B82F6", green: "#10B981", yellow: "#F5B935", purple: "#8B5CF6", red: "#EF4444",
    skin: ["#E9B48A", "#C68863", "#8D5A3B"], hair: "#2B2118", pants: "#3F4A5A", white: "#FFFFFF", wall: "#F7F4EE",
    roof: "#C2553B", grey: "#94A3B8", coin: "#F5C542", paper: "#86C27A", box: "#C8955B",
  };
  const L = K.look, col = (c) => new THREE.Color(L[c] || c);
  const mat = (c, o) => new THREE.MeshStandardMaterial({ color: col(c), roughness: 0.85, metalness: 0, flatShading: true, ...(o || {}) });
  const things = [];

  // the stage: renderer, camera, light, and the frame loop that renders and keeps labels pinned
  K.stage = function (opt) {
    opt = opt || {};
    const wrap = K.el("", 0, 0, { anchor: "tl", ground: true, css: `width:${K.W}px;height:${K.H}px;` });
    const R = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
    R.setPixelRatio(1); R.setSize(K.W, K.H);
    R.setClearColor(col("bg"));
    R.shadowMap.enabled = true; R.shadowMap.type = THREE.PCFSoftShadowMap;
    wrap.appendChild(R.domElement);
    const scene = new THREE.Scene();
    const view = opt.view || 9, aspect = K.W / K.H;
    const cam = new THREE.OrthographicCamera(-view * aspect / 2, view * aspect / 2, view / 2, -view / 2, 0.1, 200);
    // opt.pan [x, z] moves what is centred, opt.lift raises it (things stand up from the tile, so lift ~0.8 centres them)
    const pan = opt.pan || [0, 0], lift = opt.lift || 0;
    cam.position.set(30 + pan[0], 30 + lift, 30 + pan[1]); cam.lookAt(pan[0], lift, pan[1]);
    scene.add(new THREE.HemisphereLight(0xffffff, 0xcbb994, 1.5));
    const sun = new THREE.DirectionalLight(0xffffff, 2.1);
    sun.position.set(8, 16, 5); sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    Object.assign(sun.shadow.camera, { left: -14, right: 14, top: 14, bottom: -14, near: 1, far: 60 });
    sun.shadow.bias = -0.0005; sun.shadow.radius = 4;
    scene.add(sun);
    K.R = R; K.scene = scene; K.cam = cam;
    // what the checks measure: a box around every visible thing, recomputed each frame
    K.inkBox = K.el("", 0, 0, { anchor: "tl", ink: true, css: "width:1px;height:1px;" });
    K.labels = [];
    K.onFrame = (t) => {
      things.forEach(o => { o.visible = o.userData.from == null || t >= o.userData.from - 1e-6; });
      K.frames3.forEach(f => f(t));
      R.render(scene, cam);
      K.labels.forEach(l => { const p = K.project(l.at()); gsap.set(l.el, { x: p[0] - l.w / 2, y: p[1] - l.h - (l.dy || 0) }); });
      let b = null;
      things.forEach(o => {
        if (!o.visible || o.userData.noInk) return;
        const box = new THREE.Box3().setFromObject(o);
        if (box.isEmpty()) return;
        [box.min.x, box.max.x].forEach(x => [box.min.y, box.max.y].forEach(y => [box.min.z, box.max.z].forEach(z => {
          const p = K.project([x, y, z]);
          b = b ? [Math.min(b[0], p[0]), Math.min(b[1], p[1]), Math.max(b[2], p[0]), Math.max(b[3], p[1])] : [p[0], p[1], p[0], p[1]];
        })));
      });
      if (b) gsap.set(K.inkBox, { x: b[0], y: b[1], width: Math.max(1, b[2] - b[0]), height: Math.max(1, b[3] - b[1]) });
    };
    K.frames3 = [];
    return scene;
  };
  // a 3D point [x, y, z] to canvas px
  K.project = (p) => { const v = new THREE.Vector3(p[0], p[1], p[2]).project(K.cam); return [(v.x + 1) / 2 * K.W, (1 - v.y) / 2 * K.H]; };
  const add = (o, opt) => { opt = opt || {};
    o.traverse(m => { if (m.isMesh) { m.castShadow = opt.shadow !== false; m.receiveShadow = true; } });
    o.userData.noInk = !!opt.noInk; K.scene.add(o); things.push(o); return o; };
  const box = (w, h, d, c, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), mat(c)); m.position.set(x || 0, y || 0, z || 0); return m; };

  // the ground: a tile with a thick edge (top at y = 0)
  K.tile = function (w, d, opt) {
    opt = opt || {};
    const g = new THREE.Group();
    const top = box(w, 0.05, d, opt.color || "tile", 0, -0.025, 0), side = box(w, 0.4, d, opt.side || "tileSide", 0, -0.25, 0);
    g.add(side, top);
    if (opt.road) g.add(box(opt.road[2] || w, 0.02, 0.9, "#CFC3A6", opt.road[0] || 0, 0.01, opt.road[1] || 0));
    return add(g, { shadow: false, ...opt });
  };
  // a person: legs, body, arms, head, hair (about 1.6 units tall); opt: shirt, skin (0-2 or a colour), pants, face (angle)
  K.person = function (x, z, opt) {
    opt = opt || {};
    const g = new THREE.Group(), skin = typeof opt.skin === "number" ? L.skin[opt.skin] : (opt.skin || L.skin[0]);
    const legL = box(0.16, 0.55, 0.18, opt.pants || "pants", -0.11, 0.275, 0), legR = box(0.16, 0.55, 0.18, opt.pants || "pants", 0.11, 0.275, 0);
    legL.geometry.translate(0, -0.275, 0); legR.geometry.translate(0, -0.275, 0); legL.position.y = 0.55; legR.position.y = 0.55;
    const body = new THREE.Mesh(new THREE.CapsuleGeometry(0.24, 0.36, 4, 8), mat(opt.shirt || "orange")); body.position.y = 0.88;
    const armL = new THREE.Mesh(new THREE.CapsuleGeometry(0.07, 0.42, 3, 6), mat(opt.shirt || "orange"));
    const armR = armL.clone(); armL.geometry.translate(0, -0.24, 0);
    armL.position.set(-0.33, 1.1, 0); armR.position.set(0.33, 1.1, 0);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.22, 12, 10), mat(skin)); head.position.y = 1.43;
    const hair = new THREE.Mesh(new THREE.SphereGeometry(0.235, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.55), mat(opt.hair || "hair"));
    hair.position.y = 1.45; hair.rotation.x = -0.25;
    g.add(legL, legR, body, armL, armR, head, hair);
    g.position.set(x, 0, z); g.rotation.y = opt.face == null ? Math.PI / 4 : opt.face;
    g.userData.parts = { legL, legR, armL, armR };
    g.userData.top = 1.75;
    return add(g, opt);
  };
  // buildings: a house (wall, pitched roof, door), a shop (awning), a bank (columns and pediment), a tower
  K.house = function (x, z, opt) {
    opt = opt || {};
    const g = new THREE.Group(), w = opt.w || 1.6, d = opt.d || 1.4, h = opt.h || 1.1;
    g.add(box(w, h, d, opt.wall || "wall", 0, h / 2, 0));
    const roof = new THREE.Mesh(new THREE.CylinderGeometry(0.01, d * 0.78, 0.8, 4, 1), mat(opt.roof || "roof"));
    roof.rotation.y = Math.PI / 4; roof.scale.set(w / d * 1.05, 1, 1.05); roof.position.y = h + 0.4;
    g.add(roof, box(0.34, 0.6, 0.04, "#6B4E3A", 0.2, 0.3, d / 2 + 0.01), box(0.36, 0.32, 0.04, "#9CC9E8", -0.4, 0.62, d / 2 + 0.01));
    g.position.set(x, 0, z); g.userData.top = h + 0.85;
    return add(g, opt);
  };
  K.shop = function (x, z, opt) {
    opt = opt || {};
    const g = new THREE.Group(), w = opt.w || 1.8, d = opt.d || 1.3, h = opt.h || 1.2;
    g.add(box(w, h, d, "wall", 0, h / 2, 0), box(w + 0.1, 0.12, d + 0.1, opt.color || "green", 0, h + 0.06, 0));
    for (let k = 0; k < 5; k++) g.add(box(w / 5, 0.08, 0.5, k % 2 ? "white" : (opt.color || "green"), -w / 2 + w / 10 + k * w / 5, h * 0.72, d / 2 + 0.25));
    g.add(box(w * 0.7, 0.5, 0.04, "#9CC9E8", 0, 0.45, d / 2 + 0.01));
    g.position.set(x, 0, z); g.userData.top = h + 0.2;
    return add(g, opt);
  };
  K.bank = function (x, z, opt) {
    opt = opt || {};
    const g = new THREE.Group(), w = opt.w || 2, d = opt.d || 1.5, h = opt.h || 1.3;
    g.add(box(w, 0.15, d + 0.3, "#E2DCCF", 0, 0.075, 0.1), box(w, h, d, "wall", 0, h / 2 + 0.15, -0.1));
    for (let k = 0; k < 4; k++) { const c = new THREE.Mesh(new THREE.CylinderGeometry(0.09, 0.09, h, 8), mat("white"));
      c.position.set(-w / 2 + 0.25 + k * (w - 0.5) / 3, h / 2 + 0.15, d / 2 + 0.05); g.add(c); }
    const ped = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 0.6, w + 0.1, 3, 1), mat(opt.color || "grey"));
    ped.rotation.z = Math.PI / 2; ped.scale.set(1, 1, 0.9); ped.position.set(0, h + 0.38, 0.05);
    g.add(box(w + 0.1, 0.12, d + 0.4, opt.color || "grey", 0, h + 0.2, 0.05), ped);
    g.position.set(x, 0, z); g.userData.top = h + 0.9;
    return add(g, opt);
  };
  K.tower = function (x, z, opt) {
    opt = opt || {};
    const g = new THREE.Group(), w = opt.w || 1.2, h = opt.h || 3;
    g.add(box(w, h, w, opt.color || "#DCE3EC", 0, h / 2, 0));
    for (let k = 0; k < Math.floor(h / 0.45); k++) g.add(box(w * 0.8, 0.14, 0.02, "#9CC9E8", 0, 0.35 + k * 0.45, w / 2 + 0.01));
    g.position.set(x, 0, z); g.userData.top = h + 0.1;
    return add(g, opt);
  };
  // a box-shaped prop: a desk, a counter, a phone stand-in (w, h, d, colour)
  K.prop = (x, z, w, h, d, c, opt) => { const g = new THREE.Group(); g.add(box(w, h, d, c || "white", 0, h / 2, 0)); g.position.set(x, 0, z); g.userData.top = h; return add(g, opt); };
  // things that move between people
  K.coin = (opt) => { opt = opt || {}; const g = new THREE.Group(); const m = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.22, 0.07, 18), mat("coin", { metalness: 0.3, roughness: 0.4 }));
    m.rotation.x = Math.PI / 2; g.add(m); g.scale.setScalar(opt.size || 1); return add(g, opt); };
  K.parcel = (opt) => { const g = new THREE.Group(); g.add(box(0.5, 0.38, 0.4, "box"), box(0.52, 0.05, 0.08, "#F4E3C1", 0, 0.19, 0)); return add(g, opt); };
  K.note = (opt) => { const g = new THREE.Group(); g.add(box(0.6, 0.02, 0.32, "paper")); return add(g, opt); };

  // motion. Every thing is hidden until its time (K.arrive / K.show), then:
  K.show = (o, t) => { o.userData.from = t; };
  K.arrive = function (o, t, opt) {
    opt = opt || {};
    K.show(o, t);
    const s = o.scale.x || 1;
    o.scale.setScalar(0.001);
    K.tl.fromTo(o.scale, { x: 0.001, y: 0.001, z: 0.001 }, { x: s, y: s, z: s, duration: opt.d || 0.5, ease: "back.out(1.7)", immediateRender: false }, t);
  };
  // walk to (x, z) between t and t + d: legs and arms swing, the person faces where they go
  K.walk = function (p, to, t, d) {
    const from = [p.position.x, p.position.z], face = Math.atan2(to[0] - from[0], to[1] - from[1]), q = p.userData.parts;
    K.frames3.push(tt => {
      const f = Math.max(0, Math.min(1, (tt - t) / d)), e = f < 0.5 ? 2 * f * f : 1 - Math.pow(-2 * f + 2, 2) / 2;
      if (tt >= t) { p.position.x = from[0] + (to[0] - from[0]) * e; p.position.z = from[1] + (to[1] - from[1]) * e; if (f < 1) p.rotation.y = face; }
      const sw = f > 0 && f < 1 ? Math.sin((tt - t) * 12) * 0.6 : 0;
      q.legL.rotation.x = sw; q.legR.rotation.x = -sw; q.armL.rotation.x = -sw * 0.8; q.armR.rotation.x = sw * 0.8;
      p.position.y = f > 0 && f < 1 ? Math.abs(Math.sin((tt - t) * 12)) * 0.05 : 0;
    });
  };
  // toss a thing in an arc from a to b ([x, y, z]) between t and t + d, height h above the higher end
  K.toss = function (o, a, b, t, d, h) {
    if (o.userData.from == null || o.userData.from > t) K.show(o, t);
    o.position.set(a[0], a[1], a[2]);
    K.frames3.push(tt => {
      if (tt < t) return;
      const f = Math.min(1, (tt - t) / d), y0 = a[1] + (b[1] - a[1]) * f + Math.sin(Math.PI * f) * (h == null ? 1.2 : h);
      o.position.set(a[0] + (b[0] - a[0]) * f, y0, a[2] + (b[2] - a[2]) * f);
      o.rotation.y = f * Math.PI * 2;
    });
  };
  // hold a thing at a point (in a hand, over a counter) from t, with a slow float
  K.hold = (o, at, t) => { K.show(o, t); K.frames3.push(tt => { if (tt >= t) { o.position.set(at[0], at[1] + Math.sin(tt * 3) * 0.04, at[2]); o.rotation.y = tt * 1.5; } }); };
  // an arm raised (a wave, a hand-over) from t
  K.raise = (p, t, side) => K.frames3.push(tt => { const a = p.userData.parts[side === "left" ? "armL" : "armR"]; a.rotation.z = tt >= t ? (side === "left" ? 1 : -1) * Math.min(2.4, (tt - t) * 9) : 0; });
  // a label pinned above a thing (or a point [x, y, z]): a white pill with ink text
  K.label3 = function (text, target, opt) {
    opt = opt || {};
    const el = K.el(`<div style="background:${opt.bg || L.white};color:${opt.color || L.ink};border-radius:30px;padding:8px 22px;
      font:800 ${opt.size || 36}px/1.1 ${L.font};white-space:nowrap;box-shadow:0 6px 14px rgba(60,45,20,.18)">${text}</div>`, 0, 0, { anchor: "tl", word: opt.word, ink: true });
    const r = el.getBoundingClientRect();
    const at = Array.isArray(target) ? () => target : () => [target.position.x, (target.userData.top || 1) + target.position.y + 0.15, target.position.z];
    K.labels.push({ el, at, w: r.width, h: r.height, dy: opt.dy || 6 });
    return el;
  };
})();
