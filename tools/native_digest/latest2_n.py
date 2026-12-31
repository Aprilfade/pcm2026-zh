import os, re, sys
P = sys.argv[1]
lanes = sorted(d for d in os.listdir(P) if re.fullmatch(r'N\d\d', d))
bul = re.compile(r'^(?:[-*]\s*)?\[(直接|强推断|未解决|假设)\]\s*(.*)$')
out = []
for d in lanes:
    rp = os.path.join(P, d, 'reports')
    fs = sorted(f for f in os.listdir(rp) if f.endswith('.md'))
    out.append(f"===== {d} ({len(fs)}) =====")
    for f in fs[-2:]:
        t = open(os.path.join(rp, f), encoding='utf-8', errors='replace').read()
        title = re.match(r'#\s*(.*)', t).group(1).strip()
        mm = re.search(r'^##\s*结论\s*\n(.*?)(?=\n##\s|\Z)', t, re.S | re.M)
        concl = mm.group(1) if mm else ''
        out.append(f"[{title[:96]}]")
        for ln in concl.splitlines():
            m = bul.match(ln.strip())
            if m:
                out.append("  " + re.sub(r"\s+"," ",ln.strip())[:260])
open('build/native_digest/latest2_n.txt', 'w', encoding='utf-8').write('\n'.join(out))
print(len(out), 'lines', sum(len(x) for x in out), 'chars')
