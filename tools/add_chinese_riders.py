"""Add 30 Chinese riders (surname 刘, attributes 80-85) to a career save.

Strategy: clone the column values of an existing Chinese rider as the template,
override identity/attributes, then append one row per rider with the same
re-parse-between-inserts approach as tools/append_row.py (the CDB keeps a
sentinel slot after the last row, so every array must grow by exactly one).
"""
import random
import struct
import sys
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
sys.path.insert(0, str(ROOT / "tools"))
from cdb import read_cdb, write_cdb, parse_block, walk

SAVE = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"C:\Users\ice\AppData\Roaming\Pro Cycling Manager 2026\Cloud\76561198399095160\Career_2.cdb")
TABLE = "DYN_cyclist"
TEMPLATE_NAME = ("Su", "Haoyu")
TEAMS = [219, 381, 446]
COUNT = 30
GIVEN = ["伟", "强", "磊", "军", "洋", "勇", "杰", "涛", "明", "超",
         "峰", "鹏", "浩", "宇", "辉", "斌", "晨", "阳", "健", "波",
         "刚", "毅", "凯", "翔", "楠", "睿", "哲", "楠", "然", "轩"]

random.seed(20261129)


def parts(data, f):
    lengths = next((g for g in f.children if g.btype == 34), None)
    blob = next((g for g in f.children if g.btype == 35), None)
    code = next((g for g in f.children if g.btype == 36), None)
    cv = struct.unpack_from("<I", data, code.payload_off)[0] if code else None
    kind = "list" if cv == 113 else ("str" if blob is not None else "int")
    return lengths, blob, kind


def locate(data):
    root = parse_block(bytes(data), 0)
    table = next(b for b in walk(root) if b.btype == 16 and b.name == TABLE)
    meta17 = next(c for c in table.children if c.btype == 17)
    rows = struct.unpack_from("<I", data, meta17.payload_off)[0]
    container = next(c for c in table.children if c.btype == 18)
    fields = {f.name: f for f in container.children if f.btype == 32 and f.name}
    return root, table, container, fields, rows, meta17


def read_row(data, fields, rows, idx):
    out = {}
    for name, f in fields.items():
        lengths, blob, kind = parts(data, f)
        arr = list(struct.unpack_from(f"<{rows + 1}I", data, lengths.payload_off))
        if kind == "int":
            out[name] = ("int", arr[idx])
        elif kind == "str":
            size = struct.unpack_from("<I", data, blob.payload_off)[0]
            raw = data[blob.payload_off + 4: blob.payload_off + 4 + size]
            off = sum(arr[:idx])
            ln = arr[idx]
            out[name] = ("str", raw[off:off + ln - 1].decode("utf-8", "replace") if ln else "")
        else:
            size = struct.unpack_from("<I", data, blob.payload_off)[0]
            raw = data[blob.payload_off + 4: blob.payload_off + 4 + size]
            off = 4 * sum(arr[:idx])
            cnt = arr[idx]
            items = list(struct.unpack_from(f"<{cnt}I", raw, off)) if cnt else []
            out[name] = ("list", items)
    return out


def chain_to(root, start):
    def rec(blk, path):
        path = path + [blk]
        if blk.start == start:
            return path
        for c in blk.children:
            r = rec(c, path)
            if r:
                return r
        return None
    p = rec(root, [])
    assert p, "chain not found"
    return p


def grow(data, block_start, delta):
    root = parse_block(bytes(data), 0)
    for anc in chain_to(root, block_start):
        cur = struct.unpack_from("<I", data, anc.start + 4)[0]
        struct.pack_into("<I", data, anc.start + 4, cur + delta)


def append_one(data, values):
    root, table, container, fields, rows, meta17 = locate(data)
    # strings first
    for name, (kind, val) in values.items():
        if kind != "str":
            continue
        root, table, container, fields, rows, meta17 = locate(data)
        f = fields[name]
        lengths, blob, _ = parts(data, f)
        old = struct.unpack_from("<I", data, blob.payload_off)[0]
        pos = blob.payload_off + 4 + old
        text = str(val).encode("utf-8") + b"\x00"
        pad = (-len(text)) % 4
        data[pos:pos] = text + b"\x00" * pad
        struct.pack_into("<I", data, blob.payload_off, old + len(text))
        grow(data, blob.start, len(text) + pad)
    # list columns with items
    for name, (kind, val) in values.items():
        if kind != "list" or not val:
            continue
        root, table, container, fields, rows, meta17 = locate(data)
        f = fields[name]
        lengths, blob, _ = parts(data, f)
        old = struct.unpack_from("<I", data, blob.payload_off)[0]
        pos = blob.payload_off + 4 + old
        raw = b"".join(struct.pack("<I", x) for x in val)
        data[pos:pos] = raw
        struct.pack_into("<I", data, blob.payload_off, old + len(raw))
        grow(data, blob.start, len(raw))
    # one value per column, inserted before the sentinel
    for name, (kind, val) in values.items():
        root, table, container, fields, rows, meta17 = locate(data)
        f = fields[name]
        lengths, blob, _ = parts(data, f)
        if kind == "str":
            stored = len(str(val).encode("utf-8")) + 1
        elif kind == "list":
            stored = len(val)
        else:
            stored = int(val)
        pos = lengths.payload_end - 4
        data[pos:pos] = struct.pack("<I", stored)
        grow(data, lengths.start, 4)
    root, table, container, fields, rows, meta17 = locate(data)
    struct.pack_into("<I", data, meta17.payload_off, rows + 1)
    return rows + 1


def main():
    data = bytearray(read_cdb(str(SAVE)))
    root, table, container, fields, rows, meta17 = locate(data)
    print(f"{TABLE}: rows={rows}")

    _lv = next(g for g in fields["IDcyclist"].children if g.btype == 34)
    ids = list(struct.unpack_from(f"<{rows + 1}I", data, _lv.payload_off))
    real = [i for i in ids if i < 0xCCCCCCCC]
    next_id = max(real) + 1
    print("new ids from", next_id)

    # find template row
    tmpl_idx = None
    for i in range(rows):
        last = read_row(data, fields, rows, i)["gene_sz_lastname"][1]
        if last == TEMPLATE_NAME[0]:
            first = read_row(data, fields, rows, i)["gene_sz_firstname"][1]
            if first == TEMPLATE_NAME[1]:
                tmpl_idx = i
                break
    assert tmpl_idx is not None, "template rider not found"
    template = read_row(data, fields, rows, tmpl_idx)
    print("template row:", tmpl_idx)

    for n in range(COUNT):
        given = GIVEN[n]
        ident = next_id + n
        team = TEAMS[n % len(TEAMS)]
        vals = dict(template)
        vals["IDcyclist"] = ("int", ident)
        vals["gene_sz_lastname"] = ("str", "刘")
        vals["gene_sz_firstname"] = ("str", given)
        vals["gene_sz_firstlastname"] = ("str", "刘" + given)
        vals["gene_sz_photo"] = ("str", "")
        vals["gene_sz_soundname"] = ("str", f"Liu_{n:02d}")
        vals["fkIDteam"] = ("int", team)
        vals["fkIDregion"] = ("int", 2501)
        vals["fkIDcontract"] = ("int", 0)
        vals["fkIDprevcontract"] = ("int", 0)
        vals["fkIDnextcontract"] = ("int", 0)
        vals["gene_i_birthdate"] = ("int", random.randint(1998, 2003) * 10000 + random.randint(1, 12) * 100 + random.randint(1, 28))
        vals["gene_i_size"] = ("int", random.randint(175, 186))
        vals["gene_i_weight"] = ("int", random.randint(62, 74))
        vals["fkIDtype_rider"] = ("int", random.randint(1, 7))
        vals["gene_i_champion_bit"] = ("int", 0)
        vals["gene_b_nominated"] = ("int", 0)
        vals["gene_b_will_retire"] = ("int", 0)
        vals["fkIDinjury"] = ("int", 0)
        vals["fitness_i_handicap"] = ("int", 0)
        vals["value_i_yearneopro"] = ("int", 2026)
        vals["value_f_current_ability"] = ("int", struct.unpack("<I", struct.pack("<f", random.uniform(80.0, 85.0)))[0])
        vals["value_f_potentiel"] = ("int", struct.unpack("<I", struct.pack("<f", random.uniform(87.0, 92.0)))[0])
        for attr in ("plain", "mountain", "medium_mountain", "downhilling", "cobble",
                     "timetrial", "prologue", "sprint", "acceleration", "endurance",
                     "resistance", "recuperation", "hill", "baroudeur"):
            vals[f"charac_i_{attr}"] = ("int", random.randint(80, 85))
            vals[f"limit_i_{attr}"] = ("int", 85)
        vals["gene_i_nb_total_victory"] = ("int", 0)
        for k in list(vals):
            if k.startswith("gene_i_nb_") and k != "gene_i_nb_total_victory" and k != "gene_i_nb_giro":
                vals[k] = ("int", 0)
        vals["gene_ilist_fkIDfavorite_races"] = ("list", [])
        rows = append_one(data, vals)
        print(f"  +{n+1:>2}/{COUNT} id={ident} 刘{given} team={team} rows={rows}")

    stamp = "20261129-riders"
    backup = SAVE.with_name(SAVE.name + f".bak-{stamp}")
    import shutil
    shutil.copy2(SAVE, backup)
    write_cdb(str(SAVE), bytes(data))
    print(f"backup: {backup.name}")
    print(f"written: {SAVE}")

    # verify
    check = read_cdb(str(SAVE))
    r2 = parse_block(check, 0)
    t2 = next(b for b in walk(r2) if b.btype == 16 and b.name == TABLE)
    m2 = next(c for c in t2.children if c.btype == 17)
    n2 = struct.unpack_from("<I", check, m2.payload_off)[0]
    print(f"re-read rows={n2} (expected {rows})")


if __name__ == "__main__":
    main()
