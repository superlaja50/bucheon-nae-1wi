#!/usr/bin/env python3
"""v4 검색 지연 개선 전/후 측정 — 로컬 정적 서버(gzip, GitHub Pages 와 같은 압축) + 헤드리스 Chromium.

측정 시나리오
  A. 데스크톱 1280 · 제한 없음
  B. 모바일 390 · Fast 3G (1.6Mbps, 150ms RTT)
  C. 모바일 390 · Slow 3G (400kbps, 400ms RTT)

각 시나리오에서 첫 화면을 열고 #qfstatus 문구가 바뀌는 순서·시각(performance.now)을 기록한다.
사용법: python3 scripts/measure_v4.py <APP_DIR> <label> <out.json>
"""
import sys, os, json, time, gzip, threading, socket, http.server, functools, pathlib, urllib.parse
from playwright.sync_api import sync_playwright

LD = "/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu"
APP = pathlib.Path(sys.argv[1]).resolve()
LABEL = sys.argv[2]
OUT = pathlib.Path(sys.argv[3])

GZ_TYPES = (".html", ".css", ".js", ".json", ".svg", ".xml", ".txt", ".ics")
GZIP = {}  # path -> gzip bytes


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        accept = self.headers.get("Accept-Encoding", "")
        fp = pathlib.Path(self.translate_path(self.path))
        if "gzip" in accept and fp.is_file() and fp.suffix.lower() in GZ_TYPES:
            key = str(fp)
            if key not in GZIP:
                GZIP[key] = gzip.compress(fp.read_bytes(), compresslevel=6)
            data = GZIP[key]
            self.send_response(200)
            self.send_header("Content-Type", self.guess_type(str(fp)))
            self.send_header("Content-Encoding", "gzip")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass
            return
        try:
            return super().do_GET()
        except (BrokenPipeError, ConnectionResetError):
            return None


def free_port(start=8850):
    for p in range(start, start + 80):
        s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", p)); s.close(); return p
        except OSError:
            s.close()
    raise RuntimeError("no port")


PORT = free_port()
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Handler, directory=str(APP)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{PORT}"

OBSERVER = """
(() => {
  window.__qfLog = [];
  const t0 = performance.now();
  const rec = () => {
    const el = document.getElementById('qfstatus');
    if (!el) return;
    const cur = el.textContent.trim();
    window.__qfLog.push({t: Math.round(performance.now()), text: cur});
  };
  document.addEventListener('DOMContentLoaded', () => {
    rec();
    const el = document.getElementById('qfstatus');
    if (!el) return;
    new MutationObserver(rec).observe(el, {childList:true, characterData:true, subtree:true});
  });
})();
"""

SCENARIOS = [
    ("desktop_unthrottled", {"width": 1280, "height": 900}, None, False),
    ("mobile_fast3g", {"width": 390, "height": 844}, {"offline": False, "latency": 150, "downloadThroughput": 1.6 * 1024 * 1024 / 8, "uploadThroughput": 750 * 1024 / 8}, True),
    ("mobile_slow3g", {"width": 390, "height": 844}, {"offline": False, "latency": 400, "downloadThroughput": 400 * 1024 / 8, "uploadThroughput": 400 * 1024 / 8}, True),
]

report = {"label": LABEL, "app": str(APP), "index_bytes": (APP / "assets" / "search-index.json").stat().st_size,
          "index_gzip_bytes": len(gzip.compress((APP / "assets" / "search-index.json").read_bytes(), compresslevel=6)),
          "scenarios": {}}

try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LD})
        for name, vp, net, mobile in SCENARIOS:
            ctx = b.new_context(viewport=vp, device_scale_factor=2 if mobile else 1, is_mobile=mobile, has_touch=mobile)
            pg = ctx.new_page()
            pg.add_init_script(OBSERVER)
            cdp = ctx.new_cdp_session(pg)
            cdp.send("Network.enable")
            if net:
                cdp.send("Network.emulateNetworkConditions", net)
            t_nav = time.time()
            pg.goto(BASE + "/index.html", wait_until="domcontentloaded", timeout=60000)
            t_dcl = time.time() - t_nav
            # ready 신호: '검색 준비됨' 또는 v4 '색인 준비됨'
            ready = False
            try:
                pg.wait_for_function(
                    "(() => { const el=document.getElementById('qfstatus'); if(!el) return false; const t=el.textContent; return t.indexOf('검색 준비됨')>-1 || t.indexOf('색인 준비됨')>-1 || t.indexOf('곳 검색 가능')>-1; })()",
                    timeout=30000)
                ready = True
            except Exception:
                ready = False
            t_ready = time.time() - t_nav
            log = pg.evaluate("window.__qfLog || []")
            res = pg.evaluate("""() => performance.getEntriesByType('resource').filter(r => r.name.indexOf('search-index')>-1 || r.name.indexOf('app.js')>-1 || r.name.indexOf('app.css')>-1 || r.name.indexOf('.ttf')>-1).map(r => ({name: r.name.split('/').slice(-2).join('/'), start: Math.round(r.startTime), dur: Math.round(r.duration), transfer: r.transferSize, encoded: r.encodedBodySize, decoded: r.decodedBodySize}))""")
            slow_seen = any("느립니다" in x["text"] for x in log)
            slow_at = next((x["t"] for x in log if "느립니다" in x["text"]), None)
            ready_at_dom = next((x["t"] for x in log if ("검색 준비됨" in x["text"] or "검색 가능" in x["text"] or "색인 준비됨" in x["text"])), None)
            first_text = log[0]["text"] if log else None
            report["scenarios"][name] = {
                "dcl_sec": round(t_dcl, 2), "ready_sec": round(t_ready, 2), "ready": ready,
                "first_status_text": first_text,
                "slow_message_seen": slow_seen, "slow_message_at_ms": slow_at,
                "ready_at_ms": ready_at_dom,
                "status_log": log[:14], "resources": res,
            }
            ctx.close()
        b.close()
finally:
    srv.shutdown()

OUT.parent.mkdir(parents=True, exist_ok=True)
OUT.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: {"dcl": v["dcl_sec"], "ready": v["ready_sec"], "first_text": v["first_status_text"],
                      "slow_seen": v["slow_message_seen"], "slow_at_ms": v["slow_message_at_ms"],
                      "ready_at_ms": v["ready_at_ms"]} for k, v in report["scenarios"].items()}, ensure_ascii=False, indent=1))
print("index bytes:", report["index_bytes"], "gzip:", report["index_gzip_bytes"])
