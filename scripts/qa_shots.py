#!/usr/bin/env python3
"""로컬 정적 서버(app/)를 띄워 Playwright로 화면을 검사·캡처한다."""
import subprocess, time, sys, pathlib, os, socket
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = pathlib.Path(os.environ.get("APP_DIR", str(ROOT / "app")))
OUT = ROOT / "out" / "스크린샷"
OUT.mkdir(parents=True, exist_ok=True)
PORT = 8765

def free_port(p):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try: s.bind(("127.0.0.1", p)); return True
    except OSError: return False
    finally: s.close()

srv = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "-d", str(APP)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
base = f"http://127.0.0.1:{PORT}"
errors = []
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": "/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu"})
        # ── desktop
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
        pg = ctx.new_page()
        pg.on("console", lambda m: errors.append(f"console:{m.type}:{m.text}") if m.type == "error" else None)
        pg.on("pageerror", lambda e: errors.append(f"pageerror:{e}"))
        pg.goto(base + "/index.html"); pg.wait_for_load_state("networkidle")
        pg.screenshot(path=str(OUT / "01_홈_데스크톱_성인남.png"), full_page=True)
        # click 성인 여
        pg.click('[data-profile-chip="adult_f"]'); time.sleep(0.2)
        pg.screenshot(path=str(OUT / "02_홈_성인여.png"), full_page=False)
        # click 성인 남 back, then click 헬스장
        pg.click('[data-profile-chip="adult_m"]'); time.sleep(0.2)
        pg.click('a[href="c/services-fitness-gyms/index.html"]'); pg.wait_for_load_state("networkidle")
        pg.screenshot(path=str(OUT / "03_헬스장_성인남_데스크톱.png"), full_page=True)
        txt = pg.inner_text("[data-myfirst] .nm")
        print("gyms myfirst(adult_m):", txt.strip())
        pg.click('[data-profile-chip="adult_f"]'); time.sleep(0.2)
        print("gyms myfirst(adult_f):", pg.inner_text("[data-myfirst] .nm").strip())
        pg.click('[data-profile-chip="adult_m"]'); time.sleep(0.2)
        pg.goto(base + "/c/services-health-pediatrics/index.html"); pg.wait_for_load_state("networkidle")
        print("pedi myfirst(adult_m):", pg.inner_text("[data-myfirst] .nm").strip())
        pg.screenshot(path=str(OUT / "04_소아과_성인남.png"), full_page=True)
        pg.click('[data-profile-chip="kid"]'); time.sleep(0.2)
        print("pedi myfirst(kid):", pg.inner_text("[data-myfirst] .nm").strip())
        pg.screenshot(path=str(OUT / "05_소아과_아이초등.png"), full_page=False)
        pg.goto(base + "/c/services-fitness-martial-arts/index.html"); pg.wait_for_load_state("networkidle")
        pg.screenshot(path=str(OUT / "06_태권도장.png"), full_page=True)
        pg.goto(base + "/c/places-campsites/index.html"); pg.wait_for_load_state("networkidle")
        pg.screenshot(path=str(OUT / "07_캠핑장.png"), full_page=True)
        # entity page
        pg.goto(base + "/e/휘트니스피플-우먼-부천역점-gg-bucheon/index.html"); pg.wait_for_load_state("networkidle")
        pg.screenshot(path=str(OUT / "08_업체_휘트니스피플우먼부천역.png"), full_page=True)
        print("entity h1:", pg.inner_text("h1").strip())
        pg.goto(base + "/about/index.html"); pg.wait_for_load_state("networkidle")
        pg.screenshot(path=str(OUT / "09_계산방법.png"), full_page=True)
        pg.goto(base + "/q/services-fitness-gyms--gg-bucheon/index.html"); pg.wait_for_load_state("networkidle")
        pg.screenshot(path=str(OUT / "10_질문페이지.png"), full_page=True)
        ctx.close()
        # ── mobile
        ctx = b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errors.append(f"mobile pageerror:{e}"))
        pg.goto(base + "/index.html"); pg.wait_for_load_state("networkidle")
        pg.screenshot(path=str(OUT / "11_홈_모바일.png"), full_page=True)
        pg.goto(base + "/c/services-fitness-gyms/index.html"); pg.wait_for_load_state("networkidle")
        pg.screenshot(path=str(OUT / "12_헬스장_모바일.png"), full_page=True)
        pg.goto(base + "/e/휘트니스피플-우먼-부천역점-gg-bucheon/index.html"); pg.wait_for_load_state("networkidle")
        pg.screenshot(path=str(OUT / "13_업체_모바일.png"), full_page=True)
        # horizontal overflow check
        for path in ["/index.html", "/c/services-fitness-gyms/index.html", "/c/services-health-pediatrics/index.html", "/about/index.html"]:
            pg.goto(base + path); pg.wait_for_load_state("networkidle")
            w = pg.evaluate("document.documentElement.scrollWidth")
            print("mobile scrollWidth", path, w, "(viewport 390)")
        ctx.close(); b.close()
finally:
    srv.terminate()
print("errors:", errors if errors else "none")
