"""用 400djb 的 Key 起一个后台 codex 开发任务（脱离进程，关掉本终端也继续跑）。

用法：py -3.12 mod-dev/dev_run.py <任务名> <prompt文件.md>
产物：mod-dev/dev-runs/<任务名>-<时间>/{prompt.md, stdout.log, last.md, pid.txt}
"""
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CODEX = Path(r"C:/Users/ice/Documents/Codex/2026-12-27/https-free-pirten-com-keys-https/outputs/Windows-Pirten/runtime/bin/codex.exe")
HOME = ROOT / 'mod-dev' / 'codex-home'
RUNS = ROOT / 'mod-dev' / 'dev-runs'


def main():
    if len(sys.argv) != 3:
        raise SystemExit('用法: py -3.12 mod-dev/dev_run.py <任务名> <prompt文件>')
    name, prompt_file = sys.argv[1], Path(sys.argv[2])
    key = (HOME / 'key.txt').read_text('utf8').strip()
    if not key.startswith('sk-'):
        raise SystemExit('缺 key.txt')
    prompt = prompt_file.read_text('utf8')
    run = RUNS / (name + '-' + time.strftime('%Y%m%d-%H%M%S'))
    run.mkdir(parents=True)
    (run / 'prompt.md').write_text(prompt, 'utf8')
    env = dict(os.environ)
    for k in ('HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'NO_PROXY',
              'http_proxy', 'https_proxy', 'all_proxy', 'no_proxy'):
        env.pop(k, None)
    env['CODEX_HOME'] = str(HOME)
    env['DJB_API_KEY'] = key
    last = run / 'last.md'
    args = [str(CODEX), 'exec', '--sandbox', 'danger-full-access', '--skip-git-repo-check',
            '--cd', str(ROOT), '--output-last-message', str(last), '-']
    log = open(run / 'stdout.log', 'w', encoding='utf8', errors='replace')
    fin = open(prompt_file, 'r', encoding='utf8')
    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_BREAKAWAY_FROM_JOB
    p = subprocess.Popen(args, cwd=str(ROOT), env=env, stdin=fin, stdout=log, stderr=subprocess.STDOUT,
                         creationflags=flags, close_fds=True)
    fin.close()
    log.close()
    (run / 'pid.txt').write_text(str(p.pid), 'utf8')
    print(f'started pid={p.pid}')
    print(f'run={run}')


if __name__ == '__main__':
    main()
