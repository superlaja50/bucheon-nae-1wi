#!/usr/bin/env python3
"""v4 사이트 로컬 검증·캡처 — 헤드리스 Playwright (브라우저 도구 미사용).

검사 항목
  1) 정적: GenRank 업종 링크 60 · 업종 링크 60 / 검색색인 v4(112KB) / visit.ics 734 / actdata 734쪽 / 깨진 링크 0 / API 키 0
  2) 홈 검색(즉시): 업종·대표 60곳은 색인 없이도 즉시, 색인 도착 후 확장
  3) Slow 3G: '느립니다' 경고 0회 · DCL 직후 검색 즉시 결과 · 색인 도착 후 자동 확장
  4) 실행 카드: 체크·결과 선택·메모 → localStorage 복원 → AI 주장과 비교 문구(일치/다름)
  5) .ics 다운로드(JS 동적 생성) + 정적 visit.ics · 질문 복사
  6) 업종 페이지: 내 확인 배지·요약
  7) 모바일 360/375/390/414 가로 넘침 0 · 터치 타깃 44px(버튼·체크박스 줄 포함)
  8) 대비 4.5:1 자동 점검(여러 페이지)
"""
import subprocess, time, sys, pathlib, os, socket, json, re, gzip, threading, urllib.parse, http.server, functools
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = pathlib.Path(os.environ.get("APP_DIR", str(ROOT / "docs")))
OUT = pathlib.Path(os.environ.get("QA_OUT", str(ROOT / "out" / "v4_스크린샷")))
OUT.mkdir(parents=True, exist_ok=True)
REPORT_PATH = pathlib.Path(os.environ.get("QA_REPORT", str(ROOT / "out" / "v4_검증" / "v4_검증.json")))
LD = "/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu"
DELAY = {}
GZ = {}
GZ_TYPES = (".html", ".css", ".js", ".json", ".svg", ".xml", ".txt", ".ics")
KEY_PATCH = "gr" + "k_"
report = {"checks": {}, "pages": {}, "errors": [], "mobile": {}, "contrast": {}, "notes": []}


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        d = DELAY.get(p)
        if d:
            time.sleep(d)
        fp = pathlib.Path(self.translate_path(self.path))
        if "gzip" in self.headers.get("Accept-Encoding", "") and fp.is_file() and fp.suffix.lower() in GZ_TYPES:
            if str(fp) not in GZ:
                GZ[str(fp)] = gzip.compress(fp.read_bytes(), 6)
            data = GZ[str(fp)]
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


def free_port(p):
    s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("127.0.0.1", p)); return True
    except OSError:
        return False
    finally:
        s.close()


PORT = 8830
for p in range(PORT, PORT + 80):
    if free_port(p):
        PORT = p; break
srv = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), functools.partial(Handler, directory=str(APP)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f"http://127.0.0.1:{PORT}"


# ── 정적 검사 ──────────────────────────────────────────────
def static_checks():
    home = (APP / "index.html").read_text(encoding="utf-8")
    cgen = re.findall(r'class="cgen" href="(https://www\.genrank\.com/ko-kr/c/([^/"]+)/r/gg-bucheon)"', home)
    report["checks"]["cgen_links"] = len(cgen)
    report["checks"]["cgen_distinct"] = len({u for u, _ in cgen})
    report["checks"]["quickfind_before_h1"] = home.find('id="quickfind"') < home.find("<h1>")
    report["checks"]["chips"] = home.count('class="chip"')
    report["checks"]["home_bytes"] = len(home.encode("utf-8"))
    report["checks"]["catrow_top_attrs"] = home.count("data-top-href=")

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
    report["checks"]["broken_examples"] = broken[:10]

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

    # v4: 색인·ics·actdata
    idx_path = APP / "assets" / "search-index.json"
    idx = json.loads(idx_path.read_text(encoding="utf-8"))
    n_ent = sum(len(g["e"]) for g in idx.get("g", []))
    report["checks"]["index"] = {"bytes": idx_path.stat().st_size, "gzip": len(gzip.compress(idx_path.read_bytes(), 6)),
                                 "v": idx.get("v"), "n": idx.get("n"), "groups": len(idx.get("g", [])), "entities": n_ent}
    ics_files = list(APP.rglob("visit.ics"))
    report["checks"]["visit_ics_files"] = len(ics_files)
    act_e = sum(1 for f in (APP / "e").glob("*/index.html") if 'data-act="entity"' in f.read_text(encoding="utf-8"))
    act_c = sum(1 for f in (APP / "c").glob("*/index.html") if 'data-act="category"' in f.read_text(encoding="utf-8"))
    report["checks"]["act_entity_pages"] = act_e
    report["checks"]["act_category_pages"] = act_c
    css = (APP / "assets" / "app.css").read_text(encoding="utf-8")
    report["checks"]["css_v4"] = {"reflow_560": "max-width:560px" in css, "reduced_motion": "prefers-reduced-motion" in css,
                                  "focus_visible": ":focus-visible" in css, "ink3_new": "--ink3:#6e675a" in css}
    js = (APP / "assets" / "app.js").read_text(encoding="utf-8")
    report["checks"]["js_no_slow_warning"] = ("색인 응답이 느립니다" not in js) and ("계속 기다리는 중" not in js)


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

TOUCH_JS = """(sel) => {
  const out = [];
  document.querySelectorAll(sel).forEach(el => {
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden') return;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    if (r.height < 43.5 || r.width < 43.5) out.push((el.tagName + '.' + (el.className || '') + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) + ' ' + (el.textContent || '').trim().slice(0, 22)));
  });
  return out.slice(0, 20);
}"""

TOUCH_SEL = 'a, button, .btn, .chip, .fbtn, .act-q, .act-r, input[type="search"]'

CONTRAST_JS = """() => {
  const parse = c => { const m = c.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(',').map(x => parseFloat(x)); return {r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1}; };
  const lum = ({r, g, b}) => { const f = v => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b); };
  const blend = (fg, bg) => ({ r: fg.r * fg.a + bg.r * (1 - fg.a), g: fg.g * fg.a + bg.g * (1 - fg.a), b: fg.b * fg.a + bg.b * (1 - fg.a), a: 1 });
  const bgOf = el => {
    let cur = el, bg = {r: 255, g: 255, b: 255, a: 1};
    const stack = [];
    while (cur && cur.nodeType === 1) { const c = parse(getComputedStyle(cur).backgroundColor); if (c && c.a > 0) stack.push(c); cur = cur.parentElement; }
    for (let i = stack.length - 1; i >= 0; i--) bg = blend(stack[i], bg);
    return bg;
  };
  const fails = []; let total = 0;
  document.querySelectorAll('body *').forEach(el => {
    let hasText = false;
    for (const n of el.childNodes) if (n.nodeType === 3 && n.textContent.trim().length > 0) { hasText = true; break; }
    if (!hasText) return;
    const cs = getComputedStyle(el);
    if (cs.display === 'none' || cs.visibility === 'hidden' || parseFloat(cs.opacity) === 0) return;
    const r = el.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    if (el.closest('.sr-only')) return;
    const fg = parse(cs.color); if (!fg) return;
    const bg = bgOf(el);
    const fgc = blend(fg, bg);
    const l1 = lum(fgc), l2 = lum(bg); const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    const fs = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight, 10) >= 700;
    const large = fs >= 24 || (fs >= 18.66 && bold);
    const need = large ? 3 : 4.5;
    total++;
    if (ratio + 0.02 < need) fails.push({tag: el.tagName, cls: String(el.className || '').slice(0, 30), text: (el.textContent || '').trim().slice(0, 26), ratio: Math.round(ratio * 100) / 100, need, color: cs.color, bg: `rgb(${Math.round(bg.r)},${Math.round(bg.g)},${Math.round(bg.b)})`, fs: Math.round(fs)});
  });
  return {total, fails: fails.slice(0, 25), nfail: fails.length};
}"""

errors = report["errors"]
expected_errors = []
EXPECTED_PREFIX = ("err:", "failidx:", "slowidx:", "nofetch:")


def attach(pg, prefix=""):
    sink = expected_errors if prefix.startswith(EXPECTED_PREFIX) else errors
    pg.on("console", lambda m: sink.append(f"{prefix}console:{m.type}:{m.text}") if m.type == "error" else None)
    pg.on("pageerror", lambda e: sink.append(f"{prefix}pageerror:{e}"))


def ready(page):
    page.wait_for_load_state("networkidle")
    page.evaluate("document.fonts.ready.then(()=>true)")
    time.sleep(0.2)


def unfold_ics(s):
    return s.replace("\r\n ", "").replace("\n ", "")


try:
    with sync_playwright() as pw:
        b = pw.chromium.launch(env={**os.environ, "LD_LIBRARY_PATH": LD})

        # ── 데스크톱 1280 ──────────────────────────────────────
        ctx = b.new_context(viewport={"width": 1280, "height": 900}, device_scale_factor=1)
        ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
        pg = ctx.new_page(); attach(pg, "d:")

        pg.goto(base + "/index.html"); ready(pg)
        pg.wait_for_function("document.querySelector('#qfstatus').textContent.indexOf('색인 준비됨')>-1", timeout=8000)
        report["checks"]["qfstatus_ready"] = pg.inner_text("#qfstatus")
        report["checks"]["datastatus"] = pg.inner_text("#quickfind [data-fetchstatus]")
        report["pages"]["d_home"] = pg.evaluate(OVERFLOW_JS)
        pg.screenshot(path=str(OUT / "v4_d1280_01_홈_첫화면.png"))
        pg.screenshot(path=str(OUT / "v4_d1280_02_홈_전체.png"), full_page=True)

        pg.fill("#catsearch", "캠핑"); time.sleep(0.25)
        r_camp = pg.evaluate("Array.from(document.querySelectorAll('#qfresults a')).map(a=>[a.getAttribute('href'),a.textContent])")
        report["checks"]["search_캠핑"] = {"count": len(r_camp), "first": r_camp[:4], "catcount": pg.inner_text("#catcount"), "status": pg.inner_text("#qfstatus")}
        pg.screenshot(path=str(OUT / "v4_d1280_03_검색_캠핑.png"))

        pg.fill("#catsearch", "여월농업공원"); time.sleep(0.2)
        report["checks"]["search_여월농업공원"] = pg.evaluate("Array.from(document.querySelectorAll('#qfresults a')).map(a=>[a.getAttribute('href'),a.textContent])")
        pg.fill("#catsearch", "소아과"); time.sleep(0.2)
        report["checks"]["search_소아과_count"] = pg.evaluate("document.querySelectorAll('#qfresults a').length")
        pg.fill("#catsearch", "없는낱말zzz"); time.sleep(0.2)
        report["checks"]["search_빈결과"] = pg.inner_text("#qfstatus")
        pg.click("#qfclear"); time.sleep(0.15)
        report["checks"]["search_지우기"] = {"catcount": pg.inner_text("#catcount"), "results_hidden": pg.evaluate("document.getElementById('qfresults').hidden")}

        # 업종 페이지
        pg.goto(base + "/c/places-campsites/index.html"); ready(pg)
        report["pages"]["d_camp"] = pg.evaluate(OVERFLOW_JS)
        report["checks"]["camp_act_now"] = pg.inner_text("[data-act-now]")
        report["checks"]["camp_cat_summary_initial"] = pg.inner_text("[data-cat-summary]")
        pg.click('[data-filter="danger"]'); time.sleep(0.15)
        report["checks"]["camp_filter_danger"] = pg.evaluate("Array.from(document.querySelectorAll('.ent')).filter(e=>!e.classList.contains('is-hidden')).length")
        pg.click('[data-filter="all"]')
        report["pages"]["d_camp"] = pg.evaluate(OVERFLOW_JS)
        pg.screenshot(path=str(OUT / "v4_d1280_04_업종_실행스트립.png"))

        # 업체 검증 카드 — 실행 카드 흐름
        pg.goto(base + "/e/여월농업공원-캠핑장-gg-bucheon/index.html"); ready(pg)
        report["pages"]["d_ecamp"] = pg.evaluate(OVERFLOW_JS)
        report["checks"]["ecamp_act"] = {
            "now": pg.inner_text("[data-act-now]"),
            "verdict_init": pg.inner_text("[data-act-verdict]"),
            "q_boxes": pg.evaluate("document.querySelectorAll('.act [data-qc]').length"),
            "radios": pg.evaluate("document.querySelectorAll('input[name=actres]').length"),
        }
        pg.screenshot(path=str(OUT / "v4_d1280_05_업체_실행카드.png"))
        pg.check('[data-qc="0"]'); pg.check('[data-qc="2"]')
        pg.check('input[name="actres"][value="changed"]')
        pg.fill("[data-act-memo]", "12/28 10시 통화 — 폐장 확인, 이전 예정")
        time.sleep(0.5)
        report["checks"]["ecamp_verdict_after"] = pg.inner_text("[data-act-verdict]")
        report["checks"]["ecamp_saved_at"] = pg.inner_text("[data-act-saved]")
        report["checks"]["ecamp_storage"] = pg.evaluate("localStorage.getItem('grb.v4.check.여월농업공원-캠핑장-gg-bucheon')")
        # 복사 버튼
        pg.click("[data-act-copy]"); time.sleep(0.25)
        report["checks"]["copy_btn_text"] = pg.inner_text("[data-act-copy]")
        try:
            clip = pg.evaluate("navigator.clipboard.readText()")
        except Exception as e:
            clip = "ERR " + str(e)
        report["checks"]["copy_clip_has_questions"] = ("전화로 물어볼 것" in (clip or "")) and ("3)" in (clip or ""))
        # .ics 다운로드 (JS 동적)
        with pg.expect_download() as dl:
            pg.click("[data-act-ics]")
        d = dl.value
        ics = unfold_ics(open(d.path(), encoding="utf-8", newline="").read())
        report["checks"]["ics_download"] = {
            "filename": d.suggested_filename,
            "calendar": "BEGIN:VCALENDAR" in ics and "END:VCALENDAR" in ics,
            "summary": [l for l in ics.split("\r\n") if l.startswith("SUMMARY:")][:1],
            "dtstart": [l for l in ics.split("\r\n") if l.startswith("DTSTART:")][:1],
            "alarm": "BEGIN:VALARM" in ics,
            "q1": "지금(12월) 운영 중인가요?" in ics, "q2": "예약 방법과 이용 요금" in ics, "q3": "주차·화장실·샤워실" in ics,
            "url": "superlaja50.github.io/bucheon-nae-1wi/e/" in ics, "src": "GenRank.com 2026-12-20" in ics,
        }
        # 새로고침 후 복원
        pg.reload(); ready(pg)
        report["checks"]["persist_after_reload"] = {
            "qc0": pg.is_checked('[data-qc="0"]'), "qc2": pg.is_checked('[data-qc="2"]'),
            "radio_changed": pg.is_checked('input[name="actres"][value="changed"]'),
            "memo": pg.input_value("[data-act-memo]"),
            "verdict": pg.inner_text("[data-act-verdict]"),
        }
        # 정적 visit.ics
        resp = ctx.request.get(base + "/e/여월농업공원-캠핑장-gg-bucheon/visit.ics")
        static_ics = unfold_ics(resp.text())
        report["checks"]["static_ics_entity"] = {"status": resp.status, "calendar": "BEGIN:VCALENDAR" in static_ics,
                                                 "summary": [l for l in static_ics.split("\r\n") if l.startswith("SUMMARY:")][:1],
                                                 "dtstart": [l for l in static_ics.split("\r\n") if l.startswith("DTSTART:")][:1],
                                                 "three_q": all(x in static_ics for x in ("1)", "2)", "3)"))}

        # 상태 '안심' 업체에서 '휴무·종료·변경 확인' → AI와 다름
        pg.goto(base + "/c/places-campsites/index.html"); ready(pg)
        report["checks"]["camp_badge"] = pg.evaluate("Array.from(document.querySelectorAll('.mybadge')).map(b=>b.textContent)")
        report["checks"]["camp_summary"] = pg.inner_text("[data-cat-summary]")
        ok_href = pg.evaluate("(() => { const a = document.querySelector('article.ent[data-status=ok] h3 a'); return a ? a.getAttribute('href') : null; })()")
        report["checks"]["ok_entity_href"] = ok_href
        if ok_href:
            ok_url = urllib.parse.urljoin(base + "/c/places-campsites/index.html", ok_href)
            report["checks"]["ok_entity_url"] = ok_url
            pg.goto(ok_url); ready(pg)
            pg.check('input[name="actres"][value="changed"]'); time.sleep(0.3)
            report["checks"]["ok_entity_mismatch_verdict"] = pg.inner_text("[data-act-verdict]")
            report["checks"]["ok_entity_verdict_class"] = pg.get_attribute("[data-act-verdict]", "class")

        # 질문·측정주·검증규칙
        pg.goto(base + "/q/places-campsites--gg-bucheon/index.html"); ready(pg)
        report["pages"]["d_q"] = pg.evaluate(OVERFLOW_JS)
        pg.goto(base + "/runs/index.html"); ready(pg)
        report["pages"]["d_runs"] = pg.evaluate(OVERFLOW_JS)
        pg.goto(base + "/about/index.html"); ready(pg)
        report["pages"]["d_about"] = pg.evaluate(OVERFLOW_JS)
        report["checks"]["about_has_v4"] = "8. v4 — 목록을 ‘오늘 할 일’로" in pg.inner_text("main")

        # 데스크톱 대비 점검
        for name, path in (("home", "/index.html"), ("camp", "/c/places-campsites/index.html"),
                           ("ecamp", "/e/여월농업공원-캠핑장-gg-bucheon/index.html"),
                           ("q", "/q/places-campsites--gg-bucheon/index.html"), ("runs", "/runs/index.html"),
                           ("about", "/about/index.html")):
            pg.goto(base + path); ready(pg)
            report["contrast"][name] = pg.evaluate(CONTRAST_JS)
        ctx.close()

        # ── 즉시 검색: 색인 없이 ─────────────────────────────
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page(); attach(pg, "failidx:")
        pg.route("**/assets/search-index.json", lambda route: route.abort())
        pg.goto(base + "/index.html", wait_until="domcontentloaded")
        pg.fill("#catsearch", "캠핑"); time.sleep(0.15)
        report["checks"]["noindex_instant"] = pg.evaluate("Array.from(document.querySelectorAll('#qfresults a')).map(a=>[a.getAttribute('href'),a.textContent])")
        report["checks"]["noindex_status"] = pg.inner_text("#qfstatus")
        time.sleep(0.6)
        report["checks"]["noindex_fail_status"] = pg.inner_text("#qfstatus")
        pg.goto(base + "/index.html"); time.sleep(0.8)
        report["checks"]["fail_status_nofilter"] = pg.inner_text("#qfstatus")
        ctx.close()

        # ── Slow 3G: 경고 0 · 즉시 결과 · 자동 확장 ───────────
        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, device_scale_factor=2)
        pg = ctx.new_page(); attach(pg, "slowidx:")
        pg.add_init_script("""
          window.__qfLog = [];
          document.addEventListener('DOMContentLoaded', () => {
            const el = document.getElementById('qfstatus'); if (!el) return;
            const rec = () => window.__qfLog.push(el.textContent);
            rec(); new MutationObserver(rec).observe(el, {childList:true, characterData:true, subtree:true});
          });
        """)
        cdp = ctx.new_cdp_session(pg); cdp.send("Network.enable")
        cdp.send("Network.emulateNetworkConditions", {"offline": False, "latency": 400, "downloadThroughput": 400 * 1024 / 8, "uploadThroughput": 400 * 1024 / 8})
        t0 = time.time()
        pg.goto(base + "/index.html", wait_until="domcontentloaded")
        report["checks"]["slow3g_dcl_text"] = pg.inner_text("#qfstatus")
        pg.fill("#catsearch", "캠핑"); time.sleep(0.12)
        t_type = round(time.time() - t0, 2)
        report["checks"]["slow3g_instant_results"] = {"t": t_type,
            "rows": pg.evaluate("Array.from(document.querySelectorAll('#qfresults a')).map(a=>[a.getAttribute('href'),a.textContent])"),
            "status": pg.inner_text("#qfstatus")}
        pg.wait_for_function("document.querySelector('#qfstatus').textContent.indexOf('붙으면')<0 && document.querySelector('#qfstatus').textContent.indexOf('불러오지')<0 && document.querySelectorAll('#qfresults a').length>2", timeout=20000)
        report["checks"]["slow3g_after_index"] = {"t": round(time.time() - t0, 2), "status": pg.inner_text("#qfstatus"),
                                                   "count": pg.evaluate("document.querySelectorAll('#qfresults a').length")}
        log = pg.evaluate("window.__qfLog")
        report["checks"]["slow3g_status_log"] = log
        report["checks"]["slow3g_warning_seen"] = any(("느립니다" in s or "계속 기다리는 중" in s) for s in log)
        ctx.close()

        # ── 자료 상태 실패/지연 ────────────────────────────────
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page(); attach(pg, "nofetch:")
        pg.route("**/data/fetch_status.json", lambda route: route.abort())
        pg.goto(base + "/index.html"); time.sleep(0.8)
        report["checks"]["datastatus_fail"] = pg.inner_text("#quickfind [data-fetchstatus]")
        ctx.close()
        DELAY["/data/fetch_status.json"] = 9.0
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        pg = ctx.new_page(); attach(pg, "slowidx:")
        pg.goto(base + "/index.html", wait_until="domcontentloaded")
        pg.wait_for_function("document.querySelector('#quickfind [data-fetchstatus]').textContent.indexOf('늦어지고')>-1", timeout=11000)
        report["checks"]["datastatus_slow"] = pg.inner_text("#quickfind [data-fetchstatus]")
        DELAY.clear(); ctx.close()

        # ── 모바일 360 / 375 / 390 / 414 ──────────────────────
        for w in (360, 375, 390, 414):
            ctx = b.new_context(viewport={"width": w, "height": 800}, device_scale_factor=2, is_mobile=True, has_touch=True)
            ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=base)
            pg = ctx.new_page(); attach(pg, f"m{w}:")
            key = f"m{w}"
            rep = {"overflow": {}, "touch": {}}
            pg.goto(base + "/index.html"); pg.wait_for_load_state("networkidle")
            pg.wait_for_function("document.querySelector('#qfstatus').textContent.indexOf('색인 준비됨')>-1", timeout=8000)
            time.sleep(0.2)
            rep["overflow"]["home"] = pg.evaluate(OVERFLOW_JS)
            rep["touch"]["home"] = pg.evaluate(TOUCH_JS, TOUCH_SEL)
            pg.screenshot(path=str(OUT / f"v4_{key}_01_홈_첫화면.png"))
            if w == 390:
                pg.fill("#catsearch", "캠핑"); time.sleep(0.25)
                rep["search_camp_count"] = pg.evaluate("document.querySelectorAll('#qfresults a').length")
                rep["touch"]["home_search"] = pg.evaluate(TOUCH_JS, TOUCH_SEL)
                pg.screenshot(path=str(OUT / f"v4_{key}_02_검색_캠핑.png"))
                pg.click("#qfclear")
            pg.goto(base + "/c/places-campsites/index.html"); pg.wait_for_load_state("networkidle"); time.sleep(0.2)
            rep["overflow"]["camp"] = pg.evaluate(OVERFLOW_JS)
            rep["touch"]["camp"] = pg.evaluate(TOUCH_JS, TOUCH_SEL)
            pg.screenshot(path=str(OUT / f"v4_{key}_03_업종.png"), full_page=(w == 390))
            if w in (375, 390):
                pg.screenshot(path=str(OUT / f"v4_{key}_04_업종_실행스트립.png"))
            pg.goto(base + "/e/여월농업공원-캠핑장-gg-bucheon/index.html"); pg.wait_for_load_state("networkidle"); time.sleep(0.2)
            rep["overflow"]["ecamp"] = pg.evaluate(OVERFLOW_JS)
            rep["touch"]["ecamp"] = pg.evaluate(TOUCH_JS, TOUCH_SEL)
            pg.screenshot(path=str(OUT / f"v4_{key}_05_업체_실행카드.png"))
            if w == 390:
                pg.check('input[name="actres"][value="changed"]'); pg.fill("[data-act-memo]", "12/28 10시 통화 — 폐장 확인"); time.sleep(0.4)
                pg.screenshot(path=str(OUT / f"v4_{key}_06_업체_실행카드_기록후.png"))
                pg.screenshot(path=str(OUT / f"v4_{key}_07_업체_전체.png"), full_page=True)
            for name, path in (("q", "/q/places-campsites--gg-bucheon/index.html"), ("runs", "/runs/index.html"),
                               ("about", "/about/index.html"), ("dental", "/c/services-health-dental/index.html")):
                pg.goto(base + path); pg.wait_for_load_state("networkidle"); time.sleep(0.15)
                rep["overflow"][name] = pg.evaluate(OVERFLOW_JS)
                rep["touch"][name] = pg.evaluate(TOUCH_JS, TOUCH_SEL)
            if w == 375:
                pg.goto(base + "/e/여월농업공원-캠핑장-gg-bucheon/index.html")
                pg.wait_for_load_state("networkidle"); time.sleep(0.15)
                pg.screenshot(path=str(OUT / "v4_375_05_업체_실행카드.png"))
                pg.goto(base + "/q/places-campsites--gg-bucheon/index.html")
                pg.wait_for_load_state("networkidle"); time.sleep(0.15)
                pg.screenshot(path=str(OUT / "v4_375_08_질문_표_카드리플로우.png"), full_page=True)
            report["mobile"][key] = rep
            ctx.close()

        b.close()
finally:
    srv.shutdown()

report["expected_errors"] = expected_errors
REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")

ov = sum(len(v.get("bad", [])) for v in report["pages"].values() if isinstance(v, dict))
mov = sum(len(v["overflow"][k].get("bad", [])) for v in report["mobile"].values() for k in v["overflow"])
tp = sum(len(lst) for v in report["mobile"].values() for lst in v["touch"].values())
cf = sum(v.get("nfail", 0) for v in report["contrast"].values())
print("desktop overflow:", ov, "| mobile overflow:", mov, "| touch<44:", tp, "| contrast fails:", cf,
      "| js errors:", errors if errors else "none")
print("expected errors (blocked routes):", len(expected_errors))
for k in ("index", "visit_ics_files", "act_entity_pages", "act_category_pages", "css_v4", "js_no_slow_warning",
          "slow3g_warning_seen", "slow3g_instant_results", "slow3g_after_index", "ecamp_verdict_after", "persist_after_reload",
          "ics_download", "camp_summary", "ok_entity_mismatch_verdict", "noindex_fail_status", "datastatus_fail"):
    print(" ", k, "=", json.dumps(report["checks"].get(k), ensure_ascii=False)[:300])
for k, v in report["contrast"].items():
    if v.get("nfail"):
        print("  CONTRAST", k, v["fails"][:8])
for k, v in report["mobile"].items():
    for name, lst in v["touch"].items():
        if lst:
            print("  TOUCH", k, name, lst[:6])
for k, v in report["pages"].items():
    if isinstance(v, dict) and v.get("bad"):
        print("  DESKTOP OVERFLOW", k, v["bad"][:4])
for k, v in report["mobile"].items():
    for name, o in v["overflow"].items():
        if o.get("bad"):
            print("  MOBILE OVERFLOW", k, name, o["bad"][:4])
