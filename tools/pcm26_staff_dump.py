import importlib.util
import struct

spec = importlib.util.spec_from_file_location("probe", r"D:\Desktop\work\pcm2026-汉化\tools\pcm26_chain_probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

pid, base = probe.find_game()
m = probe.Mem(pid)
game = probe.u64(m, base + 0xDF3700)
mgr = probe.u64(m, game + 0xB08)
staff = probe.u64(m, mgr + 0x1FE0)
contract = probe.u64(m, mgr + 0x2000)

print(f"staff obj={staff:#x}")
for off in range(0, 0x160, 8):
    raw = m.rd(staff + off, 8)
    if not raw:
        continue
    q = struct.unpack("<Q", raw)[0]
    if probe.ptr_ok(q):
        ri = probe.region_info(m, q)
        vt = probe.u64(m, q)
        note = f"ptr vt={vt:#x}"
    else:
        note = f"val={q:#x}" if q else "0"
    print(f"+0x{off:03X}: {note}")

print("\n[staff+0x38] deref:")
p38 = probe.u64(m, staff + 0x38)
print(f" ptr={p38:#x}", probe.region_info(m, p38) if probe.ptr_ok(p38) else "")
if probe.ptr_ok(p38):
    vt = probe.u64(m, p38)
    print(f" vtable={vt:#x} rva={(vt - base) if vt > base else vt:#x}")

print("\ncontract obj fields (first 0x60):")
for off in range(0, 0x60, 8):
    raw = m.rd(contract + off, 8)
    if raw:
        q = struct.unpack("<Q", raw)[0]
        print(f"+0x{off:03X}: {q:#x}" + (" (ptr)" if probe.ptr_ok(q) else ""))
