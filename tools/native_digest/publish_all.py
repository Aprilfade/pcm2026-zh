"""Build navigable Markdown and a checkable path/hash ledger from the ordered cache."""

from collections import Counter, defaultdict
import re
import struct
import sys

from domain_notes import NOTES, SEGMENTS
from read_all import (BASE, BUILD, DIRECT, DOC, GRADES, OUT, ROOT, checkpoint,
                      digest, grades, legend, write)


def doc(group):
    prefix = '' if group.startswith(('M', 'N', 'V')) else 'pdb/'
    return prefix + group + '.md'


def source(r):
    return r['base'] + '/' + r['rel']


def anchor(r):
    return 'p-' + digest(source(r).encode())[:14]


def link(r, i=None, start='', label=None):
    text = label or r['id']
    if i:
        text += f':L{i}'
    return f'[{text}]({start}{doc(r["group"])}#{anchor(r)})'


def public(s):
    # Relative links in private inputs are evidence text, not destinations in docs/lanes.
    s = re.sub(r'[\x00-\x08\x0b-\x1f\x85\u2028\u2029]', lambda m: f'⟦U+{ord(m[0]):04X}⟧', s)
    s = re.sub(r'(?i)\b[A-Z]:[\\/]Users[\\/][^\\/`\s]+', '%USERPROFILE%', s)
    s = re.sub(r'(?i)\b[A-Z]:[\\/]Desktop[\\/]work[\\/]pcm2026-汉化', '%PROJECT%', s)
    s = re.sub(r'(?i)\b[A-Z]:[\\/]Steam[\\/]steamapps[\\/]common[\\/]Pro Cycling Manager 2026', '%GAME%', s)
    s = re.sub(r'(?i)\b[A-Z]:[\\/]Jenkins[\\/]workspace', '%CI%', s)
    s = re.sub(r'(?<!\.)\b7656119\d{10}\b', '%ACCOUNT%', s)
    s = re.sub(r'(?i)\b01[a-f0-9]{6}-[a-f0-9]{4}-7[a-f0-9]{3}-[a-f0-9]{4}-[a-f0-9]{12}\b', '%SESSION%', s)
    return re.sub(r'\]\((?=[^)]*\))', r']\\(', s.rstrip())


def table(s):
    return public(s).replace('|', r'\|')


def counts(rows):
    c = Counter()
    for r in rows:
        c.update(r.get('grades', {}))
    return c


def tally(c):
    return '，'.join(f'[{g}] {c[g]}' for g in GRADES)


def open_lines(r):
    ids = set(r['open_index'])
    for i, s in r['claim'] + r['opened']:
        if i in ids and not s.startswith(('SEARCH:', 'NEXT:', '##', '|---', 'V0', 'V1')):
            yield i, s


def native_index(rows):
    # Prefer a report that examines the function to one that only calls it.
    by_name, by_addr = defaultdict(dict), defaultdict(dict)
    rank = {}
    for r in rows:
        for name, addr, i in r['pairs']:
            key = (name, addr)
            score = (addr in r['cores'], r['group'].startswith('M'),
                     any(name in s and '直接' in s for _, s in r['claim']))
            if key not in rank or score > rank[key]:
                rank[key] = score
                by_name[name][addr] = r, i
                by_addr[addr][name] = r, i
    return by_name, by_addr


def topics(lines):
    return {m[1]: m[2] for t in lines if (m := re.match(r'^\| ([MN]\d+) \| (.+?) \| \d+ \| ', t))}


def coverage(r, by_name, start):
    lines = []
    pairs = {(n, a): (i, k) for n, a, i, k, _ in r['old']}
    for name in sorted((r['names'].keys() | r['short'].keys()) & by_name.keys()):
        addu = by_name[name]
        i = r['names'].get(name, r['short'].get(name))
        hits = [a for a in addu if (name, a) in pairs]
        old_addrs = [a for n, a in pairs if n == name]
        explicit = name in r['names'] and '::' in name
        if old_addrs and not hits:
            refs = '、'.join(link(q, j, start, a) for a, (q, j) in sorted(addu.items()))
            lines.append(f'- [未解决] L{i} `{name}` 旧址 {"、".join(old_addrs)} 与 {refs} 不符，不能按同名覆盖。')
            continue
        if not explicit and not hits:
            # A unique unqualified name in an incomplete symbol dictionary is not a match.
            continue
        for a in hits or ([next(iter(addu))] if len(addu) == 1 else []):
            target, line = addu[a]
            ev = f'全名，旧文 L{i}'
            if hits:
                idx, k = pairs[name, a]
                ev = f'旧文 L{idx} 名称及地址、symbols.jsonl L{k}'
            lines.append(f'- `{name}` · {ev}；已被新批次覆盖，见 {link(target, line, start)} `{a}`。')
        if len(addu) > 1 and not hits:
            refs = '、'.join(link(q, j, start, a) for a, (q, j) in sorted(addu.items()))
            lines.append(f'- [未解决] L{i} `{name}` 同名多址：{refs}；未判定重载。')
    return lines


def citation(t):
    return re.sub(r'\s+', '', re.sub(r'^\s*(?:[-+*]|\d+[.)、])\s*', '', t))


def compare_excerpts(lines, groups):
    index = defaultdict(lambda: defaultdict(list))
    for group in NOTES:
        for r in groups[group]:
            for i, s in r.get('claim', []):
                index[group][citation(s)].append((r, i))
    result, stats = [], Counter()
    for i, s in enumerate(lines, 1):
        if not s.strip():
            continue
        if s.startswith('=='):
            group = s.split()[1]
            result.extend(['', f'### {group}', ''])
            continue
        key = citation(s)
        matches = index[group].get(key, [])
        state = '全文相符'
        if not matches:
            matches = [entry for text, values in index[group].items()
                       if len(key) >= 40 and text.startswith(key) for entry in values]
            state = '基线截断，前缀相符' if matches else '未定位，待复核'
        stats[state] += 1
        refs = '、'.join(link(*item) for item in matches) or public(s)
        result.append(f'- [基线 L{i}](../{BASE[1]}#L{i}) · {state}：{refs}')
    return result, stats


def compare_index(old, by_name, by_addr, dictionary):
    issues, stats = [], Counter()
    for i, s in enumerate(old, 1):
        base = f'[基线 L{i}](../{BASE[0]}#L{i})'
        if m := re.fullmatch(r'\| N\d+ \| (0x.+?) \| `(.+?)` \|', s):
            stats['符号'] += 1
            name = m[2]
            for a in m[1].split(' / '):
                if a in by_name.get(name, {}):
                    stats['地址复现'] += 1
                    continue
                stats['地址差异'] += 1
                new = [f'`{addr}` {link(*ref)}' for addr, ref in by_name.get(name, {}).items()]
                other = [f'`{n}` {link(*ref)}' for n, ref in by_addr.get(a, {}).items()]
                note = {
                    '0x302c61': 'Phase_N02-0022:L83 为 call 指令，不是函数入口。',
                    '0x2e800b': 'Phase_N27-0046:L166 为 taken 分支目标，L7 为 cmp 指令。',
                    '0x4670f0': '旧表省去类名前缀，属名称差异，不判为异址。',
                    '0x45d7d0': '基线 §8 已提示相邻项误抓。',
                }.get(a, '')
                status = '与旧结论冲突' if new and (other or note) else '[未解决] 索引差异'
                revised = '、'.join(new) or '无完全同名项'
                original = '、'.join(other) or '未作符号入口'
                issues.append(f'- **{status}**：{base} `{name}` → `{a}`；同名入口：{revised}；原地址：{original}。{note}')
        elif m := re.match(r'^\| (\d+) \| `([^`]+)` \| (\d+) \| \d+ \| M', s):
            stats['EXT'] += 1
            if dictionary.get(m[1]) != (m[2], m[3]):
                stats['EXT差异'] += 1
                issues.append(f'- **与旧结论冲突**：{base} EXT {m[1]} `{m[2]}`/{m[3]}；'
                              f'M01/src/ref-vm-ext-safe.md 编号项为 `{dictionary.get(m[1])}`。')
    return issues, stats


BRIDGE_WARN = {
    ('M20', '1253'): ('CheckDate', '字典为 IsLeapYear，日期检查内部另调 0x6f3b70，不能以词根建桥。'),
    ('M41', '1130'): ('RemoveProgramNews', '预约确认调用例 Dialbox_BookStage_Click，未证对应删除新闻。'),
    ('M41', '525'): ('fnFormatString', 'DashBoardNewsRow_Set 不证明进入断言格式化。'),
    ('M45', '169'): ('SelectTable', 'FastListForm_BuildTitleJoin 的取表数与选表不是同一操作。'),
    ('M28', '1230'): ('CheckTeammateRequestNews', '没有字典调用例，仅 Teammate 词根重合。'),
}


def bridge_rows(rows, dictionary, by_name, vmap):
    result, stats, warnings = [], Counter(), defaultdict(list)
    for r in rows:
        for i, num, name, argc, fn, addr, _, _, level, _ in r['bridge']:
            stats[level] += 1
            stats['候选'] += 1
            status = '字典一致' if dictionary.get(num) == (name, argc) else '字典不符'
            stats[status] += 1
            v = vmap.get(num)
            point = link(v) if v else '无专篇'
            native = by_name.get(fn.strip('` '), {})
            entry = native.get(addr.lower().strip('` '))
            if entry:
                review = link(*entry)
                stats['具名地址'] += 1
            elif native:
                review = '待核：' + '、'.join(link(*val, label=a) for a, val in native.items())
            else:
                review = '无同名入口'
            warn_fn, note = BRIDGE_WARN.get((r['group'], num), ('', ''))
            if warn_fn not in fn:
                note = ''
            if status != '字典一致':
                note += f' 与旧结论冲突：字典 {dictionary.get(num)}，本行 {name}/{argc}。'
            if note:
                warnings[r['group']].append(f'EXT {num}（桥接 L{i}）：{note}')
            result.append(f'| {link(r, i)} | {num} `{table(name)}`/{argc} | {status} · {point} '
                          f'| `{table(fn)}` {table(addr)} | {review} | {level}。{note} |')
    return result, stats, warnings


def conflict_notes(old, index):
    def old_line(s):
        i = next(i for i, t in enumerate(old, 1) if s in t)
        return f'[基线 L{i}](../{BASE[0]}#L{i})'

    def ref(id_, line):
        return link(index['Phase_' + id_], line)

    return {
        '151': f'**与旧结论冲突**：{ref("151", 11)}、L12、L189（静态）认为 Default 先挂载；'
               f'{old_line("02:12:50")}（27476508 实机日志）先在 02:11:00 载入脚本，02:12:50 才挂载 Default。'
               '保留旧版挂载权重分析，不能据此覆盖当前启动脚本。',
        '153': f'**范围修正**：{ref("153", 9)} 是 Show 指令且 L12 明记未验证；'
               f'{old_line("Phase 153 PoC")} 记录父槽隐藏、实机未见按钮，不把静态补丁解释为可见性验证。',
        '136': f'**与旧结论冲突**：{ref("136", 69)}、L71 记 0x7d2144、0x7d219a；'
               '旧样本证据库 calls.jsonl L8/L10 的 E8 08 A4 FF FF 与 E8 39 8A FE FF 位于 '
               '0x7d2153、0x7d21a2，分别到 GetDatabase 0x7cc560、Join 0x7babe0。不是同一条指令。',
        'M20': f'**与旧结论冲突**：{old_line("另一个日期辅助函数")} 将 CheckDate 限于 0x6f36a0，'
               f'而 {ref("M17-0034", 7)}、{ref("M29-0031", 258)} 也具名 0x6f35c0；'
               f'{ref("M20-0001", 540)} 仍有 0x6f36a0。旧符号库 L11184、11185 同样记录两址。'
               f'{ref("M20-0060", 257)} 先到 GetMaxDayOfMonth 0x6f3bd0，再于 L323 到 IsLeapYear 0x6f3b70。'
               '[未解决] 同名多址不证明 EXT 1253 绑定哪一项，保留桥接驳回。',
        'M44': f'**与旧结论冲突**：{old_line("| 841 | `")}、{old_line("| 932 | `")} 对应的原摘录曾将 '
               f'841、932 对为车队评价与车手评分。{ref("M44-0013", 177)}、L178 及字典 L841、L932 '
               '分别为 EXT 886、997；EXT 841、932 则是 GetIntArrayData、fn_bRessourceManager_UpdateCdiFile。'
               f'修订后表与字典一致，但“仅 N 批”不适用于本快照，另见 {ref("M44-0011", 5)}。',
        'M15': f'**与旧结论冲突**：{old_line("GameProcess_Contract::SignContract 0x2d4a80")} 把原生入口称作 '
               f'SignContract。{ref("221", 7)}、L9 与旧 symbols.jsonl L5454 标作 OfficializeNewHumanTransfer；'
               f'新样本 {ref("M15-0003", 348)} 亦具名该入口。{ref("M34-0047", 250)} 的 LibGameManager_SignContract '
               '在 0xdd0d0，调用成就函数的是包装层 0xdd1be。保留 EXT 908 的外部名；激活有条件，不能把整条链写成无条件顺序。',
    }


ISSUES = {
    '执行路径、分支或窗口不全': '分支|截断|控制流|路径|后继|窗口|未覆盖|跳转',
    '对象、字段或枚举身份': '对象|字段|列名|键名|枚举|指针|偏移|表名|结构体',
    '读写及落盘时序': '持久|数据库|写入|落盘|同步|存档|读档|回写|覆盖周期',
    '调用关系及参数': '调用者|被调|实参|形参|参数|寄存器|栈槽|调用链|返回值',
    'VM 可达性与绑定': r'EXT\b|\bVM\b|桥接|绑定|虚拟机|脚本|可达性',
    '数值规则与单位': '公式|系数|阈值|单位|概率|权重|范围|分布|浮点',
    '时点、周期和先后': '执行顺序|时机|时点|先后|日推进|周期|调用顺序|触发条件',
    '实机、UI 和游戏效果': '运行时|实机|实际执行|生效|效果|界面|运行结果|显示',
}
ISSUE_PATTERNS = {k: re.compile(v, re.ASCII) for k, v in ISSUES.items()}


def issue_counts(rows):
    result = defaultdict(list)
    for r in rows:
        remaining = ISSUE_PATTERNS.copy()
        for i, s in open_lines(r):
            for category, pattern in list(remaining.items()):
                if pattern.search(s):
                    result[category].append((r, i))
                    del remaining[category]
    return sorted(result.items(), key=lambda kv: -len(kv[1]))


def top_entries(rows, start):
    freq, core, references = Counter(), Counter(), {}
    for r in rows:
        for name, addr, i, *rest in (r['old'] if r['base'] == 'B' else r['pairs']):
            key = name, addr
            freq[key] += 1
            is_core = addr in r['cores']
            if key not in references or (is_core and key not in core):
                proof = link(r, i, start)
                if rest:
                    proof += f'；旧符号 L{rest[0]}'
                references[key] = proof
            if is_core:
                core[key] += 1
    if not references:
        return ['[未解决] 本组无可核对的具名原生 RVA 对；VM 指令地址、Chk 文件偏移和裸值不代填。']

    def order(key):
        general = key[0].startswith(('DBS_', 'std::', 'CAssert::', 'NotCheckedFormatString'))
        return not bool(core[key]), general, -core[key], -freq[key], key

    entries = []
    for name, addr in sorted(freq, key=order)[:12]:
        key = name, addr
        entries.append(f'- `{name}` @ `{addr}` · {freq[key]} 篇 · {references[key]}')
    return entries


def observations(rows, start):
    # Index every explicitly direct line, choosing distinct functions for the short synopsis.
    facts = []
    for r in rows:
        for i, text in r['claim']:
            if not DIRECT.search(text) or legend(text) or text.startswith(('#', '|')):
                continue
            body = text
            if not 22 < len(body) < 235:
                continue
            names = set(re.findall(r'\b[A-Za-z_][A-Za-z_0-9]{5,}\b', body, re.ASCII))
            anchors = set(re.findall(r'\b0x[0-9a-fA-F]{5,7}\b', body, re.ASCII))
            weight = 4 * bool(names) + 2 * bool(anchors) + len(set('调用检查写入条件返回') & set(body))
            facts.append((weight, r, i, body, names | anchors))
    used, terms = set(), set()
    for _, r, i, s, tokens in sorted(facts, key=lambda x: -x[0]):
        if r['id'] in used or (tokens and tokens <= terms):
            continue
        yield f'- {link(r, i, start)}：{public(s.lstrip("- "))}'
        used.add(r['id'])
        terms |= tokens
        if len(used) == 4:
            break


def section(r, paths, by_name, conflicts, start):
    same = paths[r['same']] if 'same' in r else None
    name = (same or r)['title'] or '原题仅有编号'
    lines = [f'<a id="{anchor(r)}"></a>', '', f'### {r["id"]} | {table(name)} | 结论条目', '',
             f'`{source(r)}` · {r["kind"]} · {r["length"]} 行 · SHA-256 `{r["sha"]}`', '']
    if same:
        return lines + [f'同 {source(same)}；见 {link(same, start=start)}。不重复计证。', '']
    if r['id'].removeprefix('Phase_').removesuffix('-资料') in conflicts:
        lines.extend([f'**与旧结论冲突或范围有修订**：[双方证据]({start}BASELINES.md#changes)。', ''])
    for label, pairs in [('', r['claim']), ('原列证据来源', r['support']), ('未解决项与原列后续', r['opened'])]:
        if not pairs:
            continue
        if label:
            lines.extend([f'**{label}**', ''])
        for i, text in pairs:
            lines.append(f'- **L{i}** {public(text)}')
        lines.append('')
    if r['focus']:
        lines.extend(['**参数与调用点（原文，顺序为推断）**', ''])
        lines.extend('- ' + public(t) for t in r['focus'].splitlines())
        lines.append('')
    if r['base'] == 'B':
        matches = coverage(r, by_name, start)
        if matches:
            lines.extend(['**同函数索引**（仅指研究对象重叠，不外推版本行为）', '', *matches, ''])
    return lines


def lane(group, rows, title, paths, index, by_name, conflicts, warnings, dictionary, vmap):
    records = [r for r in rows if 'same' not in r]
    start = '../' if doc(group).startswith('pdb/') else ''
    lines = [f'# {group} · {public(title)}', '',
             f'[总汇总]({start}../RESEARCH_DIGEST_ALL.md) · [对照]({start}BASELINES.md) · '
             f'[桥接]({start}BRIDGES.md) · [小结](#summary)', '',
             f'{len(rows)} 个文件，{len(records)} 份独立内容。结论区明确标记：{tally(counts(records))}。'
             '粗体 L 是原始文件物理行号；引文内部的 L 和地址沿用作者编号。未标级内容不自动加级。', '']
    if group in conflicts:
        lines += ['**与旧结论冲突**：见[双方证据](BASELINES.md#changes)。', '']
    for r in rows:
        lines.extend(section(r, paths, by_name, conflicts, start))
    lines.extend(['<a id="summary"></a>', '', '## 小结', '', '### 已确认规则', ''])
    if group in NOTES:
        fact, gap, idea, related = NOTES[group]
        prime = index[f'Phase_{group}-0001']
        lines += [f'[直接] {fact} {link(prime)}。', '',
                  '关联专题（不同证据链）：' + '、'.join(f'[N{n}](N{n}.md#summary)' for n in related.split()) + '。', '']
    elif group in SEGMENTS:
        key, i, fact = SEGMENTS[group]
        lines += [f'{fact} {link(index[key], i, start)}。', '']
    elif group == 'V-index':
        lines += ['三张调用汇表有交集，未作为三批独立调用点相加；参数个数回对字典，类型和顺序保留原等级。', '']
    elif group.startswith('V'):
        lines += [public(records[0]['claim'][0][1]), '']
    if not group.startswith('V'):
        lines.extend(observations(records, start))
        lines.append('')
    lines.extend(['### 关键函数 RVA', '', *top_entries(records, start), '', '### EXT 桥接状态', ''])
    exts = Counter(k for r in records for k in r['ext'])
    bridges = [b for r in records for b in r['bridge']]
    if bridges:
        match = sum(dictionary.get(b[1]) == tuple(b[2:4]) for b in bridges)
        vseen = sum(b[1] in vmap for b in bridges)
        lines += [f'{len(bridges)} 行候选；名称及参数数与字典一致 {match} 行，有 V 专篇 {vseen} 行。'
                  + '；'.join(f'{k} {v}' for k, v in Counter(b[8] for b in bridges).items())
                  + '。候选表本身不证明绑定。', '']
        lines.extend('- [未解决] ' + w for w in warnings.get(group, []))
    if exts:
        def ext_text(no, n):
            name, argc = dictionary[no]
            ref = link(vmap[no], start=start, label='EXT ' + no) if no in vmap else 'EXT ' + no
            return f'{ref} `{name}`/{argc}（{n} 篇）'
        lines += ['编号提及（斜线后为字典参数数，按篇计数）：' + '；'.join(ext_text(*v) for v in exts.most_common()) + '。']
    if not bridges and not exts:
        lines += ['[未解决] 未按明确编号检出可核对的 EXT 绑定；函数同名或 VM 调用点不构成注册证明。']
    if group == '201-250':
        lines += ['', '[直接] Phase_222/223 提供签约参数流；新版 EXT 908 的实机记录另见'
                  '[基线 §17](../../NATIVE_RESEARCH_DIGEST.md#L2264)。不等于当前存档已测试。']
    if group == '101-150':
        lines += ['', 'Phase_145:L18–30 为 FireStaff 回调；字典 L961 为 EXT 1055、参数 2。'
                  ' [未解决] 不据 UI 静态路径断言实际解雇。']
    lines.extend(['', '### 未解决项清单', ''])
    if group in NOTES:
        lines.extend([f'[未解决] {gap}', '', f'[假设] 可做 Mod：{idea}', ''])
    opened = [r for r in records if r['open_index']]
    if opened:
        lines.extend([f'{len(opened)} 份含未决或后续段落。上文逐篇保留原文；此处按主题列涉及篇数和首个定位点，主题可交叉。', ''])
        for tag, hits in issue_counts(records):
            lines.append(f'- {tag}：{len(hits)} 篇，见 {link(*hits[0], start)}。')
        if group.startswith('V') and len(records) == 1 and records[0]['opened']:
            lines.append('- ' + public(records[0]['opened'][0][1]))
    else:
        lines.append('原件未单列可提取的未决项，不能解释为全部闭环。')
    return '\n'.join(lines).rstrip() + '\n'


def ledger(rows):
    cols = ('base', 'rel', 'group', 'kind', 'id', 'size', 'length', 'sha', 'content', 'same')
    lines = ['\t'.join((*cols, 'archive', 'claims', 'open_lines', *GRADES))]
    for r in rows:
        values = [str(r.get(k, '')) for k in cols]
        values += [doc(r['group']) + '#' + anchor(r), str(len(r.get('claim', []))),
                   str(len(r.get('open_index', [])))]
        values.extend(str(r.get('grades', {}).get(t, 0)) for t in GRADES)
        lines.append('\t'.join(values))
    return '\n'.join(lines) + '\n'


def vm_points(vmap, dictionary):
    sys.path.insert(0, str(ROOT / 'challenge-mod'))
    from vm_asm import ChkInfo, decode_linear

    raw = (BUILD / 'pcm_cxe_chk.bin').read_bytes()
    sha = digest(raw)
    if sha != '3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b':
        raise ValueError('Chk changed, review sample before publishing')
    calls = defaultdict(list)
    for ip, data in decode_linear(ChkInfo(raw).code):
        if data[0] == 0x0F:
            number, argc = struct.unpack_from('<IH', data, 1)
            calls[str(number)].append((ip, argc))
    lines = [f'原版 Chk SHA-256 `{sha}`。全段线性解码，统计 0x0F，地址为 VM 偏移。', '',
             '| 专篇 | 字典名 | 字典参数 | 静态点 | 实见参数数 | 核对 |', '|---|---|---|---:|---|---|']
    for n, r in vmap.items():
        name, argc = dictionary[n]
        t = r['claim'][0][1]
        m = re.search(r'字典参数 (\S+?)，本版 VM 代码段静态调用点 (\d+)', t)
        if not m or int(m[2]) != len(calls[n]):
            raise ValueError((r['id'], t, len(calls[n])))
        seen = ', '.join(sorted({str(a) for _, a in calls[n]})) or '无'
        status = '点数一致'
        if argc != m[1] or r['title'] != name:
            status += '；与旧结论冲突：' + table(r['title']) + '/' + table(m[1])
        lines.append(f'| {link(r)} | `{name}` | {argc} | {len(calls[n])} | {seen} | {status} |')
    return lines, calls


def audit_docs(rows, groups, baselines, by_name, by_addr, index, dictionary, conflicts, vmap):
    old, new = baselines
    diffs, amounts = compare_index(old, by_name, by_addr, dictionary)
    excerpts, states = compare_excerpts(new, groups)
    lines = ['# 两份基线逐项对照', '', '[总汇总](../RESEARCH_DIGEST_ALL.md) · [EXT 复核](BRIDGES.md)', '']
    for name, contents in zip(BASE, baselines):
        sha = digest(('\n'.join(contents) + '\n').encode())
        lines.append(f'- [{name}](../{name}) · {len(contents)} 行 · LF 末尾换行 SHA-256 `{sha}`')
    lines += ['', '<a id="changes"></a>', '', '## 机制与标识差异', '',
              '比较对象为文档内的断言。保留原有证据等级；报告没见到某路径不等于否认该路径存在。', '']
    lines += ['- ' + t for t in conflicts.values()]
    lines += ['', '### 旧称无 EXT 的八路', '', '基线 §7 的口径是当时的映射。新增编号或同篇候选不证明绑定。', '']
    for g in ('M07', 'M15', 'M22', 'M25', 'M26', 'M28', 'M40', 'M42'):
        mentions = {n for r in groups[g] for n in r['ext']}
        bridges = [b for r in groups[g] for b in r['bridge']]
        lines.append(f'- [{g}]({g}.md#summary)：现有 {len(mentions)} 个可定位编号，桥接候选 {len(bridges)} 行。')
    lines.extend(['', '### 附录 A 与 B', '',
                  f'EXT 名称/参数复核 {amounts["EXT"]} 行，差异 {amounts["EXT差异"]} 行。'
                  f'符号 {amounts["符号"]} 行，拆分同名多址后 {amounts["地址复现"]} 对在新索引复现，'
                  f'{amounts["地址差异"]} 对有差异。只比较具名入口；未命中不自动判错。', '', *diffs,
                  '', '## 新批次摘录逐条定位', '',
                  '限同车道，比对时去掉行首列表符号和空白。' + '；'.join(f'{k} {n}' for k, n in states.items()) + '。',
                  *excerpts])
    write(OUT / 'BASELINES.md', '\n'.join(lines) + '\n')
    checks, calls = vm_points(vmap, dictionary)
    br, stats, warnings = bridge_rows(rows, dictionary, by_name, vmap)
    lines = ['# EXT 双向索引', '', '[总汇总](../RESEARCH_DIGEST_ALL.md) · [冲突](BASELINES.md)', '',
             '## 静态调用', '', *checks, '', '### 基线闭环项的原脚本落点', '',
             '原始 VM 偏移与 argc 为 [直接]；接口名来自 M01/src/ref-vm-ext-safe.md，例外单列。详见基线 §16–17。', '']
    for n in ('908', '909', '1166', '990', '802', '1055'):
        sites = '、'.join(f'`{ip:#x}`/{argc}' for ip, argc in calls[n])
        name = (dictionary[n][0] if n != '802' else
                'GameManager_GetCyclistContractPatienceCount（基线 §16，非精简字典）')
        lines.append(f'- EXT {n} `{name}`：{sites or "无静态点"}。')
    lines += ['', '### 签约入口复核', '',
              '样本 27476508，DLL SHA-256 `0f636ec26f95839a75ea0868389c9f9405f2ac7a618d3977fe45058e385398d4`。'
              '按 PE 节映射文件位置，从各函数入口线性解码 x64 指令。以下是本次独立核对的指令；列名与完整业务含义另参所引报告。', '',
              '| RVA | 文件偏移 | 字节 | [直接] 指令 |', '|---|---|---|---|']
    for addr, offset, raw, instruction in (
        ('dd15c', 'dc55c', 'e80f752400', 'call 0x324670'),
        ('dd161', 'dc561', '440fb6c0', 'movzx r8d, al'),
        ('dd165', 'dc565', '8bd6', 'mov edx, esi'),
        ('dd16a', 'dc56a', 'e811791f00', 'call 0x2d4a80'),
        ('dd1be', 'dc5be', 'e83dd35d00', 'call 0x6ba500'),
        ('de308', 'dd708', 'e8437d1f00', 'call 0x2d6050'),
        ('2d4aa1', '2d3ea1', '448bea', 'mov r13d, edx'),
        ('2d4e65', '2d4265', 'e8066e4e00', 'call 0x7bbc70'),
        ('2d4e7a', '2d427a', 'e8c12a5000', 'call 0x7d7940'),
        ('2d57bf', '2d4bbf', 'e89c2e5000', 'call 0x7d8660'),
        ('2d5a61', '2d4e61', 'e8fa2b5000', 'call 0x7d8660'),
        ('2d5db1', '2d51b1', 'e89acfffff', 'call 0x2d2d50'),
        ('2d5f8a', '2d538a', 'e8c1a41600', 'call 0x440450'),
        ('2d2fc6', '2d23c6', 'e895565000', 'call 0x7d8660'),
        ('2d309f', '2d249f', 'e8bc555000', 'call 0x7d8660'),
        ('7d2153', '7d1553', 'e808a4ffff', 'call 0x7cc560'),
        ('7d21a2', '7d15a2', 'e8398afeff', 'call 0x7babe0'),
    ):
        lines.append(f'| `0x{addr}` | `0x{offset}` | `{raw}` | `{instruction}` |')
    lines += ['', f'- EXT 908：{link(index["Phase_178"], 9)}、{link(index["Phase_222"], 4)}、'
              f'L9、L11 及 {link(index["Phase_223"], 5)} 至 L7 记录报价行、工资、角色及条件激活。'
              '新样本直接调用与旧样本数据流分列；实机证据限于[基线 §17](../NATIVE_RESEARCH_DIGEST.md#L2264)记录的合同。',
              f'- EXT 909：{link(index["Phase_N08-0001"], 5)} 与 `0xde308` 吻合。字典“调用例:无”不是零调用；'
              'Chk 存在 `0x41fc45`。团队参数和原生算薪见基线 §17，不能按 EXT 908 的报价行传参。',
              '- [未解决] 上表未验证所有字段、分支和月推进；EXT 1166 在基线已有个人模式断言，不作等价入口。',
              '', '## 原生桥接候选', '',
              f'候选 {stats["候选"]}，字典一致 {stats["字典一致"]}，原生具名地址复现 {stats["具名地址"]}。'
              '同名同址只能复核索引，不能证明 VM 必定进入该函数。推定等级沿用原表。', '',
              '| 来源 | EXT/参数数 | 字典及专篇 | 原生候选 | 具名依据 | 等级和异议 |', '|---|---|---|---|---|---|', *br]
    write(OUT / 'BRIDGES.md', '\n'.join(lines) + '\n')
    stats['调用点'] = sum(len(calls[n]) for n in vmap)
    return stats, warnings, amounts, states


def overview(groups, rows, index, titles, sha, stats, amounts, states, matched):
    total = sum(map(len, groups.values()))
    papers = [r for r in rows if r['kind'] == '报告']
    out = ['# PCM26 原生机制 · 累计研究摘要', '',
           f'**{total:,} 个文件，{total - len(rows)} 个重复件，{len(rows):,} 份独立内容，'
           f'其中独立报告 {len(papers):,} 篇**。按 M、N、V、PDB 编号、补遗顺序归档，共 {len(groups)} 组。', '',
           '[45 域](#domains) · [未解决 Top](#open) · [N 与历史分段](#history) · '
           '[两份基线及冲突](lanes/BASELINES.md) · [V 与 EXT](lanes/BRIDGES.md) · [全量来源](lanes/SOURCES.tsv)', '',
           '## 口径', '',
           f'快照以来源清单 SHA-256 `{sha}` 标识。A 是 pcm32/native；V 是其同级 vm_ext；B 是项目 build。'
           '全量逐文件读入、按段落和标记自动抽取，另对机制、指令及冲突做专题复核；不是逐句人工核签，也不是实机验证。', '',
           '原件 SHA 与去 BOM、CRLF 转 LF 后的内容 SHA 并列；仅后者相同才合并。不合并措辞、路径脱敏或断点有差异的记录。'
           'L 为源文件物理行号。归档保留原结论及未决段，旧格式补录章节首段、证据和后续，转义链接并遮去本机路径、会话和账号。'
           '原文中的异常控制符记作 ⟦U+码位⟧，如 J-ITER-00026:L50，不推测原应为何字符。', '',
           '| 组 | 文件 | 独立内容 | 报告 | [直接] | [强推断] | [假设] | [未解决] |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for key in ('M', 'N', 'V', 'B', '合计'):
        subset = [r for g, rr in groups.items() for r in rr
                  if key == '合计' or (g[0] if r['base'] == 'A' else r['base']) == key]
        single = [r for r in subset if 'same' not in r]
        c = counts(single)
        out.append(f'| {key} | {len(subset)} | {len(single)} | {sum(r["kind"] == "报告" for r in single)} | '
                   + ' | '.join(str(c[k]) for k in GRADES) + ' |')
    kinds = Counter(r['kind'] for r in rows if r['kind'] != '报告')
    out += ['', '其余独立内容：' + '、'.join(f'{k} {v}' for k, v in kinds.items()) + '。'
            '显式等级按结论区方括号/方头括号次数统计，直接证据并入直接，排除可识别的分级说明。'
            'D、英文标题、混合标注、无标记和单独的后续段不擅自换级。频数不是互斥命题数。', '',
            'PDB 早期按员工报告计第 1 篇；索引所列 138、139、140、144、146、147、149 无标准报告，不补造。'
            '附录 M 是工作台迭代，非原生 M。专题 V 只计专篇，三张汇表不叠加。', '',
            '## 版本与对照', '',
            '- 旧证据库 26869579：DLL `1ab4170a56541b1e3ae3a97c519997e5911cac38eff5e43f502bf06254f26e0e`，'
            'PDB GUID `35c633fb-40c2-4b97-a168-d33a3331c43c`，Age 1。B 各篇以自身版本为准。',
            '- M/N 证据索引样本 27476508：DLL `0f636ec26f95839a75ea0868389c9f9405f2ac7a618d3977fe45058e385398d4`。'
            '原生 RVA、文件位置和 VM 偏移分列；跨版等址不等于实现不变。',
            f'- {matched} 份 B 记录有已被新批次覆盖的函数，逐篇标出具名依据；同名多址或地址有异单列。'
            f'对照旧表 {amounts["EXT"]} 个 EXT、{amounts["符号"]} 个符号，{amounts["地址差异"]} 个名址对需区别。'
            f'新批次摘录：' + '、'.join(f'{k} {v}' for k, v in states.items()) + '。',
            f'- 线性解码 Chk，V 对应 {stats["调用点"]:,} 个静态点；桥接候选 {stats["候选"]} 行。'
            '存在脚本调用不等于原生绑定已证。**与旧结论冲突**：挂载时序、Join 调用点、CheckDate 多址、'
            '签约入口名和旧 EXT 编号，见[双方证据](lanes/BASELINES.md#changes)。', '']
    out += ['<a id="domains"></a>', '', '## 45 域', '',
            '每域列一条可回查的直接观察；未解决栏限定于所引路径。点域名查看全部报告和小结。建议均为设计假设。', '',
            '| 域 | 已确认规则 | 未解决项 | 可做 Mod 的机会 |', '|---|---|---|---|']
    for group, (fact, gap, idea, _) in NOTES.items():
        r = index[f'Phase_{group}-0001']
        out.append(f'| [{group} {table(titles[group])}](lanes/{group}.md#summary) | [直接] {fact} '
                   f'{link(r, start="lanes/")} | [未解决] {gap} | [假设] {idea} |')
    out += ['', '<a id="open"></a>', '', '## 未解决 Top 清单', '',
            '按原未决、限制与后续段落涉及的独立报告数降序；同篇同主题只计一次，主题间有交叉。'
            '这是历史问题的覆盖面，不将措辞匹配等同于当前仍有这么多个缺陷。', '']
    for i, (tag, hits) in enumerate(issue_counts(papers), 1):
        out.append(f'{i}. [未解决] {tag}：{len(hits)} 篇。' + '、'.join(
            link(r, n, 'lanes/') for r, n in hits[:3]) + '。')

    def ref(name, line):
        return link(index['Phase_' + name], line, 'lanes/')

    out += ['', '### 历史问题的闭环边界', '',
            f'- 报价如何转为工资：{ref("221", 9)} 原列未决。[直接] {ref("222", 4)}、L9、L11 给出报价行、'
            '0xA04 → 0x904 与 0xA0D → 0x90C；EXT 908 一参，原脚本点 0x3a5a9f。'
            '只闭合签约路径，不声称所有签约都会立刻付款。',
            f'- 何时激活：{ref("222", 14)} 原列分支未决。[直接] {ref("223", 5)} 至 L7 分开 0x907 置 1 与置 0，'
            '激活与待生效链接不同；[未解决] 不把该证据扩大为完整赛历规则。',
            f'- 个人模式正式生效：{ref("N08-0001", 11)} 原列未闭环。[直接] {ref("N08-0001", 5)}、原脚本 '
            '0x41fc45 和[指令表](lanes/BRIDGES.md#签约入口复核)定位 EXT 909 到 0x2d6050。'
            '[未解决] 月度提案到玩家确认的全路由不能只靠这条边。',
            f'- 战术参数：{ref("M09-0001", 5)} [强推断] 首参对象键；L11 的布尔化是 [直接]，'
            '不能反推首参类型，也不能把开关当滑杆。',
            f'- 日期辅助函数：{ref("M20-0060", 257)} [未解决] EXT 1253 是否到达其中任一 CheckDate。'
            '字典名、相近地址与日期词根均不足以闭环。', '',
            '<a id="history"></a>', '', '## N 专题与历史分段', '']
    for g, batch in groups.items():
        if g.startswith('N') or g in SEGMENTS or g == 'V-index':
            out.append(f'- [{g} · {public(titles[g])}](lanes/{doc(g)}#summary)：{len(batch)} 份。')
    return '\n'.join(out) + '\n'


def verify(path, batch, sha):
    raw = path.read_bytes()
    assert digest(raw) == sha
    blocks = raw.decode().split('<a id="p-')[1:]
    for r, block in zip(batch, blocks, strict=True):
        assert block.startswith(anchor(r)[2:] + '"') and r['sha'] in block
        if 'same' in r:
            assert '同 ' + r['same'] in block
            continue
        grade = Counter()
        rendered = set(block.splitlines())
        for key in ('claim', 'support', 'opened'):
            for i, text in r[key]:
                assert f'- **L{i}** {public(text)}' in rendered, (path, r['id'], i)
                if key == 'claim':
                    grade.update(grades(text))
        assert grade == Counter(r['grades'])


def publish(groups, progress, native, baseline, dictionary):
    progress = {g: progress[g] for g in groups}
    allrows = [r for batch in groups.values() for r in batch]
    rows = [r for r in allrows if 'same' not in r]
    paths = {source(r): r for r in allrows}
    index = {r['id']: r for r in rows}
    assert len(index) == len(rows) and len(paths) == len(allrows)
    assert {r['module'] for r in rows if r['base'] == 'A' and r['kind'] == '报告'} == {
        '0f636ec26f95839a75ea0868389c9f9405f2ac7a618d3977fe45058e385398d4'}
    vmap = {str(int(r['group'][1:])): r for r in rows if r['base'] == 'V' and r['kind'] == '报告'}
    by_name, by_addr = native_index(rows)
    conflicts = conflict_notes(baseline[0], index)
    stats, warnings, amounts, states = audit_docs(rows, groups, baseline, by_name, by_addr, index,
                                                 dictionary, conflicts, vmap)
    titles = topics(baseline[0])
    titles['V-index'] = 'VM 外部函数汇表'
    titles.update({r['group']: r['title'] for r in vmap.values()})
    titles.update({k: v[2] for k, v in SEGMENTS.items()})
    sha = write(OUT / 'SOURCES.tsv', ledger(allrows))
    matched = 0
    for g, batch in groups.items():
        title = '历史报告与补遗' if g in SEGMENTS else titles[g]
        text = lane(g, batch, title, paths, index, by_name, conflicts, warnings, dictionary, vmap)
        path = OUT / doc(g)
        result = write(path, text)
        verify(path, batch, result)
        matched += sum('已被新批次覆盖，见 ' in s for s in text.split('<a id="p-')[1:])
        if progress[g].get('sha256') != result:
            checkpoint(progress, g, status='已归档并回读', output='docs/lanes/' + doc(g), sha256=result)
    text = overview(groups, rows, index, titles, sha, stats, amounts, states, matched)
    print(stats, amounts, states, matched, 'overlaps')
    print('summary:', write(DOC / 'RESEARCH_DIGEST_ALL.md', text))
