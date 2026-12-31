import sqlite3
from pathlib import Path

EXPORTS = Path(r"D:\Desktop\work\pcm2026-汉化\build\exports")
OUT = Path(r"D:\Desktop\work\pcm2026-汉化\build\staff_schema.txt")

KEYS = ("staff", "coach", "scout", "physician", "contract", "team", "employee", "mechanic")

lines = []
for name in ("Career_2", "ProCyclist_2"):
    db = EXPORTS / (name + ".sqlite")
    if not db.exists():
        lines.append(f"== {name}: missing {db}")
        continue
    con = sqlite3.connect(str(db))
    cur = con.cursor()
    tables = [r[0] for r in cur.execute("select name from sqlite_master where type='table' order by name")]
    lines.append(f"\n===== {name}: {len(tables)} tables =====")
    hit = [t for t in tables if any(k in t.lower() for k in KEYS)]
    lines.append("matched tables: " + ", ".join(hit))
    for t in hit:
        cols = list(cur.execute(f'PRAGMA table_info("{t}")'))
        lines.append(f"\n-- {t}")
        for c in cols:
            lines.append(f"   [{c[0]}] {c[1]} {c[2]} notnull={c[3]} default={c[4]} pk={c[5]}")
        # 行数与 fkIDteam 分布
        try:
            n = cur.execute(f'select count(*) from "{t}"').fetchone()[0]
            lines.append(f"   rows={n}")
        except Exception as e:
            lines.append(f"   rows err {e}")
        colnames = [c[1] for c in cols]
        for cand in ("fkIDteam", "IDteam", "fkIDcoach", "fkIDscout", "fkIDphysician"):
            if cand in colnames:
                try:
                    rows = cur.execute(f'select "{cand}", count(*) from "{t}" group by 1 order by 2 desc limit 8').fetchall()
                    lines.append(f"   {cand} top: {rows}")
                    if cand == "fkIDteam":
                        v119 = cur.execute(f'select count(*) from "{t}" where "fkIDteam"=119').fetchone()[0]
                        lines.append(f"   fkIDteam=119 rows={v119}")
                except Exception as e:
                    lines.append(f"   dist err {e}")
    con.close()

OUT.write_text("\n".join(lines), encoding="utf-8")
print("wrote", OUT, "lines", len(lines))
print("\n".join(lines[:120]))
