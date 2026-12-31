#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B 站直播弹幕客户端（纯标准库，无第三方依赖）。

只收聊天弹幕（DANMU_MSG），存最近 N 条，供手机第二屏轮询。
"""
from __future__ import annotations

import json
import socket
import ssl
import struct
import threading
import time
import urllib.request
import zlib
from collections import deque

try:
    import brotli as _brotli  # noqa: F401
    PROTOVER = 3
except Exception:
    PROTOVER = 2

ROOM_API = "https://api.live.bilibili.com/room/v1/Room/room_init?id={}"
WS_HOST = "broadcastlv.chat.bilibili.com"
WS_PORT = 443
CONF_API = "https://api.live.bilibili.com/room/v1/Danmu/getConf?room_id={}&platform=pc"
SPI_API = "https://api.bilibili.com/x/frontend/finger/spi"
NAV_API = "https://api.bilibili.com/x/web-interface/nav"
INFO_API = "https://api.live.bilibili.com/xlive/web-room/v1/index/getDanmuInfo"
MIXIN_TAB = [46,47,18,2,53,8,23,32,15,50,10,31,58,3,45,35,27,43,5,49,33,9,42,19,
             29,28,14,39,12,38,41,13,37,48,7,16,24,55,40,61,26,17,0,1,60,51,30,4,
             22,25,54,21,56,59,6,63,57,62,11,36,20,34,44,52]


def _http_json(url: str, cookie: str = "") -> dict:
    headers = {"User-Agent": "Mozilla/5.0", "Referer": "https://live.bilibili.com/"}
    if cookie:
        headers["Cookie"] = cookie
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=8) as r:
        return json.loads(r.read().decode("utf-8", "replace"))


def _mixin_key() -> str:
    try:
        nav = _http_json(NAV_API)
        img = nav["data"]["wbi_img"]["img_url"].rsplit("/", 1)[-1].split(".")[0]
        sub = nav["data"]["wbi_img"]["sub_url"].rsplit("/", 1)[-1].split(".")[0]
        raw = img + sub
        return "".join(raw[i] for i in MIXIN_TAB)[:32]
    except Exception:
        return ""


def _sign(params: dict) -> str:
    import hashlib, time as _t, urllib.parse as _p
    params = dict(params)
    params["wts"] = int(_t.time())
    q = _p.urlencode(sorted(params.items()))
    key = _mixin_key()
    params["w_rid"] = hashlib.md5((q + key).encode()).hexdigest()
    return _p.urlencode(sorted(params.items()))


def get_danmu_info(room_id: int, cookie: str = "") -> tuple:
    """wbi 签名后的 getDanmuInfo：返回 (hosts, token)。"""
    try:
        url = f"{INFO_API}?{_sign({'id': str(room_id), 'type': '0'})}"
        d = _http_json(url, cookie)
        data = d.get("data") or {}
        token = data.get("token", "")
        hosts = data.get("host_list") or []
        if not token:
            return [], ""
        return hosts, token
    except Exception:
        return "", ""


def get_room_id(short_id: int) -> int:
    try:
        req = urllib.request.Request(
            ROOM_API.format(short_id),
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://live.bilibili.com/"},
        )
        with urllib.request.urlopen(req, timeout=8) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
        return int(d["data"]["room_id"])
    except Exception:
        return int(short_id)


def get_conf(room_id: int) -> tuple:
    """返回 (host, token)。失败时用默认 host、空 token。"""
    try:
        req = urllib.request.Request(
            CONF_API.format(room_id),
            headers={"User-Agent": "Mozilla/5.0", "Referer": "https://live.bilibili.com/"},
        )
        with urllib.request.urlopen(req, timeout=8) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
        data = d.get("data", {})
        token = data.get("token", "")
        hosts = data.get("host_server_list") or []
        host = hosts[0]["host"] if hosts else WS_HOST
        return host, token
    except Exception:
        return WS_HOST, ""


def get_buvid() -> tuple:
    """游客 buvid：返回 (buvid3, cookie字符串)。"""
    try:
        req = urllib.request.Request(
            SPI_API, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://www.bilibili.com/"},
        )
        with urllib.request.urlopen(req, timeout=8) as r:
            d = json.loads(r.read().decode("utf-8", "replace"))
        b3 = str(d.get("data", {}).get("b_3", ""))
        b4 = str(d.get("data", {}).get("b_4", ""))
        return b3, f"buvid3={b3}; buvid4={b4}"
    except Exception:
        return "", ""


def _pack(op: int, body: bytes, protover: int = 1) -> bytes:
    return struct.pack(">IHHII", 16 + len(body), 16, protover, op, 1) + body


class DanmakuClient:
    def __init__(self, room_id: int, maxlen: int = 40) -> None:
        self.room_id = int(room_id)
        self.messages = deque(maxlen=maxlen)
        self.lock = threading.Lock()
        self.sock = None
        self.alive = False
        self.ws_host = WS_HOST
        self.token = ""
        self.buvid = ""
        self.cookie = ""
        self.thread = None
        self.connected = False
        self.last_frame = 0.0
        self.reconnects = 0
        self.last_error = ""

    def start(self) -> None:
        if self.thread is not None and self.thread.is_alive():
            return
        self.alive = True
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()
        threading.Thread(target=self._watchdog, daemon=True).start()

    def _watchdog(self) -> None:
        while self.alive:
            time.sleep(20)
            try:
                if not self.alive:
                    break
                if self.thread is None or not self.thread.is_alive():
                    self.reconnects += 1
                    self.thread = threading.Thread(target=self._run, daemon=True)
                    self.thread.start()
                    continue
                if self.connected and self.last_frame and time.time() - self.last_frame > 100:
                    # 连接假死：主动断开触发重连
                    try:
                        self.sock.close()
                    except Exception:
                        pass
            except Exception:
                pass

    def status(self) -> dict:
        return {"connected": self.connected, "reconnects": self.reconnects,
                "last_frame": self.last_frame}

    def stop(self) -> None:
        self.alive = False
        try:
            if self.sock:
                self.sock.close()
        except Exception:
            pass

    def recent(self) -> list:
        with self.lock:
            return list(self.messages)

    # ---------- websocket ----------
    def _connect(self) -> bool:
        try:
            raw = socket.create_connection((self.ws_host, WS_PORT), timeout=10)
            ctx = ssl.create_default_context()
            s = ctx.wrap_socket(raw, server_hostname=self.ws_host)
            key = "dGhlIHNhbXBsZSBub25jZQ=="
            cookie = f"Cookie: {self.cookie}\r\n" if getattr(self, "cookie", "") else ""
            req = (
                f"GET /sub HTTP/1.1\r\nHost: {self.ws_host}\r\nUpgrade: websocket\r\n"
                f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\n"
                "Sec-WebSocket-Version: 13\r\n"
                f"{cookie}"
                "User-Agent: Mozilla/5.0\r\nOrigin: https://live.bilibili.com\r\n\r\n"
            )
            s.sendall(req.encode())
            resp = b""
            while b"\r\n\r\n" not in resp:
                chunk = s.recv(4096)
                if not chunk:
                    return False
                resp += chunk
            if b"101" not in resp.split(b"\r\n", 1)[0]:
                return False
            self.sock = s
            return True
        except Exception:
            return False

    def _send(self, data: bytes) -> None:
        try:
            self.sock.sendall(data)
        except Exception:
            pass

    def _send_frame(self, payload: bytes, opcode: int = 2) -> None:
        """发送一个带掩码的客户端帧（B 站要求客户端必须掩码）。"""
        import os as _os
        mask = _os.urandom(4)
        header = bytearray([0x80 | opcode])
        n = len(payload)
        if n < 126:
            header.append(0x80 | n)
        elif n < 65536:
            header.append(0x80 | 126)
            header += struct.pack(">H", n)
        else:
            header.append(0x80 | 127)
            header += struct.pack(">Q", n)
        header += mask
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self._send(bytes(header) + masked)

    def _recv_exact(self, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                raise ConnectionError("closed")
            buf += chunk
        return buf

    def _recv_frame(self) -> bytes:
        h = self._recv_exact(2)
        b1, b2 = h[0], h[1]
        opcode = b1 & 0x0F
        masked = b2 & 0x80
        ln = b2 & 0x7F
        if ln == 126:
            ln = struct.unpack(">H", self._recv_exact(2))[0]
        elif ln == 127:
            ln = struct.unpack(">Q", self._recv_exact(8))[0]
        mask = self._recv_exact(4) if masked else b""
        data = self._recv_exact(ln)
        if masked:
            data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
        if opcode == 0x8:
            raise ConnectionError("close")
        if opcode == 0x9:
            self._send_frame(b"", opcode=0xA)
            return b""
        return data

    # ---------- protocol ----------
    def _auth(self) -> None:
        body = json.dumps({
            "uid": 0, "roomid": self.room_id, "protover": PROTOVER,
            "platform": "web", "type": 2, "key": self.token,
            "buvid": self.buvid,
        }).encode()
        self._send_frame(_pack(7, body))

    def _heartbeat_loop(self) -> None:
        time.sleep(3)
        while self.alive and self.sock:
            self._send_frame(_pack(2, b"[object Object]"))
            time.sleep(25)

    def _parse_packet(self, data: bytes) -> None:
        pos = 0
        while pos + 16 <= len(data):
            try:
                plen, hlen, ver, op, _seq = struct.unpack(">IHHII", data[pos:pos + 16])
            except Exception:
                break
            if plen < 16 or pos + plen > len(data) or hlen < 16 or hlen > plen:
                break
            body = data[pos + hlen:pos + plen]
            pos += plen
            if op == 5 and body:
                if ver == 2:
                    try:
                        self._parse_packet(zlib.decompress(body))
                    except Exception:
                        pass
                elif ver == 3:
                    try:
                        import brotli as _br
                        self._parse_packet(_br.decompress(body))
                    except Exception:
                        pass
                else:
                    try:
                        self._handle_json(json.loads(body.decode("utf-8", "replace")))
                    except Exception:
                        pass
            elif op in (3, 8):
                continue

    def _handle_json(self, obj) -> None:
        cmd = str(obj.get("cmd", ""))
        if cmd.startswith("DANMU_MSG"):
            try:
                info = obj["info"]
                text = str(info[1])
                user = str(info[2][1])
            except Exception:
                return
            with self.lock:
                self.messages.append({
                    "user": user, "text": text,
                    "time": time.strftime("%H:%M:%S"),
                })

    def _run(self) -> None:
        self.room_id = get_room_id(self.room_id)
        self.buvid, self.cookie = get_buvid()
        cookie = self.cookie
        hosts, token = get_danmu_info(self.room_id, cookie)
        if not token:
            host, token = get_conf(self.room_id)
            hosts = [{"host": host, "wss_port": 443}]
        self.token = token
        self.ws_host = (hosts[0]["host"] if hosts else WS_HOST)
        while self.alive:
            if not self._connect():
                time.sleep(5)
                continue
            try:
                self._auth()
                self.connected = True
                self.reconnects = 0
                try:
                    self.sock.settimeout(75)
                except Exception:
                    pass
                threading.Thread(target=self._heartbeat_loop, daemon=True).start()
                while self.alive:
                    frame = self._recv_frame()
                    if frame:
                        self.last_frame = time.time()
                        self._parse_packet(frame)
            except Exception:
                pass
            finally:
                self.connected = False
                try:
                    self.sock.close()
                except Exception:
                    pass
                self.sock = None
            time.sleep(3)
