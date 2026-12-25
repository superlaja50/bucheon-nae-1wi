#!/usr/bin/env python3
"""GenRank API v2 에서 받아 data/에 저장한다. 키는 환경변수 GENRANK_API_KEY (금고) 사용."""
import json, os, sys, time, urllib.parse, urllib.request, pathlib

BASE = "https://www.genrank.com/api/v2"
DATA = pathlib.Path(__file__).resolve().parent.parent / "data"

def get(path, params):
    qs = urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    url = f"{BASE}{path}?{qs}"
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + os.environ["GENRANK_API_KEY"],
        "Accept": "application/json",
        "User-Agent": "genrank-dev-prototype/0.1 (local cache script)",
    })
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                body = json.loads(r.read().decode("utf-8"))
                headers = dict(r.headers)
                return body, headers
        except urllib.error.HTTPError as e:
            if e.code == 429:
                wait = int(e.headers.get("Retry-After") or 30)
                print(f"429 wait {wait}s", file=sys.stderr); time.sleep(wait + 1); continue
            if e.code in (500, 503):
                wait = int(e.headers.get("Retry-After") or 5)
                print(f"{e.code} wait {wait}s", file=sys.stderr); time.sleep(wait + 1); continue
            raise
    raise RuntimeError("gave up: " + url)

def save(rel, obj):
    p = DATA / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")

if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "questions":
        keys = sys.argv[2:]
        last = 0
        for k in keys:
            out = DATA / "questions" / f"{k}__gg-bucheon.json"
            if out.exists():
                print("skip", k); continue
            if time.time() - last < 6.5: time.sleep(6.5 - (time.time() - last))
            body, h = get(f"/categories/{k}/questions", {"language": "ko", "region_id": "gg-bucheon"})
            last = time.time()
            save(f"questions/{k}__gg-bucheon.json", body)
            qs = body.get("questions", [])
            print(k, "->", len(qs), [q["text"] for q in qs], "quota-left:", h.get("x-quota-remaining"))
    elif mode == "results":
        slugs = sys.argv[2:]
        last = 0
        for s in slugs:
            out = DATA / "results" / f"{s}.json"
            if out.exists():
                print("skip", s); continue
            params = {"language": "ko"}
            if s.endswith("--gg-bucheon"): params["region_id"] = "gg-bucheon"
            if time.time() - last < 6.5: time.sleep(6.5 - (time.time() - last))
            body, h = get(f"/questions/{s}/results", params)
            last = time.time()
            save(f"results/{s}.json", body)
            print(s, "->", [m["model_id"] for m in body.get("models", [])], "quota-left:", h.get("x-quota-remaining"))
