#!/usr/bin/env python3
"""v3 사이트 로컬 검증·캡처 — 헤드리스 Playwright (브라우저 도구 미사용).

검사 항목
  1) 첫 HTML(docs/index.html): 60개 업종 줄마다 GenRank.com 업종 페이지 링크 60개(중복 0)
  2) 홈 첫 화면: 히어로 최상단 검색창·빠른 업종 칩·검색 동작(업종 필터 + 업체 색인 + 빈 결과 안내 + 지우기)
  3) 로딩·느린 응답·실패 안내: fetch_status.json / search-index.json 지연(서버 지연)·실패(라우트 차단) 화면
  4) 가로 넘침 0 · 콘솔 오류 0 (데스크톱 1280 + 모바일 360/390/414)
  5) 모바일 터치 타깃 44px 점검(주요 컨트롤)
  6) 내부 링크 깨짐 0 · API 키 접두사 문자열 0
"""
import subprocess, time, sys, pathlib, os, socket, json, re, threading, urllib.parse, http.server, functools
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = pathlib.Path(os.environ.get("APP_DIR", str(ROOT / "docs")))
OUT = pathlib.Path(os.environ.get("QA_OUT", str(ROOT / "out" / "v3_스크린샷")))
OUT.mkdir(parents=True, exist_ok=True)
REPORT_PATH = pathlib.Path(os.environ.get("QA_REPORT", str(ROOT / "out" / "v3_검증.json")))
LD = "/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu"
DELAY = {}  # path -> seconds (서버 스레드에서 지연)
BROKEN = []
KEY_PATCH = "gr" + "k_"  # API 키 접두사 — 저장소·화면에 없어야 함
report = {"checks": {}, "pages": {}, "errors": [], "mobile": {}, "notes": []}


# ── 정적 검사: 첫 HTML GenRank 링크·내부 링크·키 문자열 ──────────────
def static_checks():
    home = (APP / "index.html").read_text(encoding="utf-8")
    cgen = re.findall(r'class="cgen" href="(https://www\.genrank\.com/ko-kr/c/([^/"]+)/r/gg-bucheon)"', home)
    report["checks"]["cgen_links"] = len(cgen)
    report["checks"]["cgen_distinct"] = len({u for u, _ in cgen})
    report["checks"]["cgen_keys_sample"] = [k for _, k in cgen[:5]]
    report["checks"]["quickfind_before_h1"] = home.find('id="quickfind"') < home.find("<h1>")
    report["checks"]["chips"] = home.count('class="chip"')
    report["checks"]["home_bytes"] = len(home.encode("utf-8"))

    files = [p for p in APP.rglob("*.html")]
    report["checks"]["html_pages"] = len(files)
    hre = re.compile(r'(?:href|src)="([^"]+)"')
    broken, seen = [], set()
    for f in files:
        txt = f.read_text(encoding="utf-8")
        for raw in hre.findall(txt):
            if raw.startswith(("http://", "https://", "mailto:", "tel:", "#", "data:", "javascript:", "//")):
                continue
            path = raw.split("#")[0].split("?")[0]
            if not path:
                continue
            target = (f.parent / urllib.parse.unquote(path)).resolve()
            if target.is_dir():
                target = target / "index.html"
            key = (str(f.relative_to(APP)), raw)
            if key in seen:
                continue
            seen.add(key)
            if not target.exists():
                broken.append(f"{f.relative_to(APP)} → {raw}")
    for css in (APP / "assets").glob("*.css"):
        for raw in re.findall(r'url\("?([^")]+)"?\)', css.read_text(encoding="utf-8")):
            if raw.startswith(("http", "data:")):
                continue
            target = (css.parent / raw).resolve()
            if not target.exists():
                broken.append(f"{css.relative_to(APP)} → {raw}")
    report["checks"]["internal_links_checked"] = len(seen)
    report["checks"]["broken_links"] = len(broken)
    BROKEN.extend(broken[:20])
    # API 키 접두사 문자열 0건 (리터럴은 코드에 두지 않고 조합해 찾는다)
    hits = []
    for p in APP.rglob("*"):
        if p.is_file() and p.suffix.lower() in (".html", ".js", ".css", ".json", ".xml", ".txt", ".md", ".ics", ""):
            try:
                t = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if KEY_PATCH in t:
                hits.append(str(p.relative_to(APP)))
    report["checks"]["api_key_prefix_hits"] = len(hits)
    report["checks"]["api_key_prefix_files"] = hits[:10]
    # 첫 HTML에 GenRank 링크가 업종 60개 모두 있는지
    cgen_keys = {k for _, k in cgen}
    report["checks"]["cgen_unique_keys"] = len(cgen_keys)
    return cgen_keys


# ── 지연 가능한 정적 서버 ────────────────────────────────────────
class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        d = DELAY.get(p)
        if d:
            time.sleep(d)
        try:
            return super().do_GET()
        except (BrokenPipeError, ConnectionResetError):
            return None


def free_port(p):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("127.0.0.1", p)); return True
    except OSError:
        return False
    finally:
        s.close()


PORT = 8790
for p in range(PORT, PORT + 60):
    if free_port(p):
        PORT = p; break
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Handler, directory=str(APP)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{PORT}"
static_checks()

OVERFLOW_JS = """() => {
  const vw = document.documentElement.clientWidth;
  const bad = [];
  document.querySelectorAll('body *').forEach(el => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    if (r.right > vw + 1.5 || r.left < -1.5) {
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

PRIMARY_SEL = ('button, input[type="search"], .chip, .fbtn, .qf-results a, .nav a, .ent h3 a, .ent .elinks a, '
               '.story .links a, .catrow .cname, .catrow .cgen, .foot-links a, .ics a, .crumb a, '
               'aside .box a, .callout .call-go a')
TOUCH_JS = """(sel) => {
  const out = [];
  document.querySelectorAll(sel).forEach(el => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    if (r.height < 43.5 || r.width < 43.5) out.push((el.tagName + '.' + (el.className || '') + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) + ' ' + (el.textContent || '').trim().slice(0, 18)));
  });
  return out.slice(0, 20);
}"""
ALL_LINKS_JS = """() => {
  let n = 0, small = 0; const ex = [];
  document.querySelectorAll('a').forEach(el => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    n++;
    if (r.height < 43.5) { small++; if (ex.length < 8) ex.push((el.textContent || '').trim().slice(0, 18) + ' ' + Math.round(r.height)); }
  });
  return {all: n, under44: small, examples: ex};
}"""

errors = report["errors"]
expected_errors = []
EXPECTED_PREFIX = ("err:", "failidx:")  # 일부러 차단한 요청의 콘솔 오류는 검증 대상에서 분리


def attach(pg, prefix=""):
    sink = expected_errors if prefix.startswith(EXPECTED_PREFIX) else errors
    pg.on("console", lambda m: sink.append(f"{prefix}console:{m.type}:{m.text}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: sink.append(f"{prefix}pageerror:{e}"))


try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LD})

        # ── 데스크톱 1280 ──────────────────────────────────────
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
        pg = ctx.new_page(); attach(pg, "d:")

        def ready(page):
            page.wait_for_load_state("networkidle")
            page.evaluate("document.fonts.ready.then(()=>true)")
            time.sleep(0.25)

        pg.goto(base + "/index.html"); ready(pg)
        pg.wait_for_function("document.querySelector('#qfstatus').textContent.indexOf('검색 준비됨')>-1", timeout=6000)
        report["checks"]["qfstatus_ready"] = pg.inner_text("#qfstatus")
        report["checks"]["datastatus"] = pg.inner_text("#quickfind [data-fetchstatus]")
        report["pages"]["d_home"] = pg.evaluate(OVERFLOW_JS)
        pg.screenshot(path=str(OUT / "v3_d1280_01_홈_첫화면.png"))
        pg.screenshot(path=str(OUT / "v3_d1280_02_홈_전체.png"), full_page=True)

        # 검색 동작
        pg.fill("#catsearch", "캠핑"); time.sleep(0.25)
        r_camp = pg.evaluate("Array.from(document.querySelectorAll('#qfresults a')).map(a=>a.textContent)")
        report["checks"]["search_캠핑"] = {"results": r_camp[:6], "count": len(r_camp), "catcount": pg.inner_text("#catcount")}
        pg.screenshot(path=str(OUT / "v3_d1280_03_검색_캠핑.png"))

        pg.fill("#catsearch", "여월농업공원"); time.sleep(0.25)
        r_ent = pg.evaluate("Array.from(document.querySelectorAll('#qfresults a')).map(a=>[a.getAttribute('href'),a.textContent])")
        report["checks"]["search_여월농업공원"] = {"count": len(r_ent), "first": r_ent[:3], "status": pg.inner_text("#qfstatus")}
        pg.screenshot(path=str(OUT / "v3_d1280_04_검색_여월농업공원.png"))

        pg.fill("#catsearch", "소아과"); time.sleep(0.2)
        r_ped = pg.evaluate("Array.from(document.querySelectorAll('#qfresults a')).map(a=>a.getAttribute('href'))")
        report["checks"]["search_소아과"] = {"count": len(r_ped), "hrefs": r_ped[:4]}

        pg.fill("#catsearch", "없는낱말zzz"); time.sleep(0.25)
        report["checks"]["search_빈결과"] = pg.inner_text("#qfstatus")
        pg.click("#qfclear"); time.sleep(0.2)
        report["checks"]["search_지우기"] = {"catcount": pg.inner_text("#catcount"),
                                              "results_hidden": pg.evaluate("document.getElementById('qfresults').hidden")}

        # 업종 목차 — GenRank 링크·검색 필터 화면
        pg.evaluate("document.querySelector('#fields').scrollIntoView()"); time.sleep(0.3)
        pg.screenshot(path=str(OUT / "v3_d1280_05_업종목차_GenRank링크.png"))
        report["checks"]["cgen_visible_text"] = pg.evaluate("document.querySelector('#fields .cgen').textContent")
        report["checks"]["cgen_href"] = pg.evaluate("document.querySelector('#fields .cgen').href")

        # 업종 페이지 · 필터 · 빈 결과 안내
        pg.goto(base + "/c/places-campsites/index.html"); ready(pg)
        report["pages"]["d_camp"] = pg.evaluate(OVERFLOW_JS)
        pg.click('[data-filter="danger"]'); time.sleep(0.2)
        report["checks"]["camp_filter_danger"] = {"visible": pg.evaluate("Array.from(document.querySelectorAll('.ent')).filter(e=>!e.classList.contains('is-hidden')).length"),
                                                  "fcount": pg.inner_text("[data-fcount]")}
        pg.screenshot(path=str(OUT / "v3_d1280_06_업종_캠핑장_종료의심필터.png"))
        pg.click('[data-filter="all"]')

        pg.goto(base + "/c/services-health-dental/index.html"); ready(pg)
        report["pages"]["d_dental"] = pg.evaluate(OVERFLOW_JS)
        pg.click('[data-filter="danger"]'); time.sleep(0.2)
        report["checks"]["dental_filter_danger"] = {"visible": pg.evaluate("Array.from(document.querySelectorAll('.ent')).filter(e=>!e.classList.contains('is-hidden')).length"),
                                                     "fcount": pg.inner_text("[data-fcount]")}
        pg.click('[data-filter="all"]')

        pg.goto(base + "/e/여월농업공원-캠핑장-gg-bucheon/index.html"); ready(pg)
        report["pages"]["d_ecamp"] = pg.evaluate(OVERFLOW_JS)
        pg.goto(base + "/about/index.html"); ready(pg)
        report["pages"]["d_about"] = pg.evaluate(OVERFLOW_JS)
        report["checks"]["about_has_sec7"] = "7. 첫 화면·검색·GenRank.com 업종 링크·로딩 안내" in pg.inner_text("main")
        pg.evaluate("Array.from(document.querySelectorAll('h2')).find(h=>h.textContent.indexOf('7.')===0).scrollIntoView()"); time.sleep(0.3)
        pg.screenshot(path=str(OUT / "v3_d1280_07_검증규칙_7절.png"))
        pg.goto(base + "/runs/index.html"); ready(pg)
        report["pages"]["d_runs"] = pg.evaluate(OVERFLOW_JS)
        pg.goto(base + "/q/places-campsites--gg-bucheon/index.html"); ready(pg)
        report["pages"]["d_q"] = pg.evaluate(OVERFLOW_JS)
        ctx.close()

        # ── 로딩·느린 응답·실패 안내 (별도 컨텍스트) ─────────────
        # (a) 자료 상태 파일 차단 → 대체 안내
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page(); attach(pg, "err:")
        pg.route("**/data/fetch_status.json", lambda route: route.abort())
        pg.goto(base + "/index.html"); time.sleep(0.8)
        report["checks"]["datastatus_fail"] = pg.inner_text("#quickfind [data-fetchstatus]")
        pg.screenshot(path=str(OUT / "v3_d1280_08_안내_자료상태_실패.png"))
        ctx.close()

        # (b) 자료 상태 ok:false → ⚠ 배너 문구
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page(); attach(pg, "false:")
        pg.route("**/data/fetch_status.json", lambda route: route.fulfill(status=200, content_type="application/json",
                 body=json.dumps({"ok": False, "week_start": "2026-12-20", "error": "HTTP 503"})))
        pg.goto(base + "/index.html"); time.sleep(0.8)
        report["checks"]["datastatus_okfalse"] = pg.inner_text("#quickfind [data-fetchstatus]")
        ctx.close()

        # (c) 자료 상태 지연 5.5초 → 4초에 느린 응답 안내, 도착하면 정상
        DELAY["/data/fetch_status.json"] = 5.5
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page(); attach(pg, "slow:")
        pg.goto(base + "/index.html", wait_until="domcontentloaded")
        pg.wait_for_function("document.querySelector('#quickfind [data-fetchstatus]').textContent.indexOf('느립니다')>-1", timeout=7000)
        report["checks"]["datastatus_slow"] = pg.inner_text("#quickfind [data-fetchstatus]")
        pg.screenshot(path=str(OUT / "v3_d1280_09_안내_자료상태_느린응답.png"))
        pg.wait_for_function("document.querySelector('#quickfind [data-fetchstatus]').textContent.indexOf('자료 상태 정상')>-1", timeout=8000)
        report["checks"]["datastatus_after_slow"] = pg.inner_text("#quickfind [data-fetchstatus]")
        DELAY.clear(); ctx.close()

        # (d) 검색 색인 지연 3초 → 불러오는 중 → 느립니다 → 준비됨
        DELAY["/assets/search-index.json"] = 3.0
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page(); attach(pg, "slowidx:")
        pg.goto(base + "/index.html", wait_until="domcontentloaded")
        report["checks"]["qstatus_loading"] = pg.inner_text("#qfstatus")
        pg.wait_for_function("document.querySelector('#qfstatus').textContent.indexOf('느립니다')>-1", timeout=4000)
        report["checks"]["qstatus_slow"] = pg.inner_text("#qfstatus")
        pg.fill("#catsearch", "캠핑"); time.sleep(0.15)
        report["checks"]["qstatus_slow_with_query"] = pg.inner_text("#qfstatus")
        pg.screenshot(path=str(OUT / "v3_d1280_10_안내_색인_느린응답.png"))
        pg.wait_for_function("document.querySelector('#qfstatus').textContent.indexOf('불러오는 중')<0 && document.querySelectorAll('#qfresults a').length>1", timeout=6000)
        report["checks"]["qstatus_after_slow"] = pg.inner_text("#qfstatus")
        DELAY.clear(); ctx.close()

        # (e) 검색 색인 실패 → 업종 필터는 계속 동작
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page(); attach(pg, "failidx:")
        pg.route("**/assets/search-index.json", lambda route: route.abort())
        pg.goto(base + "/index.html"); time.sleep(0.8)
        report["checks"]["qstatus_fail"] = pg.inner_text("#qfstatus")
        pg.fill("#catsearch", "캠핑"); time.sleep(0.25)
        report["checks"]["qstatus_fail_query"] = {"status": pg.inner_text("#qfstatus"),
                                                   "results": pg.evaluate("Array.from(document.querySelectorAll('#qfresults a')).map(a=>a.textContent)")}
        pg.screenshot(path=str(OUT / "v3_d1280_11_안내_색인_실패.png"))
        ctx.close()

        # ── 모바일 360 / 390 / 414 ────────────────────────────
        for w in (360, 390, 414):
            ctx = b.new_context(viewport={"width": w, "height": 800}, device_scale_factor=2, is_mobile=True, has_touch=True)
            pg = ctx.new_page(); attach(pg, f"m{w}:")
            key = f"m{w}"
            rep = {"overflow": {}, "touch_primary": {}, "links": {}}

            pg.goto(base + "/index.html"); pg.wait_for_load_state("networkidle")
            pg.wait_for_function("document.querySelector('#qfstatus').textContent.indexOf('검색 준비됨')>-1", timeout=6000)
            time.sleep(0.2)
            rep["overflow"]["home"] = pg.evaluate(OVERFLOW_JS)
            rep["touch_primary"]["home"] = pg.evaluate(TOUCH_JS, PRIMARY_SEL)
            rep["links"]["home"] = pg.evaluate(ALL_LINKS_JS)
            pg.screenshot(path=str(OUT / f"v3_{key}_01_홈_첫화면.png"))
            if w == 390:
                pg.screenshot(path=str(OUT / f"v3_{key}_02_홈_전체.png"), full_page=True)
                pg.fill("#catsearch", "캠핑"); time.sleep(0.25)
                rep["search_camp"] = pg.evaluate("Array.from(document.querySelectorAll('#qfresults a')).map(a=>a.textContent)")
                rep["touch_primary"]["home_search"] = pg.evaluate(TOUCH_JS, PRIMARY_SEL)
                pg.screenshot(path=str(OUT / f"v3_{key}_03_검색_캠핑.png"))
                pg.click("#qfclear")

            pg.goto(base + "/c/places-campsites/index.html"); pg.wait_for_load_state("networkidle"); time.sleep(0.2)
            rep["overflow"]["camp"] = pg.evaluate(OVERFLOW_JS)
            rep["touch_primary"]["camp"] = pg.evaluate(TOUCH_JS, PRIMARY_SEL)
            rep["links"]["camp"] = pg.evaluate(ALL_LINKS_JS)
            pg.screenshot(path=str(OUT / f"v3_{key}_04_업종_캠핑장.png"))
            if w == 390:
                pg.screenshot(path=str(OUT / f"v3_{key}_05_업종_캠핑장_전체.png"), full_page=True)

            pg.goto(base + "/e/여월농업공원-캠핑장-gg-bucheon/index.html"); pg.wait_for_load_state("networkidle"); time.sleep(0.2)
            rep["overflow"]["ecamp"] = pg.evaluate(OVERFLOW_JS)
            rep["touch_primary"]["ecamp"] = pg.evaluate(TOUCH_JS, PRIMARY_SEL)
            rep["links"]["ecamp"] = pg.evaluate(ALL_LINKS_JS)
            pg.screenshot(path=str(OUT / f"v3_{key}_06_검증카드.png"))
            if w == 390:
                pg.screenshot(path=str(OUT / f"v3_{key}_07_검증카드_전체.png"), full_page=True)

            for name, path in (("dental", "/c/services-health-dental/index.html"), ("about", "/about/index.html"),
                               ("runs", "/runs/index.html"), ("q", "/q/places-campsites--gg-bucheon/index.html"),
                               ("hair", "/c/services-beauty-hair/index.html")):
                pg.goto(base + path); pg.wait_for_load_state("networkidle"); time.sleep(0.15)
                rep["overflow"][name] = pg.evaluate(OVERFLOW_JS)
                rep["touch_primary"][name] = pg.evaluate(TOUCH_JS, PRIMARY_SEL)
                rep["links"][name] = pg.evaluate(ALL_LINKS_JS)
            report["mobile"][key] = rep
            ctx.close()

        b.close()
finally:
    srv.shutdown()

report["checks"]["broken_examples"] = BROKEN
report["expected_errors"] = expected_errors
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

ov = sum(len(v.get("bad", [])) for v in report["pages"].values() if isinstance(v, dict))
mov = sum(len(v["overflow"][k].get("bad", [])) for v in report["mobile"].values() for k in v["overflow"])
tp = sum(len(lst) for v in report["mobile"].values() for lst in v["touch_primary"].values())
print("desktop overflow:", ov, "| mobile overflow:", mov, "| mobile touch<44:", tp, "| errors:", errors if errors else "none")
print("expected errors (simulated failures):", len(expected_errors))
print("checks:", json.dumps(report.get("checks", {}), ensure_ascii=False)[:1500])
for v in report["mobile"].values():
    for name, lst in v["touch_primary"].items():
        if lst:
            print("  TOUCH", name, lst[:6])
for k, v in report["pages"].items():
    if isinstance(v, dict) and v.get("bad"):
        print("  DESKTOP OVERFLOW", k, v["bad"][:4])
for k, v in report["mobile"].items():
    for name, o in v["overflow"].items():
        if o.get("bad"):
            print("  MOBILE OVERFLOW", k, name, o["bad"][:4])
