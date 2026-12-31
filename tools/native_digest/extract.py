import os, re, sys, json, collections
P = sys.argv[1]
OUT = 'build/native_digest'
lanes = sorted(d for d in os.listdir(P) if re.fullmatch(r'M\d\d', d))
bul = re.compile(r'^(?:[-*]\s*)?\[(直接|强推断|未解决|假设)\]')
vmre = re.compile(r'#{2,4}\s*VM\s*可达性[^\n]*\n(.*?)(?=\n#{2,4}\s|\n---|\Z)', re.S)
extbl = re.compile(r'\|\s*(\d+)\s*\|\s*(\d{2,4})\s*\|\s*`?([A-Za-z_][A-Za-z0-9_]*)`?\s*\|\s*(\d+)\s*\|')
summary = {}
for d in lanes:
    rp = os.path.join(P, d, 'reports')
    files = sorted(f for f in os.listdir(rp) if f.endswith('.md'))
    lines = []
    stats = collections.Counter(); exts = collections.Counter(); extn = {}
    for f in files:
        t = open(os.path.join(rp, f), encoding='utf-8', errors='replace').read()
        m = re.match(r'#\s*(.*)', t)
        title = m.group(1).strip() if m else ''
        # conclusion section = up to next ## heading
        mm = re.search(r'^##\s*结论\s*\n(.*?)(?=\n##\s|\Z)', t, re.S | re.M)
        concl = mm.group(1) if mm else ''
        bs = []
        for ln in concl.splitlines():
            mm2 = bul.match(ln.strip())
            if mm2:
                stats[mm2.group(1)] += 1
                bs.append((mm2.group(1), re.sub(r'\s+', ' ', ln.strip())[:150]))
        vm = vmre.search(t)
        vmtxt = vm.group(1) if vm else ''
        lane_exts = []
        for m3 in extbl.finditer(vmtxt):
            e = int(m3.group(2)); nm = m3.group(3); argc = m3.group(4)
            exts[e] += 1; extn.setdefault(e, (nm, argc)); lane_exts.append(f"{e}:{nm}({argc})")
        # verdict for VM section: first line starting with [..]
        vmv = ''
        for ln in vmtxt.splitlines():
            s = ln.strip()
            if s.startswith('[') or s.startswith('- ['):
                vmv = re.sub(r'\s+', ' ', s)[:140]; break
        zh = ' | '.join(f"{k}:{v}" for k, v in bs if k in ('直接',))
        un = ' | '.join(f"{k}:{v}" for k, v in bs if k in ('强推断', '未解决'))
        lines.append(f"[{f[:-3]}] {title}\n  +{zh[:230]}\n  !{un[:210]}\n  VM:{';'.join(dict.fromkeys(lane_exts))[:180]}{(' ||'+vmv) if (vmv and not lane_exts) else ''}")
    with open(os.path.join(OUT, d + '.txt'), 'w', encoding='utf-8') as w:
        w.write(f"### {d}  reports={len(files)} stats={dict(stats)}\n")
        w.write(f"### EXT mentioned: " + ', '.join(f"{e}:{extn[e][0]}({extn[e][1]})x{exts[e]}" for e in sorted(exts, key=lambda x: -exts[x])) + "\n\n")
        w.write('\n'.join(lines) + '\n')
    summary[d] = {'files': len(files), 'stats': dict(stats), 'exts': {str(e): [extn[e][0], extn[e][1], exts[e]] for e in exts}}
    print(d, len(files), dict(stats), 'exts', len(exts))
json.dump(summary, open(os.path.join(OUT, 'summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
