"""Offline, ordered PCM26 evidence archive."""

import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
from itertools import groupby
from functools import lru_cache

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / 'build'
DOC = ROOT / 'docs'
OUT = DOC / 'lanes'
WORK = BUILD / 'native_digest' / 'all'
LOG = BUILD / 'codex_read_progress.txt'
KB = ROOT / '.agents/skills/pcm26-evidence-manager/references'
BASE = ('NATIVE_RESEARCH_DIGEST.md', 'RESEARCH_DIGEST_NEWBATCH_20261231.md')


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def write(path, text):
    raw = text.encode('utf-8')
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists() or path.read_bytes() != raw:
        tmp = path.with_name(path.name + '.tmp')
        tmp.write_bytes(raw)
        tmp.replace(path)
    return digest(raw)


def natural(s):
    return tuple(int(v) if v.isdigit() else v.lower() for v in re.split(r'(\d+)', str(s)))


def segment(n):
    first = (n - 1) // 50 * 50 + 1
    return f'{first:03}-{first + 49:03}'


def inventory(native):
    lanes = sorted((p for p in native.iterdir() if re.fullmatch(r'[MNV]\d+', p.name)),
                   key=lambda p: natural(p.name))
    assert {f'{c}{n:02}' for c in 'MN' for n in range(1, 46)} <= {d.name for d in lanes}
    for lane in lanes:
        reports = sorted((lane / 'reports').rglob('*.md'), key=lambda p: natural(p.name))
        if not reports:
            raise ValueError(lane)
        for p in reports:
            kind = '桥接' if 'bridge' in p.stem else '报告'
            yield 'A', lane.name, kind, p, p.relative_to(native).as_posix()
    vm = native.parent / 'vm_ext'
    vfiles = sorted(vm.glob('V*/Phase_V*.md'), key=lambda p: natural(p.name))
    if not vfiles:
        raise ValueError(vm)
    for p in vfiles:
        yield 'V', p.stem[6:], '报告', p, p.relative_to(vm).as_posix()
    for p in sorted(vm.glob('EXT-*.md'), key=lambda p: natural(p.name)):
        yield 'V', 'V-index', '总表', p, p.name
    files = []
    for p in [*BUILD.glob('PDB_Phase*_Report.md'), *BUILD.glob('CODEX_HANDOFF_Phase*.md'),
              BUILD / 'PDB_Staff_Report.md', BUILD / 'PDB_Project_Handoff_For_Gemini.md',
              BUILD / 'PCM26_Phase_Index.md', BUILD / 'PCM26_Phase_Checkpoint_Supplement.md',
              *(BUILD / 'PCM26_Research').rglob('*.md')]:
        rel = p.relative_to(BUILD).as_posix()
        m = re.search(r'Phase(\d+)', p.name)
        n = int(m[1]) if m else (1 if p.name == 'PDB_Staff_Report.md' else 0)
        if n:
            group = segment(n)
            kind = '交接' if 'HANDOFF' in p.name else '补充' if '补充' in p.name else '报告'
            key = (0, n, int('资料/' in rel), int(kind != '报告'), natural(rel))
        else:
            folder = rel.split('/')[1] if rel.count('/') > 1 else '补遗'
            group = '附录-' + folder
            kind = '未完成' if '未完成/' in rel else '迭代' if p.name.startswith('ITER-') else '资料'
            key = (1, 0, 0, int(folder != '补遗'), natural(group + '/' + rel))
        files.append((key, ('B', group, kind, p, rel)))
    for _, item in sorted(files):
        yield item


def records(items, seen):
    for base, group, kind, p, rel in items:
        raw = p.read_bytes()
        clean = raw.removeprefix(b'\xef\xbb\xbf').replace(b'\r\n', b'\n')
        sha = digest(clean)
        row = dict(base=base, group=group, kind=kind, rel=rel, sha=digest(raw),
                   content=sha, size=len(raw), length=clean.count(b'\n') + int(not clean.endswith(b'\n')))
        if sha in seen:
            row['same'] = seen[sha]
            yield row, []
        else:
            seen[sha] = f'{base}/{rel}'
            lines = clean.decode('utf-8').removesuffix('\n').split('\n')
            assert len(lines) == row['length'], rel
            yield row, lines


def audit(native):
    counts, sizes, headings, hashes = Counter(), Counter(), defaultdict(Counter), Counter()
    info = []
    for r, lines in records(inventory(native), {}):
        key = r['base'] if r['base'] != 'A' else r['group'][0]
        label = key + ('同' if 'same' in r else r['kind'])
        counts[label] += 1
        sizes[label] += r['size']
        h = [(i, v) for i, v in enumerate(lines, 1) if re.match(r'^#{1,6}\s', v)]
        for i, v in h:
            if i > 1:
                headings[key][v] += 1
        for s in lines:
            if 'SHA' in s or 'sha' in s:
                hashes.update(re.findall(r'[0-9a-fA-F]{64}', s))
        info.append({**r, 'h': h, 'first': next((s for s in lines if s.strip()), '')})
    write(WORK / 'structure.json', json.dumps(info, ensure_ascii=False))
    for key, counter in headings.items():
        print(key, counter.most_common(12))
    print(counts, sizes, hashes.most_common(5))


GRADES = ('直接', '强推断', '假设', '未解决')
GRADE = re.compile(r'[\[【](直接(?:证据)?|强推断|假设|未解决)[\]】]')
HEADING = re.compile(r'^(#{1,6})\s+(.+)')
OPEN = re.compile(r'未解决|未决|待验证|待核|待补|待查|未解答|待确认|未闭环|仍缺|未测风险|证据缺口|下一步|未确认|尚未|未定|不能确定|无法确定|未能|局限|未证实|未知|后续问题|遗留|待办|不确定|未证明|未定位|未查明|未厘清|未还原|未覆盖|仍需|未完成')
FINDING = re.compile(r'结论|总结|小结|研究记录|原始摘要|本轮结果|本轮发现|新发现|已确认|核心发现|主要发现|关键发现|结语|本轮裁决|本次发现|本轮判断|核对结果|本次结论|本轮交付|本次交付|结案|判定结果|结论表|结论先行|要点')
SYMBOL = re.compile(r'(?<![\w:])([A-Za-z_]\w*(?:::[~\w]+)+)(?![\w:])', re.ASCII)
CODE_NAME = r'[A-Za-z_~][\w~]*(?:::[\w~]+)*'
NATIVE_PAIR = re.compile(r'(' + CODE_NAME + r')\s+RVA[= ]+(0x[0-9a-fA-F]+)', re.ASCII)
M_ENTRY = re.compile(r'DLL (?:core|function)=(0x[0-9a-fA-F]+)\s+(?:核心 |被调 |主函数 )?(' + CODE_NAME + r')', re.ASCII)
TARGET = re.compile(r'\bcall (0x[0-9a-fA-F]+) target (' + CODE_NAME + r')', re.ASCII)
TOKEN = re.compile(r'\b[A-Za-z_][A-Za-z_0-9]{3,}\b', re.ASCII)
HEX = re.compile(r'\b(?:0[xX])?([A-Fa-f0-9]{5,8})\b', re.ASCII)
DIRECT = re.compile(r'(?:\[直接(?:证据)?\]|【直接(?:证据)?】|\*\*直接(?:证据)?\*\*|^D:|^\|\s*直接\s*\|)')
LEGEND = re.compile(r'^(?:[\s>*-]*)(?:证据(?:等级|分级|标签)?|分级说明|分级|标记)(?:[：: ]|$)')


def legend(text):
    return len(set(GRADE.findall(text))) > 1 and (LEGEND.search(text) or '表示' in text)


def grades(text):
    if legend(text):
        return []
    return [tag.removesuffix('证据') for tag in GRADE.findall(text)]


@lru_cache(maxsize=1)
def symbols():
    short, addrs = defaultdict(set), defaultdict(list)
    for i, row in enumerate((KB / 'symbols.jsonl').read_text(encoding='utf-8').splitlines(), 1):
        name, rva, offset, size = json.loads(row)
        short[name.split('::')[-1]].add(name)
        addrs[int(rva, 16)].append((name, i, offset))
    return short, addrs


def identity(r):
    path = Path(r['rel'])
    if r['base'] != 'B':
        return path.stem
    n = re.search(r'Phase(\d+)', path.name)
    if path.name == 'PDB_Staff_Report.md':
        return 'Phase_1'
    if n:
        suffix = {'交接': '-交接', '补充': '-补充'}.get(r['kind'], '')
        return 'Phase_' + n[1] + suffix + ('-资料' if '资料/' in r['rel'] else '')
    return r['group'][3:] + '-' + path.stem


def classify_b(lines):
    claim, opened, fallback = set(), set(), set()
    sections, fence, first_para = {}, '', False
    checkpoint = any('研究记录' in s or '原始摘要' in s for s in lines if s.startswith('#'))
    for i, s in enumerate(lines, 1):
        t = s.strip()
        if not t or (i == 1 and t.startswith('#')) or t == '---' or t.startswith('<a id='):
            continue
        if t.startswith(('```', '~~~')):
            if t[:3] == fence:
                fence = ''
            elif not fence:
                fence = t[:3]
            continue
        h = HEADING.match(s) if not fence else None
        if h:
            depth = len(h[1])
            sections = {d: v for d, v in sections.items() if d < depth}
            sections[depth] = h[2]
            first_para = True
        names = ' / '.join(sections.values())
        if not legend(t) and (OPEN.search(names) or OPEN.search(t) or re.search(r'\[待验证\]|\[假说\]', t)
                or re.search(r'\b(open|limits?|next|unknown|unresolved|unverified)\b', names + ' ' + t, re.I)):
            opened.add(i)
        if (FINDING.search(names) or (not checkpoint and re.search(
                r'直接证据|强推断|假设|裁决|\b(direct|inference|conclusions?|findings?|results?)\b', names, re.I))
                or (not fence and (GRADE.search(t) or FINDING.search(t)
                    or re.search(r'强推断|直接证据|\|\s*(?:直接|假设|间接|推测)\s*\||^\*\*[^*]{2,100}\*\*|^(?:[DSH]:|D additional:)', t)))):
            claim.add(i)
        if fence:
            continue
        if h or first_para or not sections:
            fallback.add(i)
            if not h:
                first_para = False
    # Many early reports have only topic headings, not a conclusions section.
    if not checkpoint:
        claim.update(fallback)
    return claim, opened


def parse(r, lines, dictionary):
    r['id'] = identity(r)
    if 'same' in r:
        return r
    first = next((s for s in lines if s.strip()), '')
    title = re.sub(r'^#+\s*(?:Phase [MNV]\d+(?:-\d+)?\s*)?', '', first)
    if r['kind'] in ('桥接', '总表'):
        title = '原生桥接候选表' if r['kind'] == '桥接' else '静态调用汇表'
    claim, opened = set(), set()
    pairs, names, mentions, bridge, tagged = {}, {}, {}, [], Counter()
    short_matches, core_rvas, old_pairs = {}, {}, {}
    support = []
    heading, section, module, focus = '', '', '', ''
    if r['base'] == 'B':
        claim, opened = classify_b(lines)
        short, addrs = symbols()
        if re.fullmatch('Phase_22[1-9]|Phase_23[0-3]', r['id']):
            claim.update(i for i, s in enumerate(lines, 1) if i > 1 and s.strip() and not s.startswith('Parent:'))
        if r['id'] == 'Phase_685':
            claim.add(36)
    for i, s in enumerate(lines, 1):
        if not s.strip():
            continue
        h = HEADING.match(s)
        if h:
            heading = h[2]
            if len(h[1]) == 2:
                section = h[2]
        if r['kind'] in ('桥接', '总表'):
            claim.add(i)
            cells = [x.strip() for x in s.strip('|').split('|')]
            if r['kind'] == '桥接' and cells[0].isdigit():
                assert len(cells) == 9, (r['rel'], i, cells)
                bridge.append((i, *cells))
            continue
        if r['base'] != 'B':
            if section == '结论' and s != '## 结论':
                claim.add(i)
            if (section == '未解决' and s != '## 未解决') or '[未解决]' in s or '【未解决】' in s:
                opened.add(i)
            if r['base'] == 'V' and section in ('参数顺序与类型（推）', '最小调用范式') and not h:
                focus += f'L{i} {s}\n'
        elif heading == '证据来源' and not h and i not in claim and i not in opened:
            support.append((i, s))
        if section == '本地静态证据索引':
            if 'SHA256' in s:
                sha = re.search('[0-9a-f]{64}', s)
                if sha:
                    module = sha[0]
            if 'DLL ' in s and ('ip=' not in s or ' target ' in s):
                flat = re.sub(r'\s*::\s*', '::', s)
                if rv := re.search(r'DLL core=(0x[0-9a-fA-F]+)', s):
                    core_rvas.setdefault(rv[1].lower(), i)
                if target := TARGET.search(flat):
                    pairs.setdefault((target[2], target[1].lower()), i)
                core = M_ENTRY.search(flat)
                if core and core[2] != 'VM':
                    pairs.setdefault((core[2], core[1].lower()), i)
                for name, addr in NATIVE_PAIR.findall(flat):
                    pairs.setdefault((name, addr.lower()), i)
            continue
        if r['base'] == 'B':
            text = re.sub(r'\s*::\s*', '::', s)
            qualified = set(SYMBOL.findall(text))
            for name in sorted(qualified):
                names.setdefault(name, i)
            words = set(TOKEN.findall(text))
            for word in sorted(words & short.keys()):
                if len(short[word]) == 1 and len(word) >= 8:
                    short_matches.setdefault(next(iter(short[word])), i)
            for addr in HEX.findall(text):
                for name, k, off in addrs.get(int(addr, 16), []):
                    word = name.split('::')[-1]
                    if name in qualified or (word in words and len(short[word]) == 1):
                        old_pairs.setdefault((name, hex(int(addr, 16))), (i, k, off))
                        names.setdefault(name, i)
        if 'EXT' in s or 'ext' in s or '可达' in heading or (s.startswith('|') and r['base'] == 'A'):
            for num in re.findall(r'(?i)\bEXT\s*[:：#=]?\s*(\d{1,4})\b', s, flags=re.ASCII):
                if num in dictionary:
                    mentions.setdefault(num, i)
            if '|' in s:
                tokens = set(re.findall(r'[A-Za-z_]\w*|\d+', s, re.ASCII))
                for num in tokens & dictionary.keys():
                    if dictionary[num][0] in tokens:
                        mentions.setdefault(num, i)
    if r['base'] == 'A' and r['kind'] == '报告':
        assert module and claim and opened, r['rel']
    if not claim:
        raise ValueError(('no content', r['rel']))
    if r['base'] == 'B' and ('断点' in title or title in ('本次具体目标', '本轮目标')):
        lead = next((lines[i - 1] for i in sorted(claim) if not lines[i-1].startswith(('#', '>'))), '')
        title += ' · ' + re.split('[。；：]', lead.replace('**', '').strip())[0][:68]
    for i in sorted(claim):
        tagged.update(grades(lines[i - 1]))
    return dict(r, title=title, module=module, grades=tagged, names=names, ext=mentions,
                short=short_matches, cores=core_rvas, old=[(a,b,*v) for (a,b),v in old_pairs.items()],
                open_index=sorted(opened), support=support,
                pairs=[(a,b,i) for (a,b),i in pairs.items()], bridge=bridge, focus=focus,
                claim=[(i, lines[i-1]) for i in sorted(claim)],
                opened=[(i, lines[i-1]) for i in sorted(opened - claim)])


def load_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def packed(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


def checkpoint(progress, group, **fields):
    progress[group].update(fields)
    write(LOG, ''.join(packed(v) + '\n' for v in progress.values()))


def collect(native, progress, dictionary):
    groups, seen = {}, {}
    # Content keys include the canonical path: a newly inserted earlier copy can
    # change the attribution of a later article without changing its own bytes.
    parser = Path(__file__).read_bytes().split(b'\ndef load_json(')[0].replace(b'\r\n', b'\n')
    version = digest(parser) + digest(packed(dictionary).encode()) + digest((KB / 'symbols.jsonl').read_bytes())
    for group, items in groupby(inventory(native), key=lambda item: item[1]):
        batch = list(records(items, seen))
        assert group not in groups
        key = digest((version + packed([r for r, _ in batch])).encode())
        cache = WORK / (group + '.json')
        prev = progress.get(group, {})
        if (key == prev.get('input') and cache.exists()
                and digest(cache.read_bytes()) == prev.get('cache')):
            groups[group] = load_json(cache)
            continue
        rows = [parse(r, lines, dictionary) for r, lines in batch]
        sha = write(cache, packed(rows))
        progress[group] = dict(group=group, files=len(rows), unique=sum('same' not in r for r in rows),
                               input=key, cache=sha)
        checkpoint(progress, group, status='已抽取')
        groups[group] = rows
        if group.startswith(('M','N','0','6','附录')):
            print(group, len(rows), 'articles', sum(len(r.get('claim', [])) for r in rows), 'lines', flush=True)
    return groups


def main(native, probe):
    progress = {}
    if LOG.exists():
        for line in LOG.read_text(encoding='utf-8').splitlines():
            row = json.loads(line)
            progress[row['group']] = row
    baseline = [(DOC / f).read_text(encoding='utf-8').splitlines() for f in BASE]
    ref = (native / 'M01/src/ref-vm-ext-safe.md').read_text(encoding='utf-8')
    dictionary = {n: (name, argc) for n, name, argc in re.findall(
        r'^EXT (\d+) \| (.*?) \| 参数:(\S+) \|', ref, re.M)}
    groups = collect(native, progress, dictionary)
    print(len(groups), 'groups;', sum(map(len, groups.values())), 'files')
    if not probe:
        from publish_all import publish
        publish(groups, progress, native, baseline, dictionary)


if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('native', type=Path)
    cli.add_argument('--audit', action='store_true')
    cli.add_argument('--collect', action='store_true')
    args = cli.parse_args()
    if args.audit:
        audit(args.native)
    else:
        main(args.native, args.collect)
