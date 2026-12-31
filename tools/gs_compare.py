#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对比不同参考音/采样参数下的合成效果，输出到 build/compare。"""
from __future__ import annotations

import json
import sys
import urllib.parse
import urllib.request
import wave
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
API = "http://127.0.0.1:9880"
GS = Path(r"D:\pcm2026-tts\GPT-SoVITS")
OUT = ROOT / "build" / "compare"
OUT.mkdir(parents=True, exist_ok=True)

TEXT = "最后三公里，保存体力，准备冲刺。"


def post(path: str, payload: dict | None = None) -> bytes:
    data = json.dumps(payload).encode("utf-8") if payload else None
    req = urllib.request.Request(API + path, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return r.read()


def main():
    speaker = sys.argv[1] if len(sys.argv) > 1 else "paimon"
    if speaker == "paimon":
        gpt = GS / "logs/paimon/weights/paimon-e12.ckpt"
        sovits = GS / "logs/paimon/weights/paimon_e6_s180.pth"
        refs = [
            ("A_训练句", GS / "dataset/paimon/audio/0000.wav", "他们在白天的时候又在干什么呢"),
            ("B_6.0台词", ROOT / "build/voice_pack/paimon6_0029.wav",
             "不不不,绝对不行,一念符只有一个,他还有艾诺要照顾,我们不能拆散他们"),
            ("C_信件", Path(r"D:\pcm2026-tts\ref\paimon_letter.wav"),
             "大概做梦都没有想到,我们的旅途会越过高山,穿过原野"),
            ("D_7.0台词", ROOT / "build/voice_pack/paimon7_0138.wav",
             "只要五百摩拉,相比刚才那个简直太实惠了,下面也有很多好评。"),
        ]
    else:
        gpt = GS / "logs/traveler/weights/traveler-e20.ckpt"
        sovits = GS / "logs/traveler/weights/traveler_e15_s270.pth"
        refs = [
            ("A_训练句", GS / "dataset/traveler/audio/0000.wav", "双月之子是一个重新月神的组织"),
            ("B_6.0台词", ROOT / "build/voice_pack/paimon6_0134.wav",
             "这个,或许也是原因之一吧,毕竟蒙德人自己都喝不够酒呢。"),
        ]
    print(post("/set_gpt_weights?weights_path=" + urllib.parse.quote(str(gpt)))[:60])
    print(post("/set_sovits_weights?weights_path=" + urllib.parse.quote(str(sovits)))[:60])
    params_list = [
        ("t07", {"temperature": 0.7, "top_p": 0.8, "top_k": 15}),
        ("t10", {"temperature": 1.0, "top_p": 1.0, "top_k": 15}),
    ]
    results = []
    for name, wav, prompt in refs:
        for pname, extra in params_list[:1] if name != "A_训练句" else params_list:
            payload = {
                "text": TEXT, "text_lang": "zh",
                "ref_audio_path": str(wav), "prompt_text": prompt, "prompt_lang": "zh",
                "text_split_method": "cut5", "media_type": "wav",
                "streaming_mode": False, "speed_factor": 1.0,
            }
            payload.update(extra)
            try:
                data = post("/tts", payload)
            except Exception as e:
                print("FAIL", name, pname, e, flush=True)
                continue
            out = OUT / f"{speaker}_{name}_{pname}.wav"
            out.write_bytes(data)
            wf = wave.open(str(out))
            dur = round(wf.getnframes() / wf.getframerate(), 2)
            results.append((out.name, dur))
            print(out.name, dur, flush=True)
    (OUT / f"{speaker}_list.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
