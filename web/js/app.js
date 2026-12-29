{
  const chip = createEngine(NETLIST), healthy = chip.read(0, 0, BIO.LEN);
  const stored = BIO.PATIENTS.map((_, p) => [chip.read(0, p, BIO.LEN), chip.read(1, p, BIO.LEN)]);
  const RATES = [1, 3, 7, 14, 30, 80];
  let live = null, slot = 3, own = null, isOwn = false, T = [], res = [], k = 0, playing = false, due = 0, src = '', job = 0, view;

  // 3D is optional: a machine without WebGL still gets the codons, the circuit and the verdict
  let cells = null;
  try { view = SCENE.helix($('helix'), labels); cells = SCENE.cells($('cells')); }
  catch (e) { console.warn(e); $('no3d').hidden = false; for (const i of ['tag1', 'tag2']) $(i).hidden = true; view = { load() {}, go() {}, at: () => 0, muts: () => [[], []] }; }

  const seqs = () => isOwn ? own : stored[slot];
  const toRows = trace => trace.map(a => Object.fromEntries(chip.names.map((n, i) => [n, a[i]])));

  // Ask real Logisim when this page is served by the bridge, otherwise run the same gates here
  async function simulate() {
    if (live) {
      try {
        const r = await fetch('api/run', { method: 'POST', body: isOwn ? [slot, ...own].join(' ') : String(slot) }), j = await r.json();
        if (!r.ok) throw new Error(j.error);
        return [j.trace, `Computed by Logisim ${live.version} from ${live.file} in ${j.ms} ms.`];
      } catch (e) { console.warn(e); live = null; badge('Logisim stopped answering, using the browser engine'); }
    }
    return [chip.run(slot, ...(isOwn ? own : [])), 'Computed gate by gate from DNA_Detector.circ.'];
  }
  function badge(text) { $('engine').textContent = text; $('engine').classList.toggle('live', !!live); }

  async function load(auto) {
    const me = ++job; pause(); drawList();
    view.load(healthy, seqs()); STRIP.load(healthy, seqs(), edit);
    $('scan').disabled = true;
    const [trace, by] = await simulate(); if (me !== job) return;
    T = toRows(trace); src = by; $('scan').disabled = false;
    // what each recorder had seen by each clock
    res = T.reduce((all, r, i) => {
      const p = all[i - 1] || [{ cls: {}, stop: 0 }, { cls: {}, stop: 0 }];
      all.push(!r.REC ? p : p.map((c, j) => c.stop || !r['CLASS' + (j + 1)] ? c : { cls: { ...c.cls, [r.N]: r['CLASS' + (j + 1)] }, stop: r['CLASS' + (j + 1)] === 3 ? r.N : 0 }));
      return all;
    }, []);
    $('seek').max = T.length - 1; $('clkmax').textContent = T.length - 1;
    show(0); if (auto) play();
  }

  const found = i => { const r = T[i]; return r && r.REC ? [1, 2].filter(c => r['CLASS' + c] && !r['DONE' + c]) : []; };
  function show(i) {
    k = Math.max(0, Math.min(T.length - 1, i)); const r = T[k], done = res[k].map(c => c.stop ? BIO.FIRST + 3 * c.stop : 0), f = found(k);
    const at = r.ADDR ? lastBase(r) : 0, first = Math.min(...[r.FIRST1, r.FIRST2].filter(Boolean));
    const mut = r.SHOW && isFinite(first) ? Math.min(...view.muts().flat().filter(i => i >= BIO.FIRST + 3 * first - 3)) : at;   // finish on the mutation
    view.go(at, done, f.some(c => r['CLASS' + c] > 1), mut);
    STRIP.draw(r, res[k]); SCHEM.draw(r); if (!$('waves').hidden) WAVE.draw(T, k);
    $('clk').textContent = k; $('seek').value = k; $('back').disabled = !k; $('step').disabled = $('end').disabled = k === T.length - 1;
    $('say').textContent = say(r); verdict(r); button();
  }

  function say(r) {
    const s = stateOf(r), t = BIO.unpack(r.TRIP_REF), S = seqs();
    if (!k) return isOwn ? 'Your own patient. Press Scan and the circuit will judge your change.' : `${BIO.PATIENTS[slot]}. Press Scan to send both gene copies through the circuit.`;
    if (s === 1) return r.ATG ? 'ATG found. The gene starts here, so the circuit now counts letters in threes.' : r.ADDR < 3 ? 'SEARCH: one letter goes into the shift registers on every clock.' : `SEARCH: the last three letters are ${t}. The circuit is waiting for ATG, the start signal.`;
    if (s === 2) {
      const f = found(k);
      if (f.length) {
        const w = f.map(c => `${f.length === 2 && BIO.codon(S[0], r.N) === BIO.codon(S[1], r.N) ? '' : 'copy ' + c + ', '}${BIO.change(healthy, S[c - 1], r.N)}`);
        const text = new Set(w).size === 1 && f.length === 2 ? 'both copies, ' + w[0] : w.join('; ');
        return `Codon ${r.N}, ${text}. Result: ${[...new Set(f.map(c => BIO.CLASS[r['CLASS' + c]]))].join(' and ')}.`;
      }
      if (r.REC) return `Codon ${r.N} is complete: ${t} means ${BIO.NAMES[BIO.aa(t)]}. ${r.DONE1 || r.DONE2 ? `Copy ${r.DONE1 ? 2 : 1} matches, copy ${r.DONE1 ? 1 : 2} has already stopped.` : 'Both copies match the healthy gene.'}`;
      return `READ: letter ${r.M1 ? 2 : 1} of 3 for codon ${r.N + 1}.`;
    }
    if (s === 3) return r.DONE1 && r.DONE2 ? `Both copies hit an early STOP, so the circuit finishes at codon ${r.N} without reading the rest.` : 'Codon 50 has been read. The results are locked in.';
    return `REPORT: finished in ${T.length - 1} clocks.`;
  }

  function verdict(r) {
    const box = $('verdict'), v = r.NORMAL ? 'NORMAL' : r.CARRIER ? 'CARRIER' : r.AFFECTED ? 'AFFECTED' : '', S = seqs();
    const recs = [1, 2].map(c => ({ first: r['FIRST' + c], count: r['COUNT' + c], worst: r['WORST' + c], done: r['DONE' + c] }));
    if (!v) recs.forEach((c, i) => { const m = res[k][i].cls, n = Object.keys(m).map(Number); c.first = Math.min(...n); c.count = n.length; c.worst = Math.max(0, ...Object.values(m)); });
    box.className = v ? 'done ' + v : '';
    $('copies').innerHTML = recs.map((c, i) => `<div><b>Copy ${i + 1}</b><span>${!c.count ? (v ? 'no change' : k ? 'no change so far' : 'not read yet') : `codon ${c.first}, ${BIO.CLASS[c.worst]}${c.count > 1 ? ` (${c.count} changes)` : ''}${v ? '. ' + BIO.change(healthy, S[i], c.first) : ''}`}</span></div>`).join('');
    $('map').hidden = !!v;
    if (!v) {
      $('map').innerHTML = [0, 1].map(j => `<div>${Array.from({ length: 50 }, (_, i) => { const c = res[k][j].cls[i + 1], s = res[k][j].stop; return `<i class="${c > 1 ? 'bad' : c ? 'sil' : s && i >= s ? 'skip' : i < r.N ? 'ok' : ''}"></i>`; }).join('')}</div>`).join('');
      $('vword').textContent = isOwn ? 'Your own patient' : BIO.PATIENTS[slot]; $('vbody').textContent = $('vsrc').textContent = ''; $('cells').hidden = true;
      $('vwhy').textContent = !k ? 'Not scanned yet' : stateOf(r) === 1 ? 'Looking for the start of the gene' : `${r.N} of 50 codons checked`; return;
    }
    const b = BIO.body(...recs.map((c, i) => BIO.allele(healthy, S[i], c)));
    $('vword').textContent = v;
    $('vwhy').textContent = v === 'AFFECTED' ? 'Both gene copies have a harmful change.' : v === 'CARRIER' ? 'One copy has a harmful change and the other still works.' : recs.some(c => c.count) ? 'The DNA changed, but the protein stays the same.' : 'Neither copy has a change.';
    $('vbody').textContent = b.text; $('vsrc').textContent = src;
    $('cells').hidden = !b.look || !cells; if (b.look && cells) cells.show(b.look);
  }

  function button() { $('scan').textContent = playing ? 'Pause' : k === 0 ? 'Scan' : k === T.length - 1 ? 'Scan again' : 'Resume'; document.body.classList.toggle('paused', !playing); }
  function play() { if (!T.length) return; if (k === T.length - 1) show(0); playing = true; due = performance.now() + 250; button(); }
  function pause() { playing = false; button(); }
  (function loop(now) {
    requestAnimationFrame(loop);
    if (!playing || now < due) return;
    const rate = RATES[$('speed').value], gap = 1000 / rate;
    let n = Math.min(4, 1 + Math.floor((now - due) / gap)), i = k;       // catch up after a slow frame, but never jump past a mutation
    while (n-- && i < T.length - 1) { i++; if (found(i).length) break; }
    show(i); due = now + (found(i).length ? Math.max(gap, 1900) : T[i].ATG ? Math.max(gap, 900) : gap);
    if (k === T.length - 1) pause();
  })(0);

  function edit(copy, i) {
    if (!isOwn) { own = [...stored[slot]]; isOwn = true; }
    const s = own[copy], b = 'ACGT'['ACGT'.indexOf(s[i]) + 1 & 3], left = $('strip').scrollLeft;
    own[copy] = s.slice(0, i) + b + s.slice(i + 1);
    const back = () => { STRIP.hold(left); document.querySelector(`[data-c="${copy}"][data-i="${i}"]`)?.focus({ preventScroll: true }); };
    load().then(back);
  }
  function pick(p) { if (p === 8) { own = own || [healthy, healthy]; isOwn = true; } else { slot = p; isOwn = false; own = null; } load(); }
  function drawList() {
    const cur = isOwn ? 8 : slot;
    $('list').innerHTML = [...BIO.PATIENTS, 'Your own: click any DNA letter to change it'].map((n, i) => `<button type="button" role="radio" id="p${i}" aria-checked="${i === cur}"><b>${i < 8 ? i : '+'}</b>${n}</button>`).join('');
  }
  $('list').onclick = e => { const b = e.target.closest('button'); if (b) { pick(+b.id.slice(1)); $(b.id).focus(); } };
  $('scan').onclick = () => playing ? pause() : play();
  const step = d => { pause(); if (T.length) show(k + d); };
  $('back').onclick = () => step(-1); $('step').onclick = () => step(1); $('end').onclick = () => step(999);
  $('seek').oninput = e => { pause(); show(+e.target.value); };
  const speed = () => $('hz').textContent = RATES[$('speed').value] + ' per second'; $('speed').oninput = speed; speed();
  const tab = w => { $('blocks').hidden = w; $('waves').hidden = !w; $('tab-blocks').setAttribute('aria-selected', !w); $('tab-waves').setAttribute('aria-selected', w); if (w && T.length) WAVE.draw(T, k); };
  $('tab-blocks').onclick = () => tab(false); $('tab-waves').onclick = () => tab(true);
  $('full').hidden = !document.fullscreenEnabled;
  $('full').onclick = () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()).catch(() => {});
  addEventListener('keydown', e => {
    if (e.ctrlKey || e.metaKey || e.altKey || e.target.type === 'range') return;
    if (e.key === ' ' && e.target.tagName !== 'BUTTON') { e.preventDefault(); $('scan').click(); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); step(1); } else if (e.key === 'ArrowLeft') { e.preventDefault(); step(-1); }
    else if (/^[0-7]$/.test(e.key)) pick(+e.key);
  });

  // Flags that follow a mutated letter in the 3D view
  function labels(where) {
    if (!T.length) return;
    const here = view.at(), w = $('stage').clientWidth, left = w < 600 ? 10 : 190;
    [0, 1].forEach(j => {
      const near = view.muts()[j].map(i => [i, ...where(j, i)]).filter(([, x]) => x > left && x < w - 60).sort((a, b) => Math.abs(a[0] - here) - Math.abs(b[0] - here))[0], f = $('flag' + (j + 1));
      f.hidden = !near; if (!near) return;
      const [i, x, y] = near, quiet = view.quiet(j, i);
      f.className = 'flag' + (quiet ? ' quiet' : ''); f.textContent = `${healthy[i]} → ${seqs()[j][i]}`;
      f.style.transform = `translate(${x + 26}px,${y}px) translate(0,-50%)`;
    });
  }

  (async () => {
    badge('Running the gates of DNA_Detector.circ');
    if (/^(localhost|127\.0\.0\.1)$/.test(location.hostname)) try { const r = await fetch('api/health'); if (r.ok) { live = await r.json(); badge(`Live: Logisim ${live.version}`); } } catch {}
    load();
  })();
}
