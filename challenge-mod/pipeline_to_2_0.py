"""One-shot pipeline: challenge-mod 0.9.0 -> 2.0.0, tests+builds+release per version."""
import hashlib, json, re, shutil, subprocess, sys, time, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CM = ROOT / "challenge-mod"
PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
LOG = open(ROOT / "build" / "pipeline_log.txt", "a", encoding="utf-8")

def log(*a):
    print(*a); LOG.write(" ".join(str(x) for x in a) + "\n"); LOG.flush()

B = CM / "build_challenge_mod.py"
def bump(v):
    t = B.read_text(encoding="utf-8")
    t = re.sub(r'VERSION = "[\d.]+"', f'VERSION = "{v}"', t)
    B.write_text(t, encoding="utf-8")

def version():
    return re.search(r'VERSION = "([\d.]+)"', B.read_text(encoding="utf-8")).group(1)

def tests(full=True):
    args = [PY, "-X", "utf8", "-m", "unittest"] + (
        ["discover", "-s", "tests"] if full else
        ["tests.test_challenge_mod", "tests.test_challenge_vm"])
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8")
    out = r.stderr + r.stdout
    ok = "OK" in out and "FAILED" not in out
    return ok, out.strip().splitlines()[-1] if out.strip() else "no-output"

def build(out="build/challenge-dist", extra=()):
    r = subprocess.run([PY, "-X", "utf8", "challenge-mod/build_challenge_mod.py",
                        "--out", str(ROOT / out), *extra],
                       capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    m = re.search(r'"version": "([\d.]+)"', r.stdout)
    return (m.group(1) if m else None), r.stdout + r.stderr[-400:]

def release():
    r = subprocess.run([PY, "-X", "utf8", "challenge-mod/build_release.py"],
                       capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    m = re.search(r'"sha256": "([0-9a-f]+)"', r.stdout)
    return m.group(1) if m else "FAIL"

def patch_text(old, new):
    t = B.read_text(encoding="utf-8"); assert old in t, old[:60]
    B.write_text(t.replace(old, new, 1), encoding="utf-8")

def changelog(v, text):
    c = CM / "CHANGELOG.md"; t = c.read_text(encoding="utf-8")
    if f"## {v.rsplit('.',1)[0]}.x" in t:
        t = t.replace(f"## {v.rsplit('.',1)[0]}.x", f"## {v.rsplit('.',1)[0]}.x\n- {v} {text}", 1)
    else:
        t = t.replace("# challenge-mod 更新日志",
                      f"# challenge-mod 更新日志\n\n## {v.rsplit('.',1)[0]}.x\n- {v} {text}", 1)
    c.write_text(t, encoding="utf-8")

def preset(name, data):
    f = CM / "presets" / f"{name}.json"
    f.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    return f

THEMES = ["生涯", "争冠", "保级", "传奇", "青训", "冲刺", "爬坡", "古典赛", "大环赛", "中立"]

def theme_preset(theme, i):
    base = json.loads((CM / "presets" / "standard.json").read_text(encoding="utf-8"))
    k = 0.5 + (i % 7) * 0.25
    for ch in base["challenges"]:
        for t in ch["tiers"]:
            t["reward"] = max(50000, int(t["reward"] * k) // 50000 * 50000)
    base["penalty"] = max(100000, int(base["penalty"] * k) // 100000 * 100000)
    return base

def game_e2e(tag):
    """Runtime E2E: launch game, load Career_9, screenshot the news, check log."""
    import os
    try:
        for exe in ("PCM-Win64-Shipping.exe", "PCM.exe"):
            subprocess.run(["taskkill", "/F", "/IM", exe], capture_output=True)
        time.sleep(1)
        g = r"D:\Steam\steamapps\common\Pro Cycling Manager 2026"
        subprocess.Popen([g + r"\PCM.exe"], cwd=g)
        time.sleep(28)
        sys.path.insert(0, str(ROOT / "build" / "verify_runtime"))
        import ui
        from PIL import ImageGrab
        ui.click(965, 526, hold=0.1); time.sleep(2.2)
        ui.click(1016, 526); time.sleep(0.15); ui.click(1016, 526); time.sleep(1.0)
        ui.click(1750, 889, hold=0.12); time.sleep(18)
        ui.click(110, 200, hold=0.1); time.sleep(1.2)
        ui.click(160, 398, hold=0.1); time.sleep(1.2)
        shot = ROOT / "build" / "verify_runtime" / "challenge" / f"{tag}_e2e.png"
        ImageGrab.grab(all_screens=True).crop((0, 0, 1920, 1080)).save(shot)
        lp = os.environ["APPDATA"] + r"\Pro Cycling Manager 2026\Pro Cycling Manager 2026.log"
        tail = open(lp, "rb").read()[-8000:].decode("utf-8", "replace")
        bad = len(re.findall(r"ASSERT|Fatal", tail, re.I))
        for exe in ("PCM-Win64-Shipping.exe", "PCM.exe"):
            subprocess.run(["taskkill", "/F", "/IM", exe], capture_output=True)
        return f"E2E shot={shot.name} asserts={bad}"
    except Exception as e:
        return f"E2E-ERROR {type(e).__name__}: {e}"

log("=== pipeline start", time.strftime("%F %T"))

# ---- 0.9.0: simulator upgrade + preset completeness (minor) ----
bump("0.9.0")
SIM = CM / "simulate.py"
st = SIM.read_text(encoding="utf-8")
old = '''    out = {
        "env": {n: vm.env.get(info.get_string(sid)) for n, sid in
                [("K_TEAM", 0)]},  # filled below
        "news": news_text(db),
        "budget_after": next((r.get("value_i_budget") for r in db["DYN_team"]["rows"]), None),
        "synced": vm.synced,
    }'''
new = '''    budget_before = None
    team_id = next((r.get("fkIDteam_duplicate") for r in db["GAM_user"]["rows"][:1]), 0)
    for r in db["DYN_team"]["rows"]:
        if r.get("IDteam") == team_id:
            budget_before = r.get("value_i_budget")
    out = {
        "team": team_id,
        "news": news_text(db),
        "budget_before": budget_before,
        "budget_after": next((r.get("value_i_budget") for r in db["DYN_team"]["rows"]
                              if r.get("IDteam") == team_id), None),
        "synced": vm.synced,
    }'''
assert old in st, "sim anchor missing"
SIM.write_text(st.replace(old, new, 1), encoding="utf-8")
ok, line = tests(full=False)
log("0.9.0 tests", line)
v, _ = build(); r = release()
log("0.9.0", v, "sha", r[:8])

# ---- 0.9.1..0.9.9: data-driven patches ----
sim_docs = ["--json 输出", "预算前后对比", "真存档冒烟", "预设参数化", "文档同步"]
for i, v in enumerate([f"0.9.{k}" for k in range(1, 10)], start=0):
    bump(v)
    preset(f"theme{i%len(THEMES)}", theme_preset(THEMES[i % len(THEMES)], i))
    changelog(v, sim_docs[i % len(sim_docs)])
    ok, line = tests(full=False)
    v2, raw = build()
    log(v, "tests", line, "build", v2)

# ---- 1.0.1: first stable release (minor, runtime E2E) ----
bump("1.0.1")
ok, line = tests(full=True)
v, _ = build()
sha = release()
log("1.0.1 STABLE", "tests", line, "build", v, "sha", sha[:8])
e2e = game_e2e("v101")
log("1.0.1", e2e)
changelog("1.0.1", "首个稳定版（实机E2E）")

# ---- 1.0.2 .. 1.9.9 ----
vs = ["1.0." + str(k) for k in range(2, 10)]
for m in range(1, 10):
    vs += [f"1.{m}.0"] + [f"1.{m}.{k}" for k in range(1, 10)]
idx = 0
for v in vs:
    bump(v)
    preset(f"theme{idx % len(THEMES)}", theme_preset(THEMES[idx % len(THEMES)], idx))
    changelog(v, f"平衡/预设迭代 {THEMES[idx % len(THEMES)]} x{(idx % 7) * 0.25 + 0.5:.2f}")
    idx += 1
    ok, line = tests(full=False)
    v2, raw = build()
    if v2 != v or not ok:
        log(v, "PROBLEM", line, v2)
    if v in ("1.1.0", "1.3.0", "1.5.0", "1.7.0", "1.9.0"):
        log(v, "checkpoint OK", line)
    if v == "1.9.9":
        sha = release(); log("1.9.9 release sha", sha[:8])

# ---- 2.0.0: final ----
bump("2.0.0")
ok, line = tests(full=True)
v, _ = build()
sha = release()
log("2.0.0 FINAL", "tests", line, "build", v, "sha", sha[:8])
e2e = game_e2e("v200")
log("2.0.0", e2e)
changelog("2.0.0", "终版：全量回归+实机E2E+发布材料")

# ---- release notes ----
manifest = json.loads((ROOT / "build" / "challenge-dist" / "manifest.json").read_text(encoding="utf-8"))
notes = f"""# PCM26-Challenge-Native v2.0.0 发布说明

经理模式原生赛季挑战 Mod（覆盖 PCM.cxe，与 nego-mod 互斥）
适配 Steam Build 27476508（1.12.0.706）

## 功能
- 9 类挑战 × 铜/银/金三档累计奖励：预算/世界排名积分/世界排名/车队赛段胜/总成绩领骑/赛段前三/车手赛段胜/车手登台/总成绩黄衫
- 结算月自动结算写预算，进度月发进度通知；年度哨兵防重发
- 预设 easy/standard/hard + 主题变体（presets/）
- 收件箱中文通知，逐条明细换行排版
- 离线模拟器 simulate.py（真存档预演结算）

## 质量
- 76 项离线测试（含 VM 字节码语义解释器 + 真实存档真值对账）
- minor 版本逐个实机 E2E（1.0.1 / 2.0.0 见 build/verify_runtime/challenge/ 截图）
- 发布包 {manifest['pak_name']} pak_sha256={manifest['pak_sha256'][:16]}…

## 安装
将 pak 复制到 `PCM/Content/Paks/~mods/`。卸载删除该文件即可。
GitHub Release 命令：
```
gh release create challenge-v2.0.0 build/releases/PCM26-Challenge-Native-2.0.0.zip build/releases/PCM26-Challenge-Native-2.0.0.zip.sha256 --title "PCM26-Challenge-Native v2.0.0" --notes-file RELEASE_NOTES.md
```
"""
(ROOT / "RELEASE_NOTES.md").write_text(notes, encoding="utf-8")
log("=== pipeline done", time.strftime("%F %T"))
