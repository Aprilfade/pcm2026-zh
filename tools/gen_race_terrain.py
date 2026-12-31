"""生成 build/race_terrain.json：赛段 variant → 地形分类 + 爬升密度。
优先用剖面；缺剖面时按赛事名称/赛段数启发式兜底。"""
import json
import sqlite3
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
BUILD = ROOT / "build"
profiles = json.loads((BUILD / "cds_profiles.json").read_text(encoding="utf-8"))


def by_profile(name: str, gain_per_km: float) -> str:
    low = name.lower()
    if any(k in low for k in ("_tt", "chrono", "prologue", "itt", "timetrial", "tijdrit")):
        return "tt"
    if any(k in low for k in ("roubaix", "cobble", "strade", "flanders", "parijs", "kasseien")):
        return "cobble"
    if gain_per_km >= 18:
        return "mountain"
    if gain_per_km >= 9:
        return "hill"
    return "flat"


def fallback(race: str, variant: str, stages: int) -> str:
    low = (race + " " + variant).lower()
    if any(k in low for k in ("itt", "time trial", "chrono", "prologue", "tijdrit", "kleine ronde")):
        return "tt"
    if any(k in low for k in ("roubaix", "cobble", "strade", "flanders", "parijs", "e3", "gent")):
        return "cobble"
    if any(k in low for k in ("national championships itt", "nc itt")):
        return "tt"
    if stages >= 15:
        return "mountain"
    if any(k in low for k in ("tour de france", "giro", "vuelta", "tour de suisse", "dauphine", "tirreno")):
        return "mountain"
    if any(k in low for k in ("mountain", "berg", "mont", "alpe", "pyren", "voge", "ardenn", "liege", "fleche")):
        return "mountain"
    if any(k in low for k in ("classic", "classique", "classica", "prix", "trophy", "trofeo", "gp ", "grand prix")):
        return "hill"
    if stages >= 5:
        return "hill"
    return "flat"


out = {}
missing = 0
fallback_n = 0
for db_name, db_path in (("Career_2", BUILD / "exports" / "Career_2.sqlite"), ("ProCyclist_2", BUILD / "exports" / "ProCyclist_2.sqlite")):
    if not db_path.exists():
        continue
    con = sqlite3.connect(str(db_path))
    cur = con.cursor()
    q = '''select st."fkIDrace", st."gene_sz_variant", s."gene_sz_race_name", s."gene_i_number_stages"
           from "T_STA_stage" st left join "T_STA_race" s on s."IDrace"=st."fkIDrace"'''
    for fk, variant, race, stages in cur.execute(q):
        v = str(variant or "").strip()
        if not v:
            continue
        key = v if v.endswith(".cds") else v + ".cds"
        p = profiles.get(key)
        if p:
            d = p.get("d") or []
            e = p.get("e") or []
            length = float(p.get("length") or (d[-1] if d else 0))
            if length > 0 and len(e) >= 2:
                gain = sum(max(0.0, e[i + 1] - e[i]) for i in range(len(e) - 1))
                gpk = gain / (length / 1000.0)
                out[v] = {"t": by_profile(v, gpk), "g": round(gpk, 2), "len": round(length / 1000.0, 1)}
                continue
        missing += 1
        t = fallback(str(race or ""), v, int(stages or 1))
        out[v] = {"t": t, "g": None, "len": None}
        fallback_n += 1
    con.close()

(BUILD / "race_terrain.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
from collections import Counter
print("variants", len(out), "profile", len(out) - fallback_n, "fallback", fallback_n, Counter(x["t"] for x in out.values()))
