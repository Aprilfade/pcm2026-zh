#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 HuBERT 说话人向量重新聚类派蒙/旅行者，修正标签。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import torch
import torchaudio
from sklearn.cluster import KMeans
from transformers import HubertModel, Wav2Vec2FeatureExtractor

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
PACK = ROOT / "build" / "voice_pack"
MODEL = Path(r"D:\pcm2026-tts\GPT-SoVITS\GPT_SoVITS\pretrained_models\chinese-hubert-base")


def main():
    manifest = json.loads((PACK / "manifest.json").read_text(encoding="utf-8"))
    items = manifest["items"]
    fe = Wav2Vec2FeatureExtractor.from_pretrained(str(MODEL))
    model = HubertModel.from_pretrained(str(MODEL)).eval().cuda()
    embs = []
    keep = []
    for it in items:
        p = PACK / it["file"]
        if not p.exists():
            continue
        try:
            wav, sr = torchaudio.load(str(p))
            if wav.shape[0] > 1:
                wav = wav.mean(0, keepdim=True)
            if sr != 16000:
                wav = torchaudio.transforms.Resample(sr, 16000)(wav)
            x = fe(wav.squeeze(0).numpy(), sampling_rate=16000, return_tensors="pt").input_values.cuda()
            with torch.no_grad():
                h = model(x).last_hidden_state.mean(1)
            embs.append(h.cpu().numpy().flatten())
            keep.append(it)
        except Exception as e:
            print("skip", it["file"], e, flush=True)
    X = np.stack(embs)
    X = X / (np.linalg.norm(X, axis=1, keepdims=True) + 1e-9)
    km = KMeans(n_clusters=2, n_init=10, random_state=0).fit(X)
    labs = km.labels_
    f0 = np.array([it["f0"] for it in keep])
    mean_f0 = [float(f0[labs == k].mean()) for k in range(2)]
    paimon_cluster = int(np.argmax(mean_f0))
    print("cluster mean f0", [round(v, 1) for v in mean_f0], "paimon cluster", paimon_cluster, flush=True)
    changed = 0
    for it, lab in zip(keep, labs):
        new = "paimon" if int(lab) == paimon_cluster else "traveler"
        if new != it["speaker"]:
            changed += 1
        it["speaker_old"] = it["speaker"]
        it["speaker"] = new
    manifest["items"] = items
    (PACK / "manifest_relabeled.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
    from collections import Counter
    print("changed", changed, "of", len(keep), Counter(i["speaker"] for i in items), flush=True)


if __name__ == "__main__":
    main()
