#!/usr/bin/env python3
"""GenRank.com API v2 호출·주간 갱신 스크립트 — 「AI 추천 검증실 · 부천」의 유일한 API 호출 코드.

이 파일이 GenRank.com API v2 (https://www.genrank.com/api/v2) 에 GET 요청을 보내
응답을 data/ 에 저장합니다. 화면(scripts/build_v2.py)은 data/ 캐시만 읽습니다.
API 키는 환경변수 GENRANK_API_KEY 로만 읽고 저장소·화면 어디에도 쓰지 않습니다.

쓰는 경로 (전부 GET, language=ko, region_id=gg-bucheon):
  /regions                                   지역 목록(부천 gg-bucheon)
  /categories/{key}/questions                업종 질문
  /questions/{slug}/results                  이번 주 AI 6곳 원문 답변·cells_4w·인용 출처
  /questions/{slug}/history?weeks=6          6주 주별 호명
  /models                                    가중 패널 6곳
  /runs?scope=regional&weeks=2               측정 판(week_start·completed) 확인

실행:
  python3 genrank_fetch.py status                 # 마지막 완료 판·한도 확인 (API 1회)
  python3 genrank_fetch.py update [--force]       # /runs 로 새 판 확인 → 새 판이면 60개 업종 다시 받기 → 재빌드
  python3 genrank_fetch.py questions <key> [key…]
  python3 genrank_fetch.py results <slug> [slug…]
  python3 genrank_fetch.py history <slug> [slug…]
"""
import datetime
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

BASE = "https://www.genrank.com/api/v2"
ROOT = pathlib.Path(__file__).resolve().parent
DATA = ROOT / "data"
REGION_ID = "gg-bucheon"
LANG = "ko"
STATUS_FILE = DATA / "fetch_status.json"
ENDPOINTS = [
    "/regions?language=ko",
    "/categories/{key}/questions?language=ko&region_id=gg-bucheon",
    "/questions/{slug}/results?language=ko&region_id=gg-bucheon",
    "/questions/{slug}/history?language=ko&region_id=gg-bucheon&weeks=6",
    "/models?language=ko&scope=regional",
    "/runs?language=ko&scope=regional&weeks=2",
]


def now_iso():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def get(path, params):
    """GET <BASE><path>?<params> with Bearer GENRANK_API_KEY. 429/503 는 Retry-After 만큼 기다려 재시도."""
    qs = urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    url = f"{BASE}{path}?{qs}"
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + os.environ["GENRANK_API_KEY"],
        "Accept": "application/json",
        "User-Agent": "ai-verify-bucheon/2.0 (GenRank contest dev track; weekly cache script)",
    })
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                body = json.loads(r.read().decode("utf-8"))
                return body, {k.lower(): v for k, v in r.headers.items()}
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After") or 30)
                print(f"429 rate limited — wait {wait}s", file=sys.stderr)
                time.sleep(wait + 1)
                continue
            if e.code in (500, 502, 503, 504):
                wait = int(e.headers.get("Retry-After") or 5)
                print(f"{e.code} server error — wait {wait}s", file=sys.stderr)
                time.sleep(wait + 1)
                continue
            raise RuntimeError(f"GenRank API {e.code} {path}: {e.reason}")
        except urllib.error.URLError as e:
            print(f"network error ({e.reason}) — retry", file=sys.stderr)
            time.sleep(3)
    raise RuntimeError(f"GenRank API gave up after retries: {path}")


def save(rel, obj):
    p = DATA / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def load(rel, default=None):
    p = DATA / rel
    if not p.exists():
        return default
    return json.loads(p.read_text(encoding="utf-8"))


def write_status(ok, week_start=None, error=None, endpoints=None, quota=None):
    """data/fetch_status.json — 화면(scripts/build_v2.py)이 읽어, 실패 시 '마지막으로 받은 판' 안내 배너를 띄운다."""
    prev = load("fetch_status.json", {}) or {}
    st = {
        "ok": ok,
        "last_attempt": now_iso(),
        "week_start": week_start or prev.get("week_start"),
        "last_success": now_iso() if ok else prev.get("last_success"),
        "error": error,
        "endpoints": endpoints or ENDPOINTS,
        "quota_remaining": quota,
    }
    save("fetch_status.json", st)
    return st


def latest_run():
    """GET /runs — 지역 지수의 마지막 completed 판(week_start)을 돌려준다."""
    body, h = get("/runs", {"language": LANG, "scope": "regional", "weeks": 2})
    runs = [r for r in body.get("runs", []) if r.get("scope") == "regional" and r.get("status") == "completed"]
    runs.sort(key=lambda r: r.get("week_start", ""), reverse=True)
    return (runs[0] if runs else None), body, h


def local_week():
    r = load("runs_regional.json", {}) or {}
    runs = r.get("runs", [])
    runs = [x for x in runs if x.get("scope") == "regional" and x.get("status") == "completed"]
    runs.sort(key=lambda x: x.get("week_start", ""), reverse=True)
    return runs[0]["week_start"] if runs else None


def public_slugs():
    """data/results/*.json 에 있는 부천 공개 업종 슬러그 60개."""
    return sorted(p.stem for p in (DATA / "results").glob("*--gg-bucheon.json"))


def cmd_status():
    run, body, h = latest_run()
    lw = local_week()
    print("GenRank API v2:", BASE)
    print("마지막 완료 판(API):", run.get("week_start") if run else None, "| 로컬 data/:", lw)
    print("새 판 있음:", "예 → python3 genrank_fetch.py update" if run and run.get("week_start") != lw else "아니오 (최신)")
    print("남은 한도:", h.get("x-quota-remaining"), "/", h.get("x-quota-limit"), "· 분", h.get("x-ratelimit-remaining"))
    return 0


def cmd_update(force=False):
    """새 측정 판이 나왔으면 60개 업종을 다시 받아 data/를 갱신하고 사이트를 다시 빌드한다."""
    expect_key = "GENRANK_API_KEY" in os.environ
    if not expect_key:
        print("환경변수 GENRANK_API_KEY 가 없습니다 — vault 에서 주입한 셸에서 실행하세요.", file=sys.stderr)
        return 2
    failed, quota = [], None
    try:
        run, body, h = latest_run()
        quota = h.get("x-quota-remaining")
        if not run:
            raise RuntimeError("no completed regional run in /runs")
        week = run["week_start"]
        lw = local_week()
        if not force and lw == week:
            print(f"최신 판 {week} — 갱신 불필요 (강제 갱신: --force)")
            write_status(True, week_start=week, quota=quota)
            return 0
        print(f"새 판 {week} (로컬 {lw}) — 60개 업종 다시 받기")
        slugs = public_slugs()
        keys = [p.name.split("__")[0] for p in (DATA / "questions").glob("*__gg-bucheon.json")]
        last = [0.0]

        def pace(sec=1.2):
            if time.time() - last[0] < sec:
                time.sleep(sec - (time.time() - last[0]))
            last[0] = time.time()

        for k in keys:
            pace()
            try:
                q, _ = get(f"/categories/{k}/questions", {"language": LANG, "region_id": REGION_ID})
                save(f"questions/{k}__gg-bucheon.json", q)
            except Exception as e:  # 한 업종이 실패해도 나머지는 계속 받고 실패 목록에 남긴다
                failed.append(k)
                print("FAIL questions", k, e, file=sys.stderr)
        for s in slugs:
            pace()
            try:
                r, _ = get(f"/questions/{s}/results", {"language": LANG, "region_id": REGION_ID})
                save(f"results/{s}.json", r)
            except Exception as e:
                failed.append(s)
                print("FAIL results", s, e, file=sys.stderr)
        for p in sorted(DATA.glob("history_*.json")):
            s = p.stem[len("history_"):]
            pace()
            try:
                hs, _ = get(f"/questions/{s}/history", {"language": LANG, "region_id": REGION_ID, "weeks": 6})
                save(p.name, hs)
            except Exception as e:
                failed.append("history:" + s)
                print("FAIL history", s, e, file=sys.stderr)
        save("runs_regional.json", body)
        write_status(not failed, week_start=week, error=(";".join(failed) if failed else None), quota=quota)
        if failed:
            print(f"부분 실패 {len(failed)}건 — 이전 캐시는 건드리지 않았고 data/fetch_status.json 에 기록했습니다.")
            return 1
        print("API 갱신 완료 → 사이트 다시 빌드")
        import subprocess
        env = dict(os.environ, APP_DIR=str(ROOT / "docs"))
        subprocess.run([sys.executable, str(ROOT / "scripts" / "build_v2.py")], check=True, env=env)
        return 0
    except Exception as e:
        st = write_status(False, error=str(e), quota=quota)
        print("갱신 실패 — 마지막으로 받아 둔 data/ 를 그대로 씁니다:", e, file=sys.stderr)
        print("data/fetch_status.json:", json.dumps(st, ensure_ascii=False))
        return 1


def cmd_items(mode, items):
    if "GENRANK_API_KEY" not in os.environ:
        print("환경변수 GENRANK_API_KEY 가 없습니다.", file=sys.stderr)
        return 2
    last = [0.0]
    for k in items:
        if time.time() - last[0] < 6.5:
            time.sleep(6.5 - (time.time() - last[0]))
        last[0] = time.time()
        if mode == "questions":
            body, h = get(f"/categories/{k}/questions", {"language": LANG, "region_id": REGION_ID})
            save(f"questions/{k}__gg-bucheon.json", body)
            print(k, "->", len(body.get("questions", [])), "quota-left:", h.get("x-quota-remaining"))
        elif mode == "results":
            body, h = get(f"/questions/{k}/results", {"language": LANG, "region_id": REGION_ID})
            save(f"results/{k}.json", body)
            print(k, "->", [m.get("model_id") for m in body.get("models", [])], "quota-left:", h.get("x-quota-remaining"))
        elif mode == "history":
            body, h = get(f"/questions/{k}/history", {"language": LANG, "region_id": REGION_ID, "weeks": 6})
            save(f"history_{k}.json", body)
            print(k, "->", body.get("weeks"), "quota-left:", h.get("x-quota-remaining"))
    return 0


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print(__doc__)
        return 0
    mode = argv[0]
    if mode == "status":
        return cmd_status()
    if mode == "update":
        return cmd_update("--force" in argv[1:])
    if mode in ("questions", "results", "history"):
        return cmd_items(mode, argv[1:])
    print(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
