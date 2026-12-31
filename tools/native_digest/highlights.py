import os, re, sys, hashlib
P = sys.argv[1]
bul = re.compile(r'^(?:[-*]\s*)?\[(直接)\]\s*(.*)$')
lanes = sorted(d for d in os.listdir(P) if re.fullmatch(r'M\d\d', d))
out=[]
for d in lanes:
    rp=os.path.join(P,d,'reports'); fs=sorted(f for f in os.listdir(rp) if f.endswith('.md'))
    facts=[]; seen=set()
    for f in fs:
        t=open(os.path.join(rp,f),encoding='utf-8',errors='replace').read()
        mm=re.search(r'^##\s*结论\s*\n(.*?)(?=\n##\s|\Z)',t,re.S|re.M)
        if not mm: continue
        for ln in mm.group(1).splitlines():
            m=bul.match(ln.strip())
            if not m: continue
            s=re.sub(r'\s+',' ',m.group(2)).strip()
            # keep concrete ones: contains hex or digits or code id or table/column candidate
            if not re.search(r'0x[0-9a-fA-F]+|\b\d{2,}\b|EXT|候选|列|表|写入|调用', s): continue
            key=re.sub(r'[^0-9A-Za-z一-龥]', '', s)[:40]
            if key in seen: continue
            seen.add(key); facts.append((f, s))
    # pick up to 8: prefer those with 确认/已核实/必须/存在
    pref=[x for x in facts if re.search(r'确认|已核实|必须|直接|存在|采用|固定', x[1])]
    sel=(pref or facts)[:8]
    out.append(f"== {d} total_direct={len(facts)} ==")
    for f,s in sel: out.append(f" {f[6:16]} {s[:140]}")
open('build/native_digest/highlights.txt','w',encoding='utf-8').write('\n'.join(out))
print(len(out),'lines', sum(len(x) for x in out),'chars')
