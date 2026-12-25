#!/usr/bin/env python3
"""v2 사이트 로컬 검증·캡처 — 헤드리스 Playwright (브라우저 도구 미사용)."""
import subprocess, time, sys, pathlib, os, socket, json
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = pathlib.Path(os.environ.get("APP_DIR", str(ROOT / "app")))
OUT = ROOT / "out" / "v2_스크린샷"
OUT.mkdir(parents=True, exist_ok=True)
PORT = 8790

def free_port(p):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try: s.bind(("127.0.0.1", p)); return True
    except OSError: return False
    finally: s.close()

for p in range(PORT, PORT + 40):
    if free_port(p): PORT = p; break

srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", str(APP)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
base = f"http://127.0.0.1:{PORT}"
LD = "/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu"
errors = []
report = {"overflow": [], "errors": errors, "pages": {}}

OVERFLOW_JS = """() => {
  const vw = document.documentElement.clientWidth;
  const bad = [];
  document.querySelectorAll('body *').forEach(el => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    if (r.right > vw + 1.5 || r.left < -1.5) {
      // 안쪽에서 가로 스크롤되는 표·컨테이너는 제외
      let p = el.parentElement, inScroll = false;
      while (p && p !== document.body) {
        const ps = getComputedStyle(p);
        if (ps.overflowX === 'auto' || ps.overflowX === 'scroll' || ps.overflowX === 'hidden') { inScroll = true; break; }
        p = p.parentElement;
      }
      if (!inScroll) bad.push((el.tagName + '.' + el.className + ' ' + Math.round(r.left) + '..' + Math.round(r.right)).slice(0, 140));
    }
  });
  return {vw: vw, sw: document.documentElement.scrollWidth, bad: bad.slice(0, 12)};
}"""

try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LD})

        # ── desktop 1280 ────────────────────────────────────────
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(f"console:{m.type}:{m.text}") if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(f"pageerror:{e}"))
        def ready():
            pg.wait_for_load_state("networkidle")
            pg.evaluate("document.fonts.ready.then(()=>true)")
            time.sleep(0.2)
        def shot(name, full=False):
            pg.screenshot(path=str(OUT / name), full_page=full)

        pg.goto(base + "/index.html"); ready()
        report["pages"]["home"] = pg.evaluate(OVERFLOW_JS)
        shot("01_홈_헤드라인_데스크톱_1280.png")
        shot("01b_홈_전체_데스크톱_1280.png", full=True)
        pg.evaluate("document.querySelector('#fields').scrollIntoView()"); time.sleep(0.3)
        shot("02_홈_분야별목차_데스크톱_1280.png")
        pg.evaluate("document.querySelector('.legend').closest('.sec').scrollIntoView()"); time.sleep(0.3)
        shot("03_홈_검증상태읽는법_데스크톱_1280.png")

        pg.goto(base + "/c/places-campsites/index.html"); ready()
        report["pages"]["camp"] = pg.evaluate(OVERFLOW_JS)
        shot("04_업종_캠핑장_위험탐지_데스크톱_1280.png", full=True)
        # 필터 버튼 동작 확인
        pg.click('[data-filter="danger"]'); time.sleep(0.2)
        vis = pg.evaluate("Array.from(document.querySelectorAll('.ent')).filter(e=>!e.classList.contains('is-hidden')).length")
        report["pages"]["camp_filter_danger_visible"] = vis
        shot("05_업종_캠핑장_종료의심_필터_데스크톱_1280.png")
        pg.click('[data-filter="all"]'); time.sleep(0.1)

        pg.goto(base + "/c/services-health-dental/index.html"); ready()
        report["pages"]["dental"] = pg.evaluate(OVERFLOW_JS)
        shot("06_업종_치과_데스크톱_1280.png", full=True)
        pg.goto(base + "/c/services-events-florists/index.html"); ready()
        report["pages"]["florists"] = pg.evaluate(OVERFLOW_JS)
        shot("07_업종_꽃집_의견분열_데스크톱_1280.png", full=True)

        pg.goto(base + "/e/여월농업공원-캠핑장-gg-bucheon/index.html"); ready()
        report["pages"]["e_camp1"] = pg.evaluate(OVERFLOW_JS)
        report["pages"]["e_camp1_h1"] = pg.inner_text("h1").strip()
        shot("08_위험탐지_상세_여월농업공원캠핑장_데스크톱_1280.png", full=True)
        pg.goto(base + "/e/야인시대-캠핑장-gg-bucheon/index.html"); ready()
        report["pages"]["e_camp2"] = pg.evaluate(OVERFLOW_JS)
        report["pages"]["e_camp2_h1"] = pg.inner_text("h1").strip()
        shot("09_위험탐지_상세_야인시대캠핑장_데스크톱_1280.png", full=True)
        pg.goto(base + "/e/부천서울어린이병원-gg-bucheon/index.html"); ready()
        report["pages"]["e_pedi"] = pg.evaluate(OVERFLOW_JS)
        shot("10_검증카드_부천서울어린이병원_데스크톱_1280.png", full=True)
        pg.goto(base + "/about/index.html"); ready()
        report["pages"]["about"] = pg.evaluate(OVERFLOW_JS)
        shot("11_검증규칙_데스크톱_1280.png", full=True)
        pg.goto(base + "/q/places-campsites--gg-bucheon/index.html"); ready()
        report["pages"]["q_camp"] = pg.evaluate(OVERFLOW_JS)
        shot("12_질문페이지_캠핑장_데스크톱_1280.png", full=True)
        pg.goto(base + "/runs/index.html"); ready()
        report["pages"]["runs"] = pg.evaluate(OVERFLOW_JS)
        shot("13_측정주_데스크톱_1280.png", full=True)
        ctx.close()

        # ── mobile 390 ──────────────────────────────────────────
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(f"m-console:{m.type}:{m.text}") if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(f"m-pageerror:{e}"))
        pg.goto(base + "/index.html"); ready()
        report["pages"]["m_home"] = pg.evaluate(OVERFLOW_JS)
        shot("14_홈_모바일_390.png", full=True)
        pg.goto(base + "/c/places-campsites/index.html"); ready()
        report["pages"]["m_camp"] = pg.evaluate(OVERFLOW_JS)
        shot("15_업종_캠핑장_모바일_390.png", full=True)
        pg.goto(base + "/e/여월농업공원-캠핑장-gg-bucheon/index.html"); ready()
        report["pages"]["m_ecamp"] = pg.evaluate(OVERFLOW_JS)
        shot("16_검증카드_여월농업공원_모바일_390.png", full=True)
        pg.goto(base + "/c/services-health-dental/index.html"); ready()
        report["pages"]["m_dental"] = pg.evaluate(OVERFLOW_JS)
        pg.goto(base + "/c/services-beauty-hair/index.html"); ready()
        report["pages"]["m_hair"] = pg.evaluate(OVERFLOW_JS)
        pg.goto(base + "/about/index.html"); ready()
        report["pages"]["m_about"] = pg.evaluate(OVERFLOW_JS)
        # 전체 업종·업체 페이지 가로 넘침 표본 검사
        ctx.close(); b.close()
finally:
    srv.terminate()

(ROOT / "out" / "v2_검증.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
bad = sum(len(v.get("bad", [])) for v in report["pages"].values() if isinstance(v, dict))
print("pages checked:", len(report["pages"]), "overflow issues:", bad, "errors:", errors if errors else "none")
for k, v in report["pages"].items():
    if isinstance(v, dict) and v.get("bad"):
        print(" OVERFLOW", k, v["vw"], v["sw"], v["bad"][:5])
print("filter danger visible:", report["pages"].get("camp_filter_danger_visible"))
print("h1s:", report["pages"].get("e_camp1_h1"), "/", report["pages"].get("e_camp2_h1"))
