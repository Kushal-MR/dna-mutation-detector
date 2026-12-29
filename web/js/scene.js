// 3D views: the two gene copies passing through the scanner, and the blood-cell illustration.
const SCENE = (() => {
  const T = window.THREE, calm = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const COL = {}; for (const b of 'ACGT') COL[b] = css('--' + b);
  const PAIR = { A: 'T', T: 'A', C: 'G', G: 'C' }, DX = .44, TW = Math.PI * 2 / 10.5, GAP = 1.5, R = 1;

  function renderer(canvas) {
    const r = new T.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
    r.setPixelRatio(Math.min(devicePixelRatio || 1, 1.75));
    return r;
  }
  function fit(r, cam) {
    const c = r.domElement, w = c.clientWidth, h = c.clientHeight;
    if (!w || !h) return false;
    const s = r.getSize(new T.Vector2());
    if (s.x !== w || s.y !== h) { r.setSize(w, h, false); cam.aspect = w / h; cam.updateProjectionMatrix(); }
    return true;
  }
  function lights(scene) {
    scene.add(new T.HemisphereLight(0xe8fff8, 0x0a3a38, 1.5));
    const k = new T.DirectionalLight(0xffffff, 2.6); k.position.set(4, 7, 8); scene.add(k);
    const b = new T.DirectionalLight(0xff8a78, 1.1); b.position.set(-6, -3, 2); scene.add(b);
  }
  // Red-cell profile as (radius, half thickness); shape 0 = biconcave disc, 1 = sickle
  function cellGeometry(k) {
    const g = new T.SphereGeometry(1, 36, 22), p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i), r = Math.min(1, Math.hypot(x, y));
      const disc = [x, y, Math.sign(z) * Math.sqrt(Math.max(0, 1 - r * r)) * (.14 + .62 * r * r - .3 * r ** 4) * 1.15];
      const sick = [x * 1.45, y * .42 * (1 - Math.abs(x) ** 2.2 * .85) + .62 * x * x - .25, z * .3 * (1 - x * x * .6)];
      p.setXYZ(i, ...disc.map((d, j) => d + (sick[j] - d) * k));
    }
    g.computeVertexNormals(); return g;
  }
  const rand = (i, s) => { const v = Math.sin(i * 127.1 + s * 311.7) * 43758.5453; return v - Math.floor(v); };

  function helix(canvas, onFrame) {
    const r = renderer(canvas), scene = new T.Scene(), cam = new T.PerspectiveCamera(30, 2, .1, 100);
    lights(scene);
    const dummy = new T.Object3D(), c = new T.Color(), n = BIO.LEN;
    const back = new T.InstancedMesh(cellGeometry(0), new T.MeshStandardMaterial({ color: 0xa31d2b, roughness: .55, transparent: true, opacity: .55 }), 46);
    scene.add(back);
    const bone = new T.MeshStandardMaterial({ color: 0xf3e9d7, roughness: .35 });
    const rung = new T.CylinderGeometry(.085, .085, 1, 10), white = () => new T.MeshStandardMaterial({ color: 0xffffff, roughness: .4 });
    const glow = (() => {
      const k = document.createElement('canvas'); k.width = k.height = 64; const g = k.getContext('2d'), q = g.createRadialGradient(32, 32, 0, 32, 32, 32);
      q.addColorStop(0, 'rgba(255,90,75,.95)'); q.addColorStop(.35, 'rgba(255,60,50,.4)'); q.addColorStop(1, 'rgba(255,40,40,0)');
      g.fillStyle = q; g.fillRect(0, 0, 64, 64); return new T.CanvasTexture(k);
    })();
    class Strand extends T.Curve { constructor(o) { super(); this.o = o; } getPoint(t, v = new T.Vector3()) { const i = t * (n + 23) - 12, a = i * TW + this.o; return v.set(i * DX, Math.cos(a) * R, Math.sin(a) * R); } }
    const copies = [GAP, -GAP].map(y => {
      const g = new T.Group(); g.position.y = y; scene.add(g);
      for (const o of [0, Math.PI]) g.add(new T.Mesh(new T.TubeGeometry(new Strand(o), 900, .13, 8), bone));
      const bars = new T.InstancedMesh(rung, white(), n * 2);
      for (let i = 0; i < n; i++) for (const s of [0, 1]) {
        const a = i * TW + s * Math.PI; dummy.position.set(i * DX, Math.cos(a) * .5, Math.sin(a) * .5); dummy.rotation.set(a, 0, 0); dummy.scale.set(1, 1, 1); dummy.updateMatrix(); bars.setMatrixAt(i * 2 + s, dummy.matrix);
      }
      const halos = new T.Group(); g.add(bars, halos);
      return { g, bars, halos, seq: '', muts: [] };
    });
    // Scanner: a ring around both copies and a sheet of light
    const ring = new T.Group(); scene.add(ring);
    const hoop = new T.Mesh(new T.TorusGeometry(2.72, .1, 14, 80), new T.MeshStandardMaterial({ color: 0xffffff, emissive: 0xbfe8d0, emissiveIntensity: .7, roughness: .25, metalness: .3 }));
    hoop.rotation.y = Math.PI / 2; ring.add(hoop);
    const sheet = new T.Mesh(new T.CircleGeometry(2.66, 64), new T.MeshBasicMaterial({ color: 0xbfe8d0, transparent: true, opacity: .16, side: T.DoubleSide, depthWrite: false }));
    sheet.rotation.y = Math.PI / 2; ring.add(sheet);

    let at = 0, target = 0, head = 0, alarm = 0, painted = '';
    function paint(done) {
      const key = head + done.join() + copies.map(k => k.seq).join();
      if (key === painted) return; painted = key;
      copies.forEach((k, j) => {
        for (let i = 0; i < n; i++) {
          const read = i <= head && !(done[j] && i >= done[j]), hit = k.muts.includes(i);
          [k.seq[i], PAIR[k.seq[i]]].forEach((b, s) => {
            c.set(hit ? (k.quiet.has(i) ? '#ffffff' : '#ff3b30') : COL[b]); if (!read) c.multiplyScalar(hit ? .55 : .3); k.bars.setColorAt(i * 2 + s, c);
          });
        }
        k.bars.instanceColor.needsUpdate = true;
      });
    }
    const api = {
      load(healthy, seqs) {
        copies.forEach((k, j) => {
          k.seq = seqs[j]; k.muts = [...k.seq].flatMap((b, i) => b === healthy[i] ? [] : [i]); k.halos.clear();
          const quiet = i => { const f = Math.floor((i - BIO.FIRST) / 3) + 1; return BIO.aa(BIO.codon(k.seq, f)) === BIO.aa(BIO.codon(healthy, f)); };
          k.quiet = new Set(k.muts.filter(quiet));   // silent changes show white, not red
          for (const i of k.muts) if (!k.quiet.has(i)) { const s = new T.Sprite(new T.SpriteMaterial({ map: glow, blending: T.AdditiveBlending, depthWrite: false })); s.position.x = i * DX; s.scale.set(2.3, 3, 1); k.halos.add(s); }
        });
        painted = '';
      },
      go(base, done, hit, focus = base) { head = base; target = focus; alarm = hit ? 1 : alarm; paint(done); if (calm) at = target; },
      at: () => at,
      quiet: (j, i) => copies[j].quiet.has(i),
      muts: () => copies.map(k => k.muts),
    };
    const v = new T.Vector3();
    let last = 0;
    function frame(ms) {
      requestAnimationFrame(frame);
      if (document.hidden || !fit(r, cam)) return;
      const dt = Math.min(.1, (ms - last) / 1000), t = calm ? 0 : ms / 1000; last = ms;
      at += (target - at) * Math.min(1, dt * 9); alarm = Math.max(0, alarm - dt * .9);
      const narrow = cam.aspect < 1.9;
      cam.position.set(narrow ? 1 : 1.9, .8, narrow ? 13.6 : 12); cam.lookAt(0, 0, 0);
      copies.forEach(k => { k.g.position.x = -at * DX; k.g.rotation.x = -at * TW + .5; });
      hoop.material.emissive.set(alarm > .02 ? '#ff4d43' : '#bfe8d0'); hoop.material.emissiveIntensity = .7 + alarm * 1.6;
      sheet.material.color.set(alarm > .02 ? '#ff4d43' : '#bfe8d0'); sheet.material.opacity = .14 + alarm * .3 + Math.sin(t * 3) * .02;
      for (let i = 0; i < back.count; i++) {
        const x = ((rand(i, 1) * 44 + t * (.25 + rand(i, 2) * .4) - at * .06) % 44 + 44) % 44 - 22;
        dummy.position.set(x, rand(i, 3) * 12 - 6, -6 - rand(i, 4) * 9); dummy.rotation.set(rand(i, 5) * 6 + t * .15, rand(i, 6) * 6 + t * .1, 0); dummy.scale.setScalar(.55 + rand(i, 7) * .3); dummy.updateMatrix(); back.setMatrixAt(i, dummy.matrix);
      }
      back.instanceMatrix.needsUpdate = true;
      r.render(scene, cam);
      onFrame((j, i) => { v.set((i - at) * DX, j ? -GAP : GAP, 0).project(cam); return [(v.x + 1) / 2 * canvas.clientWidth, (1 - v.y) / 2 * canvas.clientHeight]; });
    }
    requestAnimationFrame(frame);
    return api;
  }

  function cells(canvas) {
    const r = renderer(canvas), scene = new T.Scene(), cam = new T.PerspectiveCamera(32, 2, .1, 60), N = 34; cam.position.z = 11;
    lights(scene);
    const mat = new T.MeshStandardMaterial({ color: 0xffffff, roughness: .42 }), geos = [cellGeometry(0)];
    const round = new T.InstancedMesh(geos[0], mat, N), bent = new T.InstancedMesh(cellGeometry(0), mat, N); scene.add(round, bent);
    const from = cellGeometry(0).attributes.position.array, to = cellGeometry(1).attributes.position.array;
    const d = new T.Object3D(), c = new T.Color(), red = new T.Color('#e0263a'), pink = new T.Color('#f3b6a6');
    let look = null, bend = 0, last = 0;
    function frame(ms) {
      requestAnimationFrame(frame);
      if (!look || document.hidden || !fit(r, cam)) return;
      const t = calm ? 0 : ms / 1000, dt = Math.min(.1, (ms - last) / 1000); last = ms;
      if (look.sick && bend < 1) {
        bend = calm ? 1 : Math.min(1, bend + dt * .55); const e = bend * bend * (3 - 2 * bend), p = bent.geometry.attributes.position;
        for (let i = 0; i < p.array.length; i++) p.array[i] = from[i] + (to[i] - from[i]) * e;
        p.needsUpdate = true; bent.geometry.computeVertexNormals();
      }
      const wide = 5 * cam.aspect * .62 + 1.5;
      for (let i = 0; i < N; i++) {
        const show = rand(i, 9) < look.n, sick = rand(i, 8) < (look.sick || 0);
        const x = ((rand(i, 1) * wide * 2 + t * (.5 + rand(i, 2) * .5)) % (wide * 2)) - wide;
        d.position.set(x, rand(i, 3) * 6 - 3, rand(i, 4) * 5 - 4); d.rotation.set(rand(i, 5) * 1.6 - .8 + Math.sin(t * .6 + i) * .25, rand(i, 6) * 1.6 - .8 + Math.sin(t * .5 + i * 2) * .3, rand(i, 7) * 6 + t * .12);
        for (const [m, on] of [[round, !sick], [bent, sick]]) { d.scale.setScalar(show && on ? .72 * (sick ? 1 : look.small || 1) : 0); d.updateMatrix(); m.setMatrixAt(i, d.matrix); m.setColorAt(i, c.copy(red).lerp(pink, sick ? 0 : look.pale || 0)); }
      }
      for (const m of [round, bent]) { m.instanceMatrix.needsUpdate = true; m.instanceColor.needsUpdate = true; }
      r.render(scene, cam);
    }
    requestAnimationFrame(frame);
    return { show(l) { if (l !== look) { look = l; bend = 0; bent.geometry.attributes.position.array.set(from); bent.geometry.attributes.position.needsUpdate = true; } } };
  }
  return { helix, cells };
})();
