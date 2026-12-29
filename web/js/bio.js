// Biology lookups and the plain-English text. The verdict itself never comes from here: it is read from the circuit.
const BIO = (() => {
  const LEAD = 12, FIRST = 15, LEN = 165;                       // bases before ATG, first base of codon 1, total
  const AA = 'FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG', O = 'TCAG';
  const NAMES = { A: 'alanine', R: 'arginine', N: 'asparagine', D: 'aspartate', C: 'cysteine', Q: 'glutamine', E: 'glutamate', G: 'glycine', H: 'histidine', I: 'isoleucine', L: 'leucine', K: 'lysine', M: 'methionine', F: 'phenylalanine', P: 'proline', S: 'serine', T: 'threonine', W: 'tryptophan', Y: 'tyrosine', V: 'valine', '*': 'STOP' };
  const SHORT = { A: 'Ala', R: 'Arg', N: 'Asn', D: 'Asp', C: 'Cys', Q: 'Gln', E: 'Glu', G: 'Gly', H: 'His', I: 'Ile', L: 'Leu', K: 'Lys', M: 'Met', F: 'Phe', P: 'Pro', S: 'Ser', T: 'Thr', W: 'Trp', Y: 'Tyr', V: 'Val', '*': 'STOP' };
  const aa = c => AA[16 * O.indexOf(c[0]) + 4 * O.indexOf(c[1]) + O.indexOf(c[2])];
  const codon = (seq, n) => seq.slice(FIRST + 3 * (n - 1), FIRST + 3 * n);
  const unpack = v => 'ACGT'[v >> 4 & 3] + 'ACGT'[v >> 2 & 3] + 'ACGT'[v & 3];
  const CLASS = ['no change', 'silent', 'missense', 'nonsense'];
  const PATIENTS = ['Healthy', 'Silent change, one copy', 'Sickle-cell trait', 'Sickle-cell disease', 'Beta-thalassaemia trait', 'Beta-thalassaemia major', 'Sickle / beta-thalassaemia', 'HbE / beta-thalassaemia'];

  // Which stored disease allele a copy carries, if it has exactly the change we know about
  function allele(healthy, seq, rec) {
    if (rec.worst < 2) return 'ok';
    if (rec.done) return 'stop';
    if (rec.count > 1) return 'other';
    const c = codon(seq, rec.first);
    if (rec.first === 6 && c === 'GTG') return 'S';
    if (rec.first === 26 && c === 'AAG') return 'E';
    return 'other';
  }
  // look: cell shape for the illustration. sick = share of sickled cells, pale/small for thalassaemia, few = anaemia
  function body(a, b) {
    const k = [a, b].sort().join('+');
    return {
      'ok+ok': { look: { n: 1 }, text: 'Red cells are round and carry oxygen normally.' },
      'S+ok': { look: { n: 1 }, text: 'Sickle-cell trait: cells normally stay round, but the gene can be passed on to children.' },
      'S+S': { look: { n: .75, sick: .6 }, text: 'Sickle-cell disease: red cells bend into a sickle shape and block small blood vessels.' },
      'ok+stop': { look: { n: 1, small: .84, pale: .3 }, text: 'Beta-thalassaemia trait: cells are a little small and pale, usually with mild or no symptoms.' },
      'stop+stop': { look: { n: .4, small: .68, pale: .75 }, text: 'Beta-thalassaemia major: almost no beta-globin is made, so red cells are few, small and pale.' },
      'S+stop': { look: { n: .6, small: .8, pale: .4, sick: .5 }, text: 'Sickle beta-thalassaemia: some cells sickle, and the rest are small and pale.' },
      'E+stop': { look: { n: .5, small: .72, pale: .6 }, text: 'HbE beta-thalassaemia: red cells are few, small and pale.' },
      'E+ok': { look: { n: 1, small: .92, pale: .1 }, text: 'HbE trait: cells are slightly small, usually with no symptoms.' },
    }[k] || { look: null, text: 'The circuit calls any missense change harmful. Whether this exact change causes disease would need a lab database.' };
  }
  function change(healthy, seq, n) {
    const a = codon(healthy, n), b = codon(seq, n), x = NAMES[aa(a)], y = NAMES[aa(b)];
    if (a === b) return '';
    if (x === y) return `${a} became ${b}, but both mean ${x}`;
    return y === 'STOP' ? `${a} became ${b}, which means STOP` : `${a} became ${b}, so ${x} turns into ${y}`;
  }
  return { LEAD, FIRST, LEN, aa, codon, unpack, SHORT, NAMES, CLASS, PATIENTS, allele, body, change };
})();
