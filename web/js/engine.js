// Gate-level simulator for the netlist exported from DNA_Detector.circ.
// Every AND/OR/NOT gate, flip-flop, register, comparator, adder and ROM is evaluated on every clock.
(function (root) {
  const BASES = 'ACGT';
  function createEngine(net) {
    const names = Object.keys(net.signals);
    const isPatientRom = p => p[0] === 'ROM' && p[1].length === 4096;
    const roms = net.prims.map(p => p[0] === 'ROM' ? Uint8Array.from(p[1].match(/../g), h => parseInt(h, 16)) : null);
    const patientRoms = net.prims.map((p, i) => isPatientRom(p) ? i : -1).filter(i => i >= 0);
    // copy 1's ROM is the one that drives BASE_1
    patientRoms.sort((a, b) => (net.prims[b][3].D[0] === net.signals.BASE_1[0]) - (net.prims[a][3].D[0] === net.signals.BASE_1[0]));
    const read = (copy, slot, len) => Array.from(roms[patientRoms[copy]].subarray(slot * 256, slot * 256 + len), v => BASES[v]).join('');

    function run(patient, c1, c2) {
      const v = new Uint8Array(net.nets), st = new Int32Array(net.prims.length);
      const mem = roms.slice();
      if (c1) [c1, c2].forEach((seq, k) => {
        const m = mem[patientRoms[k]].slice();
        for (let i = 0; i < seq.length; i++) m[patient * 256 + i] = BASES.indexOf(seq[i]);
        mem[patientRoms[k]] = m;
      });
      const src = { CLK: 0, Start: 1, Reset: 0, PATIENT: patient };
      const get = (bits, float = 0) => { let x = 0; for (let k = 0; k < bits.length; k++) x |= (bits[k] < 0 ? float : v[bits[k]]) << k; return x; };
      const put = (bits, x) => { for (let k = 0; k < bits.length; k++) if (bits[k] >= 0) v[bits[k]] = (x >> k) & 1; };
      function settle() {
        net.prims.forEach(([t, x, i, o], n) => {
          switch (t) {
            case 'SRC': put(o.out, src[x]); break;
            case 'CONST': put(o.out, x); break;
            case 'AND': { let r = 1; for (const k in i) r &= get(i[k]); put(o.out, r); break; }
            case 'OR': { let r = 0; for (const k in i) r |= get(i[k]); put(o.out, r); break; }
            case 'NOT': put(o.out, 1 - get(i.in)); break;
            case 'DFF': put(o.Q, st[n]); put(o.nQ, 1 - st[n]); break;
            case 'REG': if (get(i.CLR)) st[n] = 0; put(o.Q, st[n]); break;
            case 'CMP': { const a = get(i.A), b = get(i.B); put(o.GT, +(a > b)); put(o.EQ, +(a === b)); put(o.LT, +(a < b)); break; }
            case 'ADD': { const r = get(i.A) + get(i.B) + get(i.Cin); put(o.S, r); put(o.Cout, r >> o.S.length); break; }
            case 'ROM': put(o.D, mem[n][get(i.A)]); break;
          }
        });
      }
      function tick() {
        const next = net.prims.map(([t, , i], n) =>
          t === 'DFF' ? get(i.D) : t === 'REG' ? (get(i.CLR) ? 0 : get(i.EN, 1) ? get(i.D) : st[n]) : 0);
        st.set(next); settle();
      }
      settle();
      const trace = [];
      for (;;) {
        const row = names.map(s => get(net.signals[s]));
        trace.push(row);
        if (row[names.indexOf('SHOW')]) return trace;
        if (trace.length > 400) throw new Error('The circuit never reached REPORT');
        tick();
        if (src.Start) { src.Start = 0; settle(); }
      }
    }
    return { names, run, read, parts: net.prims.length };
  }
  root.createEngine = createEngine;
  if (typeof module !== 'undefined') module.exports = createEngine;
})(typeof window !== 'undefined' ? window : globalThis);
