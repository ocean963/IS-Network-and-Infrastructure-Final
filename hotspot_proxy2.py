"""Hotspot bandwidth-control proxy. Standard library only, run on Windows:
    python hotspot_proxy.py
Devices that use this PC as their Wi-Fi proxy are identified by IP, given a category
(Class / Video / Download) and limited according to the selected policy.
The same port also serves a control page: http://<this PC's IP>:8888/
"""
import asyncio
import html
import json
import os
import re
import socket
import subprocess
import sys
import time
from collections import Counter, deque
from urllib.parse import parse_qs, urlsplit

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8888
CAP = 3.0                                   # shared capacity in Mbps (keep below your real speed)
WEIGHT = {"Class": 4, "Video": 3, "Download": 3}   # guaranteed shares, like the Linux HTB rates
BPS = 125000                                 # bytes per second in 1 Mbps
policy = "dynamic"                           # off | fixed | dynamic
clients = {}
BASE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE, "settings.json")
local_ips = {"127.0.0.1"}                     # this PC is never blocked
CATEGORIES = {                                # content moderation: domain suffixes and words in the URL
    "Social media": {"domains": ["facebook.com", "instagram.com", "tiktok.com", "twitter.com", "x.com", "snapchat.com"], "words": []},
    "Video streaming": {"domains": ["youtube.com", "youtu.be", "netflix.com", "twitch.tv", "bilibili.com"], "words": []},
    "Games": {"domains": ["steampowered.com", "roblox.com", "epicgames.com"], "words": []},
    "File sharing": {"domains": ["mega.nz", "mediafire.com", "wetransfer.com"], "words": ["torrent"]},
    "Gambling": {"domains": [], "words": ["casino", "judi", "togel", "gambling"]},
    "Adult": {"domains": [], "words": ["porn", "xxx", "bokep", "hentai"]},
}


def _load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


data = _load(SETTINGS_FILE) or {}
if "names" not in data:                       # first run after upgrading: keep the old name notes
    data["names"] = _load(os.path.join(BASE, "device_names.json")) or {}
notes = data["names"]                         # device notes, saved by MAC (or by IP if the MAC is unknown)
lists = data.setdefault("lists", {})          # MAC (or IP) -> "white" | "black"
data["access"] = "whitelist"                 # registered devices only
data.setdefault("filter", {"on": False, "cats": [], "custom": []})
data["filter"].setdefault("sched", {"on": False, "start": "08:00", "end": "17:00"})   # rules only apply in this window
data["filter"].setdefault("big", {"on": False, "mb": 20})                              # cut connections over this size
BIG_EXT = (".zip", ".rar", ".7z", ".iso", ".exe", ".msi", ".apk", ".dmg", ".mp4", ".mkv", ".avi", ".torrent")
_old = _load(os.path.join(BASE, "access_policy.json"))
if _old and not data.get("migrated"):          # keep the rules made with the earlier version
    for _m in _old.get("allowlist", []):
        lists.setdefault(_m.lower(), "white")
    for _m in _old.get("blocklist", []):
        lists[_m.lower()] = "black"
    data["filter"]["custom"] += [d for d in _old.get("domains", []) if d not in data["filter"]["custom"]]
    data["migrated"] = True
events = deque(maxlen=30)                     # activity log shown on the page


def save():
    try:
        with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


class Client:
    def __init__(self, ip):
        self.ip, self.cat = ip, "Download"
        self.bytes = self.prev = 0
        self.blocked, self.denied = 0, False
        self.mbps, self.limit = 0.0, None    # limit in bytes/s, None = unlimited
        self.tokens, self.t, self.last = 0.0, time.monotonic(), 0.0

    async def take(self, n):
        """Token bucket: count n bytes and sleep if this device is over its limit."""
        now = time.monotonic()
        self.bytes += n
        self.last = now
        lim = self.limit
        if lim:
            self.tokens = min(self.tokens + (now - self.t) * lim, lim * 0.2)
            self.t = now
            self.tokens -= n
            if self.tokens < 0:
                await asyncio.sleep(-self.tokens / lim)


async def balancer():
    """Every second: measure each device and recompute its limit from the policy."""
    while True:
        await asyncio.sleep(1)
        now = time.monotonic()
        active = [c for c in clients.values() if now - c.last < 3 and not c.denied]
        per_cat = Counter(c.cat for c in active)
        wsum = sum(WEIGHT[k] for k in per_cat)
        for c in clients.values():
            c.mbps = (c.bytes - c.prev) * 8 / 1e6
            c.prev = c.bytes
            c.denied = not allowed(c.ip)
            if policy == "off":
                c.limit = None
            elif policy == "fixed":          # equal fixed cap per device
                c.limit = CAP / 3 * BPS
            elif c in active:                # dynamic: guaranteed share, idle capacity is redistributed
                c.limit = CAP * WEIGHT[c.cat] / wsum / per_cat[c.cat] * BPS
            else:
                c.limit = CAP * BPS


_mac = {"t": 0.0, "d": {}}


def macs():
    if time.time() - _mac["t"] > 5:
        d = {}
        try:
            out = subprocess.run(["arp", "-a"], capture_output=True, text=True, errors="ignore").stdout
            for line in out.splitlines():
                p = line.split()
                if len(p) >= 2 and p[0].count(".") == 3 and len(p[1]) == 17:
                    d[p[0]] = p[1].replace("-", ":").lower()
        except OSError:
            pass
        _mac.update(t=time.time(), d=d)
    return _mac["d"]


def normalize_mac(v):
    parts = v.strip().replace("-", ":").lower().split(":")
    ok = len(parts) == 6 and all(len(x) == 2 and all(ch in "0123456789abcdef" for ch in x) for x in parts)
    return ":".join(parts) if ok else None


def moderation_active():
    """Content rules are on, and (if a schedule is set) the clock is inside the window."""
    f = data["filter"]
    if not f["on"]:
        return False
    sc = f["sched"]
    if not sc["on"]:
        return True
    now = time.strftime("%H:%M")
    a, b = sc["start"], sc["end"]
    return a <= now < b if a <= b else (now >= a or now < b)


def big_limit():
    b = data["filter"]["big"]
    return b["mb"] * 1000000 if b["on"] and moderation_active() else 0


def note_event(c, msg):
    who = lookup(notes, c.ip) or c.ip
    if events and events[0]["who"] == who and events[0]["msg"] == msg:
        events[0]["n"] += 1
    else:
        events.appendleft({"t": time.strftime("%H:%M:%S"), "who": who, "msg": msg, "n": 1})


def mac_of(ip):
    m = macs()
    if ip not in m and ip not in local_ips and time.time() - _mac["t"] > 3:
        _mac["t"] = 0                         # a new device: re-read the ARP table
        m = macs()
    return m.get(ip, "").lower()


def lookup(d, ip):
    return d.get(mac_of(ip)) or d.get(ip, "")


def put(d, ip, val):
    d.pop(ip, None)
    key = mac_of(ip) or ip
    if val:
        d[key] = val
    else:
        d.pop(key, None)
    save()


def allowed(ip):
    """MAC access control: the blacklist always blocks; whitelist mode needs registration."""
    if ip in local_ips:
        return True
    lst = lookup(lists, ip)
    if lst == "black":
        return False
    return data["access"] != "whitelist" or lst == "white"


def refresh():
    for c in clients.values():
        c.denied = not allowed(c.ip)


def moderate(host, url=""):
    """Content moderation: return the matching rule, or None if the site is allowed."""
    f = data["filter"]
    if not moderation_active():
        return None
    path = urlsplit(url).path.lower() if url else ""
    if f["big"]["on"] and path.endswith(BIG_EXT):
        return "large file download (" + path.rsplit(".", 1)[-1] + ")"
    host = host.lower().rstrip(".")
    text = (url or host).lower()
    for name in f["cats"]:
        cat = CATEGORIES.get(name)
        if not cat:
            continue
        for d in cat["domains"]:
            if host == d or host.endswith("." + d):
                return f"{name} ({d})"
        for w in cat["words"]:
            if w in text:
                return f"{name} (word {w})"
    for w in f["custom"]:
        if w in text:
            return f"custom rule {w}"
    return None


async def refuse(c, w, log_msg, page_msg):
    c.blocked += 1
    note_event(c, log_msg)
    body = ("<!doctype html><meta charset=utf-8><title>Blocked</title>"
            "<body style='font:16px Arial;max-width:520px;margin:12vh auto;padding:0 16px'>"
            f"<h1>Blocked</h1><p>{html.escape(page_msg)}</p></body>").encode()
    w.write(b"HTTP/1.1 403 Forbidden\r\nContent-Type: text/html; charset=utf-8\r\nContent-Length: "
            + str(len(body)).encode() + b"\r\nConnection: close\r\n\r\n" + body)
    await w.drain()


def state():
    m = macs()
    return {"policy": policy, "capacity": CAP, "weights": WEIGHT, "clients": [
        {"ip": c.ip, "mac": m.get(c.ip, "-"), "name": lookup(notes, c.ip), "list": lookup(lists, c.ip), "allowed": allowed(c.ip), "blocked": c.blocked, "cat": c.cat, "mbps": round(c.mbps, 2),
         "limit": None if c.limit is None else round(c.limit / BPS, 2), "mb": round(c.bytes / 1e6, 1)}
        for c in clients.values()],
        "access": data["access"],
        "filter": {"on": data["filter"]["on"], "custom": data["filter"]["custom"],
                   "cats": [{"name": k, "on": k in data["filter"]["cats"]} for k in CATEGORIES],
                   "sched": data["filter"]["sched"], "big": data["filter"]["big"], "active": moderation_active()},
        "macs": [{"key": k, "v": v} for k, v in lists.items()],
        "events": list(events)}


PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Hotspot Bandwidth Control</title>
<style>
:root{color-scheme:light;--bg:#f3f5f6;--surface:#fff;--line:#dbe2e6;--text:#101c24;--muted:#66767f;--chip:#e6ecef;--accent:#0b5563;--on-accent:#fff;--c-class:#0b5563;--c-video:#7aa6d8;--c-down:#c8718a;--danger:#b3423c}
@media(prefers-color-scheme:dark){:root{color-scheme:dark;--bg:#0d1b22;--surface:#132630;--line:#223743;--text:#e6eff3;--muted:#8aa0ac;--chip:#183039;--accent:#62c4d0;--on-accent:#06242a;--c-class:#62c4d0;--c-video:#8fb2ea;--c-down:#e5899f;--danger:#ef8a82}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:15px/1.55 "Segoe UI Variable Text","Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif}
.wrap{max-width:1120px;margin:0 auto;padding:44px 28px 72px}
header{display:flex;justify-content:space-between;align-items:flex-start;gap:20px;margin-bottom:40px}
h1{font-size:22px;line-height:1.25;margin:0 0 6px;font-weight:600;letter-spacing:-.02em}
h2{font-size:17px;margin:0;font-weight:600;letter-spacing:-.01em}
.sub,.muted{color:var(--muted)}.sub{margin:0;max-width:62ch;font-size:14px}
.live{display:flex;align-items:center;gap:8px;font-size:13px;white-space:nowrap;color:var(--muted)}
.live i{width:7px;height:7px;border-radius:50%;background:var(--accent);animation:pulse 2s infinite}
.live.off i{background:var(--danger);animation:none}
@keyframes pulse{50%{opacity:.35}}
.panel{border-top:1px solid var(--line);padding:30px 0 36px}
.config-grid{display:grid;grid-template-columns:minmax(300px,.82fr) minmax(420px,1.18fr);gap:0 64px;align-items:start}
.panel-access,.panel-filters{height:100%}
.headline{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:24px 40px}
.big b{font-size:68px;line-height:1;font-weight:300;letter-spacing:-.045em;font-variant-numeric:tabular-nums}
.big span{font-size:16px;color:var(--muted);margin-left:10px}
.modes{display:flex;gap:30px}
.mode{font:inherit;text-align:left;border:0;border-bottom:2px solid transparent;background:transparent;color:var(--muted);padding:8px 0 10px;cursor:pointer;transition:color .2s,border-color .2s}
.mode b{display:block;font-size:14px;font-weight:600}.mode span{display:block;font-size:12px;color:var(--muted)}
.mode:hover{color:var(--text)}.mode.on{border-bottom-color:var(--accent);color:var(--text)}
.rule{margin:18px 0 10px;color:var(--muted);max-width:76ch;font-size:13.5px}
svg#chart{width:100%;height:auto;display:block}svg text{fill:var(--muted);font-size:11px}
.legend{display:flex;gap:20px;flex-wrap:wrap;font-size:12.5px;color:var(--muted);margin-top:10px}.legend i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:7px;vertical-align:middle}
.phead{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap;margin-bottom:14px}
.dev{display:grid;grid-template-columns:minmax(180px,1.3fr) 150px minmax(200px,2fr) 90px;gap:20px;align-items:center;padding:16px 0;border-top:1px solid var(--line)}
.colhead{border-top:0;padding:4px 0 10px;font-size:12.5px;color:var(--muted)}.r{text-align:right}
.who{display:flex;gap:12px;align-items:center;min-width:0}.dot{width:8px;height:8px;border-radius:50%;background:var(--line);flex:none}.dot.pulse{animation:pulse 2s infinite}
.ip{font-size:15px;font-weight:500}.tag{font-style:normal;font-size:11.5px;border:1px solid var(--line);color:var(--muted);padding:0 7px;border-radius:5px;margin-left:8px}.mac{font-size:12px;color:var(--muted)}
.nm{font:inherit;font-size:13.5px;font-weight:600;width:100%;max-width:230px;padding:4px 8px;margin-bottom:2px;border:1px solid transparent;border-radius:6px;background:transparent;color:var(--text)}
.nm::placeholder{color:var(--muted);font-weight:400}.nm:placeholder-shown,.nm:hover,.nm:focus{border-color:var(--line)}.nm:focus{background:var(--surface)}
select{font:inherit;font-size:13.5px;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--text)}
.meter{position:relative;height:4px;background:var(--chip);border-radius:4px;overflow:visible}.meter i{display:block;height:100%;border-radius:4px;transition:width .6s ease}.meter u{position:absolute;top:-5px;width:2px;height:14px;background:var(--text);opacity:.5;transition:left .4s ease;text-decoration:none}
.nums{display:flex;justify-content:space-between;gap:8px;font-size:12.5px;color:var(--muted);margin-top:11px;font-variant-numeric:tabular-nums}.nums b{color:var(--text);font-weight:600}.tot{text-align:right;font-variant-numeric:tabular-nums;font-size:13.5px}
.empty{margin:0;padding:24px 0 6px;color:var(--muted);border-top:1px solid var(--line)}.empty b{color:var(--text)}.foot{font-size:12.5px;margin:6px 0 0}
button:focus-visible,select:focus-visible,input:focus-visible,textarea:focus-visible,summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.stack{display:flex;flex-direction:column;gap:6px}
.seg input[type=text],.seg input[type=time],.seg input[type=number]{font:inherit;font-size:13.5px;padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--text)}
.badge{font-style:normal;font-size:11.5px;padding:0 7px;border-radius:5px;background:color-mix(in srgb,var(--danger) 14%,transparent);color:var(--danger);margin-left:8px}.dev.blocked .ip{text-decoration:line-through;opacity:.6}
.seg{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-bottom:10px}
.pill{font:inherit;font-size:13.5px;font-weight:500;border:1px solid var(--line);background:transparent;color:var(--text);padding:7px 15px;border-radius:8px;cursor:pointer;transition:border-color .2s,background .2s}.pill:hover{border-color:var(--muted)}.pill.on{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
.chk{display:inline-flex;gap:8px;align-items:center;margin:6px 18px 6px 0;font-size:13.5px}.chk input{accent-color:var(--accent);width:15px;height:15px}
textarea{font:inherit;font-size:13.5px;width:100%;min-height:78px;padding:10px 12px;border:1px solid var(--line);border-radius:8px;background:var(--surface);color:var(--text);resize:vertical}textarea::placeholder{color:var(--muted)}
.log{margin:8px 0 0;padding:0;list-style:none;font-size:13.5px}.log li{display:flex;gap:16px;padding:10px 0;border-top:1px solid var(--line)}.log time{color:var(--muted);font-variant-numeric:tabular-nums;flex:none}
details summary{font-size:13.5px;font-weight:500;padding:5px 0;cursor:pointer}input[type=time],input[type=number]{color-scheme:inherit}
@media(max-width:900px){.config-grid{grid-template-columns:1fr}}
@media(max-width:700px){.wrap{padding:28px 18px 48px}.dev{grid-template-columns:1fr 1fr;gap:12px}.colhead{display:none}.tot{text-align:left}.big b{font-size:52px}header{margin-bottom:26px}.modes{gap:18px;flex-wrap:wrap}.log li{gap:10px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <h1>Hotspot bandwidth control</h1>
      <p class="sub">Devices that use this PC as their Wi-Fi proxy are shaped by the policy you choose. Change it and watch the speeds react.</p>
    </div>
    <div id="live" class="live"><i></i><span id="liveTxt">Live</span></div>
  </header>

  <section class="panel">
    <div class="headline">
      <div>
        <div class="big"><b id="total">0.00</b><span>Mbps now</span></div>
        <div class="muted" id="totalSub"></div>
      </div>
      <div class="modes" id="modes" role="group" aria-label="Bandwidth policy"></div>
    </div>
    <p class="rule" id="rule"></p>
    <svg id="chart" viewBox="0 0 640 170" role="img" aria-label="Speed of each device over the last minute"></svg>
    <div class="legend">
      <span><i style="background:var(--c-class)"></i>Class</span>
      <span><i style="background:var(--c-video)"></i>Video</span>
      <span><i style="background:var(--c-down)"></i>Download</span>
      <span>Last 60 seconds. Dashed line is the shared capacity.</span>
    </div>
  </section>

  <section class="panel">
    <div class="phead">
      <h2>Devices</h2>
      <span class="muted" id="addr"></span>
    </div>
    <div class="dev colhead"><span>Device</span><span>Category</span><span>Speed and limit</span><span class="r">Transferred</span></div>
    <div id="list"></div>
    <p class="empty" id="empty">No devices yet. On a phone, open Wi-Fi settings, set the proxy to <b id="addr2"></b>, then browse any site.</p>
  </section>

  <div class="config-grid">
  <section class="panel panel-access">
    <div class="phead"><h2>MAC access list</h2><span class="muted">Who may use this proxy</span></div>
    <p class="rule" style="margin-top:0">Only devices marked Allow can use the proxy. Mark a device Block to deny it. This controls proxy access, not Wi-Fi association; this PC is always allowed.</p>
    <p class="muted" style="margin:14px 0 6px">Add a device by MAC address, even before it connects</p>
    <div class="seg"><input type="text" id="macIn" placeholder="AA:BB:CC:DD:EE:FF" aria-label="MAC address"><select id="macAction" aria-label="Device access"><option value="white">Allow</option><option value="black">Block</option></select><button class="pill" id="macApply">Apply</button></div>
    <p class="muted" style="margin:8px 0 4px">Registered MAC rules</p>
    <ul class="log" id="macList"></ul>
  </section>

  <section class="panel panel-filters">
    <div class="phead"><h2>Website and download filters</h2><label class="chk"><input type="checkbox" id="fOn"> Enabled</label></div>
    <p class="rule" style="margin-top:0">Separate from the MAC list: choose website categories or add domains below. These rules only affect traffic through this proxy. HTTPS filtering can identify the site name, not page contents.</p>
    <div id="cats"></div>
    <details style="margin-top:12px"><summary class="muted" style="cursor:pointer">Optional: schedule and large download limits</summary>
    <div class="seg" style="margin-top:10px;align-items:center">
      <label class="chk"><input type="checkbox" id="fSched"> Only during</label>
      <input type="time" id="fStart"><span class="muted">to</span><input type="time" id="fEnd">
      <span class="muted" id="fActive"></span>
    </div>
    <div class="seg" style="align-items:center">
      <label class="chk"><input type="checkbox" id="fBig"> Block large downloads over</label>
      <input type="number" id="fMb" min="1" max="1000" style="width:90px"><span class="muted">MB per connection, and big file types such as zip, exe, mp4</span>
    </div>
    </details>
    <p class="muted" style="margin:10px 0 4px">Extra blocked domains or words, one per line</p>
    <textarea id="custom" placeholder="example.com"></textarea>
    <button class="pill" id="saveCustom" style="margin-top:8px">Save rules</button>
  </section>
  </div>

  <section class="panel panel-log">
    <h2>Activity log</h2>
    <ul class="log" id="log"></ul>
    <p class="muted" id="logEmpty" style="margin:8px 0 0">Nothing blocked yet.</p>
  </section>

  <p class="foot muted">The dark tick on each bar marks that device's limit. Limits apply only to traffic sent through this proxy.</p>
</div>

<script>
const CATS=["Class","Video","Download"], N=60;
const MODES=[["off","Off","No limits"],["fixed","Fixed cap","Same ceiling for all"],["dynamic","Dynamic","Shares by category"]];
const COLOR={Class:"var(--c-class)",Video:"var(--c-video)",Download:"var(--c-down)"};
const $=id=>document.getElementById(id), api=async p=>(await fetch(p)).json();
const rows={}, series=[], catOf={}, nameOf={};
const esc=s=>String(s).replace(/[&<>"]/g,ch=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[ch]));

MODES.forEach(([k,t,d])=>{
  const b=document.createElement("button");
  b.className="mode"; b.dataset.k=k; b.innerHTML="<b></b><span></span>";
  b.children[0].textContent=t; b.children[1].textContent=d;
  b.onclick=async()=>{await api("/api/policy?mode="+k);tick()};
  $("modes").append(b);
});
const catBoxes={};
function sendFilter(){
  const cats=Object.entries(catBoxes).filter(([k,b])=>b.checked).map(([k])=>k).join("|");
  const x="&sched_on="+($("fSched").checked?1:0)+"&start="+$("fStart").value+"&end="+$("fEnd").value+"&big_on="+($("fBig").checked?1:0)+"&big_mb="+($("fMb").value||20);
  return api("/api/filter?on="+($("fOn").checked?1:0)+"&cats="+encodeURIComponent(cats)+x).then(tick);
}
async function macRule(mac,v){
  const r=await fetch("/api/mac?mac="+encodeURIComponent(mac)+"&v="+v);
  if(!r.ok){alert((await r.json()).error||"Invalid MAC address");}
  tick();
}
$("macApply").onclick=()=>macRule($("macIn").value,$("macAction").value).then(()=>{$("macIn").value=""});
$("fOn").onchange=sendFilter;
["fSched","fStart","fEnd","fBig","fMb"].forEach(id=>{$(id).onchange=sendFilter});
$("saveCustom").onclick=async()=>{await api("/api/filter?custom="+encodeURIComponent($("custom").value));tick()};
const host=location.hostname+" : "+(location.port||80);
$("addr").textContent="Proxy address: "+host;
$("addr2").textContent=host;

function makeRow(c){
  const el=document.createElement("div"); el.className="dev";
  el.innerHTML='<div class="who"><span class="dot"></span><div><input class="nm" maxlength="40" placeholder="Who owns this device?" aria-label="Device name"><div><span class="ip"></span><em class="tag" hidden>This PC</em><em class="badge" hidden>Blocked</em></div><div class="mac"></div></div></div>'
    +'<div class="stack"><select class="cat"></select></div>'
    +'<div><div class="meter"><i></i><u></u></div><div class="nums"><b class="now"></b><span class="lim"></span></div></div>'
    +'<div class="tot"><div class="tmb"></div><div class="muted tbl"></div></div>';
  const q=s=>el.querySelector(s), sel=q(".cat");
  CATS.forEach(k=>sel.add(new Option(k,k)));
  const nm=q(".nm");
  nm.onchange=async()=>{await api("/api/name?ip="+encodeURIComponent(c.ip)+"&name="+encodeURIComponent(nm.value));tick()};
  nm.onkeydown=e=>{if(e.key==="Enter")nm.blur()};
  sel.onchange=async()=>{await api("/api/cat?ip="+encodeURIComponent(c.ip)+"&cat="+sel.value);sel.blur();tick()};
  return {el,sel,nm,ip:q(".ip"),tag:q(".tag"),mac:q(".mac"),dot:q(".dot"),fill:q(".meter i"),mark:q(".meter u"),now:q(".now"),lim:q(".lim"),tot:q(".tmb"),badge:q(".badge"),bl:q(".tbl")};
}

function draw(cap){
  const W=640,H=170,L=34,R=6,T=8,B=18,pw=W-L-R,ph=H-T-B;
  let max=cap*1.2;
  series.forEach(p=>Object.values(p.v).forEach(v=>{max=Math.max(max,v*1.1)}));
  const x=i=>L+pw-(series.length-1-i)*pw/(N-1), y=v=>T+ph-v/max*ph;
  let g="";
  for(let k=0;k<=3;k++){
    const v=max*k/3;
    g+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+y(v)+'" y2="'+y(v)+'" stroke="var(--line)"/>'
      +'<text x="'+(L-6)+'" y="'+(y(v)+4)+'" text-anchor="end">'+v.toFixed(1)+'</text>';
  }
  g+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+y(cap)+'" y2="'+y(cap)+'" stroke="var(--muted)" stroke-dasharray="5 4"/>';
  series.forEach((p,i)=>{
    if(i&&p.policy!==series[i-1].policy){
      g+='<line x1="'+x(i)+'" x2="'+x(i)+'" y1="'+T+'" y2="'+(T+ph)+'" stroke="var(--text)" stroke-opacity=".35"/>'
        +'<text x="'+(x(i)+4)+'" y="'+(T+10)+'">'+p.policy+'</text>';
    }
  });
  const ips=[...new Set(series.flatMap(p=>Object.keys(p.v)))];
  ips.forEach(ip=>{
    const pts=series.map((p,i)=>x(i)+","+y(p.v[ip]||0)).join(" ");
    g+='<polyline points="'+pts+'" fill="none" stroke="'+(COLOR[catOf[ip]]||"#888")+'" stroke-width="2.4" stroke-linejoin="round"><title>'+esc(nameOf[ip]||ip)+'</title></polyline>';
  });
  $("chart").innerHTML=g;
}

async function tick(){
  let s;
  try{ s=await api("/api/state"); $("live").className="live"; $("liveTxt").textContent="Live"; }
  catch(e){ $("live").className="live off"; $("liveTxt").textContent="Proxy stopped"; return; }
  const cap=s.capacity, cl=s.clients, W=s.weights||{Class:4,Video:3,Download:3};
  document.querySelectorAll(".mode").forEach(b=>b.classList.toggle("on",b.dataset.k===s.policy));
  $("rule").textContent = s.policy==="off"
    ? "No limits. Every device runs at the hotspot's real speed."
    : s.policy==="fixed"
    ? "Each device is capped at "+(cap/3).toFixed(2)+" Mbps (capacity "+cap+" divided by 3), even when the others are idle."
    : cap+" Mbps is shared by weight (Class "+W.Class+", Video "+W.Video+", Download "+W.Download+") among devices that are active. A share nobody uses goes to the others.";

  const total=cl.reduce((a,c)=>a+c.mbps,0), mb=cl.reduce((a,c)=>a+c.mb,0), busy=cl.filter(c=>c.mbps>0.01).length;
  $("total").textContent=total.toFixed(2);
  $("totalSub").textContent=busy+" of "+cl.length+" devices active, "+mb.toFixed(1)+" MB transferred, capacity "+cap+" Mbps";

  cl.forEach(c=>{
    let r=rows[c.ip];
    if(!r){ r=rows[c.ip]=makeRow(c); $("list").append(r.el); }
    catOf[c.ip]=c.cat; nameOf[c.ip]=c.name||c.ip;
    if(document.activeElement!==r.nm) r.nm.value=c.name||"";
    r.ip.textContent=c.ip; r.tag.hidden=c.ip!=="127.0.0.1";
    r.mac.textContent=c.mac==="-"?"MAC not available":c.mac;
    if(document.activeElement!==r.sel) r.sel.value=c.cat;
    const col=COLOR[c.cat], on=c.mbps>0.01;
    r.dot.style.background=on?col:""; r.dot.classList.toggle("pulse",on);
    r.fill.style.background=col; r.fill.style.width=Math.min(100,c.mbps/cap*100)+"%";
    r.mark.style.display=c.limit===null?"none":"block";
    if(c.limit!==null) r.mark.style.left=Math.min(100,c.limit/cap*100)+"%";
    r.now.textContent=c.mbps.toFixed(2)+" Mbps";
    r.lim.textContent=c.limit===null?"no limit":"limit "+c.limit.toFixed(2)+" Mbps";
    r.tot.textContent=c.mb.toFixed(1)+" MB";
    r.badge.hidden=c.allowed; r.el.classList.toggle("blocked",!c.allowed);
    r.bl.textContent=c.blocked?c.blocked+" blocked":"";
    if(!c.allowed){ r.dot.style.background="#e05252"; r.lim.textContent="blocked"; }
  });
  $("empty").hidden=cl.length>0;

  const f=s.filter;
  f.cats.forEach(k=>{
    if(!catBoxes[k.name]){
      const l=document.createElement("label"), b=document.createElement("input");
      l.className="chk"; b.type="checkbox"; b.onchange=sendFilter; catBoxes[k.name]=b;
      l.append(b,document.createTextNode(" "+k.name)); $("cats").append(l);
    }
    if(document.activeElement!==catBoxes[k.name]) catBoxes[k.name].checked=k.on;
  });
  if(document.activeElement!==$("fOn")) $("fOn").checked=f.on;
  const act=(el,fn)=>{if(document.activeElement!==el)fn()};
  act($("fSched"),()=>{$("fSched").checked=f.sched.on}); act($("fStart"),()=>{$("fStart").value=f.sched.start}); act($("fEnd"),()=>{$("fEnd").value=f.sched.end});
  act($("fBig"),()=>{$("fBig").checked=f.big.on}); act($("fMb"),()=>{$("fMb").value=f.big.mb});
  $("fActive").textContent=!f.on?"Moderation is off":f.active?"Rules active now":"Outside these hours: rules paused";
  const ml=$("macList"), sig=JSON.stringify(s.macs);
  if(ml.dataset.sig!==sig && !ml.contains(document.activeElement)){   // redraw only when the list changed, never while a dropdown is open
    ml.dataset.sig=sig; ml.innerHTML="";
    s.macs.forEach(m=>{
      const li=document.createElement("li"), t=document.createElement("span"), sel=document.createElement("select"), b=document.createElement("button");
      t.textContent=m.key;
      [["white","Allow"],["black","Block"]].forEach(([v,label])=>sel.add(new Option(label,v)));
      sel.value=m.v; sel.onchange=()=>{macRule(m.key,sel.value); sel.blur();};
      b.className="pill"; b.textContent="Remove"; b.onclick=()=>macRule(m.key,"");
      li.style.justifyContent="space-between"; li.append(t,sel,b); ml.append(li);
    });
  }
  if(document.activeElement!==$("custom")) $("custom").value=f.custom.join("\n");
  const log=$("log"); log.innerHTML="";
  s.events.slice(0,15).forEach(e=>{
    const li=document.createElement("li"), t=document.createElement("time"), m=document.createElement("span");
    t.textContent=e.t; m.textContent=e.who+": "+e.msg+(e.n>1?"  x"+e.n:"");
    li.append(t,m); log.append(li);
  });
  $("logEmpty").hidden=s.events.length>0;

  series.push({policy:s.policy,v:Object.fromEntries(cl.map(c=>[c.ip,c.mbps]))});
  if(series.length>N) series.shift();
  draw(cap);
}
setInterval(tick,1000); tick();
</script>
</body>
</html>"""


async def control(w, target):
    global policy
    u = urlsplit(target)
    q = parse_qs(u.query, keep_blank_values=True)
    status, ctype, body = "200 OK", "application/json", "{}"
    if u.path == "/":
        ctype, body = "text/html; charset=utf-8", PAGE
    elif u.path == "/api/state":
        body = json.dumps(state())
    elif u.path == "/api/policy" and q.get("mode", [""])[0] in ("off", "fixed", "dynamic"):
        policy = q["mode"][0]
    elif u.path == "/api/cat" and q.get("ip", [""])[0] in clients and q.get("cat", [""])[0] in WEIGHT:
        clients[q["ip"][0]].cat = q["cat"][0]
    elif u.path == "/api/name" and q.get("ip", [""])[0] in clients:
        put(notes, q["ip"][0], q.get("name", [""])[0].strip()[:40])
    elif u.path == "/api/mac" and q.get("v", ["x"])[0] in ("", "white", "black"):
        raw, v = q.get("mac", [""])[0].strip(), q["v"][0]
        if not v:                                   # remove a rule
            lists.pop(raw.lower(), None)
            lists.pop(raw, None)
        elif normalize_mac(raw):                    # register / blacklist a MAC before it connects
            lists[normalize_mac(raw)] = v
        else:
            status, body = "400 Bad Request", '{"error":"Enter a MAC like AA:BB:CC:DD:EE:FF"}'
        save()
        refresh()
    elif u.path == "/api/filter":
        f = data["filter"]
        if "on" in q:
            f["on"] = q["on"][0] == "1"
        if "cats" in q:
            f["cats"] = [k for k in q["cats"][0].split("|") if k in CATEGORIES]
        if "custom" in q:
            f["custom"] = [w.strip().lower()[:60] for w in q["custom"][0].split("\n") if w.strip()][:30]
        sc, bg = f["sched"], f["big"]
        if "sched_on" in q:
            sc["on"] = q["sched_on"][0] == "1"
        for k in ("start", "end"):
            if k in q and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", q[k][0]):
                sc[k] = q[k][0]
        if "big_on" in q:
            bg["on"] = q["big_on"][0] == "1"
        if "big_mb" in q:
            try:
                bg["mb"] = max(1, min(1000, int(float(q["big_mb"][0]))))
            except ValueError:
                pass
        save()
    else:
        status, body = "404 Not Found", '{"error":"not found"}'
    payload = body.encode()
    w.write(f"HTTP/1.1 {status}\r\nContent-Type: {ctype}\r\nContent-Length: {len(payload)}\r\n"
            "Connection: close\r\n\r\n".encode() + payload)
    await w.drain()


async def pipe(src, dst, c, box):
    try:
        while True:
            data = await src.read(8192)
            if not data or c.denied:
                break
            box[0] += len(data)
            limit = big_limit()
            if limit and box[0] > limit:           # a single connection moved too much data
                c.blocked += 1
                note_event(c, f"Cut large download (over {limit // 1000000} MB)")
                break
            await c.take(len(data))
            dst.write(data)
            await dst.drain()
    except Exception:
        pass
    finally:
        dst.close()


async def handle(r, w):
    ip = w.get_extra_info("peername")[0]
    if ip not in clients:
        clients[ip] = Client(ip)
    c = clients[ip]
    try:
        head = await asyncio.wait_for(r.readuntil(b"\r\n\r\n"), 15)
        first, _, rest = head.partition(b"\r\n")
        method, target, ver = first.decode("latin1").split(" ", 2)
        if not allowed(ip):                          # MAC blacklist / whitelist check
            why = "blacklisted device" if lookup(lists, ip) == "black" else "unregistered device (whitelist mode)"
            await refuse(c, w, "Blocked: " + why, "This device is blocked: " + why + ".")
            return
        if method == "CONNECT":                      # HTTPS: blind tunnel
            host, _, port = target.rpartition(":")
            hit = moderate(host)
            if hit:
                await refuse(c, w, f"Blocked site {host}: {hit}", f"This site is blocked by content moderation: {hit}.")
                return
            up_r, up_w = await asyncio.wait_for(asyncio.open_connection(host, int(port)), 10)
            w.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
        elif target.startswith("/"):                 # request to the proxy itself: control page
            await control(w, target)
            return
        else:                                        # plain HTTP: rewrite to origin form
            u = urlsplit(target)
            hit = moderate(u.hostname or "", target)
            if hit:
                await refuse(c, w, f"Blocked site {u.hostname}: {hit}", f"This site is blocked by content moderation: {hit}.")
                return
            up_r, up_w = await asyncio.wait_for(asyncio.open_connection(u.hostname, u.port or 80), 10)
            path = (u.path or "/") + ("?" + u.query if u.query else "")
            hdrs = [h for h in rest.split(b"\r\n")
                    if h and not h.lower().startswith((b"proxy-connection", b"connection"))]
            up_w.write(f"{method} {path} {ver}\r\n".encode() + b"\r\n".join(hdrs)
                       + b"\r\nConnection: close\r\n\r\n")
        box = [0]
        await asyncio.gather(pipe(r, up_w, c, box), pipe(up_r, w, c, box))
    except Exception:
        pass
    finally:
        w.close()


async def main():
    server = await asyncio.start_server(handle, "0.0.0.0", PORT)
    asyncio.create_task(balancer())
    try:
        ips = [i for i in socket.gethostbyname_ex(socket.gethostname())[2] if not i.startswith("127.")]
    except OSError:
        ips = []
    local_ips.update(ips)
    print(f"Proxy and control page on port {PORT}. This PC's IPs: {ips or 'run ipconfig'}")
    print(f"Open http://<IP>:{PORT}/ in a browser. Press Ctrl+C to stop.")
    async with server:
        await server.serve_forever()


try:
    asyncio.run(main())
except KeyboardInterrupt:
    pass

