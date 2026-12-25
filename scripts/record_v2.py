#!/usr/bin/env python3
"""「AI 추천 검증실 · 부천」 v2 시연 영상용 데스크톱 16:9(1920×1080) 화면 녹화 — 헤드리스 Chromium/Playwright(로컬).

app/ 정적 사이트를 로컬 http.server 로 띄우고, 1920×1080 데스크톱 화면에서
① 홈(헤드라인·KPI) → ② 분야별 60개 업종 목차 → ③ 캠핑장 종료 의심(필터) →
④ 여월농업공원 캠핑장 검증 카드 → ⑤ 꽃집 의견 분열 vs 소아과 만장일치 → ⑥ 체크리스트·출처·출처: GenRank.com
순서로 스크롤·클릭하며 CDP Page.captureScreenshot 로 30fps 프레임을 찍는다.

산출: video_v2/frames/*.jpg, video_v2/segments.json, video_v2/timeline.json
사용:  python3 scripts/record_v2.py [작업폴더]   # 기본 video_v2
"""
import json, math, os, pathlib, shutil, socket, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = pathlib.Path(os.environ.get("APP_DIR", str(ROOT / "app")))
WORK = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "video_v2"
FR = WORK / "frames"
PORT = 8796
LD = "/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu"
FPS = 30
VW, VH = 1920, 1080


def free_port(p):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try: s.bind(("127.0.0.1", p)); return True
    except OSError: return False
    finally: s.close()


for p in range(PORT, PORT + 60):
    if free_port(p):
        PORT = p; break

if FR.exists():
    shutil.rmtree(FR)
FR.mkdir(parents=True, exist_ok=True)

srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", str(APP)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.0)
base = f"http://127.0.0.1:{PORT}"

from playwright.sync_api import sync_playwright
import base64

segments = []
events = []
errors = []
clock = [0.0]
nframe = [0]


def mark(name):
    events.append({"name": name, "t": round(clock[0], 3)})


class Rec:
    def __init__(self, pg, cdp):
        self.pg = pg; self.cdp = cdp

    def shot(self, dur):
        nframe[0] += 1
        p = FR / f"f_{nframe[0]:06d}.jpg"
        sy = self.pg.evaluate("window.scrollY")
        r = self.cdp.send("Page.captureScreenshot", {
            "format": "jpeg", "quality": 92, "optimizeForSpeed": True,
            "clip": {"x": 0, "y": sy, "width": VW, "height": VH, "scale": 1}})
        p.write_bytes(base64.b64decode(r["data"]))
        segments.append({"path": p.name, "dur": round(dur, 4)})
        clock[0] += dur

    def still(self, dur):
        self.shot(dur)

    def scroll_to(self, y, dur=1.0):
        if y is None:
            return
        cur = self.pg.evaluate("window.scrollY")
        y = max(0, min(y, self.pg.evaluate("document.documentElement.scrollHeight - window.innerHeight")))
        n = max(1, int(round(dur * FPS)))
        for i in range(1, n + 1):
            e = 0.5 - 0.5 * math.cos(math.pi * i / n)
            self.pg.evaluate("(v)=>window.scrollTo(0,v)", cur + (y - cur) * e)
            self.shot(dur / n)


def top_of(pg, sel, pad=110):
    return pg.evaluate(
        "([s,p])=>{const e=document.querySelector(s); if(!e) return null;"
        "const y=Math.round(e.getBoundingClientRect().top + window.scrollY - p); return Math.max(0,y);}",
        [sel, pad])


def ready(pg):
    pg.wait_for_load_state("networkidle")
    pg.evaluate("document.fonts.ready.then(()=>true)")
    time.sleep(0.15)


try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LD})
        ctx = b.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(f"pageerror:{e}"))
        pg.on("console", lambda m: errors.append(f"console:{m.type}:{m.text}") if m.type == "error" else None)
        cdp = ctx.new_cdp_session(pg)
        rec = Rec(pg, cdp)

        # ── ① 홈: 헤드라인 · KPI ─────────────────────────────
        pg.goto(base + "/index.html"); ready(pg)
        mark("s1")
        rec.still(1.4)
        rec.scroll_to(430, 1.3)                 # KPI 바
        rec.still(2.5)
        rec.scroll_to(1150, 1.5)                # 헤드라인 스토리
        rec.still(1.7)
        rec.scroll_to(top_of(pg, "#fields", 130), 1.4)   # 분야별 목차 시작
        mark("s2")

        # ── ② 분야별 60개 업종 목차 ──────────────────────────
        rec.still(1.2)
        rec.scroll_to(top_of(pg, "#g-edu", 130), 2.0)
        rec.still(1.0)
        rec.scroll_to(top_of(pg, "#g-beauty", 130), 1.5)
        rec.still(0.8)
        rec.scroll_to(top_of(pg, "#g-living", 130), 2.1)
        rec.still(0.9)
        rec.scroll_to(top_of(pg, "#g-leisure", 130), 2.1)
        rec.still(1.2)
        mark("s3_pre")
        pg.goto(base + "/c/places-campsites/index.html"); ready(pg)
        mark("s3")

        # ── ③ 캠핑장 · 종료 의심 ─────────────────────────────
        rec.still(0.9)
        rec.scroll_to(top_of(pg, ".callout", 150), 1.1)
        rec.still(2.6)                           # “이 업종에서 먼저 확인할 것” — 클로드·제미나이 원문
        rec.scroll_to(top_of(pg, ".subhead", 90), 0.9)
        rec.still(0.7)
        pg.click('[data-filter="danger"]'); time.sleep(0.15)   # 종료 의심 2곳만
        rec.scroll_to(top_of(pg, ".ent", 110), 0.5)
        rec.still(2.9)
        rec.scroll_to(top_of(pg, ".ent:nth-of-type(2)", 110), 1.0)
        rec.still(2.9)
        mark("s4_pre")
        pg.goto(base + "/e/여월농업공원-캠핑장-gg-bucheon/index.html"); ready(pg)
        mark("s4")

        # ── ④ 여월농업공원 캠핑장 검증 카드 ───────────────────
        rec.still(1.0)
        rec.scroll_to(300, 0.8)                  # 종료 의심 배지 · 숫자 4칸
        rec.still(1.4)
        rec.scroll_to(top_of(pg, ".layout h2", 120), 0.9)
        rec.still(2.6)                           # AI가 한 말 — 원문 문장
        rec.scroll_to(top_of(pg, ".hist-table", 150), 0.9)
        rec.still(2.0)                           # 주별 호명 (6주)
        rec.scroll_to(top_of(pg, "table.pm", 150), 0.8)
        rec.still(1.2)                           # AI 6곳별로 몇 번 말했나
        mark("s5_pre")
        pg.goto(base + "/c/services-events-florists/index.html"); ready(pg)
        mark("s5")

        # ── ⑤ 의견 분열(꽃집) vs 만장일치(소아과) ─────────────
        rec.still(0.8)
        rec.scroll_to(330, 0.9)
        rec.still(3.0)                           # 꽃집 1위 2/6 붉은 미터
        mark("s5b")
        pg.goto(base + "/c/services-health-pediatrics/index.html"); ready(pg)
        rec.still(1.6)                           # 소아과 6/6 만장일치
        rec.scroll_to(330, 0.9)
        rec.still(2.3)
        mark("s6_pre")
        pg.goto(base + "/e/여월농업공원-캠핑장-gg-bucheon/index.html"); ready(pg)
        mark("s6")

        # ── ⑥ 전화 체크리스트 · 인용 출처 · 출처: GenRank.com ─
        rec.scroll_to(470, 1.0)
        rec.still(2.3)
        pg.goto(base + "/index.html"); ready(pg)
        pg.evaluate("window.scrollTo(0, document.documentElement.scrollHeight)")
        time.sleep(0.15)
        rec.still(0.7)
        rec.scroll_to(top_of(pg, "footer.foot", 200), 1.0)
        rec.still(2.6)
        mark("end")
        rec.still(0.4)

        ctx.close(); b.close()
finally:
    srv.terminate()

(WORK / "segments.json").write_text(json.dumps(segments, ensure_ascii=False), encoding="utf-8")
(WORK / "timeline.json").write_text(json.dumps({"events": events, "errors": errors, "duration": round(clock[0], 3)},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({"events": events, "errors": errors, "n_frames": len(segments), "duration": round(clock[0], 3)},
                 ensure_ascii=False))
