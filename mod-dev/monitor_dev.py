"""持续盯着一个 dev_run 的后台 codex 任务，把进展写到 monitor.log，退出时打总结。

用法：py -3.12 mod-dev/monitor_dev.py <run目录> [轮询秒数=20] [最长小时=4]
"""
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = ROOT / 'mod-dev' / 'codex-home'
SESS = HOME / 'sessions'


import ctypes
from ctypes import wintypes as w

_k32 = ctypes.windll.kernel32
_k32.OpenProcess.restype = w.HANDLE
_k32.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]
_k32.GetExitCodeProcess.argtypes = [w.HANDLE, ctypes.POINTER(w.DWORD)]
_k32.CloseHandle.argtypes = [w.HANDLE]


def alive(pid):
    """用 Win32 API 查进程是否存活，绝不 subprocess（子进程会闪 Windows Terminal 窗口抢前台）。"""
    h = _k32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return False
    try:
        code = w.DWORD()
        if not _k32.GetExitCodeProcess(h, ctypes.byref(code)):
            return False
        return code.value == 259  # STILL_ACTIVE
    finally:
        _k32.CloseHandle(h)


def find_rollout(run):
    """优先按 stdout.log 里的 session id 精确匹配 rollout；退回 prompt 标记匹配。"""
    sid = ''
    so = run / 'stdout.log'
    if so.exists():
        try:
            head = so.read_text('utf8', errors='replace')[:4000]
            m = re.search(r'session id:\s*([0-9a-f-]{36})', head)
            if m:
                sid = m.group(1)
        except Exception:
            pass
    if sid:
        for p in SESS.rglob(f'*{sid}*.jsonl'):
            return p
    prompt = (run / 'prompt.md')
    marker = ''
    if prompt.exists():
        txt = prompt.read_text('utf8', errors='replace')
        # 取最长的一段连续中文做标记（最可能专属本任务，避开通用提示词里的公共短语）
        runs = re.findall(r'[\u4e00-\u9fff]{4,}', txt)
        if runs:
            marker = max(runs, key=len)
    candidates = []
    for p in SESS.rglob('*.jsonl'):
        try:
            if marker:
                with open(p, 'r', encoding='utf8', errors='replace') as f:
                    if marker in f.read():
                        candidates.append(p)
        except Exception:
            pass
    if candidates:
        return max(candidates, key=lambda p: p.stat().st_size)
    return None


def digest(rollout):
    """返回 (调用数, 助手消息数, 总tokens, 最后一条动作, 最后助手文本)"""
    calls = msgs = tokens = 0
    last_action = ''
    last_text = ''
    try:
        with open(rollout, 'r', encoding='utf8', errors='replace') as f:
            for line in f:
                try:
                    r = json.loads(line)
                except Exception:
                    continue
                t = r.get('type')
                pl = r.get('payload') or {}
                if t == 'response_item':
                    pt = pl.get('type')
                    if pt in ('function_call', 'custom_tool_call'):
                        calls += 1
                        inp = str(pl.get('input') or pl.get('arguments') or '')
                        last_action = f'{pl.get("name","tool")}:{inp[:90]}'
                    elif pt == 'message' and pl.get('role') == 'assistant':
                        msgs += 1
                        for c in pl.get('content', []):
                            if c.get('type') == 'output_text':
                                last_text = c.get('text', '')
                elif t == 'event_msg' and pl.get('type') == 'token_count':
                    info = pl.get('info') or {}
                    tu = info.get('total_token_usage') or {}
                    tokens = tu.get('total_tokens') or tokens
    except Exception as e:
        last_action = f'(读rollout失败 {e})'
    return calls, msgs, tokens, last_action, last_text


def main():
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    if run is None:
        runs = sorted((ROOT / 'mod-dev' / 'dev-runs').iterdir(), key=lambda p: p.stat().st_mtime)
        run = runs[-1]
    poll = int(sys.argv[2]) if len(sys.argv) > 2 else 20
    hours = float(sys.argv[3]) if len(sys.argv) > 3 else 4.0
    pid = int((run / 'pid.txt').read_text()) if (run / 'pid.txt').exists() else 0
    log = run / 'monitor.log'
    start = time.time()

    def emit(msg):
        line = time.strftime('[%H:%M:%S] ') + msg
        print(line, flush=True)
        with open(log, 'a', encoding='utf8') as f:
            f.write(line + '\n')

    emit(f'开始监控 {run.name} pid={pid} 轮询={poll}s 上限={hours}h')
    seen_alive = False
    roll_path = None
    while time.time() - start < hours * 3600:
        if roll_path is None:
            roll_path = find_rollout(run)
        up = alive(pid) if pid else False
        rollout = roll_path or find_rollout(run)
        if rollout:
            roll_path = rollout
            calls, msgs, tokens, last_action, last_text = digest(rollout)
            lastmd = (run / 'last.md')
            size = lastmd.stat().st_size if lastmd.exists() else 0
            line = f'alive={up} calls={calls} msgs={msgs} tokens={tokens} last.md={size}B | {last_action[:120]}'
            emit(line)
        else:
            emit(f'alive={up} (尚未找到本次会话 rollout)')
        if up:
            seen_alive = True
        elif seen_alive:
            emit('进程已退出，任务结束。')
            time.sleep(2)
            break
        if seen_alive is False and time.time() - start > 180:
            emit('3 分钟没看到进程存活，放弃监控。')
            break
        time.sleep(poll)

    # 退出总结
    lastmd = run / 'last.md'
    size = lastmd.stat().st_size if lastmd.exists() else 0
    emit(f'=== 结束：last.md={size}B ===')
    if size:
        text = lastmd.read_text('utf8', errors='replace')
        emit('last.md 摘要：\n' + text[:1500])
    stdout = run / 'stdout.log'
    if stdout.exists():
        tail = stdout.read_text('utf8', errors='replace')[-1500:]
        errs = re.findall(r'(403|429|insufficient|balance|error[^\n]{0,80})', tail, re.I)
        if errs:
            emit('尾部疑似错误关键字：' + ', '.join(sorted(set(e if isinstance(e, str) else e[0] for e in errs))[:8]))


if __name__ == '__main__':
    main()
