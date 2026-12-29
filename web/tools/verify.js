// Compares the browser engine with real Logisim: all 44 recorded wires, on every clock.
//   node web/tools/verify.js path/to/logisim-evolution-x.y.z-all.jar [random pairs, default 150]
const { spawn } = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
const web = path.join(__dirname, '..'), root = path.join(web, '..');
globalThis.window = globalThis;
eval(fs.readFileSync(path.join(web, 'js/netlist.js'), 'utf8'));
const engine = require('../js/engine.js')(NETLIST);
const [jar, pairs = 150] = process.argv.slice(2);
const healthy = engine.read(0, 0, 165), jobs = [...Array(8).keys()].map(p => [p]);
const put = (s, i, b) => s.slice(0, i) + b + s.slice(i + 1);
for (let i = 15; i < 165; i++) for (const b of 'ACGT') if (b !== healthy[i])
  jobs.push(i % 2 ? [i % 8, put(healthy, i, b), healthy] : [i % 8, healthy, put(healthy, i, b)]);
const singles = jobs.length - 8;
let seed = 7; const rnd = n => (seed = (seed * 48271) % 2147483647) % n;
for (let k = 0; k < +pairs; k++) {
  const mut = () => { let s = healthy; for (let n = rnd(4); n--;) s = put(s, 15 + rnd(150), 'ACGT'[rnd(4)]); return s; };
  jobs.push([rnd(8), mut(), mut()]);
}
const n = Math.max(1, Math.min(8, os.cpus().length)), parts = Array.from({ length: n }, (_, i) => jobs.filter((_, j) => j % n === i));
const cp = [jar, path.join(web, 'live/bridge.jar')].join(path.delimiter);
let clocks = 0, bad = 0, done = 0;
Promise.all(parts.map(part => new Promise((ok, fail) => {
  const p = spawn('java', ['-cp', cp, 'LogisimBridge', '--batch', path.join(root, 'logisim/DNA_Detector.circ')], { stdio: ['pipe', 'pipe', 'ignore'] });
  let out = ''; p.stdout.on('data', d => out += d);
  p.on('close', () => {
    const got = out.split('\n').filter(l => l.startsWith('TRACE ')).map(l => l.slice(6));
    if (got.length !== part.length) return fail(new Error(`Logisim answered ${got.length} of ${part.length} runs`));
    part.forEach((j, i) => { const t = engine.run(...j); clocks += t.length; done++; if (JSON.stringify(t) !== got[i]) { if (bad++ < 3) console.log('MISMATCH patient slot', j[0]); } });
    ok();
  });
  p.stdin.end(part.map(j => j.join(' ')).join('\n') + '\n');
}))).then(() => {
  console.log(`${done} runs (8 patients, ${singles} single-letter changes, ${pairs} random pairs), ${clocks} clock samples x ${engine.names.length} wires: ${bad} mismatched runs`);
  process.exit(bad ? 1 : 0);
});
