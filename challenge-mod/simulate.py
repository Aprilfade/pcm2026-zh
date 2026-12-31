"""Offline settlement simulator: run the built VM block on a real save via MockVM."""
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests")); sys.path.insert(0, str(ROOT))
import build_challenge_mod as bcm
from test_challenge_vm import MockVM, load_mock_db, news_text
import vm_asm

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chk", type=Path, default=ROOT / "build" / "challenge-dist" / "pcm_cxe_chk.modified.bin")
    ap.add_argument("--save", type=Path, required=True, help="Career .cdb path")
    ap.add_argument("--month", type=int, default=12)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    chk = a.chk.read_bytes()
    info = vm_asm.ChkInfo(chk)
    meta = json.loads((a.chk.parent / "manifest.json").read_text(encoding="utf-8"))
    db = load_mock_db(a.save)
    import struct
    before = None
    for r in db["DYN_team"]["rows"]:
        team_id = next((r2.get("fkIDteam_duplicate") for r2 in db["GAM_user"]["rows"]), 0)
    vm = MockVM(chk, int(meta["hook"]["block"], 16), db, info, month=a.month, year=2026)
    vm.run()
    budget_before = None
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
    }
    print(json.dumps(out, ensure_ascii=False, indent=1) if a.json else out["news"])

if __name__ == "__main__":
    main()
