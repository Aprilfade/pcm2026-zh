import json, re, os, sys, collections
P = sys.argv[1]
summ = open(os.path.join(P, 'SUMMARY.md'), encoding='utf-8', errors='replace').read()
mt = {}
for m in re.finditer(r'^##\s*\[(M\d\d)\s+([^\]]+)\]', summ, re.M):
    mt[m.group(1)] = m.group(2).strip()
print('M titles', len(mt), list(mt.items())[:2])
HERE = os.path.dirname(os.path.abspath(__file__))
def load(name):
    p = os.path.join(HERE, name)
    return json.load(open(p if os.path.exists(p) else os.path.join('build', 'native_digest', name), encoding='utf-8'))
s = load('summary.json')
def extfmt(e, v):
    nm, argc, c = v
    nm = nm.replace('GameManager_', '').replace('IRC_', '')
    return "%s %s(%s)" % (e, nm, argc)
mrows = []
for lane in sorted(s):
    exs = sorted(s[lane]['exts'].items(), key=lambda kv: -kv[1][2])[:5]
    exs_s = ' · '.join(extfmt(e, v) for e, v in exs) if exs else '—（无 EXT 映射）'
    mrows.append("| %s | %s | %d | %s |" % (lane, mt.get(lane, '?'), s[lane]['files'], exs_s))
ns = load('summary_n.json')
rva = load('n_symbols_rva.json')
symre = re.compile(r'([A-Za-z_][A-Za-z0-9_]*(?:::[A-Za-z_][A-Za-z0-9_]*)+)')
infra = re.compile(r'^(DBS_|Assert|std::|GM2_News::|CDate|Date|CEvent::|GM2_CGameProcess_Common|GameProcess_Ranking::InsertNewResults)')
nrows = []
for lane in sorted(ns):
    rp = os.path.join(P, lane, 'reports'); cnt = collections.Counter()
    for f in os.listdir(rp):
        if not f.endswith('.md'): continue
        t = open(os.path.join(rp, f), encoding='utf-8', errors='replace').read()
        mm = re.search(r'^##\s*结论\s*\n(.*?)(?=\n##\s|\Z)', t, re.S | re.M)
        seg = mm.group(1) if mm else ''
        for sname in set(symre.findall(seg)): cnt[sname] += 1
    cand = [(k, v) for k, v in cnt.most_common() if not infra.match(k)][:3]
    def fmt(kv):
        k, v = kv
        r = rva.get(k, {}).get('rva')
        return "%s%s" % (k.split('::', 1)[-1], ('@' + r[0]) if r and len(r) == 1 else '')
    top = ' · '.join(fmt(kv) for kv in cand) or '—'
    first = re.sub(r'^Phase\s+\S+\s*', '', ns[lane]['titles'][0])
    nrows.append("| %s | %s | %d | %s |" % (lane, first, ns[lane]['files'], top))
agg = {}
for lane, v in s.items():
    for e, (nm, argc, c) in v['exts'].items():
        a = agg.setdefault(e, {'name': nm, 'argc': argc, 'count': 0, 'lanes': []})
        a['count'] += c; a['lanes'].append(lane)
extrows = []
for e, a in sorted(agg.items(), key=lambda kv: int(kv[0])):
    extrows.append("| %s | `%s` | %s | %d | %s |" % (e, a['name'], a['argc'], a['count'], ','.join(a['lanes'][:4])))
open('build/native_digest/_mrows.txt', 'w', encoding='utf-8').write('\n'.join(mrows))
open('build/native_digest/_nrows.txt', 'w', encoding='utf-8').write('\n'.join(nrows))
open('build/native_digest/_extrows.txt', 'w', encoding='utf-8').write('\n'.join(extrows))
print('rows', len(mrows), len(nrows), len(extrows)); print(mrows[0]); print(nrows[0]); print(extrows[0])
