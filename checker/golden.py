"""Golden reference: biology rules only (no circuit details)."""
LEADER = "CAAACAGACACC"          # last 12 bases of the HBB 5' UTR before ATG
CDS = ("ATG" "GTGCATCTGACTCCTGAGGAGAAGTCTGCCGTTACTGCCCTGTGGGGCAAGGTGAACGTGGATGAAGTTGGTGGTGAGGCC"
       "CTGGGCAGGCTGCTGGTGGTCTACCCTTGGACCCAGAGGTTCTTTGAGTCCTTTGGGGATCTGTCCACT")
HEALTHY = LEADER + CDS[:3 + 150]
BASES = "ACGT"
CODE = {}
_aa = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
_n = "TCAG"
for i, a in enumerate(_n):
    for j, b in enumerate(_n):
        for k, c in enumerate(_n):
            CODE[a + b + c] = _aa[16 * i + 4 * j + k]
AA_LIST = sorted(set(_aa) - {"*"})          # 20 amino acids, alphabetical
def aa_code(aa): return 31 if aa == "*" else AA_LIST.index(aa)
NORMAL, SILENT, MISSENSE, NONSENSE = 0, 1, 2, 3
NAMES = ["NORMAL", "SILENT", "MISSENSE", "NONSENSE"]
def classify(ref, pat):
    if ref == pat: return NORMAL
    a, b = CODE[ref], CODE[pat]
    if a == b: return SILENT
    if b == "*" and a != "*": return NONSENSE
    return MISSENSE
def codons(seq):
    s = seq[len(LEADER) + 3:]
    return [s[3 * i:3 * i + 3] for i in range(50)]
def analyse(copy):
    """Per copy: list of (triplet no, class) for changes, first pos, count, worst, stop triplet."""
    first = 0; count = 0; worst = 0; stop_at = None
    for n, (r, p) in enumerate(zip(codons(HEALTHY), codons(copy)), 1):
        c = classify(r, p)
        if c:
            count += 1; worst = max(worst, c)
            if not first: first = n
        if c == NONSENSE:
            stop_at = n; break
    return dict(first=first, count=count, worst=worst, stop=stop_at)
def mutate(seq, triplet, pos, base):
    i = len(LEADER) + 3 + 3 * (triplet - 1) + pos
    return seq[:i] + base + seq[i + 1:]
def protein():
    return "".join(CODE[c] for c in codons(HEALTHY))
if __name__ == "__main__":
    assert len(HEALTHY) == 165, len(HEALTHY)
    print(protein(), len(protein()))
    from collections import Counter
    cnt = Counter()
    for t in range(1, 51):
        for p in range(3):
            for b in BASES:
                ref = codons(HEALTHY)[t - 1]
                if ref[p] == b: continue
                m = ref[:p] + b + ref[p + 1:]
                cnt[NAMES[classify(ref, m)]] += 1
    print(cnt, sum(cnt.values()))
    print(codons(HEALTHY)[5], codons(HEALTHY)[14])
