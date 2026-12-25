#!/usr/bin/env python3
"""GenRank.com API v2 캐시(data/) → 「부천 내 순위」 정적 사이트(app/) 빌드.

- API 응답은 data/ 에 저장해 둔 것을 읽는다 (빌드 중 API 호출 없음).
- 출력: app/index.html, app/c/<key>/index.html, app/e/<slug>/index.html, app/q/<slug>/index.html,
        app/about/index.html, app/assets/*, app/data/*.json, app/og/*.png, robots.txt, sitemap.xml, 404.html
"""
import json, re, math, shutil, html, textwrap, datetime, pathlib, sys, os

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
APP = pathlib.Path(os.environ.get("APP_DIR", str(ROOT / "app")))
if os.environ.get("FONTS_SRC"):
    FONTS_SRC = pathlib.Path(os.environ["FONTS_SRC"])
elif (ROOT / "fonts").exists():
    FONTS_SRC = ROOT / "fonts"
else:
    FONTS_SRC = ROOT.parent.parent / "2026-12" / "genrank-video" / "src" / "fonts"
SITE_URL = os.environ.get("SITE_URL", "https://superlaja50.github.io/bucheon-nae-1wi").rstrip("/")
SITE_NAME = "부천 내 순위"
REGION_SLUG = "gg-bucheon"

# ───────────────────────── 카테고리 설정 ─────────────────────────
# 표시 순서·그룹·전화로 물어볼 것·태그 설명
CATS = [
    ("services-fitness-gyms", "운동", [
        "여성 전용인가요? 남성도 등록할 수 있나요?",
        "평일 저녁 몇 시까지 운영하나요? 주차는 되나요?",
        "체험권이나 일일권이 있나요?",
    ]),
    ("services-fitness-pt", "운동", [
        "여성 전용인가요? 성인 남성도 수업을 받을 수 있나요?",
        "체험 상담이 있나요? 1회 가격은 얼마인가요?",
        "담당 코치가 고정인가요?",
    ]),
    ("services-fitness-yoga", "운동", [
        "여성 전용 스튜디오인가요, 남녀 모두 가능한가요?",
        "초보·임산부 반이 있나요?",
        "주차와 예약 방법을 알려 주세요.",
    ]),
    ("services-fitness-martial-arts", "운동", [
        "초등 저학년 반이 있나요? 성인반도 있나요?",
        "학원 차량(셔틀)을 운행하나요?",
        "체험 수업이 있나요? 월 수강료는 얼마인가요?",
    ]),
    ("services-health-pediatrics", "건강", [
        "오늘·이번 주에 야간 진료를 하나요?",
        "일요일·공휴일에도 진료하나요?",
        "예방접종·영유아검진을 받을 수 있나요?",
    ]),
    ("services-health-dental", "건강", [
        "야간 진료·토요일 진료를 하나요?",
        "임플란트·교정 상담이 가능한가요?",
        "예약 없이 방문해도 되나요?",
    ]),
    ("services-health-orthopedics", "건강", [
        "일요일·토요일에도 진료하나요?",
        "야간 진료는 몇 시까지인가요?",
        "도수치료·주사 비용은 얼마인가요?",
    ]),
    ("services-health-oriental", "건강", [
        "일요일·토요일에도 진료하나요?",
        "야간 진료를 하나요? 주차는 되나요?",
        "첩약·추나 진료도 보나요?",
    ]),
    ("services-education-art", "배움", [
        "초등 저학년 반이 있나요? 성인 수업도 있나요?",
        "한 달 수강료와 재료비는 얼마인가요?",
        "체험 수업이 있나요? 차량 운행을 하나요?",
    ]),
    ("services-education-math", "배움", [
        "초등·중등·고등 어느 학년을 받나요?",
        "학원 차량(셔틀)이 있나요?",
        "한 달 수강료와 상담 예약 방법을 알려 주세요.",
    ]),
    ("services-education-english", "배움", [
        "초등 반이 있나요? 성인 반도 있나요?",
        "학원 차량(셔틀)이 있나요?",
        "한 달 수강료는 얼마인가요?",
    ]),
    ("services-beauty-hair", "생활", [
        "예약 없이 갈 수 있나요?",
        "주차가 되나요?",
        "남성 커트도 하나요?",
    ]),
    ("places-cafes", "생활", [
        "주차가 되나요?",
        "예약을 받나요?",
        "영업시간과 정기 휴무가 언제인가요?",
    ]),
    ("places-campsites", "생활", [
        "지금(12월) 운영 중인가요? 겨울 휴무가 있나요?",
        "예약 방법과 이용 요금을 알려 주세요.",
        "주차·화장실·샤워실이 있나요?",
    ]),
]

PROFILES = [
    ("adult_m", "나 · 성인 남", "남"),
    ("adult_f", "나 · 성인 여", "여"),
    ("kid", "아이 · 초등", "아이"),
    ("toddler", "아이 · 유아", "아이"),
]

MODEL_SHORT = {
    "serpapi/naver-ai-overview": "네이버 브리핑",
    "openai/gpt-6-luna": "GPT",
    "anthropic/claude-haiku-5.5": "클로드",
    "serpapi/google-ai-overview": "구글 AI",
    "google/gemini-3.5-flash-lite": "제미나이",
    "serpapi/naver-ai-mode": "네이버 AI탭",
}
MODEL_CODE = {
    "serpapi/naver-ai-overview": "브",
    "openai/gpt-6-luna": "G",
    "anthropic/claude-haiku-5.5": "클",
    "serpapi/google-ai-overview": "구",
    "google/gemini-3.5-flash-lite": "제",
    "serpapi/naver-ai-mode": "탭",
}

# 조건(플래그) 규칙 — AI 답변 '문장' 안에 그 업체 이름과 함께 나온 것만 쓴다.
FLAGS = [
    ("women_only", "여성 전용",
     r"(여성\s*회원\s*(전용|만)|여성\s*회원들만|여성만\s*이용|여성\s*전문(?!\s*의료)|여성\s*전용\s*(헬스장|헬스|피트니스|센터|스튜디오|미용실|샵)|여성\s*전용(이에요|입니다|예요|으로)|여성\s*전용\s*센터|여성\s*전용\s*피트니스)",
     r"여성\s*전용\s*레이디존|여성\s*전용\s*존|여성\s*전용\s*구역"),
    ("men_only", "남성 전용", r"남성\s*(전용|회원만)", None),
    ("night", "야간 진료·운영", r"야간\s*(진료|운영|에도)|야간진료|밤\s*1[01]시|평일\s*(야간|저녁\s*진료)|저녁\s*진료|달빛어린이", None),
    ("sunday", "일요일", r"일요일\s*(진료|에도|오전|09|9시|~)|일요일에도|주말\s*[·/]?\s*공휴일|토\s*[·/]?\s*일|연중무휴|365일", None),
    ("saturday", "토요일", r"토요일\s*(진료|오전|09|점심|08|10|~)|토요일에도|토\s*09|토\s*10", None),
    ("parking", "주차", r"주차\s*(가능|무료|편|장|2시간|불가|어려|는\s*되|를\s*할)|무료\s*주차|지하\s*주차|발렛|주차장", None),
    ("reservation", "예약", r"예약\s*(을\s*받|제|가능|지원|으로\s*상담|이\s*필요|을\s*통해|없이)|네이버\s*예약|일반\s*예약", None),
    ("shuttle", "차량·셔틀", r"셔틀|차량\s*(운행|지원|이\s*있|을\s*운행)|학원\s*차|학원차", None),
    ("trial", "체험 수업", r"체험\s*(수업|가능|을\s*해|해\s*보|권)|무료\s*체험|1회\s*체험", None),
    ("kids", "유아·초등 대상", r"유치부|유아\s*(반|부|전용|놀이방|체육)|미취학|초등부|초등\s*(반|저학년|고학년|학생|대상)|초·중·고|초중고|초등\s*저학년", None),
    ("adult", "성인반", r"성인\s*(반|부|수업|대상|수련|도)|성인도", None),
    ("closure", "휴무·종료 언급", r"운영\s*(이\s*)?종료|종료\s*(되었|됐|된)|폐업|동절기[^.\n]{0,20}휴무|임시\s*휴관|운영을\s*종료", None),
]
FLAG_LABEL = {k: v for k, v, _, _ in FLAGS}

# ───────────────────────── 유틸 ─────────────────────────
def load(p):
    return json.loads(pathlib.Path(p).read_text(encoding="utf-8"))

MD_LINK = re.compile(r"\[([^\]]*)\]\((?:[^)]*)\)")
MD_BOLD = re.compile(r"\*\*|__|`")
def clean_md(s):
    s = MD_LINK.sub(r"\1", s)
    s = MD_BOLD.sub("", s)
    s = re.sub(r"\[[0-9,\s]+\]", "", s)
    s = re.sub(r"^\s*(?:[-*•+]|\d+[.)]|#+)\s*", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    return s

def split_sentences(text):
    text = MD_LINK.sub(r"\1", text)
    parts = re.split(r"(?<=[.!?。])\s+|\n+|\s[|]\s", text)
    return [p for p in (clean_md(x) for x in parts) if p]

def shorten(s, n=150):
    s = s.strip()
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"

def esc(s):
    return html.escape(str(s), quote=True)

# ───────────────────────── 분석 ─────────────────────────
def analyze():
    regions = load(DATA / "regions.json")
    region = next(r for r in regions["regions"] if r["slug"] == REGION_SLUG)
    models = load(DATA / "models_regional.json")["models"]
    active = [m["model_id"] for m in models]
    runs = load(DATA / "runs_regional.json")["runs"]
    latest_run = max(runs, key=lambda r: r["week_start"])

    cats = []
    for key, group, phone_qs in CATS:
        qdoc = load(DATA / "questions" / f"{key}__gg-bucheon.json")
        q = qdoc["questions"][0]
        slug = q["slug"]
        res = load(DATA / "results" / f"{slug}.json")
        week_start = res["week_start"]
        win = {"from": res["cells_4w"]["from_week"], "to": res["cells_4w"]["to_week"]}
        names = {e["id"]: e for e in res["entities"]}

        # 최신 답변에서의 순위/목록
        latest = {}
        for m, r in zip(res["models"], res["responses"]):
            if m["model_id"] not in active:
                continue
            for e in r.get("entities", []):
                if e.get("role") == "answer" or e.get("rank"):
                    cur = latest.setdefault(e["id"], {})
                    cur[m["model_id"]] = e.get("rank")

        # cells_4w 집계 (활성 6곳만)
        agg = {}
        for c in res["cells_4w"]["cells"]:
            mid = c["model_id"]
            if mid not in active:
                continue
            a = agg.setdefault(c["entity_id"], {"per_model": {}})
            a.setdefault("mentions", 0); a.setdefault("trials", 0)
            a["mentions"] += c["mentions"]; a["trials"] += c["trials"]
            a["per_model"][mid] = {"mentions": c["mentions"], "trials": c["trials"], "mean_rank": c.get("mean_rank")}

        # 인용 출처
        src_domains = {}
        src_types = {}
        for m, r in zip(res["models"], res["responses"]):
            if m["model_id"] not in active:
                continue
            seen = set()
            for c in r.get("citations", []):
                d = c.get("domain") or ""
                if not d or d == "genrank.com":
                    continue
                if d in seen:
                    continue
                seen.add(d)
                t = c.get("type") or "other"
                if d not in src_domains:
                    src_domains[d] = {"domain": d, "type": t, "models": [], "count": 0, "example_title": (c.get("title") or "")[:80]}
                src_domains[d]["count"] += 1
                src_domains[d]["models"].append(MODEL_SHORT.get(m["model_id"], m["name"]))
                src_types[t] = src_types.get(t, 0) + 1
        sources = sorted(src_domains.values(), key=lambda x: (-x["count"], x["domain"]))[:10]

        # 조건 플래그 추출 (문장 단위, 그 문장에 그 업체 이름이 함께 있을 때만)
        flags = {}   # eid -> {flagkey: [ {model, quote} ]}
        unit_cover = set()
        ents_sorted = sorted(res["entities"], key=lambda e: -len(e["name"]))
        matcher = build_matchers(ents_sorted)
        name_by_id = {e["id"]: e["name"] for e in res["entities"]}

        def ents_in(sent):
            n = norm_kr(sent)
            return {eid for k, eid in matcher.items() if k in n}

        for m, r in zip(res["models"], res["responses"]):
            if m["model_id"] not in active:
                continue
            text = r.get("response_text") or ""
            for unit_ents, unit_text in iter_units(text, matcher):
                if len(unit_ents) == 1:
                    unit_cover |= unit_ents
                sents = split_sentences(unit_text)
                for sent in sents:
                    se = ents_in(sent)
                    if len(se) == 1:
                        targets = se
                    elif len(se) == 0 and len(unit_ents) == 1 and len(unit_text) <= 400:
                        targets = unit_ents
                    else:
                        continue
                    if GENERIC.search(sent) and not re.search(r"(진료합니다|운영합니다|진료한다|영업합니다|가능합니다|있습니다|입니다\s*$|오전|오후|\d{1,2}:\d{2}|까지)", sent):
                        continue
                    # 나열 문장("A이나 B")은 조건이 다른 곳에 붙을 수 있어 뺀다
                    eid = next(iter(targets))
                    fname = name_by_id[eid]
                    n_sent = norm_kr(sent)
                    n_name = norm_kr(fname)
                    pos = n_sent.find(n_name)
                    if pos >= 0 and LIST_AFTER.search(n_sent[pos + len(n_name): pos + len(n_name) + 4]):
                        continue
                    for fkey, label, pat, negex in FLAGS:
                        if re.search(pat, sent) and not (negex and re.search(negex, sent) and fkey == "women_only"):
                            if fkey in ("women_only", "men_only"):
                                # 문장에 다른 업체 이름이 함께 있으면 이 업체의 조건으로 보지 않는다
                                if len(se) > 1:
                                    continue
                                # '찾는다면/원한다면' 뒤 다른 브랜드가 나오는 요약 문장 방지
                                if re.search(r"원하면|원한다면|찾는다면", sent) and not re.search(re.escape(fname), sent) and "우먼" not in fname:
                                    continue
                            flags.setdefault(eid, {}).setdefault(fkey, [])
                            q1 = shorten(sent, 140)
                            existing = flags[eid][fkey]
                            if not any(x["model_id"] == m["model_id"] and x["quote"] == q1 for x in existing):
                                existing.append({"model_id": m["model_id"], "model": MODEL_SHORT.get(m["model_id"], m["name"]), "quote": q1})

        # 이름에 '우먼' → 여성 전용 근거(이름)
        for e in res["entities"]:
            if "우먼" in e["name"]:
                flags.setdefault(e["id"], {}).setdefault("women_only", [])

        entities = []
        for eid, a in agg.items():
            if a["mentions"] <= 0:
                continue
            e = names.get(eid)
            if not e:
                continue
            pm = a["per_model"]
            wr = [(pm[k]["mentions"], pm[k]["mean_rank"]) for k in pm if pm[k]["mentions"] > 0 and pm[k]["mean_rank"]]
            wmean = round(sum(m * r for m, r in wr) / sum(m for m, _ in wr), 2) if wr else None
            models_named = sum(1 for k in pm if pm[k]["mentions"] > 0)
            entities.append({
                "id": eid, "slug": e["slug"], "name": e["name"],
                "mentions": a["mentions"], "trials": a["trials"], "models_named": models_named,
                "mean_rank": wmean,
                "per_model": {k: {**pm[k], "latest_rank": latest.get(eid, {}).get(k)} for k in active},
                "flags": flags.get(eid, {}),
                "covered": eid in unit_cover,
            })
        entities.sort(key=lambda x: (-x["mentions"], x["mean_rank"] if x["mean_rank"] is not None else 99, -x["models_named"], x["name"]))
        for i, e in enumerate(entities, 1):
            e["order"] = i

        cats.append({
            "key": key, "name": qdoc["category"]["name_ko"], "group": group,
            "question": {"slug": slug, "text": q["text"], "score": q["rank"]["score"], "basis": q["rank"]["basis"],
                         "signals": q["signals"], "gate": q["gate"], "weeks_measured": q["weeks_measured"],
                         "first_measured_week": q["first_measured_week"]},
            "week_start": week_start, "window": win, "methodology": res["methodology_version"],
            "genrank_category_url": f"https://www.genrank.com/ko-kr/c/{key}/r/{REGION_SLUG}",
            "genrank_question_url": f"https://www.genrank.com/ko-kr/c/{key}/r/{REGION_SLUG}",
            "entities": entities, "sources": sources, "source_types": src_types,
            "phone_questions": phone_qs,
        })
    return {
        "region": {"name": region["name_ko"], "slug": region["slug"], "leaves": len(region["leaves"]),
                   "published": sum(1 for l in region["leaves"] if l["published"])},
        "week_start": latest_run["week_start"], "run": {k: latest_run[k] for k in ("week_start", "status", "questions_total", "questions_completed", "completed_at")},
        "models": [{"id": m["model_id"], "name": m["name"], "short": MODEL_SHORT.get(m["model_id"], m["name"]),
                    "code": MODEL_CODE.get(m["model_id"], m["name"]), "weight": m["weight"]} for m in models],
        "categories": cats,
    }


def norm_kr(s):
    return re.sub(r"[\s()\[\]·・&,\-]", "", s).lower()


def norm_kr_name(s):
    return re.sub(r"[\s()\[\]·・&,\-]", "", s).lower()


def build_matchers(ents_sorted):
    """업체 이름(+끝말을 뗀 변형) → id. 변형은 이 업종 안에서 유일할 때만 쓴다."""
    full = {norm_kr(e["name"]): e["id"] for e in ents_sorted}
    counts = {}
    variants = {}
    for e in ents_sorted:
        n = e["name"]
        cands = {n}
        for suf in ("의원", "병원", "학원", "스튜디오", "센터", "본원", "점", " 부천", " 부천점", " 부천본원"):
            if n.endswith(suf) and len(norm_kr(n[:-len(suf)])) >= 4:
                cands.add(n[:-len(suf)].strip())
        if " " in n:
            cands.add(n.split()[0])
        if "태권도" in n:
            cands.add(n.replace("태권도", "태권"))
        if "치과의원" in n:
            cands.add(n.replace("치과의원", "치과"))
        for c in cands:
            k = norm_kr(c)
            if len(k) < 4:
                continue
            if k not in counts:
                counts[k] = 0
                variants[k] = e["id"]
            counts[k] += 1
    out = {}
    for k, v in variants.items():
        if k in full or counts[k] == 1:
            out[k] = v
    return out


LIST_AFTER = re.compile(r"^(이나|나\s|·|,\s*등|등)")
GENERIC = re.compile(r"(여부|확인하시|확인하세요|확인해\s*보|알려주시면|알려주세요|문의하시|문의하세요|찾는다면\s*$|\[강조 표시|에 따라)")


def iter_units(text, matcher):
    """답변 원문을 '한 업체를 말하는 덩어리'로 나눈다. 반환: (entity id set, text)."""
    def find_ents(s):
        n = norm_kr(s)
        return {eid for k, eid in matcher.items() if k in n}

    lines = text.split("\n")
    if sum(1 for l in lines if l.strip().startswith("#")) >= 2:
        sections, cur = [], []
        for l in lines:
            if l.strip().startswith("#") and cur:
                sections.append(cur); cur = [l]
            else:
                cur.append(l)
        if cur: sections.append(cur)
    else:
        sections, cur = [], []
        for l in lines:
            if not l.strip():
                if cur: sections.append(cur); cur = []
            else:
                cur.append(l)
        if cur: sections.append(cur)

    for sec in sections:
        cur = None
        for l in sec:
            st = l.strip()
            if not st:
                continue
            e = find_ents(st)
            if st.startswith("|"):
                if cur: yield cur; cur = None
                if e: yield (e, st)
                continue
            is_item = bool(re.match(r"^(\s*[-*•+]|\s*\d+[.)]|\s*#{1,6})", l))
            if e:
                if cur is None:
                    cur = [set(e), st]
                elif is_item or (cur[0] - e):
                    yield (cur[0], cur[1]); cur = [set(e), st]
                else:
                    cur[0] |= e; cur[1] += "\n" + st
            else:
                if cur is None: cur = [set(), st]
                else: cur[1] += "\n" + st
        if cur: yield (cur[0], cur[1])


# ───────────────────────── HTML 조각 ─────────────────────────
def dots_html(ent, models):
    out = []
    for m in models:
        pm = ent["per_model"].get(m["id"], {})
        n = pm.get("mentions", 0); t = pm.get("trials", 0) or 4
        filled = "on" if n > 0 else "off"
        out.append(f'<span class="dot {filled}" title="{esc(m["short"])}: 4주 중 {n}번 언급 (답변 {t}번 중)"><i>{esc(m["code"])}</i></span>')
    return "".join(out)


def flag_chips(ent, maxq=1):
    """조건 배지 + 근거 문장 (JavaScript 없이도 읽히게 정적 HTML로)."""
    rows = []
    for fkey, qs in ent["flags"].items():
        label = FLAG_LABEL.get(fkey, fkey)
        nmodels = len({q["model"] for q in qs})
        if not qs:
            quote = "업체 이름에 ‘우먼’이 들어갑니다 (이름만으로 판단)."
            rows.append(f'<li class="flag flag-{fkey}"><b>{esc(label)}</b><span class="flag-note">이름 근거</span><p class="quote">{esc(quote)}</p></li>')
            continue
        qhtml = "".join(f'<p class="quote"><span class="q-by">{esc(q["model"])}</span> “{esc(q["quote"])}”</p>' for q in qs[:maxq])
        more = f'<span class="flag-note">AI {nmodels}곳이 말함</span>' if nmodels > 1 else '<span class="flag-note">AI 1곳이 말함</span>'
        rows.append(f'<li class="flag flag-{fkey}"><b>{esc(label)}</b>{more}{qhtml}</li>')
    return "".join(rows)


def verdict_static(ent, cat, profile="adult_m"):
    """기본 프로필(성인 남) 기준 정적 판정."""
    v = judge(ent, cat, profile)
    return f'<span class="verdict v-{v["code"]}">{esc(v["label"])}</span>'


def judge(ent, cat, profile):
    flags = ent["flags"]
    if profile in ("adult_m", "adult_f"):
        if profile == "adult_m" and "women_only" in flags:
            return {"code": "no", "label": "해당 없음", "reason": "여성 전용"}
        if profile == "adult_f" and "men_only" in flags:
            return {"code": "no", "label": "해당 없음", "reason": "남성 전용"}
        if cat["key"] == "services-health-pediatrics":
            return {"code": "no", "label": "해당 없음", "reason": "어린이 소아과 진료"}
    if "closure" in flags:
        return {"code": "warn", "label": "확인 필요", "reason": "AI가 휴무·종료를 말함"}
    return {"code": "ok", "label": "후보", "reason": ""}


def my_top(cat, profile):
    for e in cat["entities"]:
        if judge(e, cat, profile)["code"] != "no":
            return e
    return None


# ───────────────────────── 페이지 렌더 ─────────────────────────
CSS = r"""
@font-face{font-family:"Plex";src:url("../assets/fonts/IBMPlexSansKR-Regular.ttf") format("truetype");font-weight:400;font-display:swap}
@font-face{font-family:"Plex";src:url("../assets/fonts/IBMPlexSansKR-Medium.ttf") format("truetype");font-weight:500;font-display:swap}
@font-face{font-family:"Plex";src:url("../assets/fonts/IBMPlexSansKR-SemiBold.ttf") format("truetype");font-weight:600;font-display:swap}
@font-face{font-family:"Plex";src:url("../assets/fonts/IBMPlexSansKR-Bold.ttf") format("truetype");font-weight:700;font-display:swap}
@font-face{font-family:"Myeongjo";src:url("../assets/fonts/NanumMyeongjo-ExtraBold.ttf") format("truetype");font-weight:800;font-display:swap}
:root{
  --paper:#f2ede1; --sheet:#faf6ec; --ink:#1b1a17; --ink2:#57524a; --ink3:#7c766a;
  --line:#c8bfad; --line-soft:#ddd5c5; --seal:#ae372b; --pass:#2e5a43; --warn:#8a5a12; --mark:#e9dcbf;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font-family:"Plex",system-ui,sans-serif;font-size:16px;line-height:1.62;word-break:keep-all;overflow-wrap:anywhere}
a{color:inherit}
.sheet{max-width:1040px;margin:0 auto;padding:0 20px 72px}
header.top{display:flex;align-items:baseline;justify-content:space-between;gap:8px 16px;padding:20px 0 14px;border-bottom:2px solid var(--ink)}
.brand{font-family:"Myeongjo",serif;font-weight:800;font-size:22px;letter-spacing:-.01em;text-decoration:none;white-space:nowrap}
.brand small{font-family:"Plex";font-weight:500;font-size:12px;letter-spacing:.04em;color:var(--ink2);margin-left:10px}
nav.top{display:flex;flex-wrap:nowrap;gap:14px;white-space:nowrap}
nav.top a{font-size:13px;color:var(--ink2);text-decoration:none;border-bottom:1px solid var(--line);white-space:nowrap}
nav.top a:hover{color:var(--ink);border-color:var(--ink)}
@media(max-width:600px){
  header.top{gap:6px 10px;padding:16px 0 10px}
  .brand{font-size:19px}
  .brand small{display:none}
  nav.top{gap:10px}
  nav.top a{font-size:12.5px}
}
.kicker{font-size:12px;font-weight:600;letter-spacing:.14em;color:var(--ink2);text-transform:none;margin:0 0 8px}
h1{font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(28px,5.2vw,44px);line-height:1.18;letter-spacing:-.01em;margin:0 0 12px}
h2{font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(20px,3vw,26px);line-height:1.25;margin:40px 0 10px;padding-top:14px;border-top:1px solid var(--ink)}
h3{font-size:17px;font-weight:700;margin:26px 0 8px}
p.lead{font-size:17px;color:var(--ink2);margin:0 0 18px;max-width:46em}
.hero{padding:34px 0 8px}
.hero .one{font-size:clamp(18px,2.6vw,22px);font-weight:600;line-height:1.45;margin:0 0 6px}

/* 프로필 (누가 가나) */
.who{background:var(--sheet);border:1px solid var(--ink);padding:14px 16px 16px;margin:22px 0 8px}
.who .who-label{font-size:12px;font-weight:600;letter-spacing:.12em;color:var(--ink2);margin:0 0 8px}
.chips{display:flex;flex-wrap:wrap;gap:8px}
.chip{appearance:none;background:transparent;border:1px solid var(--line);border-radius:0;color:var(--ink2);
  font:600 15px/1 "Plex",sans-serif;padding:11px 14px;cursor:pointer}
.chip[aria-pressed="true"]{background:var(--ink);border-color:var(--ink);color:var(--paper)}
.chip:focus-visible{outline:2px solid var(--seal);outline-offset:2px}
.who .hint{font-size:13px;color:var(--ink3);margin:10px 0 0}

/* 목록 행 */
.catlist{list-style:none;margin:0;padding:0}
.catrow{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1.4fr) auto;gap:6px 18px;align-items:baseline;
  padding:16px 0;border-bottom:1px solid var(--line)}
.catrow .cname{font-weight:700;font-size:17px}
.catrow .cname a{text-decoration:none}
.catrow .cname a:hover{border-bottom:1px solid var(--ink)}
.catrow .cname .grp{display:block;font-size:12px;font-weight:500;color:var(--ink3);letter-spacing:.06em}
.catrow .top1{min-width:0}
.catrow .top1 .rankpos{font-size:12px;color:var(--ink3);margin-right:6px}
.catrow .top1 .nm{font-weight:600}
.catrow .top1 .note{display:block;font-size:13px;color:var(--ink2)}
.catrow .num{text-align:right;font-variant-numeric:tabular-nums;font-size:13px;color:var(--ink2);white-space:nowrap}
.catrow .num b{font-size:20px;font-weight:700;color:var(--ink);font-family:"Plex"}
@media(max-width:720px){
  .catrow{grid-template-columns:1fr auto;gap:2px 12px}
  .catrow .top1{grid-column:1 / -1}
  .catrow .num{grid-row:1;grid-column:2;text-align:right}
  .catrow .cname{grid-column:1}
}

/* 호명 점 6개 */
.six{display:inline-flex;gap:4px;vertical-align:middle}
.dot{display:inline-flex;align-items:center;justify-content:center;width:27px;height:22px;border:1px solid var(--line);border-radius:0;
  font-size:11px;letter-spacing:0;font-weight:600;color:var(--ink3);background:transparent}
.dot.on{background:var(--ink);border-color:var(--ink);color:var(--paper)}
.dot i{font-style:normal}

/* 업체 행 (카테고리 페이지) */
.ent{border-top:1px solid var(--line);padding:16px 0 14px}
.ent:first-child{border-top:1px solid var(--ink)}
.ent.excl{background:linear-gradient(0deg,transparent,transparent)}
.ent.excl .ent-name{color:var(--ink2)}
.ent-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 12px}
.ent-no{font-family:"Myeongjo",serif;font-weight:800;font-size:20px;min-width:2.1em;color:var(--ink2)}
.ent-name{font-size:19px;font-weight:700;text-decoration:none}
.ent-name:hover{border-bottom:1px solid var(--ink)}
.ent .six{margin-left:auto}
.ent-meta{font-size:13px;color:var(--ink2);margin:2px 0 0 0;padding-left:0}
.ent-meta span+span:before{content:" · ";color:var(--line)}
.verdict{display:inline-block;font-weight:700;font-size:12px;letter-spacing:.06em;padding:2px 7px;border:1px solid currentColor;white-space:nowrap}
.v-no{color:var(--seal)}
.v-ok{color:var(--pass)}
.v-warn{color:var(--warn)}
.ent .stampbox{display:inline-block;margin-left:6px}
ul.flags{list-style:none;margin:10px 0 0;padding:0}
li.flag{margin:8px 0 0;padding:0 0 0 12px;border-left:2px solid var(--line);font-size:14px}
li.flag b{font-weight:700;margin-right:8px}
li.flag.flag-women_only,li.flag.flag-men_only{border-left-color:var(--seal)}
li.flag.flag-closure{border-left-color:var(--warn)}
.flag-note{font-size:12px;color:var(--ink3)}
p.quote{margin:3px 0 0;color:var(--ink2);font-size:13.5px;line-height:1.5}
.q-by{font-weight:600;color:var(--ink);margin-right:4px}
.ent-links{font-size:12.5px;color:var(--ink3);margin:8px 0 0}
.ent-links a{color:var(--ink2);text-decoration:none;border-bottom:1px solid var(--line);margin-right:12px}

/* 대형 판정 스탬프 */
.stamp{display:inline-flex;align-items:center;justify-content:center;width:86px;height:86px;border:3px double var(--seal);border-radius:50%;
  color:var(--seal);font-family:"Myeongjo",serif;font-weight:800;font-size:17px;line-height:1.1;text-align:center;transform:rotate(-7deg);
  letter-spacing:.02em;padding:6px}
.stamp.ok{border-color:var(--pass);color:var(--pass)}

/* 나의 1위 블록 */
.myfirst{display:grid;grid-template-columns:1fr auto;gap:12px 22px;align-items:center;background:var(--sheet);border:1px solid var(--ink);
  padding:18px 20px 16px;margin:18px 0 6px}
.myfirst .lbl{font-size:12px;font-weight:600;letter-spacing:.12em;color:var(--ink2)}
.myfirst .nm{font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(24px,4.4vw,34px);line-height:1.2;margin:2px 0 2px}
.myfirst .why{font-size:14px;color:var(--ink2)}
.myfirst .why b{color:var(--ink)}
.myfirst .six{margin-top:4px}
@media(max-width:600px){.myfirst{grid-template-columns:1fr}.myfirst .stampbox{justify-self:start}}

/* 사실 상자 */
.finds{display:grid;gap:0;margin:8px 0 0;border-top:1px solid var(--ink)}
.finds article{padding:14px 0 12px;border-bottom:1px solid var(--line);display:grid;grid-template-columns:64px 1fr;gap:4px 16px}
.finds .fnum{font-family:"Myeongjo",serif;font-weight:800;font-size:28px;color:var(--ink2);line-height:1}
.finds h3{margin:0 0 2px;font-size:17px}
.finds p{margin:0;color:var(--ink2);font-size:14.5px}
.finds .srclink{font-size:12.5px;color:var(--ink3);margin-top:4px;display:block}

/* 전화 질문 / 출처 */
.ask{list-style:none;margin:8px 0 0;padding:0;counter-reset:ask}
.ask li{counter-increment:ask;padding:8px 0 8px 30px;border-bottom:1px solid var(--line-soft);position:relative;font-size:15px}
.ask li:before{content:counter(ask,decimal-leading-zero);position:absolute;left:0;top:9px;font-size:11px;font-weight:600;color:var(--ink3);letter-spacing:.08em}
ul.srclist{list-style:none;margin:8px 0 0;padding:0}
ul.srclist li{padding:7px 0;border-bottom:1px solid var(--line-soft);font-size:13px;line-height:1.45}
ul.srclist li b{font-weight:600;font-size:13.5px}
ul.srclist li .st{color:var(--ink2);margin-left:6px}
ul.srclist li .sn{float:right;font-variant-numeric:tabular-nums;color:var(--ink)}
ul.srclist li .sm{display:block;font-size:11.5px;color:var(--ink3);margin-top:1px}
.small{font-size:12.5px;color:var(--ink3)}
.meta-line{font-size:13px;color:var(--ink2);margin:6px 0 0}
.weekbadge{display:inline-block;font-size:12px;font-weight:600;letter-spacing:.06em;border:1px solid var(--ink2);padding:3px 8px;margin-right:8px;white-space:nowrap}
.crumb{font-size:13px;color:var(--ink2);margin:18px 0 8px}
.crumb a{text-decoration:none;border-bottom:1px solid var(--line)}
.twocol{display:grid;grid-template-columns:minmax(0,1fr);gap:0}
@media(min-width:920px){.twocol{grid-template-columns:minmax(0,1fr) 280px;gap:44px}.twocol aside{position:sticky;top:16px;align-self:start}}
aside.box{border-top:2px solid var(--ink);padding-top:10px;margin-top:36px}
aside.box h3{margin-top:0}
footer.foot{margin-top:56px;border-top:2px solid var(--ink);padding-top:14px;font-size:12.5px;color:var(--ink2)}
footer.foot p{margin:4px 0}
footer.foot a{color:var(--ink2)}
.src-note{font-size:12px;color:var(--ink3)}
.ics{margin-top:8px}
.ics a{font-size:13px;color:var(--ink);text-decoration:none;border-bottom:1px solid var(--ink)}
table.pm{width:100%;border-collapse:collapse;font-size:13.5px;margin-top:8px}
table.pm th,table.pm td{border-bottom:1px solid var(--line-soft);padding:7px 6px;text-align:left}
table.pm td.n,table.pm th.n{text-align:right;font-variant-numeric:tabular-nums}
.tag{display:inline-block;font-size:11.5px;border:1px solid var(--line);padding:1px 6px;margin:2px 4px 0 0;color:var(--ink2)}
.tag.women_only,.tag.men_only,.tag.closure{border-color:var(--seal);color:var(--seal)}
.hidden{display:none}
"""

JS = r"""
(function(){
  var KEY='bucheon-1wi-profile';
  var DATA=window.__DATA__;
  if(!DATA) return;
  function getProfile(){ try{ var p=localStorage.getItem(KEY); return (p&&DATA.profiles.some(function(x){return x[0]===p}))?p:'adult_m'; }catch(e){ return 'adult_m'; } }
  function setProfile(p){ try{ localStorage.setItem(KEY,p); }catch(e){} }
  function judge(ent,catKey,profile){
    var f=ent.flags||{};
    if(profile==='adult_m'&&f.women_only) return {code:'no',label:'해당 없음',reason:'여성 전용'};
    if(profile==='adult_f'&&f.men_only) return {code:'no',label:'해당 없음',reason:'남성 전용'};
    if((profile==='adult_m'||profile==='adult_f')&&catKey==='services-health-pediatrics') return {code:'no',label:'해당 없음',reason:'어린이 소아과 진료'};
    if(f.closure) return {code:'warn',label:'확인 필요',reason:'AI가 휴무·종료를 말함'};
    return {code:'ok',label:'후보',reason:''};
  }
  function apply(profile){
    document.documentElement.setAttribute('data-profile',profile);
    // 프로필 칩
    document.querySelectorAll('[data-profile-chip]').forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-profile-chip')===profile?'true':'false'); });
    // 홈: 업종별 나의 1위
    document.querySelectorAll('[data-catrow]').forEach(function(row){
      var key=row.getAttribute('data-catrow');
      var cat=DATA.byKey[key]; if(!cat) return;
      var top=null, skipped=[];
      for(var i=0;i<cat.entities.length;i++){ var e=cat.entities[i]; var v=judge(e,key,profile); if(v.code!=='no'){ top=e; break;} else skipped.push(e); }
      var out=row.querySelector('.top1');
      if(!out) return;
      if(!top){ out.innerHTML='<span class="note">갈 수 있는 곳이 없습니다.</span>'; return; }
      var html='<span class="rankpos">AI 집계 '+(top.order)+'위</span><span class="nm">'+top.name+'</span>';
      if(skipped.length){ html+='<span class="note">앞의 '+skipped.length+'곳은 해당 없음 ('+skipped.map(function(x){return x.name;}).join(', ')+')</span>'; }
      else { html+='<span class="note">'+top.mentions+'/24번 호명 · AI '+(top.models_named)+'곳이 말함</span>'; }
      out.innerHTML=html;
    });
    // 카테고리 페이지: 나의 1위 블록 + 각 업체 판정
    var mybox=document.querySelector('[data-myfirst]');
    if(mybox){
      var mkey=mybox.getAttribute('data-myfirst');
      var cat=DATA.byKey[mkey];
      var top=null, skipped=[];
      for(var i=0;i<cat.entities.length;i++){ var e=cat.entities[i]; var v=judge(e,mkey,profile); if(v.code!=='no'){ top=e; break;} else skipped.push({e:e,v:v}); }
      var nm=mybox.querySelector('.nm'), why=mybox.querySelector('.why'), st=mybox.querySelector('.stamp');
      if(top){
        nm.innerHTML='<a href="../../e/'+top.slug+'/index.html" style="text-decoration:none">'+top.name+'</a>';
        var w='<b>4주(' + cat.window.from.slice(5) + '~' + cat.window.to.slice(5) + ') 동안 AI 6곳이 '+top.mentions+'번 호명</b> · '+top.models_named+'곳이 말함';
        var skTop=cat.entities.slice(0,8).map(function(x){return {e:x,v:judge(x,mkey,profile)};}).filter(function(x){return x.v.code==='no';});
        if(skTop.length){ w+='<br>집계 상위 8곳 중 '+skTop.length+'곳은 해당 없음 — ' + skTop.map(function(x){return x.e.order+'위 '+x.e.name+'('+x.v.reason+')';}).join(', '); }
        else if(skipped.length){ w+='<br>해당 없음: ' + skipped.map(function(x){return 'AI 집계 '+x.e.order+'위 '+x.e.name+' — '+x.v.reason;}).join(' / '); }
        why.innerHTML=w;
        var v=judge(top,mkey,profile);
        st.className='stamp'+(v.code==='ok'?' ok':''); st.textContent=(v.code==='ok'?'후보':v.label);
      } else { nm.textContent='갈 수 있는 곳이 없습니다'; why.textContent=''; }
    }
    document.querySelectorAll('[data-verdict-ent]').forEach(function(el){
      var key=el.getAttribute('data-verdict-cat'); var slug=el.getAttribute('data-verdict-ent');
      var cat=DATA.byKey[key]; var ent=cat.entities.filter(function(x){return x.slug===slug;})[0]; if(!ent) return;
      var v=judge(ent,key,profile);
      el.className='verdict v-'+v.code; el.textContent=v.label+(v.reason?' · '+v.reason:'');
      var row=el.closest('.ent'); if(row){ row.classList.toggle('excl', v.code==='no'); }
    });
    document.querySelectorAll('[data-pm-verdict]').forEach(function(el){
      var key=el.getAttribute('data-pm-cat'), slug=el.getAttribute('data-pm-ent');
      var cat=DATA.byKey[key]; var ent=cat.entities.filter(function(x){return x.slug===slug;})[0]; if(!ent) return;
      var v=judge(ent,key,profile); el.className='verdict v-'+v.code; el.textContent=v.label+(v.reason?' · '+v.reason:'');
    });
  }
  document.querySelectorAll('[data-profile-chip]').forEach(function(b){
    b.addEventListener('click',function(){ var p=b.getAttribute('data-profile-chip'); setProfile(p); apply(p); });
  });
  apply(getProfile());
})();
"""

def page(title, desc, rel, body, data_js=None, og=None, canonical=None, extra_head=""):
    """rel: path from current page to app root (e.g. '../' or '')."""
    og_url = f"{SITE_URL}/{og}" if og else f"{SITE_URL}/og/home.png"
    canonical = canonical or ""
    data_block = f"<script>window.__DATA__={json.dumps(data_js, ensure_ascii=False)};</script>" if data_js else ""
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(SITE_NAME)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:image" content="{esc(og_url)}">
<meta name="twitter:card" content="summary_large_image">
{f'<link rel="canonical" href="{esc(canonical)}">' if canonical else ''}
<link rel="stylesheet" href="{rel}assets/app.css">
{extra_head}
</head>
<body>
<div class="sheet">
{body}
<footer class="foot">
<p><b>출처: GenRank.com</b> — 이 화면의 AI 추천·호명 수·인용 문장은 GenRank.com API v2 응답(2026-52주 · 2026-12-20 측정, 4주 창 11-29~12-20)에서 가져왔습니다.</p>
<p>GenRank.com의 공식 순위 점수와 이 화면의 ‘4주 호명 수(6곳×4주=24칸)’는 다릅니다. AI가 추천한 순위는 품질이나 판매 순위가 아닙니다. 방문 전에 전화로 확인하세요.</p>
<p><a href="{rel}about/">이 서비스는 어떻게 계산하나</a> · <a href="{rel}runs/">측정 상태</a> · <a href="{rel}next-edition.ics">다음 판 2026-12-27 캘린더에 넣기 (.ics)</a> · <a href="https://www.genrank.com/ko-kr/r/gg-bucheon" rel="noopener">GenRank 부천 지역 지수</a> · <a href="https://www.genrank.com/ko-kr/contest" rel="noopener">GenRank.com 공모전 2027</a></p>
<p class="src-note">데이터 출처: GenRank.com (https://www.genrank.com). 이 앱은 주최사와 별개이며, GenRank.com이 추천 업체를 보증하지 않습니다.</p>
</footer>
</div>
{data_block}
<script src="{rel}assets/app.js"></script>
</body>
</html>
"""


def header(rel, cur=""):
    return f"""<header class="top">
<a class="brand" href="{rel}index.html">{SITE_NAME}<small>부천 · 2026-52주</small></a>
<nav class="top">
<a href="{rel}index.html">업종별</a><a href="{rel}about/">계산 방법</a><a href="{rel}runs/">측정 주</a>
</nav>
</header>"""


def profile_box(static_profile="adult_m"):
    btns = "".join(f'<button class="chip" type="button" data-profile-chip="{k}" aria-pressed="{"true" if k==static_profile else "false"}">{esc(lbl)}</button>' for k, lbl, _ in PROFILES)
    return f"""<section class="who" aria-label="누가 가나">
<p class="who-label">누가 가나 · 고르면 순위를 다시 세어요</p>
<div class="chips">{btns}</div>
<p class="hint">성인 남을 고르면 여성 전용은 ‘해당 없음’으로 빼고, 갈 수 있는 1위를 보여 줍니다.</p>
</section>"""


def build_home(site):
    cats = site["categories"]
    # 기본 프로필(성인 남) 기준 정적 내용
    rows = []
    for c in cats:
        top = my_top(c, "adult_m")
        skips = [e for e in c["entities"] if judge(e, c, "adult_m")["code"] == "no"]
        if top:
            note = (f'앞의 {len(skips)}곳은 해당 없음 ({", ".join(x["name"] for x in skips)})' if skips
                    else f'{top["mentions"]}/24번 호명 · AI {top["models_named"]}곳이 말함')
            top_html = f'<div class="top1"><span class="rankpos">AI 집계 {top["order"]}위</span><span class="nm">{esc(top["name"])}</span><span class="note">{esc(note)}</span></div>'
            num_html = f'<div class="num"><b>{top["mentions"]}</b>/24</div>'
        else:
            top_html, num_html = '<div class="top1"><span class="note">어린이 진료 업종입니다 — 위에서 ‘아이 · 초등’이나 ‘아이 · 유아’를 고르면 나의 1위가 나옵니다.</span></div>', '<div class="num">—</div>'
        rows.append(f'''<li class="catrow" data-catrow="{esc(c["key"])}">
<a class="cname" href="c/{esc(c["key"])}/index.html"><span class="grp">{esc(c["group"])}</span>{esc(c["name"])}</a>
{top_html}{num_html}
</li>''')

    # 사실들 (계산해서 문장으로)
    all_ents = [(c, e) for c in cats for e in c["entities"]]
    top_mentions = sorted(all_ents, key=lambda x: (-x[1]["mentions"], x[1]["name"]))[:3]
    gyms = next(c for c in cats if c["key"] == "services-fitness-gyms")
    gym_women = [e for e in gyms["entities"][:5] if "women_only" in e["flags"]]
    math = next(c for c in cats if c["key"] == "services-education-math")
    camp = next(c for c in cats if c["key"] == "places-campsites")
    camp_closed = [e for e in camp["entities"] if "closure" in e["flags"]]
    pedi = next(c for c in cats if c["key"] == "services-health-pediatrics")

    gym_top = gyms["entities"][:8]
    gym_women = [e for e in gym_top if "women_only" in e["flags"]]
    gym_m_top = my_top(gyms, "adult_m")
    max_m = max(e["mentions"] for _, e in all_ents)
    top_shared = [(c, e) for c, e in all_ents if e["mentions"] == max_m]
    shared_txt = " · ".join(f"{e['name']}({c['name']})" for c, e in top_shared)
    math_top = math["entities"][0]
    camp_cl = [e for e in camp["entities"] if "closure" in e["flags"]]
    camp_cl_name = camp_cl[0]["name"] if camp_cl else "야인시대 캠핑장"
    camp_cl_n = camp_cl[0]["mentions"] if camp_cl else 0
    finds = [
        ("1", f"부천 헬스장 4주 집계 상위 8곳 중 {len(gym_women)}곳이 ‘여성 전용’",
         f"{', '.join(e['name'] for e in gym_women)}. AI 6곳의 답변 문장에도 ‘여성 전용 헬스장’, ‘여성 회원만 이용’이라고 적혀 있습니다. 남성이라면 이 {len(gym_women)}곳을 빼고 <b>{esc(gym_m_top['name'])}</b>부터가 나의 1위입니다.",
         '<a href="c/services-fitness-gyms/index.html">헬스장 판정표 보기</a>'),
        ("2", f"4주 동안 AI가 가장 많이 부른 이름 — 24번 중 {max_m}번",
         f"{shared_txt}. ‘6곳 × 4주 = 24칸’에서 나온 횟수이고, 지금 이번 주 답변에서 1등으로 꼽힌 횟수와는 다릅니다.",
         ''.join(f'<a href="c/{c["key"]}/index.html">{esc(c["name"])} 판정표</a> ' for c, _ in top_shared)),
        ("3", f"‘{math['name']}’은 AI 6곳 중 {math['question']['gate']['models_agreeing']}곳만 같은 곳을 말했다",
         f"부천 지역에서 이 화면이 확인한 14개 업종 중 가장 낮은 GenRank.com 공개 게이트 값입니다. 4주 집계 1위 {math_top['name']}도 24번 중 {math_top['mentions']}번 불리는 데 그칩니다. 많이 찾는 업종일수록(질문 검색 점수 {math['question']['score']}) AI 답을 그대로 믿기 어렵습니다.",
         '<a href="c/services-education-math/index.html">수학학원 판정표 보기</a>'),
        ("4", f"AI가 4주간 {camp_cl_n}번 부른 ‘{camp_cl_name}’을 한 AI는 ‘운영 종료’라고 말했다",
         "같은 질문에 제미나이는 ‘야인시대 캠핑장은 운영이 종료되었습니다’라고 답했고, 구글 AI는 ‘여월농업공원 캠핑장도 운영이 종료되거나 시즌별로 변동이 크다’고 말했습니다. 12월 지금 가도 되는 곳인지 전화로 먼저 확인해야 합니다.",
         '<a href="c/places-campsites/index.html">캠핑장 판정표 보기</a>'),
        ("5", f"소아과 1위 {pedi['entities'][0]['name']}은 AI {pedi['entities'][0]['models_named']}곳이 모두 말했다 — 24번 중 {pedi['entities'][0]['mentions']}번",
         f"반대로 수학학원 1위 {math_top['name']}는 {math_top['models_named']}곳만 말했습니다. 점 6개 중 어두운 점이 몇 개인지 보면 AI 답이 얼마나 겹치는지 알 수 있습니다.",
         '<a href="c/services-health-pediatrics/index.html">소아과 판정표 보기</a>'),
    ]
    finds_html = "".join(f'<article><div class="fnum">{n}</div><div><h3>{esc(h)}</h3><p>{p}</p><span class="srclink">{src}</span></div></article>' for n, h, p, src in finds)

    body = f"""{header('')}
<main>
<section class="hero">
<p class="kicker">부천시 · {esc(site['week_start'])} 측정 · AI 6곳</p>
<h1>AI가 1위라고 한 곳,<br>내가 갈 수 있는 곳인가.</h1>
<p class="lead">부천에서 AI 6곳(<b>네이버 AI 브리핑 · GPT · 클로드 · 구글 AI · 제미나이 · 네이버 AI탭</b>)의 답변을 모아, 내 조건으로 순위를 다시 세웁니다. 여성 전용은 빼고, 어린이 진료는 빼고, 이미 끝난 곳은 ‘확인 필요’로 표시합니다.</p>
{profile_box()}
</section>

<h2>업종별 · 나의 1위</h2>
<p class="small">오른쪽 숫자는 지난 4주(6곳×4주=24칸) 동안 AI가 이 이름을 댄 횟수입니다. 업종을 누르면 전체 판정표·전화로 물어볼 것·근거 문장이 나옵니다.</p>
<ul class="catlist">
{''.join(rows)}
</ul>

<h2>이번 주 부천에서 찾은 것</h2>
<div class="finds">{finds_html}</div>

<h2>이 화면이 하지 않는 것</h2>
<p class="lead">공식 순위점수를 다시 그리지 않습니다. GenRank.com 공식 순위는 각 업종 페이지에서 보세요. 이 화면은 “AI 답변 원문에서 내 조건에 걸리는 곳을 빼고, 남은 순서를 보여 주는 것”만 합니다. 화면의 판정은 GenRank.com 공식 지표가 아니며, 전화로 확인하기 전에는 결정이 아닙니다.</p>
</main>"""
    data_js = {
        "profiles": [[k, lbl] for k, lbl, _ in PROFILES],
        "byKey": {c["key"]: {"window": c["window"], "entities": [{k: e[k] for k in ("slug", "name", "mentions", "trials", "models_named", "mean_rank", "order", "flags")} for e in c["entities"]][:20]} for c in cats},
    }
    (APP / "index.html").write_text(page(f"{SITE_NAME} — AI가 1위라고 한 부천, 내가 갈 수 있는 곳인가", "부천에서 AI 6곳이 추천한 업체를 내 조건(성별·나이)으로 다시 세어 ‘나의 1위’를 보여 줍니다. GenRank.com API 2026-52주·4주 집계.", "", body, data_js=data_js, og="og/home.png", canonical=f"{SITE_URL}/"), encoding="utf-8")


def build_category(site, c):
    key = c["key"]
    ents = c["entities"]
    all_html = []
    for e in ents[:12]:
        v = judge(e, c, "adult_m")
        flags_html = flag_chips(e, maxq=1)
        flag_box = f'<ul class="flags">{flags_html}</ul>' if flags_html else ""
        per = e["per_model"]
        pranks = " · ".join(f'{m["short"]} {per[m["id"]]["mentions"]}번' for m in site["models"]) if False else ""
        meta_bits = [f'4주 호명 <b>{e["mentions"]}/{e["trials"]}</b>', f'AI {e["models_named"]}곳이 말함']
        if e["mean_rank"]:
            meta_bits.append(f'평균 {e["mean_rank"]}위')
        all_html.append(f'''<article class="ent{' excl' if v['code']=='no' else ''}" id="{esc(e['slug'])}">
<div class="ent-head"><span class="ent-no">{e['order']:02d}</span>
<a class="ent-name" href="../../e/{esc(e['slug'])}/index.html">{esc(e['name'])}</a>
<span class="verdict v-{v['code']}" data-verdict-cat="{esc(key)}" data-verdict-ent="{esc(e['slug'])}">{esc(v['label'])}{(' · '+esc(v['reason'])) if v['reason'] else ''}</span>
<span class="six">{dots_html(e, site['models'])}</span></div>
<p class="ent-meta">{' <span>'.join(meta_bits)}</p>
{flag_box}
<p class="ent-links"><a href="../../e/{esc(e['slug'])}/index.html">업체 상세</a><a href="https://www.genrank.com/ko-kr/e/{esc(e['slug'])}" rel="noopener">GenRank.com에서 이 업체 보기</a></p>
</article>''')
    rest = len(ents) - 12
    more = f'<p class="small">… 4주 호명이 있는 나머지 {rest}곳은 이 화면에 싣지 않았습니다. 전체는 <a href="https://www.genrank.com/ko-kr/c/{esc(key)}/r/{REGION_SLUG}" rel="noopener">GenRank 부천 {esc(c["name"])} 페이지</a>에서 보세요.</p>' if rest > 0 else ""

    ask_html = "".join(f"<li>{esc(q)}</li>" for q in c["phone_questions"])
    TYPE_KO = {"directory": "디렉터리", "social": "SNS", "community": "커뮤니티", "portal": "포털", "media": "미디어", "shopping": "쇼핑", "reference": "백과·참고", "public": "공공", "other": "기타"}
    src_rows = "".join(
        f'<li><span class="sn">{s["count"]}</span><b>{esc(s["domain"])}</b><span class="st">{esc(TYPE_KO.get(s["type"], s["type"]))}</span><span class="sm">{esc(" · ".join(dict.fromkeys(s["models"])))}</span></li>'
        for s in c["sources"][:8])
    n_models_in_answers = len(site["models"])
    g = c["question"]["gate"]
    top0 = my_top(c, "adult_m")
    if top0:
        sk0 = [x for x in ents if judge(x, c, "adult_m")["code"] == "no"]
        sk_top = [x for x in sk0 if x["order"] <= 8]
        if sk_top:
            sk_note = '<br>집계 상위 8곳 중 ' + str(len(sk_top)) + '곳은 해당 없음 — ' + ', '.join(f'{x["order"]}위 {x["name"]}({judge(x, c, "adult_m")["reason"]})' for x in sk_top)
        elif sk0:
            sk_note = '<br>해당 없음: ' + ' / '.join(f'AI 집계 {x["order"]}위 {x["name"]} — {judge(x, c, "adult_m")["reason"]}' for x in sk0)
        else:
            sk_note = ''
        myfirst_html = f'''<div class="myfirst" data-myfirst="{esc(key)}">
<div>
<p class="lbl">당신이 갈 수 있는 1위 (성인 남 기준)</p>
<p class="nm"><a href="../../e/{esc(top0["slug"])}/index.html" style="text-decoration:none">{esc(top0["name"])}</a></p>
<p class="why"><b>4주 동안 AI 6곳이 {top0["mentions"]}번 호명</b> · {top0["models_named"]}곳이 말함{sk_note}</p>
<div class="six">{dots_html(top0, site["models"])}</div>
</div>
<div class="stampbox"><span class="stamp {'ok' if judge(top0, c, 'adult_m')['code']=='ok' else ''}">후보</span></div>
</div>'''
    else:
        myfirst_html = f'''<div class="myfirst" data-myfirst="{esc(key)}">
<div>
<p class="lbl">당신이 갈 수 있는 1위</p>
<p class="nm">성인은 이 업종의 대상이 아닙니다</p>
<p class="why">어린이 소아과 진료입니다. 위에서 <b>아이 · 초등</b>이나 <b>아이 · 유아</b>를 고르면 나의 1위가 나옵니다.</p>
</div>
<div class="stampbox"><span class="stamp">해당 없음</span></div>
</div>'''
    body = f"""{header('../../')}
<main>
<p class="crumb"><a href="../../index.html">업종별</a> / {esc(c['group'])} / {esc(c['name'])}</p>
<p class="kicker">{esc(c['group'])} · 부천시</p>
<h1>부천 {esc(c['name'])},<br>나의 1위</h1>
<p class="meta-line"><span class="weekbadge">{esc(c['week_start'])} 측정 (2026-52주)</span>4주 집계 {esc(c['window']['from'])}~{esc(c['window']['to'])} · GenRank.com 질문 “{esc(c['question']['text'])}” · AI {n_models_in_answers}곳 · 질문 검색 점수 {c['question']['score']} · 4주 호명 있는 업체 {len(ents)}곳(언급 {g['entities']}곳 중)</p>
{profile_box()}
{myfirst_html}

<div class="twocol">
<div>
<h2>판정표 — 4주 호명 순</h2>
<p class="small">점 6개는 AI 6곳입니다(왼쪽부터 브리핑 · G(GPT) · 클(클로드) · 구(구글 AI) · 제(제미나이) · 탭(네이버 AI탭)). 어두운 점 = 지난 4주 동안 그 AI가 이 이름을 댔음. ‘해당 없음’은 AI 답변 문장이나 이름에서 확인된 조건으로 뺀 것입니다.</p>
{''.join(all_html)}
{more}
</div>
<aside>
<div class="box">
<h3>전화로 물어볼 것</h3>
<ol class="ask">{ask_html}</ol>
<p class="small" style="margin-top:10px">AI 답변은 4주 전~이번 주 것이고, 영업시간·휴무·요금은 바뀝니다. 방문 전에 전화로 확인하세요.</p>
</div>
<div class="box">
<h3>이 질문에 AI가 인용한 출처</h3>
<ul class="srclist">{src_rows}</ul>
<p class="small" style="margin-top:8px">숫자는 이 출처를 인용한 AI 답변 수. GenRank.com API가 답변마다 밝힌 인용 출처(활성 6곳)이고, GenRank.com 자체 인용은 뺐습니다.</p>
</div>
<div class="box">
<h3>GenRank.com에서 보기</h3>
<p class="small"><a href="{esc(c['genrank_category_url'])}" rel="noopener">부천 {esc(c['name'])} 지역 지수 (공식 순위·점수)</a><br>
<a href="https://www.genrank.com/ko-kr/r/gg-bucheon" rel="noopener">부천 지역 지수 전체</a></p>
<p class="small">질문: “{esc(c['question']['text'])}” · 첫 측정 {esc(c['question']['first_measured_week'])} · {c['question']['weeks_measured']}주 측정</p>
</div>
</aside>
</div>
</main>"""
    out = APP / "c" / key / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    data_js = {"profiles": [[k, lbl] for k, lbl, _ in PROFILES],
               "byKey": {key: {"window": c["window"], "entities": [{k2: e[k2] for k2 in ("slug", "name", "mentions", "trials", "models_named", "mean_rank", "order", "flags")} for e in ents]}}}
    title = f"부천 {c['name']} — 나의 1위 | {SITE_NAME}"
    desc = f"부천 {c['name']}: AI 6곳이 4주 동안 {ents[0]['name']}을(를) 가장 많이 불렀습니다. 내 조건으로 여성 전용·어린이 진료를 빼면 나의 1위가 바뀝니다. 2026-52주 · 출처: GenRank.com"
    out.write_text(page(title, desc, "../../", body, data_js=data_js, og=f"og/c-{key}.png", canonical=f"{SITE_URL}/c/{key}/"), encoding="utf-8")
    return out


def build_question(site, c):
    key = c["key"]; slug = c["question"]["slug"]
    q = c["question"]
    sig = q["signals"]
    body = f"""{header('../../')}
<main>
<p class="crumb"><a href="../../index.html">업종별</a> / {esc(c['name'])} / 질문</p>
<p class="kicker">GenRank.com 질문 · 부천시</p>
<h1>“{esc(q['text'])}”</h1>
<p class="meta-line"><span class="weekbadge">{esc(c['week_start'])} 측정</span>질문 슬러그 <code>{esc(slug)}</code></p>
<h2>이 질문의 측정값</h2>
<table class="pm">
<tr><th>항목</th><th>값</th><th>뜻</th></tr>
<tr><td>검색 점수(rank.score)</td><td class="n">{q['score']}</td><td>GenRank가 질문에 매긴 검색 수요 점수(0~100, basis {esc(q['basis'])})</td></tr>
<tr><td>네이버 PC 신호</td><td class="n">{sig.get('naver_pc')}</td><td>신호 조회일 {esc(str(sig.get('fetched_at')))}</td></tr>
<tr><td>공개 게이트</td><td class="n">{"열림" if q['gate']['published'] else "닫힘"}</td><td>이 지역·업종 쌍이 GenRank 공개 페이지에 보이는지</td></tr>
<tr><td>언급 업체</td><td class="n">{q['gate']['entities']}</td><td>이 질문의 답변에 나온 부천 업체 수</td></tr>
<tr><td>합의 모델</td><td class="n">{q['gate']['models_agreeing']}</td><td>GenRank 공개 게이트의 models_agreeing 값</td></tr>
<tr><td>측정 주 수</td><td class="n">{q['weeks_measured']}</td><td>첫 측정 {esc(q['first_measured_week'])}</td></tr>
</table>
<p class="small" style="margin-top:12px"><a href="../../c/{esc(key)}/index.html">이 질문으로 만든 판정표 — 부천 {esc(c['name'])}, 나의 1위</a> · <a href="{esc(c['genrank_category_url'])}" rel="noopener">GenRank.com에서 이 지역·업종 보기</a></p>
</main>"""
    out = APP / "q" / slug / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(f"“{q['text']}” — 질문 | {SITE_NAME}", f"GenRank.com 부천 질문 “{q['text']}”의 검색 점수·공개 게이트·측정 주와 AI 6곳 답변으로 만든 판정표.", "../../", body, og=f"og/q-{key}.png", canonical=f"{SITE_URL}/q/{slug}/"), encoding="utf-8")


def build_entities(site):
    order_keys = [k for k, _, _ in CATS]
    occ = {}
    for c in site["categories"]:
        for e in c["entities"][:12]:
            occ.setdefault(e["slug"], []).append((c, e))
    made = 0
    for slug, lst in occ.items():
        lst = sorted(lst, key=lambda ce: (-ce[1]["mentions"], order_keys.index(ce[0]["key"])))
        c, e = lst[0]
        key = c["key"]
        # 같은 이름이 여러 업종에 나오면 조건 근거를 합친다
        merged_flags = {}
        for c2, e2 in lst:
            for fk, qs in e2["flags"].items():
                cur = merged_flags.setdefault(fk, [])
                for q in qs:
                    if not any(x["model_id"] == q["model_id"] and x["quote"] == q["quote"] for x in cur):
                        cur.append(q)
        ef = dict(e); ef["flags"] = merged_flags
        others = lst[1:]
        other_html = ""
        if others:
            other_html = '<p class="meta-line">다른 업종에서도 불린 곳: ' + " · ".join(
                f'<a href="../../c/{esc(c2["key"])}/index.html">{esc(c2["name"])}</a> — 4주 {e2["mentions"]}번 호명, 집계 {e2["order"]}위 (질문 “{esc(c2["question"]["text"])}”)'
                for c2, e2 in others) + '</p>'
        v = judge(e, c, "adult_m")
        flags_html = flag_chips(ef, maxq=3)
        flag_box = f'<h2>AI가 이 업체에 대해 한 말 중 조건이 들어간 문장</h2><ul class="flags">{flags_html}</ul>' if flags_html else '<h2>조건 문장</h2><p class="small">이번 주 6곳의 답변에서 이 업체 이름과 함께 확인된 조건 문장이 없습니다. AI가 말하지 않았다는 뜻이며, 조건이 없다는 뜻은 아닙니다.</p>'
        pm_rows = "".join(
            f'<tr><td>{esc(m["short"])}</td><td class="n">{e["per_model"][m["id"]]["mentions"]} / {e["per_model"][m["id"]]["trials"]}</td><td class="n">{e["per_model"][m["id"]]["mean_rank"] if e["per_model"][m["id"]]["mean_rank"] is not None else "—"}</td><td class="n">{e["per_model"][m["id"]]["latest_rank"] if e["per_model"][m["id"]]["latest_rank"] else "—"}</td></tr>'
            for m in site["models"])
        body = f"""{header('../../')}
<main>
<p class="crumb"><a href="../../index.html">업종별</a> / <a href="../../c/{esc(key)}/index.html">{esc(c['name'])}</a> / 업체</p>
<p class="kicker">{esc(c['name'])} · 부천시 · AI 4주 집계 {e['order']}위</p>
<h1>{esc(e['name'])}</h1>
<p class="meta-line"><span class="weekbadge">{esc(c['week_start'])} 측정</span>4주({esc(c['window']['from'])}~{esc(c['window']['to'])}) AI 6곳 답변 중 <b>{e['mentions']}번</b> 호명 · <b>{e['models_named']}곳</b>이 말함 · 평균 순위 {e['mean_rank'] if e['mean_rank'] is not None else '—'}</p>
<p class="meta-line"><span class="verdict v-{v['code']}" data-pm-verdict data-pm-cat="{esc(key)}" data-pm-ent="{esc(e['slug'])}">{esc(v['label'])}{(' · '+esc(v['reason'])) if v['reason'] else ''}</span> <span class="small">(성인 남 기준 · 누가 가는지 고르면 판정이 바뀝니다)</span></p>
<div class="six" style="margin-top:8px">{dots_html(e, site['models'])}</div>
{other_html}
{profile_box()}
{flag_box}
<h2>AI 6곳별로 몇 번 말했나</h2>
<table class="pm"><tr><th>AI</th><th class="n">4주 호명/답변</th><th class="n">평균 순위</th><th class="n">이번 주 순위</th></tr>{pm_rows}</table>
<p class="small" style="margin-top:6px">GenRank.com API cells_4w(4주 창)와 이번 주 답변의 업체 목록에서 계산했습니다. ‘—’는 그 AI가 이 이름을 한 번도 말하지 않았다는 뜻입니다.</p>
<h2>전화로 물어볼 것</h2>
<ol class="ask">{''.join(f'<li>{esc(q)}</li>' for q in c['phone_questions'])}</ol>
<p class="meta-line"><a href="{esc(c['genrank_category_url'])}" rel="noopener">GenRank.com 부천 {esc(c['name'])} 지역 지수 보기</a> · <a href="https://www.genrank.com/ko-kr/e/{esc(e['slug'])}" rel="noopener">GenRank.com에서 이 업체 보기</a></p>
</main>"""
        out = APP / "e" / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        data_js = {"profiles": [[k, lbl] for k, lbl, _ in PROFILES],
                   "byKey": {key: {"window": c["window"], "entities": [{k2: x[k2] for k2 in ("slug", "name", "mentions", "trials", "models_named", "mean_rank", "order", "flags")} for x in c["entities"]]}}}
        desc = f"부천 {c['name']} {e['name']}: 4주 동안 AI 6곳 중 {e['models_named']}곳이 {e['mentions']}번 호명. AI 답변 원문 근거와 전화로 확인할 것. 출처: GenRank.com"
        out.write_text(page(f"{e['name']} — 부천 {c['name']} | {SITE_NAME}", desc, "../../", body, data_js=data_js, og=f"og/e-{slug[:40]}.png", canonical=f"{SITE_URL}/e/{slug}/"), encoding="utf-8")
        made += 1
    return made


def build_about(site):
    body = f"""{header('../')}
<main>
<p class="crumb"><a href="../index.html">업종별</a> / 계산 방법</p>
<p class="kicker">이 서비스는 어떻게 계산하나</p>
<h1>규칙을 그대로 적습니다</h1>
<h2>1. 데이터</h2>
<p class="lead">GenRank.com API v2 (2026-52주 · 2026-12-20 측정, 지역 필터 <code>region_id=gg-bucheon</code>). 자세한 경로는 README에 있습니다. 응답은 주별 파일로 저장해 두고 쓰며, 새 주 측정이 완료되면 다시 읽습니다.</p>
<h2>2. 4주 호명 수</h2>
<p class="lead">GenRank.com API의 <code>cells_4w</code>(2026-11-29~2026-12-20)에서 활성 AI 6곳(네이버 AI 브리핑 · GPT-6 Luna · 클로드 · 구글 AI Overviews · 제미나이 · 네이버 AI탭)의 <code>mentions</code> 합입니다. 6곳 × 4주 = 24칸. GenRank.com 공개 순위의 가중 점수와는 다른 숫자입니다. 동점이면 4주 평균 순위, 말한 AI 수, 이름 순으로 줄을 세웁니다.</p>
<h2>3. 판정(해당 없음 · 후보 · 확인 필요)</h2>
<p class="lead">이 화면의 판정은 GenRank.com 공식 지표가 아니라 <b>이 서비스의 규칙</b>입니다. AI 6곳의 이번 주 답변 원문 문장 중, 그 업체 이름과 함께 확인된 문장만 근거로 씁니다.</p>
<ul class="ask">
<li><b>해당 없음 — 여성 전용</b>: 이름에 ‘우먼’이 있거나, 답변 문장에 ‘여성 전용 헬스장’, ‘여성 회원만 이용’처럼 그 업체가 여성 전용이라고 적힌 경우. 성인 남 프로필에서 뺍니다.</li>
<li><b>해당 없음 — 어린이 소아과</b>: 소아과 업종은 성인 프로필에서 뺍니다.</li>
<li><b>확인 필요 — 휴무·종료 언급</b>: 답변 문장에 ‘운영 종료’, ‘동절기 휴무’ 같은 말이 나온 경우.</li>
<li><b>후보</b>: 위에 걸리지 않은 곳. 조건이 없다는 뜻이 아니므로 전화로 확인하세요.</li>
</ul>
<h2>4. 누가 가나(프로필)</h2>
<p class="lead">성인 남 · 성인 여 · 초등 · 유아 넷. ‘해당 없음’으로 빼는 규칙만 프로필에 따라 달라집니다. 고른 값은 브라우저에만 저장됩니다.</p>
<h2>5. 측정 주와 갱신</h2>
<p class="lead">GenRank.com 한국어 지수는 매주 일요일 00:00(KST)에 새 판이 나옵니다. 이 사이트의 자료는 2026-52주 판입니다. 다음 판은 2026-12-27(일) 00:00 KST에 나옵니다.</p>
<h2>6. 출처·저작권</h2>
<p class="lead">데이터 출처: GenRank.com. GenRank.com의 이용 조건에 따라 화면마다 출처를 밝히고 해당 GenRank.com 페이지로 링크합니다. 이 사이트는 공식 순위 사이트가 아니며, GenRank.com의 지수를 다시 배포하지 않습니다.</p>
</main>"""
    out = APP / "about" / "index.html"; out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(f"계산 방법 | {SITE_NAME}", "부천 내 순위가 AI 6곳의 4주 호명 수와 조건 판정을 어떻게 계산하는지, 무엇이 GenRank.com 공식 지표가 아닌지 적었습니다.", "../", body, og="og/about.png", canonical=f"{SITE_URL}/about/"), encoding="utf-8")


def build_runs(site):
    rows = "".join(f"<tr><td>{esc(c['key'])}</td><td>{esc(c['name'])}</td><td class='n'>{esc(c['week_start'])}</td><td class='n'>{len(c['entities'])}</td></tr>" for c in site["categories"])
    r = site["run"]
    body = f"""{header('../')}
<main>
<p class="crumb"><a href="../index.html">업종별</a> / 측정 주</p>
<p class="kicker">측정 상태</p>
<h1>언제 잰 자료인가</h1>
<p class="lead">GenRank.com 한국어 지역 지수 최신 판: <b>{esc(r['week_start'])}</b> ({esc(r['status'])}, 문항 {r['questions_completed']}/{r['questions_total']}, 완료 {esc(str(r['completed_at']))} UTC). 새 판은 매주 일요일 00:00 KST에 나옵니다. 다음 판: 2026-12-27(일).</p>
<div class="ics"><a href="../next-edition.ics">다음 판 날짜를 캘린더에 넣기 (.ics)</a></div>
<h2>이 사이트가 읽은 14개 업종</h2>
<table class="pm"><tr><th>업종 키</th><th>이름</th><th class="n">측정 주</th><th class="n">4주 호명 있는 업체</th></tr>{rows}</table>
<p class="small" style="margin-top:10px">부천시 지역 지수는 업종 65개(공개 60개)를 측정 중입니다. 이 프로토타입은 그중 14개 업종을 먼저 다룹니다.</p>
</main>"""
    out = APP / "runs" / "index.html"; out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(f"측정 주 | {SITE_NAME}", "GenRank.com 부천 지역 지수 최신 측정 주(2026-12-20)와 다음 판 일정, 이 사이트가 읽은 14개 업종.", "../", body, og="og/runs.png", canonical=f"{SITE_URL}/runs/"), encoding="utf-8")
    # .ics: 다음 판 2026-12-27 00:00 KST
    ics = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//bucheon-nae-1wi//KO\r\nBEGIN:VEVENT\r\n"
           "UID:genrank-bucheon-next-edition-20261227@bucheon-nae-1wi\r\n"
           "DTSTAMP:20261225T000000Z\r\nDTSTART:20261226T150000Z\r\nDTEND:20261226T153000Z\r\n"
           "SUMMARY:GenRank 부천 새 판 나오는 날 (2026-53주)\r\n"
           "DESCRIPTION:GenRank.com 한국어 지수 새 판이 일요일 00:00 KST에 나옵니다. 부천 내 순위 https://www.genrank.com/ko-kr/r/gg-bucheon\r\n"
           "END:VEVENT\r\nEND:VCALENDAR\r\n")
    (APP / "next-edition.ics").write_text(ics, encoding="utf-8")


def build_404():
    body = f"""{header('')}
<main>
<p class="kicker">404</p>
<h1>이 주소에는 화면이 없습니다</h1>
<p class="lead">찾는 업종·업체가 아직 이 사이트에 없을 수 있습니다. 부천 지역 지수 65개 업종 중 이 사이트는 14개를 다룹니다.</p>
<p><a href="index.html">업종별로 돌아가기</a> · <a href="https://www.genrank.com/ko-kr/r/gg-bucheon" rel="noopener">GenRank 부천 지역 지수 전체 보기</a></p>
</main>"""
    (APP / "404.html").write_text(page(f"찾을 수 없음 | {SITE_NAME}", "이 주소에는 화면이 없습니다.", "", body, extra_head='<meta name="robots" content="noindex">'), encoding="utf-8")


def build_site_files(site):
    (APP / "robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: " + SITE_URL + "/sitemap.xml\n", encoding="utf-8")
    urls = [f"{SITE_URL}/", f"{SITE_URL}/about/", f"{SITE_URL}/runs/"]
    for c in site["categories"]:
        urls.append(f"{SITE_URL}/c/{c['key']}/")
        urls.append(f"{SITE_URL}/q/{c['question']['slug']}/")
        for e in c["entities"][:12]:
            urls.append(f"{SITE_URL}/e/{e['slug']}/")
    today = "2026-12-25"
    sm = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    for u in urls:
        sm += f"  <url><loc>{esc(u)}</loc><lastmod>{today}</lastmod></url>\n"
    sm += "</urlset>\n"
    (APP / "sitemap.xml").write_text(sm, encoding="utf-8")


def build_assets():
    (APP / "assets" / "fonts").mkdir(parents=True, exist_ok=True)
    for fn in ["IBMPlexSansKR-Regular.ttf", "IBMPlexSansKR-Medium.ttf", "IBMPlexSansKR-SemiBold.ttf", "IBMPlexSansKR-Bold.ttf", "NanumMyeongjo-ExtraBold.ttf"]:
        src = FONTS_SRC / fn
        if src.exists():
            shutil.copyfile(src, APP / "assets" / "fonts" / fn)
    (APP / "assets" / "app.css").write_text(CSS.strip() + "\n", encoding="utf-8")
    (APP / "assets" / "app.js").write_text(JS.strip() + "\n", encoding="utf-8")


def build_og(site):
    """페이지별 공유 그림(1200×630). PIL로 글자만 얹는다."""
    from PIL import Image, ImageDraw, ImageFont
    og_dir = APP / "og"; og_dir.mkdir(parents=True, exist_ok=True)
    F_SERIF = str(FONTS_SRC / "NanumMyeongjo-ExtraBold.ttf")
    F_SANS = str(FONTS_SRC / "IBMPlexSansKR-Medium.ttf")
    F_SANS_B = str(FONTS_SRC / "IBMPlexSansKR-Bold.ttf")
    PAPER = (242, 237, 225); INK = (27, 26, 23); INK2 = (87, 82, 74); SEAL = (174, 55, 43); LINE = (200, 191, 173)

    def wrap(draw, text, font, maxw):
        words = text.split(" ") if " " in text else list(text)
        lines, cur = [], ""
        for w in (text.split() if " " in text else list(text)):
            t = (cur + (" " if " " in text and cur else "") + w)
            if draw.textlength(t, font=font) <= maxw: cur = t
            else:
                if cur: lines.append(cur)
                cur = w
        if cur: lines.append(cur)
        return lines[:3]

    def make(name, kicker, title, sub=None):
        img = Image.new("RGB", (1200, 630), PAPER)
        d = ImageDraw.Draw(img)
        f_k = ImageFont.truetype(F_SANS_B, 24)
        f_t = ImageFont.truetype(F_SERIF, 64)
        f_s = ImageFont.truetype(F_SANS, 28)
        d.rectangle([0, 0, 1200, 10], fill=INK)
        d.text((64, 52), kicker, font=f_k, fill=INK2)
        lines = wrap(d, title, f_t, 1040)
        y = 110 if len(lines) <= 2 else 96
        size = 64 if len(lines) <= 2 else 50
        f_t = ImageFont.truetype(F_SERIF, size)
        for ln in lines:
            d.text((64, y), ln, font=f_t, fill=INK); y += int(size * 1.28)
        if sub:
            y += 10
            for ln in wrap(d, sub, f_s, 1040)[:2]:
                d.text((64, y), ln, font=f_s, fill=INK2); y += 40
        d.line([64, 566, 1136, 566], fill=LINE, width=2)
        d.text((64, 580), "출처: GenRank.com  ·  2026-52주 (2026-12-20 측정)", font=f_s, fill=INK2)
        # 도장
        d.ellipse([1010, 470, 1130, 590], outline=SEAL, width=4)
        d.text((1044, 512), "부천", font=ImageFont.truetype(F_SERIF, 34), fill=SEAL)
        img.save(og_dir / f"{name}.png", optimize=True)

    make("home", "부천시 · AI 6곳 · 2026-52주", "AI가 1위라고 한 곳, 내가 갈 수 있는 곳인가", "여성 전용은 빼고, 어린이 진료는 빼고, 끝난 곳은 확인 필요로")
    make("about", "부천 내 순위 · 계산 방법", "어떻게 계산하는지 그대로 적었습니다")
    make("runs", "부천 내 순위 · 측정 주", "언제 잰 자료인가 — 2026-12-20 판")
    for c in site["categories"]:
        top = c["entities"][0]
        make(f"c-{c['key']}", f"부천 {c['name']} · AI 6곳", f"부천 {c['name']}, 나의 1위", f"4주 호명 1위 {top['name']} ({top['mentions']}/24) — 6곳 중 {top['models_named']}곳이 말함")
        make(f"q-{c['key']}", f"GenRank.com 질문 · 부천시", c["question"]["text"], f"검색 점수 {c['question']['score']} · 언급 업체 {c['question']['gate']['entities']}곳")
        for e in c["entities"][:12]:
            head = f"{e['models_named']}곳이 말함 · {e['mentions']}/24번"
            make(f"e-{e['slug'][:40]}", f"부천 {c['name']} · AI 4주 집계 {e['order']}위", e["name"], head)


def main():
    site = analyze()
    (APP / "data").mkdir(parents=True, exist_ok=True)
    # JS용 요약 데이터
    slim = {"week_start": site["week_start"], "window": site["categories"][0]["window"], "models": site["models"],
            "profiles": [[k, lbl] for k, lbl, _ in PROFILES],
            "categories": [{"key": c["key"], "name": c["name"], "group": c["group"], "question": c["question"]["text"],
                            "entities": [{k: e[k] for k in ("slug", "name", "mentions", "trials", "models_named", "mean_rank", "order", "flags")} for e in c["entities"]]} for c in site["categories"]]}
    (APP / "data" / "bucheon.json").write_text(json.dumps(slim, ensure_ascii=False), encoding="utf-8")
    build_assets()
    build_home(site)
    for c in site["categories"]:
        build_category(site, c)
        build_question(site, c)
    n_ent = build_entities(site)
    build_about(site); build_runs(site); build_404(); build_site_files(site)
    build_og(site)
    print("built categories:", len(site["categories"]), "entity pages:", n_ent)
    print("site url:", SITE_URL)


if __name__ == "__main__":
    main()
