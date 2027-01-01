"""只读离线校验：无障碍选项页「额外标题行」候选插入点。

仅读取 CHK 与译文索引，不修改游戏、不写业务数据、不产出补丁。
"""
from __future__ import annotations
import hashlib
import json
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'supermod'))
sys.path.insert(0, str(ROOT / 'mod-dev/analysis'))
from vm_asm import ChkInfo, VM_LEN  # noqa: E402
from vm_disasm import Dis, EXT  # noqa: E402

CHK_SHA = '3a5c8b49ecdc35830886f4d56d00854c1730343e26b8d8b0012e7a6f5c53648b'
FUNC = 0x22984F
FUNC_END = 0x2299C5
BLOCK_TITLE = (0x2298BD, 0x2298EB)   # 标题构造 + 挂载 + pop
ANCHOR = (0x2298C2, 0x2298DB)        # 唯一短锚点

# 候选块及其直接被调用函数里允许的 UI-only 外部调用
UI_EXT_WHITELIST = {
    308: 'NewComponent', 322: 'BuildComponentFromFile', 332: 'ReplaceLocalizationTag',
    344: 'SetComponentVisualState', 366: 'GetData', 371: 'ComponentFind',
    412: 'MountComponent', 438: 'MultiRes_StretchTo', 480: 'GetParent', 526: 'Localize',
    434: 'MoveTo', 437: 'StretchTo', 447: 'AbsPosX', 449: 'AbsPosY',
    452: 'RelPosX', 454: 'RelPosY', 456: 'SizeX', 458: 'SizeY',
    459: 'MultiRes_SizeY', 457: 'MultiRes_SizeX', 462: 'MultiRes_ToRel',
}
UI_ICALL_WHITELIST = {
    0x227289: 'OptionMenu_NewTitleOption', 0x2271FA: 'OptionMenu_MountComponent',
    0xA8A2: 'MultiRes_MoveTo', 0x86A3: 'MultiRes_RelPosYUnderCompoment',
    0x97C4: 'MoveTo_Edge', 0xA2FA: 'RelMoveTo',
}


def u32(b, o): return struct.unpack_from('<I', b, o)[0]
def u16(b, o): return struct.unpack_from('<H', b, o)[0]


def main():
    data = (ROOT / 'build/pcm_cxe_chk.bin').read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    assert sha == CHK_SHA, f'CHK 散列不符: {sha}'
    info = ChkInfo(data)
    dis = Dis(info)
    code = info.code
    report = []
    report.append(f'CHK SHA-256 OK: {sha}')
    report.append(f'函数 {dis.func_name(FUNC)} VM 0x{FUNC:X} / CHK 0x{0xF1380+FUNC:X} .. 0x{0xF1380+FUNC_END:X}')
    report.append(f'脚本来源: {info.get_string(u16(code, FUNC + 10))} (line {u32(code, FUNC + 6)})')

    for label, (s, e) in [('标题构造+挂载整块', BLOCK_TITLE), ('短锚点', ANCHOR)]:
        b = code[s:e]
        report.append(f'{label} VM 0x{s:X}-0x{e:X} ({len(b)}B) CHK 0x{0xF1380+s:X}-0x{0xF1380+e:X} 全代码唯一性命中={code.count(b)}')

    # 栈深度模拟（已由 SafeDeleteComponent / NewTitleOption 等函数校准）：
    # 02/03/04/05/0B push1; 17 store pop1; 01 pop1; 0F/0D call: -argc +1;
    # 0x27+0x1B/1C 复合 -1 (数组+下标 -> 元素); 二元运算 -1; 15 条件跳 -1
    depth = 0
    checkpoints = {0x2298BD: 0, 0x2298EC: 0, 0x229972: 0, 0x2299A6: 0}
    for line in dis.lines(FUNC, FUNC_END):
        vm = int(line[:6], 16)
        op = code[vm]
        b = code[vm:vm + VM_LEN[op]]
        if op in (0x02, 0x03, 0x04, 0x05, 0x0B):
            depth += 1
        elif op == 0x17:
            depth -= 1
        elif op == 0x01:
            depth -= 1
        elif op in (0x0D, 0x0F):
            depth += 1 - u16(b, 5)
        elif op == 0x15:
            depth -= 1
        elif op == 0x27:
            depth -= 1  # 数组引用 + 下标 -> 元素值（后随 0x1B/0x1C）
        elif op in (0x20, 0x1D, 0x1E, 0x21, 0x23, 0x28, 0x2A, 0x2D, 0x2B, 0x35, 0x36):
            depth -= 1  # 二元运算收敛为 1 个结果
        elif op == 0x29:
            pass  # 栈中性（由整函数栈深核对反推，具体语义未证）
        if vm in checkpoints:
            report.append(f'栈深核对 VM 0x{vm:X}: 期望 {checkpoints[vm]}, 模拟 {depth}')
            assert depth == checkpoints[vm], (hex(vm), depth, checkpoints[vm])

    # 候选块 + 直接被调函数的调用白名单审计
    calls = []
    for s, e, label in [(0x2298BD, 0x2298EB, '候选插入块'),
                        (0x227289, 0x22730F, 'OptionMenu_NewTitleOption'),
                        (0x2271FA, 0x227289, 'OptionMenu_MountComponent'),
                        (0xA8A2, 0xA8A2 + 0x100, 'MultiRes_MoveTo 片段'),
                        (0x86A3, 0x86A3 + 0x120, 'MultiRes_RelPosYUnderCompoment 片段')]:
        for line in dis.lines(s, e):
            vm = int(line[:6], 16)
            op = code[vm]
            if op == 0x0F:
                idx = u32(code, vm + 1)
                calls.append((label, hex(vm), f'EXT[{idx}]={EXT[idx]}', idx in UI_EXT_WHITELIST))
            elif op == 0x0D:
                idx = u32(code, vm + 1)
                calls.append((label, hex(vm), f'ICALL 0x{idx:X} {dis.func_name(idx)}', idx in UI_ICALL_WHITELIST))
    bad = [c for c in calls if not c[3]]
    report.append(f'审计调用数={len(calls)} 白名单外={len(bad)}')
    for c in bad:
        report.append('  白名单外: ' + ' | '.join(c[:3]))
    (ROOT / 'mod-dev/analysis/native_ui_insertion_check.txt').write_text('\n'.join(report) + '\n', 'utf8')
    assert not bad, '存在非白名单调用'

    # 本地化 ID 与译文表对照
    zh = json.loads((ROOT / 'translations/zh-CN.json').read_text('utf8'))
    id2str = {e['idloc']: (e.get('strid'), e.get('zh')) for e in zh if 'idloc' in e}
    for g, sid in [(0x87D, 19072), (0x1665, 4594), (0x1661, 4604), (0x196E, 1677), (0x1A63, 1047)]:
        report.append(f'本地化 ID {sid} (global {hex(g)}): {id2str.get(sid)}')

    text = '\n'.join(report) + '\n'
    out = ROOT / 'mod-dev/analysis/native_ui_insertion_check.txt'
    out.write_text(text, 'utf8')
    print(text)


if __name__ == '__main__':
    main()
