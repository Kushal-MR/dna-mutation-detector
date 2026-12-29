// Codon strip, block diagram and waveform. Each draws one clock sample (an object of wire name -> value).
const $ = id => document.getElementById(id);
const STATES = ['IDLE', 'SEARCH', 'READ', 'STOP', 'REPORT'];
const stateOf = r => r.ST2 * 4 + r.ST1 * 2 + r.ST0;
const lastBase = r => Math.min(BIO.LEN - 1, r.ADDR - 1);          // index of the letter most recently shifted in
const frameOf = r => r.ADDR ? Math.floor(lastBase(r) / 3) : 0;     // 0-3 before the gene, 4 = ATG, 5.. = codon 1..

const STRIP = (() => {
  let cells = [], frame = -1, goal = null;
  const box = $('strip');
  function load(healthy, seqs, onEdit) {
    const letters = (seq, f, row) => [0, 1, 2].map(j => {
      const i = f * 3 + j, mut = row && seq[i] !== healthy[i] ? ' mut' : '', col = mut ? '' : ` style="color:var(--${seq[i]})"`;
      return row && f > 4 ? `<button type="button" class="cod-l${mut}"${col} data-c="${row - 1}" data-i="${i}" title="Change this letter" aria-label="Copy ${row}, codon ${f - 4}, letter ${j + 1}: ${seq[i]}. Change it">${seq[i]}</button>` : `<i class="${mut}"${col}>${seq[i]}</i>`;
    }).join('');
    const line = (name, cls, cell) => `<div class="row ${cls}"><span>${name}</span>${Array.from({ length: 55 }, (_, f) => cell(f)).join('')}</div>`;
    const row = (name, seq, k) => line(name, '', f => {
      const c = seq.slice(f * 3, f * 3 + 3);
      return `<div class="cod"><div>${letters(seq, f, k)}</div><small>${f < 4 ? '·' : f === 4 ? 'START' : BIO.SHORT[BIO.aa(c)]}</small></div>`;
    });
    $('rows').innerHTML = line('Codon', 'num', f => `<div class="cod">${f < 4 ? '' : f === 4 ? 'start' : f - 4}</div>`) + row('Healthy', healthy, 0) + row('Copy 1', seqs[0], 1) + row('Copy 2', seqs[1], 2);
    cells = [...$('rows').children].map(r => [...r.children].slice(1)); frame = -1;
    $('rows').onclick = e => { const b = e.target.closest('[data-i]'); if (b) onEdit(+b.dataset.c, +b.dataset.i); };
  }
  // results[copy][codon] = class, only for codons already recorded
  function draw(r, results) {
    const now = frameOf(r), show = r.SHOW;
    cells.forEach((row, k) => row.forEach((c, f) => {
      const cl = k > 1 ? results[k - 2].cls[f - 4] : 0, stop = k > 1 && results[k - 2].stop, skip = stop && f - 4 > stop;
      c.className = 'cod' + (f < now || (f === now && show) ? ' read' : '') + (f === now && r.ADDR && !show ? ' now' : '') + (skip ? ' skip' : '') + (cl === 1 ? ' sil' : cl > 1 ? ' bad' : '');
    }));
    const first = Math.min(...[r.FIRST1, r.FIRST2].filter(Boolean)), look = show && isFinite(first) ? first + 4 : now;   // end on the mutation
    if (look !== frame) { frame = look; center(look); }
  }
  function center(f) {
    const c = cells[1][f]; if (!c) return;
    goal = Math.max(0, c.offsetLeft - (box.clientWidth - 84) / 2 - 84 + c.offsetWidth / 2);
  }
  const ease = () => {
    if (goal !== null) { const d = goal - box.scrollLeft; if (Math.abs(d) < 2) { box.scrollLeft = goal; goal = null; } else box.scrollLeft += Math.sign(d) * Math.max(1, Math.abs(d) * .22); }
    requestAnimationFrame(ease);
  };
  for (const e of ['wheel', 'pointerdown', 'keydown']) box.addEventListener(e, () => goal = null, { passive: true });
  requestAnimationFrame(ease);
  return { load, draw, center, hold(x) { goal = null; box.scrollLeft = x; } };
})();

const SCHEM = (() => {
  const box = (id, x, y, w, h, name) => `<rect class="b" id="b-${id}" x="${x}" y="${y}" width="${w}" height="${h}" rx="7"/><text class="t" x="${x + 9}" y="${y + 16}">${name}</text>`;
  const val = (id, x, y, cls = 'v', a = 'start') => `<text class="${cls}" id="v-${id}" x="${x}" y="${y}" text-anchor="${a}"></text>`;
  const wire = (id, d) => `<path class="w" id="w-${id}" d="${d}"/>`;
  const rows = [['REF', 130, 'Healthy ROM', 'Shift register'], ['1', 170, 'Copy 1 ROM', 'Shift register'], ['2', 210, 'Copy 2 ROM', 'Shift register']];
  $('schem').innerHTML =
    [['1  Read the DNA', 0], ['2  Make codons', 215], ['3  Control', 450], ['4  Compare and record', 645], ['5  Decide', 880]].map(([t, x]) => `<text class="h" x="${x}" y="15">${t}</text>`).join('') +
    wire('addr', 'M14 72V226H30M14 146H30M14 186H30') + rows.map(([k, y]) => wire('base' + k, `M190 ${y + 16}H215`)).join('') +
    wire('atg', 'M247 130V92') + wire('frame', 'M425 60H450') +
    wire('tripREF', 'M425 146H630V178H645M630 178V218H645') + wire('trip1', 'M425 192H645') + wire('trip2', 'M425 232H645') +
    wire('rec', 'M620 101H742V226H750M742 186H750') + wire('cls1', 'M733 176H750') + wire('cls2', 'M733 236H750') +
    wire('harm1', 'M856 186H880') + wire('harm2', 'M856 226H880') +
    box('addr', 0, 28, 190, 44, 'Address counter') + val('addr', 9, 62) +
    rows.map(([k, y, a, b]) => box('rom' + k, 30, y, 160, 32, '') + `<text class="t" x="39" y="${y + 21}">${a}</text>` + val('base' + k, 181, y + 21, 'v', 'end') +
      box('reg' + k, 215, y, 210, 32, '') + `<text class="t" x="224" y="${y + 21}">${b}</text>` + [0, 1, 2].map(j => val('t' + k + j, 350 + j * 27, y + 23, 'big', 'middle')).join('')).join('') +
    box('atg', 215, 28, 64, 64, 'ATG?') + val('atg', 247, 74, 'big', 'middle') + box('mod', 287, 28, 64, 64, 'Mod-3') + val('mod', 319, 74, 'big', 'middle') + box('n', 359, 28, 66, 64, 'Codon') + val('n', 392, 74, 'big', 'middle') +
    STATES.map((s, i) => { const x = 450 + (i % 3) * 58, y = i < 3 ? 28 : 58, w = i < 3 ? 54 : 83, X = i < 3 ? x : 450 + (i - 3) * 87; return `<rect class="b" id="b-s${i}" x="${X}" y="${y}" width="${w}" height="26" rx="13"/><text x="${X + w / 2}" y="${y + 17}" text-anchor="middle" style="font-size:${s === 'SEARCH' ? 11.5 : 12.5}px">${s}</text>`; }).join('') +
    box('rec', 450, 88, 170, 26, '') + '<text class="t" x="459" y="105">REC, codon ready</text>' + val('rec', 611, 106, 'v', 'end') +
    ['Same codon: no change', 'Same amino acid: silent', 'New amino acid: missense', 'Early STOP: nonsense'].map((t, i) => `<rect id="b-r${i}" class="b" x="645" y="${25 + i * 18}" width="211" height="17" rx="4" style="stroke-width:0"/><text x="652" y="${38 + i * 18}">${t}</text>`).join('') +
    ['1', '2'].map((k, i) => { const y = 170 + i * 40; return box('cl' + k, 645, y, 88, 32, '') + val('cl' + k, 689, y + 21, 'v', 'middle') + box('rc' + k, 750, y, 106, 32, '') + val('rc' + k, 803, y + 21, 'v', 'middle'); }).join('') +
    '<text class="t" x="645" y="163">Classifier</text><text class="t" x="762" y="163">Recorder</text>' +
    '<text class="t" x="880" y="42">Harmful copies</text>' + val('harm', 880, 88, 'big') + ['NORMAL', 'CARRIER', 'AFFECTED'].map((t, i) => `<rect class="b" id="b-g${i}" x="880" y="${130 + i * 38}" width="160" height="34" rx="7"/><text class="h" x="960" y="${152 + i * 38}" text-anchor="middle">${t}</text>`).join('');
  const el = {}; $('schem').querySelectorAll('[id]').forEach(e => el[e.id] = e);
  el['v-harm'].style.fontSize = '44px';
  const on = (id, a, hit) => { const e = el[id], base = id[0] === 'w' ? 'w' : 'b'; e.setAttribute('class', base + (hit ? ' hit' : a ? ' on' : '')); };
  const txt = (id, t) => { const e = el['v-' + id]; if (e.textContent !== t) e.textContent = t; };
  function draw(r) {
    const s = stateOf(r), run = s === 1 || s === 2, cls = [0, r.CLASS1, r.CLASS2], done = [0, r.DONE1, r.DONE2], rec = !!r.REC, L = 'ACGT', b2 = v => v.toString(2).padStart(2, '0');
    txt('addr', `letter ${r.ADDR}  ${r.ADDR.toString(2).padStart(8, '0')}`); on('b-addr', r.SHIFT); on('w-addr', run);
    const hit = k => rec && !done[k] && cls[k] > 1;
    for (const k of ['REF', '1', '2']) {
      const b = r['BASE_' + k], t = BIO.unpack(r['TRIP_' + k]), bad = k !== 'REF' && hit(+k);
      txt('base' + k, `${L[b]} ${b2(b)}`); [0, 1, 2].forEach(j => { txt('t' + k + j, t[j]); el[`v-t${k}${j}`].style.fill = `var(--${t[j]})`; });
      on('b-rom' + k, run); on('w-base' + k, run); on('b-reg' + k, run, bad); on('w-trip' + k, rec, bad);
    }
    txt('atg', r.ATG ? 'YES' : 'no'); on('b-atg', r.ATG); on('w-atg', s === 1);
    txt('mod', `${r.M1}${r.M0}`); on('b-mod', s === 2); txt('n', String(r.N)); on('b-n', rec); on('w-frame', run);
    for (let i = 0; i < 5; i++) on('b-s' + i, i === s);
    txt('rec', rec ? '1' : '0'); on('b-rec', rec); on('w-rec', rec);
    for (let i = 0; i < 4; i++) on('b-r' + i, rec && [1, 2].some(k => !done[k] && cls[k] === i), i > 1 && rec && [1, 2].some(k => !done[k] && cls[k] === i));
    for (const k of [1, 2]) {
      txt('cl' + k, done[k] ? 'stopped' : rec ? ['same', 'silent', 'missense', 'nonsense'][cls[k]] : '·'); on('b-cl' + k, rec && !done[k], hit(k)); on('w-cls' + k, rec && !done[k], hit(k));
      const c = r['COUNT' + k], w = r['WORST' + k]; txt('rc' + k, c ? `#${r['FIRST' + k]}  x${c}` : 'none'); on('b-rc' + k, c, w > 1); on('w-harm' + k, 0, r['HARM' + k]);
    }
    txt('harm', String(r.HARM1 + r.HARM2)); on('b-g0', r.NORMAL); on('b-g1', r.CARRIER); on('b-g2', 0, r.AFFECTED);
  }
  return { draw };
})();

const WAVE = (() => {
  const X0 = 78, SPAN = 40, W = (1040 - X0) / SPAN, H = 25;
  const S = [['CLK'], ['START', r => r.S], ['State', stateOf, v => STATES[v]], ['Letter', r => r.ADDR, String], ['ATG', r => r.ATG], ['REC', r => r.REC], ['Codon', r => r.N, String], ['Worst 1', r => r.WORST1, v => BIO.CLASS[v]], ['Worst 2', r => r.WORST2, v => BIO.CLASS[v]], ['Harmful', r => r.HARM1 + r.HARM2, String]];
  function draw(T, k) {
    const from = Math.max(0, Math.min(k - 20, T.length - SPAN)), to = Math.min(T.length, from + SPAN); let h = '';
    S.forEach(([name, get, fmt], i) => {
      const y = i * H + 4, hi = y + 2, lo = y + H - 7; h += `<text class="t" x="0" y="${y + 15}">${name}</text>`;
      if (!get || !fmt) {
        let d = '';
        for (let c = from; c < to; c++) { const x = X0 + (c - from) * W; d += get ? `${d ? 'L' : 'M'}${x} ${get(T[c]) ? hi : lo}H${x + W}` : `${d ? 'L' : 'M'}${x} ${hi}H${x + W / 2}V${lo}H${x + W}`; }
        h += `<path d="${d}" fill="none" stroke="${name === 'REC' ? 'var(--mint)' : name === 'CLK' ? 'var(--soft)' : 'var(--ink)'}" stroke-width="1.6"/>`; return;
      }
      for (let c = from, e; c < to; c = e) {
        for (e = c + 1; e < to && get(T[e]) === get(T[c]); e++);
        const v = get(T[c]), x = X0 + (c - from) * W, w = (e - c) * W, t = fmt(v), bad = name.startsWith('Worst') ? v > 1 : name === 'Harmful' && v;
        h += `<rect x="${x + 1}" y="${hi}" width="${w - 2}" height="${lo - hi}" rx="4" fill="${bad ? 'var(--deep)' : '#06302f'}" stroke="var(--line)"/>` + (w > t.length * 7.4 ? `<text x="${x + w / 2}" y="${y + 14}" text-anchor="middle" style="font-size:12px">${t}</text>` : '');
      }
    });
    const x = X0 + (k - from) * W;
    $('wave').innerHTML = `<rect x="${x}" y="0" width="${W}" height="250" fill="var(--ink)" opacity=".2"/>` + h;
  }
  return { draw };
})();
