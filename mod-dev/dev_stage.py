"""按阶段起一个全新的 codex 开发会话（短上下文：每阶段新会话，靠 notes/ 交接）。

用法：py -3.12 mod-dev/dev_stage.py <task> <stage> <prompt文件.md>
阶段：0-recon / 1-impl / 2-build / 3-verify / 4-wrap（自由命名也行）
产物：mod-dev/dev-runs/<task>-<stage>-<时间>/{prompt.md, stdout.log, last.md, pid.txt}
状态：mod-dev/notes/<task>/{plan.md, notes.md, handoff.md, stages.md}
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
NOTES = ROOT / 'mod-dev' / 'notes'

STAGE_HINT = {
    '0-recon': '只做摸底与方案，不写实现代码。产出 plan.md：改哪些文件、验收标准、风险与待证项。',
    '1-impl': '只做实现与离线测试循环：改代码、跑相关单测直到全绿；不实机、不出包。完成后把改动文件逐个 git add 并 commit（不要 git add -A）。',
    '2-build': '只做出包与校验：build_super.py 出 pak，记录 pak 路径与 sha256。',
    '3-verify': '只做实机验证：先备份存档与 ~mods，再装包、启动游戏、截图对照、还原。只保留最新一张截图在对话里，观察到的数值/现象立刻写成文字记进 notes.md。',
    '4-wrap': '只做收尾：核对改动、整理交付清单、写 build/research_notes/ 报告、更新 handoff.md。',
}

HEADER = """你是《Pro Cycling Manager 2026》汉化/Mod 项目的开发工程师。工作目录：D:/Desktop/work/pcm2026-汉化。
先读根目录 AGENTS.md 的硬规则，再读本任务的状态文件（存在就读，不存在就算了）：
- mod-dev/notes/{task}/plan.md
- mod-dev/notes/{task}/notes.md
- mod-dev/notes/{task}/handoff.md

## 本轮是阶段 {stage}（全新会话，只做本阶段）
{stage_hint}

## 上下文纪律
- 不假设记得前几轮对话；一切以 notes/ 文件与仓库现状为准。
- 大输出（表格、日志、测试详情、长列表）写进文件，屏幕只打印摘要（≤40 行）。
- 图片：每次只看最新一张；看完立刻把结论写成文字（数值、字段名、坐标、行号）记进 notes.md，不要把多张图堆在对话里。
- 结束时更新 mod-dev/notes/{task}/handoff.md（当前状态 / 下一步第一条指令 / 未解决），并向 mod-dev/notes/{task}/stages.md 追加一行本阶段结果。

## 红线
- 不 git push、不发 release、不改 ~/.codex 全局配置、不碰农场目录（C:/Users/ice/Documents/Codex/...）。
- 不改存档、不写数据库（任务明确允许的除外）；不整出同时装两个互相覆盖 pak 的包。
- 提交只用 `git add <本轮改动的具体文件>`，禁止 `git add -A`。

## 本轮任务
"""


def ensure_notes(task):
    d = NOTES / task
    d.mkdir(parents=True, exist_ok=True)
    for f, tpl in (
        ('plan.md', '# 计划（阶段 0 产出）\n\n'),
        ('notes.md', '# 事实记录（只写确认过的）\n\n'),
        ('handoff.md', '# 交接\n\n- 当前阶段：\n- 已完成：\n- 下一步第一条指令：\n- 未解决：\n'),
        ('stages.md', '# 阶段日志\n\n'),
    ):
        p = d / f
        if not p.exists():
            p.write_text(tpl, 'utf8')
    return d


def main():
    if len(sys.argv) != 4:
        raise SystemExit('用法: py -3.12 mod-dev/dev_stage.py <task> <stage> <prompt文件.md>')
    task, stage, prompt_file = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    key = (HOME / 'key.txt').read_text('utf8').strip()
    if not key.startswith('sk-'):
        raise SystemExit('缺 key.txt')
    ensure_notes(task)
    body = prompt_file.read_text('utf8')
    hint = STAGE_HINT.get(stage, '只做本阶段的事，完成即停。')
    prompt = HEADER.format(task=task, stage=stage, stage_hint=hint) + body
    run = RUNS / f'{task}-{stage}-{time.strftime("%Y%m%d-%H%M%S")}'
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
    fin = open(run / 'prompt.md', 'r', encoding='utf8')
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
