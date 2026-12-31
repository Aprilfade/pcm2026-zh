import os, re, sys, json, collections
P = sys.argv[1]
lanes = sorted(d for d in os.listdir(P) if re.fullmatch(r'N\d\d', d))
bul = re.compile(r'^(?:[-*]\s*)?\[(直接|强推断|未解决|假设)\]\s*(.*)$')
out = []
lanesym = {}
for d in lanes:
    rp = os.path.join(P, d, 'reports')
    fs = sorted(f for f in os.listdir(rp) if f.endswith('.md'))
    syms = collections.Counter()
    facts = []; seen = set()
    for f in fs:
        t = open(os.path.join(rp, f), encoding='utf-8', errors='replace').read()
        for s in re.findall(r'([A-Za-z_][A-Za-z0-9_]*(?:::[A-Za-z_][A-Za-z0-9_]*)+)', t):
            syms[s] += 1
        mm = re.search(r'^##\s*结论\s*\n(.*?)(?=\n##\s|\Z)', t, re.S | re.M)
        if not mm: continue
        for ln in mm.group(1).splitlines():
            m = bul.match(ln.strip())
            if not m or m.group(1) != '直接': continue
            s = re.sub(r'\s+', ' ', m.group(2)).strip()
            if not re.search(r'0x[0-9a-fA-F]{4,}|::[A-Za-z_]|EXT', s): continue
            key = re.sub(r'[^0-9A-Za-z一-龥]', '', s)[:45]
            if key in seen: continue
            seen.add(key); facts.append((f[:-3], s))
    pref = [x for x in facts if re.search(r'入口|RVA|新增|已完成|已确认|本批确认|本批全部', x[1])]
    sel = (pref or facts)[:9]
    lanesym[d] = syms
    out.append(f"== {d} direct_with_symbol={len(facts)} ==")
    for fid, s in sel: out.append(f" {fid[6:16]} {s[:150]}")
open('build/native_digest/highlights_n.txt', 'w', encoding='utf-8').write('\n'.join(out))
rows = {}
for d, syms in lanesym.items():
    rows[d] = ', '.join(f"{k.split('::')[-1]}({v})" for k, v in syms.most_common(10) if v >= 20)
json.dump(rows, open('build/native_digest/lanesym_n.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(out), 'lines', sum(len(x) for x in out), 'chars')
