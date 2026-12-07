#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用 .cds 剖面计算真实坡度（零延迟）。

数据来源（构建期已生成）：
  build/cds_profiles.json   {文件名: {"length": m, "step": 20, "elev": [...]}}

运行期：
  1. 从游戏内存里找当前舞台文件名（比赛对象附近的有界扫描，快）
  2. 查剖面，按车手距离取海拔差 → 坡度
"""
from __future__ import annotations

import bisect
import ctypes
import ctypes.wintypes as wt
import json
import re
import struct
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
PROFILE_JSON = ROOT / "build" / "cds_profiles.json"
NAME_RE = re.compile(r"[A-Za-z0-9_./\\-]{4,90}\.cds", re.I)
k32 = ctypes.WinDLL("kernel32", use_last_error=True)
PROC = 0x0410  # QUERY_INFORMATION | VM_READ


class Mem:
    def __init__(self, pid: int):
        k32.OpenProcess.restype = wt.HANDLE
        self.h = k32.OpenProcess(PROC, False, pid)
        k32.ReadProcessMemory.argtypes = [wt.HANDLE, ctypes.c_void_p, ctypes.c_void_p,
                                          ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]

    def rd(self, addr: int, n: int) -> bytes:
        if not self.h:
            return b""
        buf = ctypes.create_string_buffer(n)
        got = ctypes.c_size_t(0)
        if not k32.ReadProcessMemory(self.h, ctypes.c_void_p(addr), buf, n, ctypes.byref(got)):
            return b""
        return buf.raw[:got.value]


class StageProfiles:
    def __init__(self) -> None:
        self.profiles: dict[str, dict] = {}
        self._loaded = False
        self._stage_cache: dict[tuple[int, int], str | None] = {}

    def load(self) -> bool:
        if self._loaded:
            return bool(self.profiles)
        self._loaded = True
        try:
            self.profiles = json.loads(PROFILE_JSON.read_text(encoding="utf-8"))
        except Exception:
            self.profiles = {}
        return bool(self.profiles)

    def names(self) -> list[str]:
        return list(self.profiles)

    # ------------------------------------------------------------ 坡度
    def slope_at(self, name: str, distance_m: float, window_m: float = 20.0) -> float | None:
        """百分比坡度（正=上坡）。超过一圈按圈取模。"""
        p = self.profiles.get(name)
        if not p:
            return None
        dists = p.get("d") or []
        elevs = p.get("e") or []
        if len(dists) < 2:
            return None
        length = float(p.get("length") or dists[-1])
        if length <= 0:
            return None
        x = distance_m % length

        def elev_at(xx: float) -> float:
            xx = xx % length
            i = bisect.bisect_right(dists, xx) - 1
            if i < 0:
                return elevs[0]
            if i >= len(dists) - 1:
                return elevs[-1]
            x0, x1 = dists[i], dists[i + 1]
            if x1 <= x0:
                return elevs[i]
            t = (xx - x0) / (x1 - x0)
            return elevs[i] + (elevs[i + 1] - elevs[i]) * t

        e1 = elev_at(x)
        e2 = elev_at(x + window_m)
        return (e2 - e1) / window_m * 100.0

    def climb_after(self, name: str, distance_m: float, min_gain: float = 20.0):
        """返回前方最近的爬坡 (起点, 终点, 爬升, 平均坡度)。"""
        p = self.profiles.get(name)
        if not p:
            return None
        dists = p.get("d") or []
        elevs = p.get("e") or []
        if len(dists) < 3:
            return None
        length = float(p.get("length") or dists[-1])
        x = distance_m % length
        i = max(0, bisect.bisect_right(dists, x) - 1)
        n = len(dists)
        while i < n - 2:
            if elevs[i + 1] > elevs[i]:
                j = i
                while j + 1 < n and elevs[j + 1] > elevs[j]:
                    j += 1
                gain = elevs[j] - elevs[i]
                span = dists[j] - dists[i]
                if gain >= min_gain and span >= 200:
                    return (dists[i], dists[j], gain, gain / span * 100.0)
                i = j + 1
            else:
                i += 1
        return None

    def find_candidates(self, mem: "Mem", race_ptr: int | None, limit: int = 40) -> list[str]:
        """收集内存里出现的 .cds 文件名（比赛对象附近 + 全局），去重。"""
        names: list[str] = []
        if race_ptr:
            self._collect_near(mem, race_ptr, names)
        if len(names) < limit:
            self._collect_global(mem, names)
        out = []
        for n in names:
            base = n.replace("\\", "/").split("/")[-1]
            if base in self.profiles and base not in out:
                out.append(base)
        return out[:limit]

    def _collect_near(self, mem: "Mem", root: int, names: list[str]) -> None:
        seen = set()
        queue = [root]
        level = {root: 0}
        budget = 32 * 1024 * 1024
        while queue and budget > 0:
            addr = queue.pop(0)
            if addr in seen or not (0x10000 < addr < 0x7FFFFFFFFFFF):
                continue
            seen.add(addr)
            data = mem.rd(addr, 0x800)
            budget -= len(data)
            if not data:
                continue
            for blob in (data, data.decode("latin-1", "ignore").encode()):
                pass
            for mt in NAME_RE.finditer(data.decode("latin-1", "ignore")):
                names.append(mt.group(0))
            for mt in re.finditer(r"[A-Za-z0-9_./\\-]{4,90}\.cds", data.decode("utf-16le", "ignore")):
                names.append(mt.group(0))
            depth = level.get(addr, 0)
            if depth < 2:
                for off in range(0, min(len(data), 0x400) - 8, 8):
                    ptr, = struct.unpack_from("<Q", data, off)
                    if 0x10000 < ptr < 0x7FFFFFFFFFFF and ptr not in seen:
                        level.setdefault(ptr, depth + 1)
                        queue.append(ptr)

    def _collect_global(self, mem: "Mem", names: list[str]) -> None:
        class MBI(ctypes.Structure):
            _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                        ("AllocationProtect", wt.DWORD), ("PartitionId", wt.WORD),
                        ("RegionSize", ctypes.c_size_t), ("State", wt.DWORD),
                        ("Protect", wt.DWORD), ("Type", wt.DWORD)]

        addr = 0
        mbi = MBI()
        siz = ctypes.sizeof(mbi)
        for _ in range(200000):
            if not k32.VirtualQueryEx(mem.h, ctypes.c_void_p(addr), ctypes.byref(mbi), siz):
                break
            b = int(mbi.BaseAddress or 0)
            rsize = int(mbi.RegionSize or 0x1000)
            if mbi.State == 0x1000 and mbi.Type == 0x20000 and (mbi.Protect & 0xCC) and rsize < 0x2000000:
                data = mem.rd(b, min(rsize, 0x400000))
                if data:
                    for mt in NAME_RE.finditer(data.decode("latin-1", "ignore")):
                        names.append(mt.group(0))
            addr = (b if b else addr) + rsize
            if addr > 0x7FFFFFFFFFFF:
                break

    # ------------------------------------------------------------ 舞台识别
    def find_stage(self, mem: Mem, race_ptr: int | None) -> str | None:
        """在比赛对象附近找 ".cds" 文件名；找不到再退回全内存扫描（较慢）。"""
        if not self.profiles:
            return None
        key = (id(mem), race_ptr or 0)
        if key in self._stage_cache:
            return self._stage_cache[key]
        name = None
        if race_ptr:
            name = self._scan_near(mem, race_ptr)
        if not name:
            name = self._scan_global(mem)
        self._stage_cache[key] = name
        return name

    def _match(self, blob: bytes) -> str | None:
        if b".cds" not in blob and ".cds".encode("utf-16le") not in blob:
            return None
        for mt in NAME_RE.finditer(blob.decode("latin-1", "ignore")):
            base = mt.group(0).replace("\\", "/").split("/")[-1]
            if base in self.profiles:
                return base
        for mt in re.finditer(r"[A-Za-z0-9_./\\-]{4,90}\.cds",
                              blob.decode("utf-16le", "ignore")):
            base = mt.group(0).replace("\\", "/").split("/")[-1]
            if base in self.profiles:
                return base
        return None

    def _scan_near(self, mem: Mem, root: int) -> str | None:
        """有界扫描：root 及其两层指针目标（限制 64MB）。"""
        seen = set()
        queue = [root]
        budget = 64 * 1024 * 1024
        level = {root: 0}
        while queue and budget > 0:
            addr = queue.pop(0)
            if addr in seen or not (0x10000 < addr < 0x7FFFFFFFFFFF):
                continue
            seen.add(addr)
            data = mem.rd(addr, 0x800)
            budget -= len(data)
            if not data:
                continue
            hit = self._match(data)
            if hit:
                return hit
            depth = level.get(addr, 0)
            if depth < 2:
                for off in range(0, min(len(data), 0x400) - 8, 8):
                    ptr, = struct.unpack_from("<Q", data, off)
                    if 0x10000 < ptr < 0x7FFFFFFFFFFF and ptr not in seen:
                        level.setdefault(ptr, depth + 1)
                        queue.append(ptr)
        return None

    def _scan_global(self, mem: Mem) -> str | None:
        """全内存扫描（私有可写区），只在有界扫描失败时用。"""
        class MBI(ctypes.Structure):
            _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                        ("AllocationProtect", wt.DWORD), ("PartitionId", wt.WORD),
                        ("RegionSize", ctypes.c_size_t), ("State", wt.DWORD),
                        ("Protect", wt.DWORD), ("Type", wt.DWORD)]

        addr = 0
        mbi = MBI()
        siz = ctypes.sizeof(mbi)
        for _ in range(200000):
            if not k32.VirtualQueryEx(mem.h, ctypes.c_void_p(addr), ctypes.byref(mbi), siz):
                break
            b = int(mbi.BaseAddress or 0)
            rsize = int(mbi.RegionSize or 0x1000)
            if mbi.State == 0x1000 and mbi.Type == 0x20000 and (mbi.Protect & 0xCC) and rsize < 0x2000000:
                data = mem.rd(b, min(rsize, 0x400000))
                hit = self._match(data) if data else None
                if hit:
                    return hit
            addr = (b if b else addr) + rsize
            if addr > 0x7FFFFFFFFFFF:
                break
        return None


_shared: StageProfiles | None = None


def shared() -> StageProfiles:
    global _shared
    if _shared is None:
        _shared = StageProfiles()
        _shared.load()
    return _shared


# ---------------------------------------------------------------- 内存剖面
class MemProfileFinder:
    """在游戏内存里找当前舞台的（海拔, 距离）剖面数组。

    数组特征：每 8 字节一对 (elevation, distance)，distance 从 20 开始、步进 20。
    找到后按 20m 窗口算坡度，与游戏面板一致（已实测）。
    """

    D20 = struct.pack("<f", 20.0)
    D40 = struct.pack("<f", 40.0)
    D60 = struct.pack("<f", 60.0)
    D80 = struct.pack("<f", 80.0)

    def __init__(self, mem: "Mem"):
        self.mem = mem
        self.address: int | None = None
        self.length: float | None = None
        self.points: int = 0

    # -- 查找 --------------------------------------------------------
    def find(self, expect_len: float | None = None) -> bool:
        cands = []
        class MBI(ctypes.Structure):
            _fields_ = [("BaseAddress", ctypes.c_void_p), ("AllocationBase", ctypes.c_void_p),
                        ("AllocationProtect", wt.DWORD), ("PartitionId", wt.WORD),
                        ("RegionSize", ctypes.c_size_t), ("State", wt.DWORD),
                        ("Protect", wt.DWORD), ("Type", wt.DWORD)]

        addr = 0
        mbi = MBI()
        siz = ctypes.sizeof(mbi)
        for _ in range(300000):
            if not k32.VirtualQueryEx(self.mem.h, ctypes.c_void_p(addr), ctypes.byref(mbi), siz):
                break
            b = int(mbi.BaseAddress or 0)
            rsize = int(mbi.RegionSize or 0x1000)
            if (mbi.State == 0x1000 and mbi.Type == 0x20000 and (mbi.Protect & 0xCC)
                    and 0x1000 <= rsize <= 0x4000000):
                data = self.mem.rd(b, rsize)
                if data:
                    for first, second, third in ((self.D20, self.D40, self.D60),
                                                 (self.D40, self.D60, self.D80)):
                        st = 0
                        while True:
                            j = data.find(first, st)
                            if j < 0:
                                break
                            if data[j + 8:j + 12] == second and data[j + 16:j + 20] == third:
                                cands.append(b + j - 4)
                            st = j + 1
            addr = (b if b else addr) + rsize
            if addr > 0x7FFFFFFFFFFF:
                break

        best = None
        for elev_addr in cands[:128]:
            run = self._read_profile(elev_addr)
            if len(run) < 50:
                continue
            last = run[-1][0]
            # 有已知赛道长度时，必须长度对得上，否则宁可不用
            if expect_len:
                if abs(last - expect_len) > max(30.0, expect_len * 0.02):
                    continue
            elevs = [e for _, e in run]
            relief = max(elevs) - min(elevs)
            plausible = 20.0 < relief < 3000.0 and min(elevs) > -100.0 and max(elevs) < 5000.0
            if not plausible:
                continue
            score = len(run) + (2_000_000 if plausible else 0)
            if best is None or score > best[0]:
                best = (score, elev_addr, run)
        if best:
            self.address = best[1]
            self.points = len(best[2])
            self.length = best[2][-1][0]
            return True
        return False

    def _read_profile(self, elev_addr: int, nmax: int = 1500):
        run = []
        pos = elev_addr
        chunk = 0x800
        while len(run) < nmax:
            data = self.mem.rd(pos, chunk)
            if len(data) < 8:
                break
            n = len(data) // 8
            stop = False
            for k in range(n):
                e, d = struct.unpack_from("<ff", data, k * 8)
                if not (-300 < e < 6000) or not (0 < d <= 500000):
                    stop = True
                    break
                if run and not (0.2 < d - run[-1][0] <= 300):
                    stop = True
                    break
                run.append((d, e))
                if len(run) >= nmax:
                    stop = True
                    break
            pos += n * 8
            if stop:
                break
        return run

    # -- 前方爬坡 ----------------------------------------------------
    def next_climb(self, distance_m: float, min_gain: float = 20.0):
        """返回前方最近爬坡 (起点, 终点, 爬升, 平均坡度)，支持跨圈。"""
        if not self.address:
            return None
        run = self._read_profile(self.address)
        if len(run) < 5:
            return None
        ds = [d for d, _ in run]
        es = [e for _, e in run]
        loop = ds[-1]
        x = distance_m % loop
        i = max(0, bisect.bisect_right(ds, x) - 1)
        n = len(ds)

        def scan(a, b):
            k = a
            while k < b:
                if es[k + 1] > es[k]:
                    j = k
                    while j + 1 < b + 1 and es[j + 1] > es[j]:
                        j += 1
                    gain = es[j] - es[k]
                    span = ds[j] - ds[k]
                    if gain >= min_gain and span >= 200:
                        return (ds[k], ds[j], gain, gain / span * 100.0)
                    k = j + 1
                else:
                    k += 1
            return None

        return scan(i, n - 2) or scan(0, max(0, i - 1))

    # -- 坡度 --------------------------------------------------------
    def slope_at(self, distance_m: float, window_m: float = 20.0) -> float | None:
        if not self.address:
            return None
        run = self._read_profile(self.address)
        if len(run) < 3:
            return None
        ds = [d for d, _ in run]
        es = [e for _, e in run]
        loop = ds[-1]

        def elev_at(x: float) -> float:
            x = x % loop
            i = bisect.bisect_right(ds, x) - 1
            if i < 0:
                return es[0]
            if i >= len(ds) - 1:
                return es[-1]
            x0, x1 = ds[i], ds[i + 1]
            t = (x - x0) / (x1 - x0) if x1 > x0 else 0.0
            return es[i] + (es[i + 1] - es[i]) * t

        return (elev_at(distance_m + window_m) - elev_at(distance_m)) / window_m * 100.0


# ---------------------------------------------------------------- cds 兜底
_CDS_CACHE: dict | None = None


def _load_cds_profiles() -> dict:
    global _CDS_CACHE
    if _CDS_CACHE is None:
        try:
            _CDS_CACHE = json.loads(PROFILE_JSON.read_text(encoding="utf-8"))
        except Exception:
            _CDS_CACHE = {}
    return _CDS_CACHE


def find_cds_by_length(length_m: float, tol: float = 60.0):
    """按赛道长度在 .cds 剖面里找最匹配的舞台，返回 (文件名, 差值)。"""
    profs = _load_cds_profiles()
    best = None
    for name, p in profs.items():
        diff = abs(float(p.get("length") or 0) - float(length_m))
        if diff <= tol and (best is None or diff < best[1]):
            best = (name, diff)
    return best


class CdsProfileFinder:
    """用 .cds 剖面（20m 采样）兜底计算坡度。"""

    def __init__(self, name: str):
        profs = _load_cds_profiles()
        p = profs.get(name) or {}
        self.name = name
        self.d = p.get("d") or []
        self.e = p.get("e") or []
        self.length = float(p.get("length") or (self.d[-1] if self.d else 0))
        self.points = len(self.d)
        self.address = 0

    def _elev_at(self, x: float) -> float:
        if not self.d:
            return 0.0
        loop = self.length or self.d[-1]
        x = x % loop
        i = bisect.bisect_right(self.d, x) - 1
        if i < 0:
            return self.e[0]
        if i >= len(self.d) - 1:
            return self.e[-1]
        x0, x1 = self.d[i], self.d[i + 1]
        t = (x - x0) / (x1 - x0) if x1 > x0 else 0.0
        return self.e[i] + (self.e[i + 1] - self.e[i]) * t

    def slope_at(self, distance_m: float, window_m: float = 20.0):
        if len(self.d) < 2:
            return None
        return (self._elev_at(distance_m + window_m) - self._elev_at(distance_m)) / window_m * 100.0

    def next_climb(self, distance_m: float, min_gain: float = 20.0):
        if len(self.d) < 5:
            return None
        loop = self.length or self.d[-1]
        x = distance_m % loop
        i = max(0, bisect.bisect_right(self.d, x) - 1)
        n = len(self.d)

        def scan(a, b):
            k = a
            while k < b:
                if self.e[k + 1] > self.e[k]:
                    j = k
                    while j + 1 < b + 1 and self.e[j + 1] > self.e[j]:
                        j += 1
                    gain = self.e[j] - self.e[k]
                    span = self.d[j] - self.d[k]
                    if gain >= min_gain and span >= 200:
                        return (self.d[k], self.d[j], gain, gain / span * 100.0)
                    k = j + 1
                else:
                    k += 1
            return None

        return scan(i, n - 2) or scan(0, max(0, i - 1))
