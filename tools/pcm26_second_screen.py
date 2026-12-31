#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""手机第二屏：局域网网页实时看数据。

HUD 每个 tick 写 build/live_state.json；本模块起一个 HTTP 服务，
手机浏览器打开 http://<电脑IP>:8765 即可看到大字号数据，每秒刷新。
"""
from __future__ import annotations

import json
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(r"D:\Desktop\work\pcm2026-汉化")
STATE = ROOT / "build" / "live_state.json"
PORT = 8765
CHAT = {"client": None, "room": 0}
ACTION = {"handler": None}
LIVE = {"d": {}, "ts": 0.0, "file_ts": 0.0}


def set_action_handler(fn) -> None:
    ACTION["handler"] = fn


def start_chat(room_id: int) -> None:
    try:
        import pcm26_danmaku
        CHAT["room"] = int(room_id)
        if CHAT["client"] is not None:
            CHAT["client"].stop()
        CHAT["client"] = pcm26_danmaku.DanmakuClient(int(room_id), maxlen=60)
        CHAT["client"].start()
    except Exception:
        pass

PAGE = """<!doctype html><html lang="zh"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="theme-color" content="#0b1220">
<link rel="manifest" href="/manifest.json">
<title>派蒙 · 实时数据</title>
<style>
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html,body{height:100%}
body{margin:0;background:#0b1220;color:#eaf2ff;overflow:hidden;
 font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;
 padding:env(safe-area-inset-top) env(safe-area-inset-right) env(safe-area-inset-bottom) env(safe-area-inset-left)}
.h{height:38px;display:flex;justify-content:space-between;align-items:center;padding:0 12px;color:#7fd3ff;font-size:14px}
.h .r{display:flex;gap:8px;align-items:center}
.h button{background:#1b2a3d;color:#cfe8ff;border:1px solid #2a3f57;border-radius:8px;padding:4px 10px;font-size:12px}
.main{display:flex;gap:8px;padding:0 12px 10px;height:calc(100% - 40px)}
.grid{flex:1;display:grid;gap:8px;min-width:0;
 grid-template-columns:1.25fr 1fr 1fr 1fr;grid-template-rows:1fr .85fr .9fr auto;
 grid-template-areas:"speed power wkg hr" "speed grade energy energy" "climb climb climb climb" "detail detail detail detail" "buff buff buff buff"}
#detailcard{grid-area:detail;padding:6px 12px}
.detail{display:flex;flex-wrap:wrap;gap:4px 16px;align-items:center}
.detail span{font-size:clamp(10px,1.7vh,13px);color:#8fa3bf;white-space:nowrap}
.detail b{color:#eaf2ff;font-weight:600;margin-left:2px}
.card{background:#121c2b;border:1px solid #22344a;border-radius:14px;padding:8px 12px;
 display:flex;flex-direction:column;justify-content:center;min-height:0;overflow:hidden}
.k{color:#8fa3bf;font-size:clamp(10px,1.5vh,14px)}
.v{font-weight:700;font-size:clamp(20px,5.5vh,44px);line-height:1.05}
.small{font-size:clamp(10px,1.8vh,15px);color:#cfe8ff;line-height:1.45;overflow:hidden}
#speedcard{grid-area:speed}#powercard{grid-area:power}#wkgcard{grid-area:wkg}
#hrcard{grid-area:hr}#gradecard{grid-area:grade}#energycard{grid-area:energy}
#climbcard{grid-area:climb}
#speedcard .v{font-size:clamp(48px,15vh,120px);color:#7fd3ff}
.bar{height:12px;background:#1b2a3d;border-radius:6px;overflow:hidden;margin-top:6px}
.fill{height:100%;background:linear-gradient(90deg,#34d399,#38bdf8);transition:width .4s}
.warn{color:#ff9b6a}
.chat{width:min(34vw,420px);min-width:240px;background:#0f1926;border:1px solid #22344a;
 border-radius:14px;display:flex;flex-direction:column;overflow:hidden}
.chat .t{color:#7fd3ff;font-size:12px;padding:8px 12px;border-bottom:1px solid #1d2c3f}
.chat .list{flex:1;overflow-y:auto;padding:6px 10px;display:flex;flex-direction:column;gap:4px}
.chat .m{font-size:13px;line-height:1.35;color:#dcecff;word-break:break-all}
.chat .u{color:#7fd3ff}
.chat .empty{color:#5f738c;font-size:12px;padding:8px 4px}
#opBtn{position:fixed;left:14px;bottom:14px;z-index:20;background:#31527a;color:#fff;border:none;
 border-radius:12px;padding:10px 18px;font-size:14px;box-shadow:0 4px 16px #0008}
#opPanel{position:fixed;inset:0;background:#0b1220ee;z-index:30;display:none;padding:16px 18px;overflow:auto}
#opPanel.show{display:block}
#opPanel h3{margin:6px 0 8px;color:#7fd3ff;font-size:13px;font-weight:600}
.grp{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:10px}
.grp button{background:#18283c;color:#dcecff;border:1px solid #2a4160;border-radius:10px;
 padding:10px 14px;font-size:13px}
#opClose{position:fixed;right:16px;top:14px;background:#31527a;color:#fff;border:none;border-radius:10px;padding:8px 14px;font-size:13px;z-index:31}
#toast{position:fixed;left:50%;bottom:70px;transform:translateX(-50%);background:#193049;color:#dcecff;
 border:1px solid #2a4160;border-radius:10px;padding:8px 14px;font-size:13px;opacity:0;transition:opacity .25s;z-index:40;max-width:80vw}
@media (orientation:portrait){
 body{overflow:auto}
 .main{flex-direction:column;height:auto}
 .grid{height:auto;grid-template-columns:1fr 1fr;grid-template-rows:auto;
  grid-template-areas:"speed speed" "power wkg" "hr grade" "energy energy" "climb climb" "detail detail" "buff buff"}
 #speedcard .v{font-size:64px}
 .v{font-size:32px}
 .chat{width:auto;height:300px}
}
</style></head><body>
<div class="h"><span>✦ 派蒙 · 实时数据</span>
<span class="r"><span id="t">--</span><button id="wake" onclick="keepAwake()">常亮</button>
<button id="fs" onclick="goFs()">全屏</button></span></div>
<div class="main">
 <div class="grid">
  <div class="card" id="speedcard"><div class="k">速度 km/h</div><div class="v" id="speed">--</div></div>
  <div class="card" id="powercard"><div class="k">功率 W</div><div class="v" id="power">--</div></div>
  <div class="card" id="wkgcard"><div class="k">W/kg</div><div class="v" id="wkg">--</div></div>
  <div class="card" id="hrcard"><div class="k">心率 bpm</div><div class="v" id="hr">--</div></div>
  <div class="card" id="gradecard"><div class="k">坡度 %</div><div class="v" id="grade">--</div></div>
  <div class="card" id="energycard"><div class="k">体力</div><div class="v" id="energy">--</div>
   <div class="bar"><div class="fill" id="ebar" style="width:0%"></div></div></div>
  <div class="card" id="climbcard"><div class="k">赛况</div>
   <div class="small" id="climb">--</div><div class="small" id="role">--</div><div class="small" id="say">--</div></div>
  <div class="card" id="detailcard"><div class="k">本场数据</div>
   <div class="detail">
    <span>均功率<b id="avp">--</b>W</span>
    <span>峰值<b id="mxp">--</b>W</span>
    <span>均心率<b id="avh">--</b></span>
    <span>最高心率<b id="mxh">--</b></span>
    <span>名次<b id="rank">--</b></span>
    <span>距离<b id="dist">--</b>km</span>
    <span>成长<b id="lvl">--</b></span>
    <span>人气/车队<b id="popv">--</b></span>
    <span>外星人<b id="alien">--</b></span>
   </div></div>
  <div class="card" id="buffcard"><div class="k">当前 Buff</div><div class="small" id="buff">--</div></div>
 </div>
 <div class="chat"><div class="t">直播弹幕 <span id="room" style="color:#5f738c"></span></div>
  <div class="list" id="chatlist"><div class="empty">还没有弹幕</div></div></div>
</div>
<button id="opBtn" onclick="togglePanel(true)">操作</button>
<div id="opPanel">
 <button id="opClose" onclick="togglePanel(false)">关闭</button>
 <h3>战术卡（每场限 2 张）</h3>
 <div class="grp">
  <button data-action="card" data-id="supply">补给车 · 2分</button>
  <button data-action="card" data-id="air">空中支援 · 3分</button>
  <button data-action="card" data-id="radio">无线电干扰 · 3分</button>
 </div>
 <h3>训练计划</h3>
 <div class="grp">
  <button data-action="training" data-id="hill">爬坡</button>
  <button data-action="training" data-id="sprint">冲刺</button>
  <button data-action="training" data-id="endurance">耐力</button>
  <button data-action="training" data-id="tt">计时</button>
  <button data-action="training" data-id="recovery">恢复</button>
 </div>
 <h3>生涯</h3>
 <div class="grp">
  <button data-action="coach">教练开关</button>
  <button data-action="camp">高原训练营 80万</button>
  <button data-action="settle">结算月薪</button>
  <button data-action="snapshot">存能力快照</button>
  <button data-action="tts_test">语音测试·派蒙</button>
  <button data-action="tts_test" data-id="traveler">语音测试·旅行者</button>
  <button data-action="voice_start">启动语音服务</button>
  <button data-action="voice_stop">停止语音服务</button>
  <button data-action="replay_report">重播战报</button>
  <button data-action="dialogue">听她们聊天</button>
  <button data-action="voice_preview">试听解说</button>
 </div>
 <h3>成长</h3>
 <div class="grp">
  <button data-action="growth_status">成长状态</button>
  <button data-action="alien_status">外星人进度</button>
  <button data-action="buy_skill" data-id="sprint">冲刺 +1</button>
  <button data-action="buy_skill" data-id="climb">爬坡 +1</button>
  <button data-action="buy_skill" data-id="endurance">耐力 +1</button>
  <button data-action="buy_skill" data-id="recovery">恢复 +1</button>
  <button data-action="buy_skill" data-id="tactics">战术 +1</button>
  <button data-action="apply_growth">属性加点</button>
 </div>
</div>
<div id="toast"></div>
<script>
function toast(msg){const t=document.getElementById('toast');t.textContent=msg;t.style.opacity=1;
 clearTimeout(t._h);t._h=setTimeout(()=>t.style.opacity=0,2200);}
async function act(btn){
 const action=btn.dataset.action, id=btn.dataset.id||'';
 try{
  const r=await fetch('/api/action',{method:'POST',headers:{'Content-Type':'application/json'},
   body:JSON.stringify({action:action,id:id})});
  const d=await r.json(); toast((d.ok?'✓ ':'✗ ')+(d.msg||''));
 }catch(e){toast('✗ 网络错误');}
}
document.getElementById('opPanel').addEventListener('click',e=>{
 const b=e.target.closest('button[data-action]'); if(b) act(b);
});
function togglePanel(v){document.getElementById('opPanel').classList.toggle('show',v);}
async function tick(){
 try{
  const r=await fetch('/api/state?ts='+Date.now());const d=await r.json();
  const set=(id,v)=>{const e=document.getElementById(id);if(e)e.textContent=v};
  set('t',d.time||'--');
  set('speed',d.speed!=null?d.speed.toFixed(1):'--');
  set('power',d.power!=null?Math.round(d.power):'--');
  set('wkg',d.wkg!=null?d.wkg.toFixed(2):'--');
  set('hr',d.hr!=null?Math.round(d.hr):'--');
  set('grade',d.grade!=null?d.grade.toFixed(1):'--');
  const en=d.energy;
  const ee=document.getElementById('energy');
  ee.textContent=en!=null?en.toFixed(1)+'%':'--';
  ee.className='v'+(en!=null&&en<25?' warn':'');
  document.getElementById('ebar').style.width=Math.max(0,Math.min(100,en||0))+'%';
  set('climb',d.climb||(d.speed==null?'等待比赛数据…':'--'));set('role',d.role||'');set('say',d.say||'');
  const n=(v,u)=>v!=null?(''+v+u):'--';
  set('avp',n(d.avg_power,''));set('mxp',n(d.max_power,''));set('avh',n(d.avg_hr,''));set('mxh',n(d.max_hr,''));
  set('rank',d.rank!=null?('第 '+d.rank):'--');set('dist',n(d.dist_km,''));
  set('lvl',d.level!=null?('Lv.'+d.level+' '+d.xp+'/'+d.xp_next):'--');
  set('popv',(d.pop!=null?((d.pop>=0?'+':'')+d.pop):'--')+' / '+(d.team!=null?((d.team>=0?'+':'')+d.team):'--'));
  set('alien',d.alien!=null?('Lv.'+d.alien):'--');
  const pn={hill:'爬坡',sprint:'冲刺',endurance:'耐力',tt:'计时',recovery:'恢复'};
  const ses=(d.sessions!=null?Math.floor(d.sessions):0)+'/'+(d.need||4);
  let bt='训练 '+(pn[d.plan]||d.plan||'--')+' '+ses;
  if(d.buff_name) bt+=' · '+d.buff_name+'（剩'+(d.buff_left||0)+'场）';
  bt+=' | 技能：体力+'+(d.bonus_energy||0)+'% 上限+'+(d.bonus_max||0)+'% 恢复+'+(d.bonus_regen||0)+'%';
  set('buff',bt);
 }catch(e){}
}
let chatKey='';
async function chatTick(){
 try{
  const r=await fetch('/api/chat?ts='+Date.now());const d=await r.json();
  const ms=d.messages||[];
  const rm=document.getElementById('room');
  if(rm){const st=d.connected?'已连接':(d.room?'重连中…':'');rm.textContent=(d.room?('房间 '+d.room+' · '):'')+st;rm.style.color=d.connected?'#34d399':'#f0a35e';}
  const key=ms.map(m=>m.time+m.user+m.text).join('|');
  if(key===chatKey) return; chatKey=key;
  const box=document.getElementById('chatlist');
  if(!ms.length){box.innerHTML='<div class="empty">还没有弹幕</div>';return;}
  box.innerHTML=ms.slice(-30).map(m=>'<div class="m"><span class="u">'+escapeHtml(m.user)+'</span>：'+escapeHtml(m.text)+'</div>').join('');
  box.scrollTop=box.scrollHeight;
 }catch(e){}
}
function escapeHtml(s){return String(s).replace(/[&<>"']/g,c=>({'"':'"','<':'<','>':'>','&':'&',"'":'&#39;'}[c]));}
let wl=null;
async function keepAwake(){
 try{
  if('wakeLock' in navigator){
   wl=await navigator.wakeLock.request('screen');
   document.getElementById('wake').textContent='已常亮';
   toast('屏幕常亮已开启');
   wl.addEventListener('release',()=>{document.getElementById('wake').textContent='常亮';});
   return;
  }
 }catch(e){}
 toast('浏览器不支持常亮：请用 Chrome/系统设置保持屏幕');
}
document.addEventListener('visibilitychange',()=>{ if(document.visibilityState==='visible'&&wl===null){} });
tick();chatTick();setInterval(tick,500);setInterval(chatTick,1000);
function goFs(){const el=document.documentElement;
 if(!document.fullscreenElement){(el.requestFullscreen||el.webkitRequestFullscreen||function(){}).call(el);}
 else{(document.exitFullscreen||document.webkitExitFullscreen||function(){}).call(document);}}
</script></body></html>"""


MANIFEST = {
    "name": "派蒙 · 实时数据",
    "short_name": "派蒙",
    "start_url": "/",
    "display": "fullscreen",
    "orientation": "landscape",
    "background_color": "#0b1220",
    "theme_color": "#0b1220",
}


class _Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if self.path.startswith("/manifest.json"):
                body = json.dumps(MANIFEST, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/manifest+json; charset=utf-8")
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/api/action"):
                try:
                    length = int(self.headers.get("Content-Length", "0") or 0)
                    raw = self.rfile.read(length) if length else b"{}"
                    payload = json.loads(raw.decode("utf-8", "replace") or "{}")
                except Exception:
                    payload = {}
                fn = ACTION.get("handler")
                result = {"ok": False, "msg": "没有可用的处理器"}
                if fn is not None:
                    try:
                        result = fn(payload) or {"ok": True, "msg": ""}
                    except Exception as e:
                        result = {"ok": False, "msg": str(e)}
                body = json.dumps(result, ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/ca.crt"):
                try:
                    import pcm26_tls
                    pcm26_tls.ensure()
                    body = pcm26_tls.CA_CERT.read_bytes()
                except Exception:
                    body = b""
                self.send_response(200)
                self.send_header("Content-Type", "application/x-x509-ca-cert")
                self.send_header("Content-Disposition", "attachment; filename=paimon-ca.crt")
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/api/chat"):
                client = CHAT.get("client")
                msgs = client.recent() if client else []
                st = client.status() if client and hasattr(client, "status") else {}
                body = json.dumps({"room": CHAT.get("room"), "messages": msgs,
                                   "connected": st.get("connected", False),
                                   "reconnects": st.get("reconnects", 0)},
                                  ensure_ascii=False).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path.startswith("/api/state"):
                if LIVE.get("d") and (time.time() - LIVE.get("ts", 0) < 5.0):
                    body = json.dumps(LIVE["d"], ensure_ascii=False).encode("utf-8")
                else:
                    body = STATE.read_bytes() if STATE.exists() else b"{}"
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Cache-Control", "no-store")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(body)
                return
            body = PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(body)
        except Exception:
            pass

    def do_POST(self):
        self.do_GET()

    def log_message(self, *args):
        pass


def lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def start(port: int = PORT):
    try:
        srv = ThreadingHTTPServer(("0.0.0.0", port), _Handler)
    except OSError:
        return None
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv


def url(port: int = PORT) -> str:
    return f"http://{lan_ip()}:{port}"


def start_https(port: int = 8443):
    try:
        import ssl
        import pcm26_tls
        if not pcm26_tls.ensure():
            return None
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.load_cert_chain(str(pcm26_tls.SRV_PEM))
        srv = ThreadingHTTPServer(("0.0.0.0", port), _Handler)
        srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
        t = threading.Thread(target=srv.serve_forever, daemon=True)
        t.start()
        return srv
    except Exception:
        return None


def url_https(port: int = 8443) -> str:
    return f"https://{lan_ip()}:{port}"


def write_state(payload: dict) -> None:
    import time as _t
    now = _t.time()
    LIVE["d"] = payload
    LIVE["ts"] = now
    if now - LIVE.get("file_ts", 0) < 2.0:
        return
    LIVE["file_ts"] = now
    try:
        STATE.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass
