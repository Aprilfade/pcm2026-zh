#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""跑 GPT-SoVITS 三段预处理：文本 / HuBERT / semantic。"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

GS = Path(r"D:\pcm2026-tts\GPT-SoVITS")
PY = Path(r"D:\pcm2026-tts\.venv-gs\Scripts\python.exe")
PM = GS / "GPT_SoVITS" / "pretrained_models"


def run(script: str, env: dict, tag: str) -> bool:
    print("==", tag, flush=True)
    p = subprocess.run([str(PY), "-s", str(GS / "GPT_SoVITS" / "prepare_datasets" / script)],
                       cwd=str(GS), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        print("FAILED", tag, flush=True)
        print((p.stdout or "")[-2000:], flush=True)
        print((p.stderr or "")[-3000:], flush=True)
        return False
    print((p.stdout or "")[-600:], flush=True)
    return True


def main():
    base = dict(os.environ)
    base["PYTHONPATH"] = str(GS) + os.pathsep + str(GS / "GPT_SoVITS") + os.pathsep + base.get("PYTHONPATH", "")
    base["PATH"] = r"D:\pcm2026-tts\bin" + os.pathsep + base.get("PATH", "")
    base["version"] = "v2"
    base["is_half"] = "True"
    base["bert_pretrained_dir"] = str(PM / "chinese-roberta-wwm-ext-large")
    base["cnhubert_base_dir"] = str(PM / "chinese-hubert-base")
    base["pretrained_s2G"] = str(PM / "gsv-v2final-pretrained" / "s2G2333k.pth")
    base["s2config_path"] = str(GS / "GPT_SoVITS" / "configs" / "s2.json")
    for speaker in ("paimon", "traveler"):
        ds = GS / "dataset" / speaker
        exp = GS / "logs" / speaker
        exp.mkdir(parents=True, exist_ok=True)
        env = dict(base)
        env.update({
            "inp_text": str(ds / "list.txt"),
            "inp_wav_dir": str(ds / "audio"),
            "exp_name": speaker,
            "opt_dir": str(exp),
            "i_part": "0",
            "all_parts": "1",
        })
        ok = run("1-get-text.py", env, f"{speaker} text")
        ok = ok and run("2-get-hubert-wav32k.py", env, f"{speaker} hubert")
        ok = ok and run("3-get-semantic.py", env, f"{speaker} semantic")
        print(speaker, "OK" if ok else "FAILED", flush=True)


if __name__ == "__main__":
    main()
