import os, re, sys, json, collections
P = sys.argv[1]
OUT = 'build/native_digest'
lanes = sorted(d for d in os.listdir(P) if re.fullmatch(r'N\d\d', d))
bul = re.compile(r'^(?:[-*]\s*)?\[(直接|强推断|未解决|假设)\]\s*(.*)$')
summary = {}
total_bytes = 0
for d in lanes:
    rp = os.path.join(P, d, 'reports')
    files = sorted(f for f in os.listdir(rp) if f.endswith('.md'))
    lines = []; stats = collections.Counter(); titles = []
    nbytes = 0
    for f in files:
        path = os.path.join(rp, f)
        t = open(path, encoding='utf-8', errors='replace').read()
        nbytes += len(t)
        m = re.match(r'#\s*(.*)', t)
        title = m.group(1).strip() if m else ''
        titles.append((f[:-3], title))
        mm = re.search(r'^##\s*结论\s*\n(.*?)(?=\n##\s|\Z)', t, re.S | re.M)
        concl = mm.group(1) if mm else ''
        bs = []
        for ln in concl.splitlines():
            m2 = bul.match(ln.strip())
            if m2:
                stats[m2.group(1)] += 1
                bs.append((m2.group(1), re.sub(r'\s+', ' ', m2.group(2)).strip()))
        zd = ' | '.join(b for k, b in bs if k == '直接')
        qt = ' | '.join(b for k, b in bs if k != '直接')
        nhex = len(re.findall(r'0x[0-9a-fA-F]{4,}', t))
        lines.append(f"[{f[:-3]}] {title}\n  +{zd[:420]}\n  !{qt[:260]}\n  #hex={nhex}")
    with open(os.path.join(OUT, d + '.txt'), 'w', encoding='utf-8') as w:
        w.write(f"### {d} reports={len(files)} bytes={nbytes} stats={dict(stats)}\n")
        w.write("### titles: " + ' ;; '.join(f"{i}:{t}" for i, t in titles[-6:]) + "\n\n")
        w.write('\n'.join(lines) + '\n')
    summary[d] = {'files': len(files), 'bytes': nbytes, 'stats': dict(stats),
                  'titles': [t for _, t in titles]}
    total_bytes += nbytes
    print(d, len(files), dict(stats))
json.dump(summary, open(os.path.join(OUT, 'summary_n.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('TOTAL bytes', total_bytes)
