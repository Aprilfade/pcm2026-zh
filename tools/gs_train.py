#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跑 GPT-SoVITS 训练：先 SoVITS(s2)，再 GPT(s1)。"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

GS = Path(r"D:\pcm2026-tts\GPT-SoVITS")
PY = Path(r"D:\pcm2026-tts\.venv-gs\Scripts\python.exe")
PM = GS / "GPT_SoVITS" / "pretrained_models"
S2_TEMPLATE = GS / "GPT_SoVITS" / "configs" / "s2.json"
S1_TEMPLATE = GS / "GPT_SoVITS" / "configs" / "s1longer-v2.yaml"


def env_for() -> dict:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(GS) + os.pathsep + str(GS / "GPT_SoVITS")
    env["PATH"] = r"D:\pcm2026-tts\bin" + os.pathsep + env.get("PATH", "")
    env["_CUDA_VISIBLE_DEVICES"] = "0"
    env["hz"] = "25hz"
    env["version"] = "v2"
    return env


def build_s2(speaker: str) -> Path:
    exp = GS / "logs" / speaker
    cfg = json.loads(S2_TEMPLATE.read_text(encoding="utf-8"))
    cfg["data"]["exp_dir"] = str(exp)
    cfg["data"]["n_speakers"] = 1
    cfg["s2_ckpt_dir"] = str(exp)
    cfg["name"] = speaker
    cfg["model"]["version"] = "v2"
    cfg["version"] = "v2"
    cfg["train"].update({
        "epochs": 15,
        "batch_size": 6,
        "fp16_run": True,
        "pretrained_s2G": str(PM / "gsv-v2final-pretrained" / "s2G2333k.pth"),
        "pretrained_s2D": str(PM / "gsv-v2final-pretrained" / "s2D2333k.pth"),
        "if_save_latest": True,
        "if_save_every_weights": True,
        "save_every_epoch": 1,
        "gpu_numbers": "0",
        "text_low_lr_rate": 0.4,
        "grad_ckpt": False,
    })
    cfg["save_weight_dir"] = str(exp / "weights")
    p = exp / "s2_config.json"
    p.write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")
    return p


def build_s1(speaker: str) -> Path:
    import yaml
    exp = GS / "logs" / speaker
    cfg = yaml.safe_load(S1_TEMPLATE.read_text(encoding="utf-8"))
    cfg["train"].update({
        "epochs": 20,
        "batch_size": 4,
        "precision": "16-mixed",
        "save_every_n_epoch": 1,
        "if_save_latest": True,
        "if_save_every_weights": True,
        "half_weights_save_dir": str(exp / "weights"),
        "exp_name": speaker,
        "if_dpo": False,
    })
    cfg["pretrained_s1"] = str(PM / "gsv-v2final-pretrained" / "s1bert25hz-5kh-longer-epoch=12-step=369668.ckpt")
    cfg["train_semantic_path"] = str(exp / "6-name2semantic.tsv")
    cfg["train_phoneme_path"] = str(exp / "2-name2text.txt")
    cfg["output_dir"] = str(exp / "s1_logs")
    p = exp / "s1_config.yaml"
    p.write_text(yaml.dump(cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return p


def run(cmd, tag: str) -> bool:
    print("==", tag, flush=True)
    p = subprocess.run(cmd, cwd=str(GS), env=env_for(), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    log = GS.parent / f"gs_{tag}.log"
    log.write_text((p.stdout or "") + "\n[stderr]\n" + (p.stderr or ""), encoding="utf-8")
    print("exit", p.returncode, "log", log, flush=True)
    if p.returncode != 0:
        print((p.stderr or "")[-2500:], flush=True)
    return p.returncode == 0


def main():
    speaker = sys.argv[1] if len(sys.argv) > 1 else "paimon"
    stage = sys.argv[2] if len(sys.argv) > 2 else "all"
    if stage in ("all", "s2"):
        cfg = build_s2(speaker)
        if not run([str(PY), "-s", "GPT_SoVITS/s2_train.py", "--config", str(cfg)], f"{speaker}_s2"):
            return
    if stage in ("all", "s1"):
        cfg = build_s1(speaker)
        if not run([str(PY), "-s", "GPT_SoVITS/s1_train.py", "-c", str(cfg)], f"{speaker}_s1"):
            return
    print("done", speaker, flush=True)


if __name__ == "__main__":
    main()
