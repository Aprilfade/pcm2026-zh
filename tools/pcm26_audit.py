"""统一审计日志：Recon 与派蒙共写 build/audit.log（JSONL）。"""
from __future__ import annotations

import json
import time
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
LOG = ROOT / "build" / "audit.log"


def log(action: str, detail: str = "", source: str = "paimon") -> None:
    try:
        LOG.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(
            {"time": time.strftime("%Y-%m-%d %H:%M:%S"), "source": source, "action": action, "detail": str(detail)},
            ensure_ascii=False,
        )
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(line + "\n")
    except Exception:
        pass
