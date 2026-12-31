import ctypes, hashlib, struct
from pathlib import Path

DLL = Path(r"D:\Desktop\work\pcm2026-汉化\build\oo2core_9_win64.dll")
RAW = Path(r"D:\Desktop\work\pcm2026-汉化\build\pcm_cxe_raw.bin")
OUT = Path(r"D:\Desktop\work\pcm2026-汉化\build\pcm_cxe.bin")

print("dll sha256", hashlib.sha256(DLL.read_bytes()).hexdigest())
raw = RAW.read_bytes()
sizes = [257155, 261622, 262146, 262146, 262146, 262146, 260764, 14502]
total_unc = 1849508
outs = []
for i, s in enumerate(sizes):
    if i < 7:
        osz = 262144
    else:
        osz = total_unc - 7 * 262144
    outs.append(osz)
print("block out sizes", outs, "sum", sum(outs))

lib = ctypes.WinDLL(str(DLL))
fn = lib.OodleLZ_Decompress
fn.restype = ctypes.c_ssize_t
fn.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t,
               ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32,
               ctypes.c_uint64, ctypes.c_size_t, ctypes.c_uint64, ctypes.c_uint64,
               ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32]

buf = b"".join([])
src = 0
parts = []
for i, (cs, osz) in enumerate(zip(sizes, outs)):
    comp = raw[src:src + cs]; src += cs
    ob = ctypes.create_string_buffer(osz)
    n = fn(comp, cs, ob, osz, 1, 1, 0, 0, 0, 0, 0, None, 0, 3)
    print("block", i, "comp", cs, "out", osz, "ret", n)
    if n != osz:
        raise SystemExit(f"block {i} failed: {n}")
    parts.append(ob.raw[:osz])
data = b"".join(parts)
OUT.write_bytes(data)
print("total", len(data), "sha256", hashlib.sha256(data).hexdigest())
for key in (b"GameManager", b"FireStaff", b"HireStaff", b"GameManager_FireStaff"):
    print(key, data.find(key))
print("head", data[:64].hex())
print("ascii", "".join(chr(b) if 32 <= b < 127 else "." for b in data[:64]))
