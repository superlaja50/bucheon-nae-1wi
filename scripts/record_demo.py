#!/usr/bin/env python3
"""「부천 내 순위」 시연 영상용 폰 화면(390x844 · 2배=780x1688) 컷 녹화 — 헤드리스 Chromium/Playwright(로컬).

app/ 정적 사이트를 로컬 http.server 로 띄우고, 폰 폭 화면에서
① 홈 → ② 헬스장(성인 남) → ③ 소아과(아이·초등) → ④ 캠핑장(야인시대 확인 필요) → ⑤ 전화 질문 3개·출처
순서로 스크롤·클릭하며 CDP Page.captureScreenshot(2배)로 프레임을 찍는다.
스크롤은 프레임마다 위치를 계산해 넣으므로 30fps 로 일정하다.

산출: [작업폴더]/frames/*.jpg, segments.json (프레임 경로·표시 시간), timeline.json (장 시작 시각)
사용:  python3 scripts/record_demo.py [작업폴더]   # 기본 ../video_work
"""
import json, math, os, pathlib, shutil, socket, subprocess, sys, time

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = ROOT / "app"
WORK = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "video_work"
FR = WORK / "frames"
PORT = 8794
LD = "/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu"
FPS = 30


def free_port(p):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try: s.bind(("127.0.0.1", p)); return True
    except OSError: return False
    finally: s.close()


for p in range(PORT, PORT + 40):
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

segments = []      # {"path":..., "dur": seconds}
events = []        # {"name":..., "t": 초}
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
            "format": "jpeg", "quality": 88, "optimizeForSpeed": True,
            "clip": {"x": 0, "y": sy, "width": 390, "height": 844, "scale": 2}})
        p.write_bytes(base64.b64decode(r["data"]))
        segments.append({"path": p.name, "dur": round(dur, 4)})
        clock[0] += dur

    def still(self, dur):
        self.shot(dur)

    def scroll_to(self, y, dur=1.0):
        if y is None:
            return 0
        cur = self.pg.evaluate("window.scrollY")
        n = max(1, int(round(dur * FPS)))
        for i in range(1, n + 1):
            e = 0.5 - 0.5 * math.cos(math.pi * i / n)
            self.pg.evaluate("(v)=>window.scrollTo(0,v)", cur + (y - cur) * e)
            self.shot(dur / n)
        return y


def top_of(pg, sel, pad=70):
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
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2,
                            is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(f"pageerror:{e}"))
        pg.on("console", lambda m: errors.append(f"console:{m.type}:{m.text}") if m.type == "error" else None)
        cdp = ctx.new_cdp_session(pg)
        rec = Rec(pg, cdp)

        pg.goto(base + "/index.html"); ready(pg)
        pg.evaluate("localStorage.setItem('bucheon-1wi-profile','adult_m')")
        pg.reload(); ready(pg)

        # ── ① 홈 ─────────────────────────────────────────────
        mark("s1")
        rec.still(1.4)                                           # “AI가 1위라고 한 곳, 내가 갈 수 있는 곳인가.”
        rec.scroll_to(top_of(pg, ".who", 120), 1.3)               # 누가 가나 4칩
        rec.still(1.7)
        rec.scroll_to(top_of(pg, ".catlist", 90), 1.5)            # 업종별 · 나의 1위
        rec.still(5.6)
        mark("s2_pre")
        pg.click('a[href="c/services-fitness-gyms/index.html"]')
        ready(pg)
        mark("s2")

        # ── ② 헬스장 · 성인 남 ───────────────────────────────
        rec.still(0.9)
        rec.scroll_to(top_of(pg, "[data-myfirst]", 150), 1.2)     # 나의 1위 + 상위 8곳 중 3곳 해당 없음
        rec.still(3.6)
        rec.scroll_to(top_of(pg, "#휘트니스피플-우먼-신중동점-gg-bucheon", 70), 1.2)
        rec.still(2.3)
        rec.scroll_to(top_of(pg, "#휘트니스피플-우먼-부천역점-gg-bucheon", 70), 1.0)
        rec.still(1.9)
        rec.scroll_to(top_of(pg, "#스탠다드-피트니스-부천상동점-gg-bucheon", 100), 1.0)
        rec.still(2.7)
        mark("s3_pre")
        pg.goto(base + "/c/services-health-pediatrics/index.html"); ready(pg)
        mark("s3")

        # ── ③ 소아과 · 아이 초등 ─────────────────────────────
        rec.still(0.7)
        rec.scroll_to(top_of(pg, "[data-myfirst]", 150), 1.0)     # 성인 남: 갈 수 있는 곳이 없습니다
        rec.still(2.5)
        pg.click('[data-profile-chip="kid"]')
        mark("s3_kid")
        rec.still(3.4)                                            # 부천서울어린이병원
        rec.scroll_to(top_of(pg, "article.ent", 70), 1.0)
        rec.still(2.8)
        mark("s4_pre")
        pg.evaluate("localStorage.setItem('bucheon-1wi-profile','adult_m')")
        pg.goto(base + "/c/places-campsites/index.html"); ready(pg)
        mark("s4")

        # ── ④ 캠핑장 · 야인시대 ‘확인 필요’ ───────────────────
        rec.still(0.7)
        rec.scroll_to(top_of(pg, "[data-myfirst]", 150), 1.0)     # 여월농업공원 캠핑장 1위
        rec.still(2.0)
        rec.scroll_to(top_of(pg, "#야인시대-캠핑장-gg-bucheon", 80), 1.4)
        rec.still(4.6)                                            # 확인 필요 + 제미나이 근거 문장
        y = pg.evaluate("window.scrollY")
        rec.scroll_to(y + 110, 0.9)
        rec.still(2.4)
        mark("s5_pre")
        pg.goto(base + "/c/services-fitness-gyms/index.html"); ready(pg)
        mark("s5")

        # ── ⑤ 전화 질문 3개 + 출처: GenRank.com ──────────────
        rec.still(0.4)
        rec.scroll_to(top_of(pg, ".twocol aside .box", 70), 0.4)  # 빠르게 이동(전화로 물어볼 것)
        rec.still(4.4)
        rec.scroll_to(top_of(pg, "footer.foot", 150), 1.2)        # 출처: GenRank.com
        rec.still(3.6)
        mark("end")
        rec.still(0.5)

        ctx.close(); b.close()
finally:
    srv.terminate()

(WORK / "segments.json").write_text(json.dumps(segments, ensure_ascii=False), encoding="utf-8")
(WORK / "timeline.json").write_text(json.dumps({"events": events, "errors": errors, "duration": round(clock[0], 3)},
                                               ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({"events": events, "errors": errors, "n_frames": len(segments), "duration": round(clock[0], 3)},
                 ensure_ascii=False))
