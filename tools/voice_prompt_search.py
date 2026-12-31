#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为 CosyVoice2 自动挑选参考音频：输出稳定 + 音色相似度最高。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
CV = Path(r"D:\pcm2026-tts\CosyVoice-main")
MODEL = Path(r"D:\pcm2026-tts\CosyVoice2-0.5B")
sys.path.insert(0, str(CV))
sys.path.insert(0, str(CV / "third_party" / "Matcha-TTS"))

from cosyvoice.cli.cosyvoice import CosyVoice2  # noqa: E402


def duration_of(chunks) -> float:
    if not chunks:
        return 0.0
    wav = torch.cat([c["tts_speech"] for c in chunks], dim=-1)
    return float(wav.shape[-1]) / 24000.0


def main():
    cv = CosyVoice2(str(MODEL), load_jit=False, load_trt=False, load_vllm=False, fp16=False)
    manifest = json.loads((ROOT / "build" / "voice_pack" / "manifest.json").read_text(encoding="utf-8"))
    items = manifest["items"]
    tests = {
        "paimon": ("体力偏低，注意补给。", [i for i in items if i["speaker"] == "paimon" and 5 <= i["dur"] <= 9][:10]),
        "traveler": ("稳住节奏，我在你后面。", [i for i in items if i["speaker"] == "traveler" and 5 <= i["dur"] <= 9][:10]),
    }
    # 派蒙追加信件参考
    tests["paimon"][1].insert(0, {"file": "", "text": "大概做梦都没有想到,我们的旅途会越过高山,穿过原野",
                                  "dur": 6.2, "speaker": "paimon",
                                  "_path": str(Path(r"D:\pcm2026-tts\ref\paimon_letter.wav"))})
    result = {}
    for spk, (text, cands) in tests.items():
        rows = []
        for it in cands:
            path = it.get("_path") or str(ROOT / "build" / "voice_pack" / it["file"])
            if not Path(path).exists():
                continue
            try:
                chunks = list(cv.inference_zero_shot(text, it["text"], path, stream=False))
                dur = duration_of(chunks)
                if dur <= 0:
                    continue
                emb_p = cv.frontend._extract_spk_embedding(path).detach().cpu().numpy().flatten()
                out = torch.cat([c["tts_speech"] for c in chunks], dim=-1)
                tmp = ROOT / "build" / "tts_cache_cv" / f"eval_{spk}.wav"
                tmp.parent.mkdir(parents=True, exist_ok=True)
                import torchaudio
                torchaudio.save(str(tmp), out, cv.sample_rate, encoding="PCM_S", bits_per_sample=16)
                emb_o = cv.frontend._extract_spk_embedding(str(tmp)).detach().cpu().numpy().flatten()
                sim = float(np.dot(emb_p, emb_o) / (np.linalg.norm(emb_p) * np.linalg.norm(emb_o) + 1e-9))
                stable = 1.0 if 2.0 <= dur <= 6.0 else 0.0
                rows.append({"path": path, "text": it["text"], "dur": round(dur, 2),
                             "sim": round(sim, 3), "score": round(sim + 0.15 * stable, 3)})
            except Exception as e:
                print("ERR", it.get("file"), e, flush=True)
        rows.sort(key=lambda r: -r["score"])
        result[spk] = rows
        print("==", spk, flush=True)
        for r in rows[:6]:
            print("  ", r["score"], "sim", r["sim"], "dur", r["dur"], r["text"][:24], flush=True)
    (ROOT / "build" / "voice_prompts.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
