#!/usr/bin/env python3
"""GenRank.com API v2 캐시(data/) → 「AI 추천 검증실 · 부천」 v2 정적 사이트(app/) 빌드.

- API 응답은 data/ 에 저장해 둔 것을 읽는다 (빌드 중 API 호출 없음).
- 출력: app/index.html, app/c/<key>/index.html, app/e/<slug>/index.html, app/q/<slug>/index.html,
        app/about/index.html, app/runs/index.html, app/assets/*, app/og/*.png, robots.txt, sitemap.xml, 404.html
"""
import json, re, math, shutil, html, datetime, pathlib, sys, os, urllib.parse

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
SITE_NAME = "AI 추천 검증실 · 부천"
SITE_TAG = "AI가 추천한 우리 동네, 가기 전에 팩트체크"
REGION_SLUG = "gg-bucheon"
WEEK_LABEL = "2026-52주"
WEEK_START = "2026-12-20"
WIN_FROM = "2026-11-29"
WIN_TO = "2026-12-20"

# 데이터 갱신 상태(genrank_fetch.py 가 기록). 실패하면 화면 상단에 ‘마지막으로 받은 판’ 안내를 띄운다.
try:
    FETCH_STATUS = json.loads((DATA / "fetch_status.json").read_text(encoding="utf-8"))
except Exception:
    FETCH_STATUS = {"ok": True}


def map_url(name):
    """네이버 지도 검색 링크 — 업체 이름 + 부천(지도에서 위치·영업시간 확인)."""
    return "https://map.naver.com/p/search/" + urllib.parse.quote("부천 " + name)

# ───────────────────────── 분야(목차)와 업종 순서 ─────────────────────────
# (group_code, 분야명, 한 줄 설명, [업종 key …])
GROUPS = [
    ("health", "의료·건강", "아플 때·검진 전에 찾는 곳", [
        "services-health-pediatrics", "services-health-dental", "services-health-orthopedics",
        "services-health-ent", "services-health-dermatology", "services-health-ophthalmology",
        "services-health-oriental", "services-health-obgyn", "services-health-checkup",
        "services-health-mental", "services-health-obesity", "services-health-plastic-surgery",
        "services-health-urology", "services-health-fertility", "services-health-hair-transplant",
    ]),
    ("edu", "교육·아이", "학원 상담·입소 전에 찾는 곳", [
        "services-education-math", "services-education-english", "services-education-art",
        "services-care-childcare", "services-care-postpartum", "services-education-driving",
    ]),
    ("beauty", "미용·운동", "예약·등록 전에 찾는 곳", [
        "services-beauty-hair", "services-beauty-nails", "services-beauty-skincare",
        "services-beauty-spa", "services-beauty-waxing", "services-beauty-barber",
        "services-beauty-tattoo", "services-fitness-gyms", "services-fitness-pt",
        "services-fitness-yoga", "services-fitness-martial-arts",
    ]),
    ("living", "주거·생활", "집·차·돈·법률 일을 맡기기 전에 찾는 곳", [
        "services-realestate-agents", "services-home-remodeling", "services-home-cleaning",
        "services-home-hvac", "services-home-plumbing", "services-logistics-moving",
        "services-auto-repair", "services-auto-wash", "services-auto-tires", "services-auto-dealers",
        "services-legal", "services-legal-criminal", "services-legal-divorce",
        "services-legal-realestate", "services-legal-scriveners",
        "services-professional-accounting", "services-professional-labor",
        "services-care-senior", "services-care-funeral",
    ]),
    ("leisure", "여가·외식·반려동물", "주말·모임·반려동물과 가기 전에 찾는 곳", [
        "places-cafes", "places-campsites", "places-study-cafes",
        "services-events-wedding", "services-events-photography", "services-events-florists",
        "services-pets-vets", "services-pets-grooming", "services-pets-boarding",
    ]),
]

# 업종별 「방문 전 전화로 물어볼 것 3개」
PHONE_QUESTIONS = {
    "services-health-pediatrics": ["오늘·이번 주 야간 진료를 하나요?", "일요일·공휴일에도 진료하나요?", "예방접종·영유아검진을 받을 수 있나요?"],
    "services-health-dental": ["야간·토요일 진료를 하나요?", "임플란트·교정 상담이 가능한가요?", "예약 없이 방문해도 되나요?"],
    "services-health-orthopedics": ["토요일·일요일에도 진료하나요?", "야간 진료는 몇 시까지인가요?", "도수치료·주사 비용은 얼마인가요?"],
    "services-health-ent": ["오늘·내일 진료 시간을 알려 주세요.", "목감기·중이염 당일 진료가 되나요?", "주차와 예약 방법을 알려 주세요."],
    "services-health-dermatology": ["토요일에도 진료하나요?", "피부 질환 진료와 미용 시술을 모두 보나요?", "예약 없이 방문해도 되나요?"],
    "services-health-ophthalmology": ["토요일·야간 진료를 하나요?", "라식·백내장 상담이 가능한가요?", "예약 없이 검사받을 수 있나요?"],
    "services-health-oriental": ["야간·토요일 진료를 하나요?", "첩약·추나 진료도 보나요?", "주차가 되나요? 예약이 필요한가요?"],
    "services-health-obgyn": ["산전 검사·출산 예약을 받고 있나요?", "토요일에도 진료하나요?", "여성 전문의 선생님이 계신가요?"],
    "services-health-checkup": ["국민건강보험 검진 대상인가요?", "검진 전 금식·예약은 어떻게 하나요?", "주말 검진이 가능한가요?"],
    "services-health-mental": ["첫 방문 예약이 필요한가요?", "상담·검사 비용은 얼마인가요?", "토요일·저녁 시간 진료가 있나요?"],
    "services-health-obesity": ["비만 관련 보험 진료가 되나요?", "첫 상담에 필요한 검사가 있나요?", "주사·처방 비용은 어떻게 되나요?"],
    "services-health-plastic-surgery": ["첫 상담 예약이 필요한가요?", "수술 전후 사진 상담이 가능한가요?", "토요일 상담이 되나요?"],
    "services-health-urology": ["토요일 진료를 하나요?", "검사 당일 결과를 알 수 있나요?", "예약 없이 방문해도 되나요?"],
    "services-health-fertility": ["난임 시술 지원 대상 진료를 받고 있나요?", "첫 방문에 배우자 동반이 필요한가요?", "시술 대기 기간은 얼마나 되나요?"],
    "services-health-hair-transplant": ["탈모 치료와 모발이식 상담이 모두 가능한가요?", "상담·검사 비용은 얼마인가요?", "수술 후 경과 관리는 어떻게 하나요?"],

    "services-education-math": ["초등·중등·고등 어느 학년을 받나요?", "학원 차량(셔틀)이 있나요?", "한 달 수강료와 상담 예약 방법을 알려 주세요."],
    "services-education-english": ["초등 반이 있나요? 성인 반도 있나요?", "학원 차량(셔틀)이 있나요?", "한 달 수강료는 얼마인가요?"],
    "services-education-art": ["초등 저학년 반이 있나요? 성인 수업도 있나요?", "한 달 수강료와 재료비는 얼마인가요?", "체험 수업이 있나요? 차량 운행을 하나요?"],
    "services-care-childcare": ["현재 모집 중인 반과 정원이 있나요?", "입소 대기 기간은 얼마나 되나요?", "종일반·차량 운행이 가능한가요?"],
    "services-care-postpartum": ["출산 예정일 기준 예약이 가능한가요?", "2주·3주 요금과 포함 서비스는 어떻게 되나요?", "신생아실·산모실 견학이 되나요?"],
    "services-education-driving": ["장내기능·도로주행 과정이 있나요?", "수강료와 시험 일정을 알려 주세요.", "주말 수업도 받을 수 있나요?"],

    "services-beauty-hair": ["예약 없이 갈 수 있나요?", "주차가 되나요?", "남성 커트·기장별 가격을 알려 주세요."],
    "services-beauty-nails": ["예약 없이 방문해도 되나요?", "오늘·이번 주 예약 시간이 있나요?", "손·발 기본 가격은 얼마인가요?"],
    "services-beauty-skincare": ["남성도 관리가 되나요?", "첫 방문 상담이 필요한가요?", "1회·정기권 요금은 얼마인가요?"],
    "services-beauty-spa": ["예약이 필수인가요?", "주말·야간 예약이 되나요?", "요금과 코스 시간을 알려 주세요."],
    "services-beauty-waxing": ["남성·여성 모두 가능한가요?", "당일 예약이 되나요?", "부위별 가격과 소요 시간을 알려 주세요."],
    "services-beauty-barber": ["예약제로 운영하나요?", "주차가 되나요?", "커트 가격은 얼마인가요?"],
    "services-beauty-tattoo": ["예약제로 운영하나요?", "상담은 얼마나 걸리나요?", "도안·사이즈별 견적을 알려 주세요."],
    "services-fitness-gyms": ["성인 남·여 모두 등록할 수 있나요?", "평일·주말 운영 시간과 주차를 알려 주세요.", "체험권이나 일일권이 있나요?"],
    "services-fitness-pt": ["체험 상담이 있나요? 1회 가격은 얼마인가요?", "담당 코치가 고정인가요?", "주차와 운영 시간을 알려 주세요."],
    "services-fitness-yoga": ["초보·임산부 반이 있나요?", "남녀 모두 수강할 수 있나요?", "주차와 예약 방법을 알려 주세요."],
    "services-fitness-martial-arts": ["초등 저학년 반이 있나요? 성인반도 있나요?", "학원 차량(셔틀)을 운행하나요?", "체험 수업이 있나요? 월 수강료는 얼마인가요?"],

    "services-realestate-agents": ["중개보수 요율은 어떻게 되나요?", "매물 확인 전 예약이 필요한가요?", "전세·월세 매물이 있나요?"],
    "services-home-remodeling": ["무료 실측·견적이 되나요?", "철거·자재·공사 기간을 구분해 견적을 주시나요?", "A/S 보증 기간은 얼마인가요?"],
    "services-home-cleaning": ["이사·입주 청소 견적은 어떻게 하나요?", "예약 가능한 날짜와 소요 시간을 알려 주세요.", "세제·장비·인원이 포함되나요?"],
    "services-home-hvac": ["에어컨 이전설치·세척 견적을 알려 주세요.", "출장비·철거비가 별도인가요?", "A/S 보증 기간은 얼마인가요?"],
    "services-home-plumbing": ["누수 탐지·수리 출장이 가능한가요?", "출장비·공사비 견적은 어떻게 되나요?", "야간·주말 긴급 수리가 되나요?"],
    "services-logistics-moving": ["방문 견적과 전화 견적 중 가능한 방식은?", "포장·정리·운반이 모두 포함되나요?", "예약 가능한 날짜와 요금을 알려 주세요."],
    "services-auto-repair": ["수입차·국산차 모두 정비하나요?", "정비 전 견적을 미리 받을 수 있나요?", "예약 없이 방문해도 되나요?"],
    "services-auto-wash": ["예약제로 운영하나요?", "소요 시간과 요금을 알려 주세요.", "실내·실외 세차 모두 가능한가요?"],
    "services-auto-tires": ["타이어 교체·얼라인먼트 비용은 얼마인가요?", "보유 재고를 전화로 확인할 수 있나요?", "예약이 필요한가요?"],
    "services-auto-dealers": ["매물 실차 확인이 가능한가요?", "성능점검기록부·보험이력을 열람할 수 있나요?", "수수료·부대비용이 있는지 알려 주세요."],
    "services-legal": ["첫 상담 비용이 있나요?", "어떤 사건을 주로 다루시나요?", "상담 예약 방법을 알려 주세요."],
    "services-legal-criminal": ["형사 사건 첫 상담이 되나요?", "선임 비용과 진행 기간을 알려 주세요.", "경찰 조사 동석이 가능한가요?"],
    "services-legal-divorce": ["이혼·양육권 상담이 되나요?", "첫 상담 비용과 준비 서류를 알려 주세요.", "조정·소송 진행 기간은 얼마나 걸리나요?"],
    "services-legal-realestate": ["임대차 분쟁 상담이 되나요?", "내용증명·소송 비용을 알려 주세요.", "첫 상담 시 준비할 서류가 있나요?"],
    "services-legal-scriveners": ["등기·내용증명 업무가 가능한가요?", "수수료와 소요 기간을 알려 주세요.", "방문 없이 서류 제출이 되나요?"],
    "services-professional-accounting": ["개인·법인 기장 상담이 되나요?", "월 기장료와 부가세 신고 비용은 얼마인가요?", "상담 예약 없이 방문해도 되나요?"],
    "services-professional-labor": ["노동청 상담·권리구제 업무가 가능한가요?", "첫 상담 비용은 얼마인가요?", "산재·해고 문제 상담이 되나요?"],
    "services-care-senior": ["장기요양등급 절차를 안내받을 수 있나요?", "입소 대기 기간과 비용은 얼마나 될까요?", "면회 시간과 견학이 가능한가요?"],
    "services-care-funeral": ["임종 시 바로 이용 가능한가요?", "상주·빈소·식당 이용 요금을 알려 주세요.", "상조 가입 여부와 할인 혜택이 있나요?"],

    "places-cafes": ["주차가 되나요?", "예약을 받나요?", "영업시간과 정기 휴무가 언제인가요?"],
    "places-campsites": ["지금(12월) 운영 중인가요? 겨울 휴무가 있나요?", "예약 방법과 이용 요금을 알려 주세요.", "주차·화장실·샤워실이 있나요?"],
    "places-study-cafes": ["시간권·기간권 요금은 얼마인가요?", "예약 없이 이용할 수 있나요?", "콘센트·개인 좌석이 있는지 알려 주세요."],
    "services-events-wedding": ["화요일·주말 예약이 가능한가요?", "예식 비용과 보증 인원을 알려 주세요.", "견학·상담 예약이 필요한가요?"],
    "services-events-photography": ["예약제로 운영하나요?", "촬영 패키지와 가격을 알려 주세요.", "원본·수정본 제공 범위는 어떻게 되나요?"],
    "services-events-florists": ["예약제로 운영하나요?", "당일 배달·픽업이 가능한가요?", "꽃다발 가격대를 알려 주세요."],
    "services-pets-vets": ["야간·공휴일 진료가 되나요?", "예약 없이 방문해도 되나요?", "중성화·접종 비용은 얼마인가요?"],
    "services-pets-grooming": ["예약제로 운영하나요?", "견종·체중별 요금을 알려 주세요.", "접종 완료 확인이 필요한가요?"],
    "services-pets-boarding": ["예약제로 운영하나요?", "1박 요금과 요구 접종을 알려 주세요.", "24시간 케어·CCTV 확인이 되나요?"],
}

# 첫 화면 빠른 업종 칩 (업종 key, 칩 라벨) — 해당 업종 검증 페이지로 바로 이동
QUICK_CHIPS = [
    ("services-health-pediatrics", "소아과"),
    ("places-campsites", "캠핑장"),
    ("services-events-florists", "꽃집"),
    ("services-health-ophthalmology", "안과"),
    ("services-health-dental", "치과"),
    ("services-health-orthopedics", "정형외과"),
    ("services-beauty-hair", "미용실"),
    ("services-fitness-gyms", "헬스장"),
    ("services-education-math", "수학학원"),
    ("services-realestate-agents", "부동산"),
    ("services-legal", "변호사"),
    ("services-pets-vets", "동물병원"),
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
# v1 표시 순서 유지 (가중치 순)
MODEL_ORDER = ["serpapi/naver-ai-overview", "openai/gpt-6-luna", "anthropic/claude-haiku-5.5",
               "serpapi/google-ai-overview", "google/gemini-3.5-flash-lite", "serpapi/naver-ai-mode"]

# ───────────────────────── 검증 규칙 (문장 패턴) ─────────────────────────
CLOSURE = re.compile(
    r"운영\s*(이\s*)?종료|운영을\s*(중단|종료)|운영\s*중단|영업\s*(이\s*)?(종료|중단)|영업\s*중단|"
    r"폐업|폐점|폐장|폐쇄|문을\s*닫|더\s*이상\s*(운영|영업)|운영\s*중인\s*곳으로\s*보면\s*안|"
    r"철거\s*(예정|되었|됐|중)|철거됐|이전\s*(예정|했습니다|했|중)|이사를\s*(갔|왔)|사라졌|없어졌")
SEASON = re.compile(
    r"동절기\s*(휴무|휴장)|동절기(?:인|에는|기간)?[^\n]{0,24}휴무|겨울\s*(휴무|휴장)|시즌별|"
    r"임시\s*휴(업|관|원)|휴업\s*(중|중입니다)")
WORKS = re.compile(
    r"리모델링\s*(중이라고|중이며|중입니다|중이어서|예정)|공사\s*(중이라고|중이며|중입니다|중이어서|진행\s*중)|"
    r"확장\s*공사|오픈\s*예정|운영\s*시간(?:이|은)?\s*(바뀌|변경|달라)")
BOOKING = re.compile(r"예약제|예약\s*필수|사전\s*예약|100%\s*예약|당일\s*예약")

FLAGS = [
    ("closure", "종료·폐업 언급", CLOSURE),
    ("season", "동절기·시즌 변동", SEASON),
    ("works", "공사·변경 언급", WORKS),
    ("booking", "예약제", BOOKING),
    ("women_only", "여성 전용", re.compile(
        r"(여성\s*회원\s*(전용|만)|여성\s*회원들만|여성만\s*이용|여성\s*전문(?!\s*의료)|여성\s*전용\s*(헬스장|헬스|피트니스|센터|스튜디오|미용실|샵|공간|샵)|여성\s*전용(이에요|입니다|예요|으로)|여성\s*전용\s*센터|여성\s*전용\s*피트니스)")),
    ("men_only", "남성 전용", re.compile(r"남성\s*(전용|회원만)")),
    ("night", "야간 진료·운영", re.compile(r"야간\s*(진료|운영|에도)|야간진료|밤\s*1[01]시|평일\s*(야간|저녁\s*진료)|저녁\s*진료|달빛어린이")),
    ("sunday", "일요일", re.compile(r"일요일\s*(진료|에도|오전|09|9시|~)|일요일에도|주말\s*[·/]?\s*공휴일|토\s*[·/]?\s*일|연중무휴|365일")),
    ("saturday", "토요일", re.compile(r"토요일\s*(진료|오전|09|점심|08|10|~)|토요일에도|토\s*09|토\s*10")),
    ("parking", "주차", re.compile(r"주차\s*(가능|무료|편|장|2시간|불가|어려|는\s*되|를\s*할)|무료\s*주차|지하\s*주차|발렛|주차장")),
    ("shuttle", "차량·셔틀", re.compile(r"셔틀|차량\s*(운행|지원|이\s*있|을\s*운행)|학원\s*차|학원차")),
    ("trial", "체험 수업", re.compile(r"체험\s*(수업|가능|을\s*해|해\s*보|권)|무료\s*체험|1회\s*체험")),
    ("kids", "유아·초등 대상", re.compile(r"유치부|유아\s*(반|부|전용|놀이방|체육)|미취학|초등부|초등\s*(반|저학년|고학년|학생|대상)|초·중·고|초중고|초등\s*저학년")),
    ("adult", "성인반", re.compile(r"성인\s*(반|부|수업|대상|수련|도)|성인도")),
]
FLAG_LABEL = {k: v for k, v, _ in FLAGS}
FLAG_ORDER = [k for k, _, _ in FLAGS]

# 상태 배지 (개별 업체)
STATUS_LABEL = {
    "danger": "종료 의심",
    "warn": "변동 주의",
    "note": "예약제",
    "ok": "안심",
}
STATUS_DESC = {
    "danger": "AI 답변 원문에 운영 종료·폐장·폐업 언급이 있습니다.",
    "warn": "동절기 휴무·시즌 변동·공사·변경 언급이 있습니다.",
    "note": "답변에 예약제·사전 예약이 언급되어 있습니다.",
    "ok": "AI 원문에서 종료·변동 문장이 발견되지 않았습니다. 영업을 보증하지는 않습니다.",
}
CONSENSUS_LABEL = {6: "만장일치", "major": "다수 합의", "split": "의견 분열"}


# ───────────────────────── v4: 경량 색인·실행 카드(.ics) ─────────────────────────
STATUS_CODE = {"ok": 0, "note": 1, "warn": 2, "danger": 3}
KST_TZ = datetime.timezone(datetime.timedelta(hours=9))
# 미리 만들어 두는 .ics 알림 시각(JS가 없거나 링크를 바로 열 때). 다음 영업일(월) 09:00 KST.
VISIT_SLOT_KST = datetime.datetime(2026, 12, 28, 9, 0)


def ics_escape(s):
    return (str(s).replace("\\", "\\\\").replace("\r\n", "\n").replace("\n", "\\n")
            .replace(";", "\\;").replace(",", "\\,"))


def ics_fold(line):
    """RFC 5545 줄 접기 — UTF-8 바이트 기준 75옥텟(이어지는 줄은 74)씩."""
    line = str(line)
    out, cur, first = [], line, True
    while cur:
        limit = 75 if first else 74
        b = 0
        i = 0
        while i < len(cur):
            w = len(cur[i].encode("utf-8"))
            if b + w > limit:
                break
            b += w
            i += 1
        if i == 0:
            i = 1
        out.append(("" if first else " ") + cur[:i])
        cur = cur[i:]
        first = False
    return "\r\n".join(out)


def visit_ics(uid, name, cat, label, qs, url, start_kst=None):
    """전화 확인 알림 .ics — 요약(업체·업종), 메모에 전화 질문 3개·페이지 주소·출처."""
    start = start_kst or VISIT_SLOT_KST
    su = start.replace(tzinfo=KST_TZ).astimezone(datetime.timezone.utc)
    eu = su + datetime.timedelta(minutes=30)
    z = lambda d: d.strftime("%Y%m%dT%H%M%SZ")
    desc = ["부천 " + cat + (" · " + name if name else "") + (" · AI 주장: " + label if label else ""), "전화로 물어볼 것:"]
    for i, q in enumerate(qs, 1):
        desc.append(f"{i}) {q}")
    desc.append("검증 페이지: " + url)
    desc.append("자료: GenRank.com " + WEEK_START + " 측정")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//ai-verify-bucheon//v4 KO", "CALSCALE:GREGORIAN", "METHOD:PUBLISH",
             "BEGIN:VEVENT", "UID:" + uid + "@ai-verify-bucheon",
             "DTSTAMP:" + z(datetime.datetime(2026, 12, 26, 3, 0, tzinfo=datetime.timezone.utc)),
             "DTSTART:" + z(su), "DTEND:" + z(eu),
             "SUMMARY:" + ics_escape("전화 확인 — " + (name or ("부천 " + cat))),
             "DESCRIPTION:" + ics_escape("\n".join(desc)),
             "BEGIN:VALARM", "ACTION:DISPLAY",
             "DESCRIPTION:" + ics_escape("전화로 물어볼 것 3개 — " + (name or cat)),
             "TRIGGER:PT0M", "END:VALARM", "END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(ics_fold(l) for l in lines) + "\r\n"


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


def josa(word, pair):
    """받침에 맞는 조사 붙이기. pair=('이','가')"""
    w = str(word).strip()
    ch = w[-1] if w else ""
    if "가" <= ch <= "힣":
        return w + (pair[0] if (ord(ch) - 0xAC00) % 28 else pair[1])
    return w + pair[1]


def norm_kr(s):
    return re.sub(r"[\s()\[\]·・&,\-]", "", s).lower()


def build_matchers(ents_sorted):
    """업체 이름(+끝말을 뗀 변형) → id. 변형은 이 업종 안에서 유일할 때만 쓴다."""
    full = {norm_kr(e["name"]): e["id"] for e in ents_sorted}
    counts, variants = {}, {}
    for e in ents_sorted:
        n = e["name"]
        cands = {n}
        for suf in ("의원", "병원", "학원", "스튜디오", "센터", "본원", "점", " 부천", " 부천점", " 부천본원"):
            if n.endswith(suf) and len(norm_kr(n[: -len(suf)])) >= 4:
                cands.add(n[: -len(suf)].strip())
        if " " in n:
            cands.add(n.split()[0])
        if "태권도" in n:
            cands.add(n.replace("태권도", "태권"))
        if "치과의원" in n:
            cands.add(n.replace("치과의원", "치과"))
        if "캠핑장" in n:
            cands.add(n.replace("캠핑장", "야영장"))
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
    # 캠핑장→야영장 변형은 이름이 달라도 같은 곳으로 본다
    for e in ents_sorted:
        if "캠핑장" in e["name"]:
            k = norm_kr(e["name"].replace("캠핑장", "야영장"))
            out.setdefault(k, e["id"])
    return out


LIST_AFTER = re.compile(r"^(이나|나\s|·|,\s*등|등)")
GENERIC = re.compile(r"(여부|확인하시|확인하세요|확인해\s*보|알려주시면|알려주세요|문의하시|문의하세요|찾는다면\s*$|\[강조 표시|에 따라)")
HAS_FACT = re.compile(r"(진료합니다|운영합니다|진료한다|영업합니다|가능합니다|있습니다|입니다\s*$|오전|오후|\d{1,2}:\d{2}|까지|폐장|종료|휴무|예약제|공사|리모델링)")
STALE = re.compile(r"오래된\s*(글|자료|정보)|영업\s*여부|현재\s*영업|확인되지\s*않|찾을\s*수\s*없|정보가\s*없|변동이\s*(클|크|있)|달라질\s*수|미리\s*(전화|확인)")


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
        if cur:
            sections.append(cur)
    else:
        sections, cur = [], []
        for l in lines:
            if not l.strip():
                if cur:
                    sections.append(cur); cur = []
            else:
                cur.append(l)
        if cur:
            sections.append(cur)

    for sec in sections:
        cur = None
        for l in sec:
            st = l.strip()
            if not st:
                continue
            e = find_ents(st)
            if st.startswith("|"):
                if cur:
                    yield cur; cur = None
                if e:
                    yield (e, st)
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
                if cur is None:
                    cur = [set(), st]
                else:
                    cur[1] += "\n" + st
        if cur:
            yield (cur[0], cur[1])


def consensus_class(n):
    if n >= 6:
        return "unanim"
    if n >= 4:
        return "major"
    return "split"


CONSENSUS_KO = {"unanim": "만장일치", "major": "다수 합의", "split": "의견 분열"}


# ───────────────────────── 분석 ─────────────────────────
def analyze():
    regions = load(DATA / "regions.json")
    region = next(r for r in regions["regions"] if r["slug"] == REGION_SLUG)
    models_all = load(DATA / "models_regional.json")["models"]
    by_id = {m["model_id"]: m for m in models_all}
    active = [mid for mid in MODEL_ORDER if mid in by_id]
    runs = load(DATA / "runs_regional.json")["runs"]
    latest_run = max(runs, key=lambda r: r["week_start"])
    cat_names = {c["key"]: c["name_ko"] for c in load(DATA / "categories.json")["categories"]}

    leaves = {l["key"]: l for l in region["leaves"]}
    group_of = {}
    for gi, (gcode, gname, gdesc, keys) in enumerate(GROUPS):
        for k in keys:
            group_of[k] = (gi, gcode, gname, gdesc)

    cats = []
    for gi, (gcode, gname, gdesc, keys) in enumerate(GROUPS):
        for key in keys:
            slug = f"{key}--gg-bucheon"
            res = load(DATA / "results" / f"{slug}.json")
            leaf = leaves.get(key, {"published": True, "weeks_measured": 4})
            qmeta = None
            qfile = DATA / "questions" / f"{key}__gg-bucheon.json"
            if qfile.exists():
                qs = load(qfile)["questions"]
                if qs:
                    qmeta = qs[0]
            names = {e["id"]: e for e in res["entities"]}
            ents_sorted = sorted(res["entities"], key=lambda e: -len(e["name"]))
            matcher = build_matchers(ents_sorted)

            # 최신 주 답변에서의 순위/목록
            latest = {}
            latest_models = {}
            for m, r in zip(res["models"], res["responses"]):
                mid = m["model_id"]
                if mid not in active:
                    continue
                for e in r.get("entities", []):
                    if e.get("role") == "answer" or e.get("rank"):
                        cur = latest.setdefault(e["id"], {})
                        cur[mid] = e.get("rank")
                        latest_models.setdefault(e["id"], set()).add(mid)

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
            src_domains, src_types = {}, {}
            for m, r in zip(res["models"], res["responses"]):
                mid = m["model_id"]
                if mid not in active:
                    continue
                seen = set()
                for c in r.get("citations", []):
                    d = c.get("domain") or ""
                    if not d or d == "genrank.com" or d in seen:
                        continue
                    seen.add(d)
                    t = c.get("type") or "other"
                    if d not in src_domains:
                        src_domains[d] = {"domain": d, "type": t, "models": [], "count": 0}
                    src_domains[d]["count"] += 1
                    src_domains[d]["models"].append(MODEL_SHORT.get(mid, m.get("name", mid)))
                    src_types[t] = src_types.get(t, 0) + 1
            sources = sorted(src_domains.values(), key=lambda x: (-x["count"], x["domain"]))[:10]

            # 조건 문장 추출
            flags = {}
            name_by_id = {e["id"]: e["name"] for e in res["entities"]}

            def ents_in(sent):
                n = norm_kr(sent)
                return {eid for k, eid in matcher.items() if k in n}

            for m, r in zip(res["models"], res["responses"]):
                mid = m["model_id"]
                if mid not in active:
                    continue
                text = r.get("response_text") or ""
                for unit_ents, unit_text in iter_units(text, matcher):
                    sents = split_sentences(unit_text)
                    for sent in sents:
                        se = ents_in(sent)
                        if GENERIC.search(sent) and not HAS_FACT.search(sent):
                            continue
                        for fkey, label, pat in FLAGS:
                            if not pat.search(sent):
                                continue
                            if fkey in ("closure", "season", "works"):
                                if se:
                                    targets = se
                                elif len(unit_ents) == 1 and len(unit_text) <= 500:
                                    targets = unit_ents
                                else:
                                    continue
                            else:
                                if len(se) == 1:
                                    targets = se
                                elif len(se) == 0 and len(unit_ents) == 1 and len(unit_text) <= 400:
                                    targets = unit_ents
                                else:
                                    continue
                            if fkey in ("women_only", "men_only"):
                                if len(se) > 1:
                                    continue
                            for eid in targets:
                                fname = name_by_id.get(eid, "")
                                if fkey not in ("closure", "season", "works"):
                                    n_sent = norm_kr(sent); n_name = norm_kr(fname)
                                    pos = n_sent.find(n_name)
                                    if pos >= 0 and LIST_AFTER.search(n_sent[pos + len(n_name): pos + len(n_name) + 4]):
                                        continue
                                q1 = shorten(sent, 150)
                                cur = flags.setdefault(eid, {}).setdefault(fkey, [])
                                if not any(x["model_id"] == mid and x["quote"] == q1 for x in cur):
                                    cur.append({"model_id": mid, "model": MODEL_SHORT.get(mid, m.get("name", mid)), "quote": q1})

            # 이름에 '우먼' → 여성 전용 근거(이름)
            for e in res["entities"]:
                if "우먼" in e["name"]:
                    flags.setdefault(e["id"], {}).setdefault("women_only", [])

            # 주별 호명 추이 (history 파일이 있는 업종만)
            hist = None
            hfile = DATA / f"history_{slug}.json"
            if hfile.exists():
                h = load(hfile)
                weeks = sorted({p["week_start"] for p in h["points"]})
                series, hnames = {}, {}
                for he in h.get("entities", []):
                    hnames[he["id"]] = he["name"]
                for p in h["points"]:
                    if p["model_id"] in active and p.get("mentioned"):
                        series.setdefault(p["entity_id"], {w: 0 for w in weeks})
                        series[p["entity_id"]][p["week_start"]] = series[p["entity_id"]].get(p["week_start"], 0) + 1
                hist = {"weeks": weeks, "by_name": {hnames.get(eid, eid): {w: series.get(eid, {}).get(w, 0) for w in weeks} for eid in hnames},
                        "by_id": {eid: {w: series.get(eid, {}).get(w, 0) for w in weeks} for eid in hnames}}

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
                fl = flags.get(eid, {})
                if "closure" in fl:
                    status = "danger"
                elif "season" in fl or "works" in fl:
                    status = "warn"
                elif "booking" in fl:
                    status = "note"
                else:
                    status = "ok"
                lmods = latest_models.get(eid, set())
                entities.append({
                    "id": eid, "slug": e["slug"], "name": e["name"],
                    "mentions": a["mentions"], "trials": a["trials"], "models_named": models_named,
                    "mean_rank": wmean,
                    "per_model": {k: {**pm.get(k, {"mentions": 0, "trials": 0, "mean_rank": None}), "latest_rank": latest.get(eid, {}).get(k)} for k in active},
                    "flags": fl, "status": status,
                    "latest_models": sorted(lmods, key=lambda x: MODEL_ORDER.index(x) if x in MODEL_ORDER else 99),
                    "latest_rank": min([r for r in latest.get(eid, {}).values() if r] or [None]) if latest.get(eid) else None,
                    "history": hist["by_id"].get(eid) if hist else None,
                })
            entities.sort(key=lambda x: (-x["mentions"], x["mean_rank"] if x["mean_rank"] is not None else 99, -x["models_named"], x["name"]))
            for i, e in enumerate(entities, 1):
                e["order"] = i

            top = entities[0] if entities else None
            cclass = consensus_class(top["models_named"]) if top else "split"
            counts = {"danger": 0, "warn": 0, "note": 0, "ok": 0}
            for e in entities:
                counts[e["status"]] += 1

            q = {
                "slug": slug,
                "text": (qmeta or {}).get("text") or res["question"]["text"],
                "score": ((qmeta or {}).get("rank") or {}).get("score"),
                "basis": ((qmeta or {}).get("rank") or {}).get("basis"),
                "gate": (qmeta or {}).get("gate"),
                "weeks_measured": (qmeta or {}).get("weeks_measured", leaf.get("weeks_measured")),
                "first_measured_week": (qmeta or {}).get("first_measured_week"),
                "published": leaf.get("published", True),
            }
            cats.append({
                "key": key, "name": cat_names.get(key, key), "group": gname, "gcode": gcode, "gi": gi,
                "question": q, "week_start": res["week_start"],
                "window": {"from": res["cells_4w"]["from_week"], "to": res["cells_4w"]["to_week"]},
                "methodology": res["methodology_version"],
                "genrank_category_url": f"https://www.genrank.com/ko-kr/c/{key}/r/{REGION_SLUG}",
                "genrank_question_url": f"https://www.genrank.com/ko-kr/c/{key}/r/{REGION_SLUG}",
                "entities": entities, "sources": sources, "source_types": src_types,
                "phone_questions": PHONE_QUESTIONS.get(key, []),
                "consensus": {"models": top["models_named"] if top else 0, "class": cclass,
                              "label": CONSENSUS_KO[cclass]},
                "counts": counts, "history": hist,
                "latest_week_models": len({mid for e in entities for mid in e["latest_models"]}),
            })

    # 응답 원문 수준 통계 (360개 답변)
    n_answers = 0; n_stale = 0; n_booking = 0; booking_hits = 0
    for leaf in region["leaves"]:
        if not leaf["published"] or leaf["key"] not in group_of:
            continue
        res = load(DATA / "results" / f"{leaf['key']}--gg-bucheon.json")
        for m, r in zip(res["models"], res["responses"]):
            if m["model_id"] not in active:
                continue
            t = r.get("response_text") or ""
            if r.get("status") == "ok" and t:
                n_answers += 1
            if STALE.search(t):
                n_stale += 1
            bh = len(BOOKING.findall(t))
            if bh:
                n_booking += 1; booking_hits += bh

    all_entities = [(c, e) for c in cats for e in c["entities"]]
    site = {
        "region": {"name": region["name_ko"], "slug": region["slug"], "leaves": len(region["leaves"]),
                   "published": sum(1 for l in region["leaves"] if l["published"])},
        "week_start": latest_run["week_start"],
        "run": {k: latest_run.get(k) for k in ("week_start", "status", "questions_total", "questions_completed", "completed_at")},
        "models": [{"id": mid, "name": by_id[mid]["name"], "short": MODEL_SHORT.get(mid, by_id[mid]["name"]),
                    "code": MODEL_CODE.get(mid, by_id[mid]["name"]), "weight": by_id[mid]["weight"]} for mid in active],
        "categories": cats,
        "groups": [{"code": g[0], "name": g[1], "desc": g[2], "keys": g[3]} for g in GROUPS],
        "totals": {
            "cats": len(cats),
            "entities": len(all_entities),
            "entities_over": len([1 for c, e in all_entities if e["mentions"] >= 3]),
            "cells": len(cats) * 6,
            "answers": n_answers,
            "stale": n_stale,
            "booking_answers": n_booking,
            "booking_hits": booking_hits,
            "danger": sum(1 for c, e in all_entities if e["status"] == "danger"),
            "warn": sum(1 for c, e in all_entities if e["status"] == "warn"),
            "note": sum(1 for c, e in all_entities if e["status"] == "note"),
            "ok": sum(1 for c, e in all_entities if e["status"] == "ok"),
            "unanim": sum(1 for c in cats if c["consensus"]["class"] == "unanim"),
            "major": sum(1 for c in cats if c["consensus"]["class"] == "major"),
            "split": sum(1 for c in cats if c["consensus"]["class"] == "split"),
        },
    }
    return site


# ───────────────────────── HTML 조각 ─────────────────────────
def votes_html(n, total=6, cls="", title=None):
    t = title or f"AI {total}곳 중 {n}곳이 4주 동안 이 이름을 댔습니다"
    cells = "".join(f'<i class="{"on" if i < n else "off"}"></i>' for i in range(total))
    return f'<span class="votes {cls}" role="img" aria-label="{esc(t)}" title="{esc(t)}">{cells}<span class="vn">{n}/{total}</span></span>'


def badge_html(code, label=None):
    label = label or STATUS_LABEL.get(code, code)
    return f'<span class="badge b-{esc(code)}">{esc(label)}</span>'


def cons_badge_html(c):
    cc = c["consensus"]["class"]
    label = {"unanim": "만장일치 6/6", "major": f'다수 합의 {c["consensus"]["models"]}/6', "split": f'의견 분열 {c["consensus"]["models"]}/6'}[cc]
    return f'<span class="badge b-{cc}">{esc(label)}</span>'


def quote_html(model, text, extra=""):
    return f'<p class="q">{extra}<span class="q-ai">{esc(model)}</span>“{esc(text)}”</p>'


def flags_block(ent, maxq=1, only=None, show_label=True):
    """조건/위험 문장 블록 (정적 HTML)."""
    fl = ent["flags"]
    rows = []
    keys = [k for k in FLAG_ORDER if k in fl and (only is None or k in only)]
    for fkey in keys:
        qs = fl[fkey]
        label = FLAG_LABEL.get(fkey, fkey)
        if not qs:
            if fkey == "women_only":
                rows.append('<li class="fl fl-women_only"><b>여성 전용</b><span class="fl-note">업체 이름에 ‘우먼’</span></li>')
            continue
        qhtml = "".join(quote_html(q["model"], q["quote"]) for q in qs[:maxq])
        nmodels = len({q["model"] for q in qs})
        more = f'<span class="fl-note">AI {nmodels}곳</span>' if nmodels > 1 else ""
        rows.append(f'<li class="fl fl-{esc(fkey)}"><b>{esc(label)}</b>{more}{qhtml}</li>')
    if not rows:
        return ""
    return f'<ul class="fl-list">{"".join(rows)}</ul>'


def primary_quote(ent):
    """목록용 대표 문장: 위험/변동 → 예약 → 여성전용 → 기타 순."""
    for fkey in ("closure", "season", "works", "booking", "women_only", "men_only", "night", "sunday", "parking"):
        qs = ent["flags"].get(fkey)
        if qs:
            q = qs[0]
            return fkey, q
    return None, None


# ───────────────────────── CSS ─────────────────────────
CSS = r"""
@font-face{font-family:"Plex";src:url("../assets/fonts/IBMPlexSansKR-Regular.ttf") format("truetype");font-weight:400;font-display:swap}
@font-face{font-family:"Plex";src:url("../assets/fonts/IBMPlexSansKR-Medium.ttf") format("truetype");font-weight:500;font-display:swap}
@font-face{font-family:"Plex";src:url("../assets/fonts/IBMPlexSansKR-SemiBold.ttf") format("truetype");font-weight:600;font-display:swap}
@font-face{font-family:"Plex";src:url("../assets/fonts/IBMPlexSansKR-Bold.ttf") format("truetype");font-weight:700;font-display:swap}
@font-face{font-family:"Myeongjo";src:url("../assets/fonts/NanumMyeongjo-ExtraBold.ttf") format("truetype");font-weight:800;font-display:swap}
:root{
  --paper:#f2ede1; --sheet:#faf7ee; --ink:#181612; --ink2:#4b463d; --ink3:#6e675a;
  --rule:#c4baa6; --rule2:#ddd5c4;
  --danger:#9b2317; --warn:#8a5606; --ok:#1e5a41; --note:#3a5a6b;
  --maxw:1240px;
}
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-behavior:smooth}
body{margin:0;background:var(--paper);color:var(--ink);font-family:"Plex",system-ui,sans-serif;font-size:16px;line-height:1.65;word-break:keep-all;overflow-wrap:anywhere}
a{color:inherit;text-underline-offset:3px}
.wrap{max-width:var(--maxw);margin:0 auto;padding:0 28px}
@media(max-width:640px){.wrap{padding:0 16px}}

/* ── 마스트헤드 ── */
.mast{border-bottom:2px solid var(--ink)}
.mast-strip{display:flex;justify-content:space-between;gap:10px;font-size:12px;letter-spacing:.03em;color:var(--ink2);padding:8px 0;border-bottom:1px solid var(--rule2)}
.mast-main{display:flex;align-items:center;justify-content:space-between;gap:12px 24px;padding:15px 0 13px;flex-wrap:wrap}
.logo{font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(22px,3.3vw,31px);letter-spacing:-.01em;text-decoration:none;line-height:1;white-space:nowrap}
.logo .city{display:inline-block;font-family:"Plex";font-size:12px;font-weight:700;letter-spacing:.12em;border:1px solid var(--ink);padding:2px 7px;margin-left:9px;vertical-align:4px}
.nav{display:flex;gap:20px;font-size:13.5px;font-weight:600}
.nav a{text-decoration:none;border-bottom:1px solid transparent;padding-bottom:2px;white-space:nowrap}
.nav a:hover,.nav a.on{border-color:var(--ink)}
@media(max-width:720px){
  .mast-main{padding:12px 0 8px}
  .nav{width:100%;gap:16px;overflow-x:auto;padding-bottom:3px}
  .mast-strip .ms-r{display:none}
}

/* ── 공통 타이포 ── */
.kicker{font-size:12px;font-weight:700;letter-spacing:.14em;color:var(--ink2);margin:0 0 12px}
h1{font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(32px,5vw,62px);line-height:1.12;letter-spacing:-.02em;margin:0 0 18px}
h1 em{font-style:normal;color:var(--danger)}
h2{font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(23px,2.9vw,33px);line-height:1.25;letter-spacing:-.01em;margin:0}
h3{letter-spacing:-.01em}
.lead{font-size:clamp(16px,1.45vw,19px);color:var(--ink2);margin:0;max-width:44em}
.small{font-size:12.5px;color:var(--ink3)}
.meta-line{font-size:13px;color:var(--ink2);margin:6px 0 0;line-height:1.6}
.meta-line b{color:var(--ink)}
.weekbadge{display:inline-block;font-size:12px;font-weight:700;letter-spacing:.04em;border:1px solid var(--ink);padding:2px 8px;margin-right:8px;white-space:nowrap}
.crumb{font-size:13px;color:var(--ink2);margin:18px 0 6px}
.crumb a{text-decoration:none;border-bottom:1px solid var(--rule)}
.crumb a:hover{border-color:var(--ink)}

/* ── 히어로 ── */
.hero{padding:20px 0 4px}
.hero-cols{display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,.85fr);gap:18px 56px;align-items:start;margin-top:6px}
.axes{list-style:none;margin:0;padding:0;border-top:1px solid var(--ink)}
.axes li{display:grid;grid-template-columns:32px 1fr;gap:10px;padding:9px 0;border-bottom:1px solid var(--rule2);font-size:14px;color:var(--ink2);line-height:1.5}
.axes .ax-no{font-family:"Myeongjo",serif;font-size:15px;color:var(--ink3);line-height:1.5}
.axes b{display:block;color:var(--ink);font-size:15.5px}
@media(max-width:860px){.hero-cols{grid-template-columns:1fr}}

/* ── KPI ── */
.kpi{display:grid;grid-template-columns:repeat(6,minmax(0,1fr));border-top:2px solid var(--ink);border-bottom:1px solid var(--rule);margin:30px 0 0}
.kpi>div{padding:15px 14px 13px;border-left:1px solid var(--rule2)}
.kpi>div:first-child{border-left:0;padding-left:0}
.kpi b{display:block;font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(25px,3.2vw,42px);line-height:1;letter-spacing:-.02em}
.kpi span{display:block;font-size:12px;color:var(--ink2);margin-top:7px;line-height:1.42}
.kpi .is-danger b{color:var(--danger)}
.kpi .is-warn b{color:var(--warn)}
@media(max-width:980px){.kpi{grid-template-columns:repeat(3,minmax(0,1fr))}
  .kpi>div:nth-child(3n+1){border-left:0;padding-left:0}
  .kpi>div:nth-child(n+4){border-top:1px solid var(--rule2)}}
@media(max-width:540px){.kpi{grid-template-columns:repeat(2,minmax(0,1fr))}
  .kpi>div:nth-child(3n+1){border-left:1px solid var(--rule2);padding-left:14px}
  .kpi>div:nth-child(2n+1){border-left:0;padding-left:0}
  .kpi>div:nth-child(n+3){border-top:1px solid var(--rule2)}}

/* ── 섹션 ── */
.sec{margin-top:60px}
.sec-head{display:flex;align-items:baseline;justify-content:space-between;gap:10px 16px;border-top:2px solid var(--ink);padding-top:12px;margin-bottom:8px;flex-wrap:wrap}
.sec-note{font-size:12.5px;color:var(--ink3)}

/* ── 헤드라인 스토리 ── */
.story{display:grid;grid-template-columns:74px minmax(0,1fr);gap:4px 20px;padding:24px 0 22px;border-bottom:1px solid var(--rule)}
.story:last-child{border-bottom:0}
.story-no{font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(30px,4vw,50px);line-height:1;color:var(--ink3)}
.story .tagline{font-size:12px;font-weight:700;letter-spacing:.12em;color:var(--danger);margin:4px 0 6px}
.story .tagline.t-warn{color:var(--warn)}
.story .tagline.t-ok{color:var(--ok)}
.story h3{font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(21px,2.5vw,30px);line-height:1.28;margin:0 0 10px}
.story h3 a{text-decoration:none}
.story h3 a:hover{text-decoration:underline}
.story p.body{color:var(--ink2);margin:0 0 10px;font-size:15.5px;max-width:50em}
.story .links{margin-top:12px;font-size:13.5px;display:flex;flex-wrap:wrap;gap:6px 18px}
.story .links a{font-weight:600}
@media(max-width:640px){.story{grid-template-columns:1fr;gap:0}.story-no{font-size:24px;margin-bottom:4px}}

/* ── 인용 ── */
.q{margin:8px 0 0;font-size:14px;color:var(--ink2);line-height:1.55;padding-top:8px;border-top:1px solid var(--rule2)}
.q .q-fl{display:inline-block;font-size:11px;font-weight:700;letter-spacing:.04em;color:var(--ink2);border:1px solid var(--rule);padding:0 5px;margin-right:6px;vertical-align:2px}
.q .q-ai{display:inline-block;font-size:11px;font-weight:700;letter-spacing:.06em;border:1px solid var(--ink);padding:1px 6px;margin-right:7px;color:var(--ink);vertical-align:2px;white-space:nowrap}
.q-list{margin:8px 0 0}
.q-list .q:first-child{border-top:0;padding-top:0}

/* ── 분야별 목차 ── */
.group{padding:22px 0 4px}
.group-head{display:flex;align-items:baseline;gap:12px;border-bottom:2px solid var(--ink);padding-bottom:7px;flex-wrap:wrap}
.group-head .gno{font-family:"Myeongjo",serif;font-size:19px;color:var(--ink3)}
.group-head h3{font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(21px,2.3vw,27px);margin:0}
.group-head .gmeta{font-size:12.5px;color:var(--ink3);margin-left:auto}
.catlist{list-style:none;margin:0;padding:0}
.catrow{display:grid;grid-template-columns:minmax(0,1.05fr) minmax(0,1.5fr) 108px auto;gap:4px 18px;align-items:center;padding:10px 0;border-bottom:1px solid var(--rule2)}
.catrow .cnamecell{display:flex;flex-direction:column;align-items:flex-start;gap:1px;min-width:0}
.catrow .cname{font-weight:700;font-size:16px;text-decoration:none;line-height:1.4}
.catrow .cname:hover{text-decoration:underline}
.catrow .cgen{font-size:11.5px;font-weight:600;color:var(--ink2);text-decoration:none;border-bottom:1px solid var(--rule);line-height:1.5;padding:2px 0;white-space:nowrap}
.catrow .cgen:hover,.catrow .cgen:focus{color:var(--ink);border-color:var(--ink)}
.catrow .ctop{color:var(--ink2);font-size:13.5px;min-width:0;line-height:1.45}
.catrow .ctop b{color:var(--ink);font-weight:600}
.catrow .ctop .cn{font-variant-numeric:tabular-nums;color:var(--ink3);margin-left:6px;font-size:12px}
.catrow .cflag{justify-self:end}
@media(max-width:820px){
  .catrow{grid-template-columns:minmax(0,1fr) auto;gap:2px 10px;padding:11px 0}
  .catrow .cnamecell{grid-column:1;grid-row:1}
  .catrow .cflag{grid-column:2;grid-row:1}
  .catrow .ctop{grid-column:1 / -1}
  .catrow .cvotes{grid-column:1 / -1}
}

/* ── 합의 미터 ── */
.votes{display:inline-flex;align-items:center;gap:3px;white-space:nowrap;font-variant-numeric:tabular-nums;font-size:12px;color:var(--ink2)}
.votes i{display:inline-block;width:8px;height:13px;background:transparent;border:1px solid var(--ink)}
.votes i.on{background:var(--ink)}
.votes .vn{margin-left:4px;font-weight:700;color:var(--ink);font-size:12.5px}
.votes.split i.on{background:var(--danger);border-color:var(--danger)}
.votes.split .vn{color:var(--danger)}

/* ── 배지 ── */
.badge{display:inline-block;font-size:11.5px;font-weight:700;letter-spacing:.05em;padding:2px 7px;border:1px solid currentColor;white-space:nowrap;line-height:1.55}
.b-danger{color:var(--paper);background:var(--danger);border-color:var(--danger)}
.b-warn{color:var(--warn);border-color:var(--warn)}
.b-note{color:var(--note);border-color:var(--note)}
.b-ok{color:var(--ok);border-color:var(--ok)}
.b-split{color:var(--danger);border-color:var(--danger)}
.b-unanim{color:var(--ok);border-color:var(--ok)}
.b-major{color:var(--ink2);border-color:var(--ink2)}

/* ── 읽는 법 ── */
.legend{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:1px solid var(--ink);border-bottom:1px solid var(--rule)}
.legend>div{padding:14px 18px 14px 0;border-left:1px solid var(--rule2);padding-left:16px}
.legend>div:first-child{border-left:0;padding-left:0}
.legend p{margin:6px 0 0;font-size:13.5px;color:var(--ink2);line-height:1.55}
@media(max-width:860px){.legend{grid-template-columns:repeat(2,minmax(0,1fr))}
  .legend>div:nth-child(3){border-left:0;padding-left:0}
  .legend>div:nth-child(n+3){border-top:1px solid var(--rule2)}}
@media(max-width:520px){.legend{grid-template-columns:1fr}.legend>div{border-left:0;padding-left:0;border-top:1px solid var(--rule2)}.legend>div:first-child{border-top:0}}

/* ── 업종 페이지 ── */
.cat-head{padding:24px 0 0}
.facts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:2px solid var(--ink);border-bottom:1px solid var(--rule);margin:20px 0 0}
.facts>div{padding:13px 16px 12px;border-left:1px solid var(--rule2)}
.facts>div:first-child{border-left:0;padding-left:0}
.facts .fl{display:block;font-size:11.5px;font-weight:700;letter-spacing:.1em;color:var(--ink3)}
.facts .fv{display:block;font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(18px,1.9vw,23px);line-height:1.3;margin-top:4px}
.facts .fs{display:block;font-size:12.5px;color:var(--ink2);margin-top:2px;line-height:1.45}
@media(max-width:900px){.facts{grid-template-columns:repeat(2,minmax(0,1fr))}
  .facts>div:nth-child(3){border-left:0;padding-left:0}
  .facts>div:nth-child(n+3){border-top:1px solid var(--rule2)}}
@media(max-width:379px){.facts{grid-template-columns:1fr}.facts>div{border-left:0;padding-left:0}.facts>div+div{border-top:1px solid var(--rule2)}}

.callout{margin:22px 0 0;border:1px solid var(--danger);background:var(--sheet);padding:15px 18px 14px}
.callout h3{margin:0 0 4px;font-family:"Myeongjo",serif;font-weight:800;font-size:20px;color:var(--danger)}
.callout p{margin:0 0 4px;font-size:14.5px;color:var(--ink2)}
.callout .q{border-top-color:var(--rule)}
.callout .call-go{margin-top:8px;font-size:13.5px;font-weight:600}

.layout{display:grid;grid-template-columns:minmax(0,1fr);gap:0}
.layout aside{margin-top:36px}
@media(min-width:1020px){
  .layout{grid-template-columns:minmax(0,1fr) 322px;gap:56px}
  .layout aside{position:sticky;top:16px;align-self:start}
}
.subhead{display:flex;align-items:baseline;justify-content:space-between;gap:10px 16px;flex-wrap:wrap;border-top:2px solid var(--ink);padding-top:11px;margin:40px 0 4px}
.subhead h2{font-size:clamp(21px,2.4vw,27px)}
.filters{display:flex;flex-wrap:wrap;gap:7px;margin:12px 0 6px}
.fbtn{appearance:none;background:transparent;border:1px solid var(--rule);color:var(--ink2);font:600 13px/1 "Plex",sans-serif;padding:8px 11px;cursor:pointer}
.fbtn:hover{border-color:var(--ink);color:var(--ink)}
.fbtn[aria-pressed="true"]{background:var(--ink);border-color:var(--ink);color:var(--paper)}
.fbtn .cnt{font-variant-numeric:tabular-nums;font-weight:700;margin-left:3px}
.fcount{font-size:12.5px;color:var(--ink3);margin:0 0 4px}

.ent{border-top:1px solid var(--rule);padding:15px 0 13px}
.ent.is-hidden{display:none}
.ent.first{border-top:1px solid var(--ink)}
.ent .ehead{display:flex;align-items:baseline;gap:6px 10px;flex-wrap:wrap}
.ent .eno{font-family:"Myeongjo",serif;font-weight:800;font-size:18px;color:var(--ink3);min-width:1.8em}
.ent h3{margin:0;font-size:19px;line-height:1.32;font-weight:700}
.ent h3 a{text-decoration:none}
.ent h3 a:hover{text-decoration:underline}
.ent .emeta{display:flex;flex-wrap:wrap;align-items:center;gap:4px 14px;font-size:13px;color:var(--ink2);margin:5px 0 0;padding-left:0}
.ent .emeta b{color:var(--ink);font-variant-numeric:tabular-nums}
.ent .emeta .to-gen{font-size:12.5px;text-decoration:none;border-bottom:1px solid var(--rule);color:var(--ink2)}
.ent .q{margin-top:8px}
.ent .elinks{margin:8px 0 0;font-size:12.5px;color:var(--ink3)}
.ent .elinks a{color:var(--ink2);text-decoration:none;border-bottom:1px solid var(--rule);margin-right:12px}
.ent .elinks a:hover{border-color:var(--ink)}

.fl-list{list-style:none;margin:8px 0 0;padding:0}
.fl-list .fl{margin:0 0 6px;font-size:13.5px}
.fl-list .fl b{font-weight:700;margin-right:6px}
.fl-list .fl .fl-note{font-size:11.5px;color:var(--ink3);margin-left:2px}
.fl-list .fl .q{margin:4px 0 0;border-top:0;padding-top:0}
.fl-list .fl.fl-closure b{color:var(--danger)}
.fl-list .fl.fl-season b,.fl-list .fl.fl-works b{color:var(--warn)}
.fl-list .fl.fl-booking b{color:var(--note)}

/* ── 사이드 박스 ── */
aside .box{border-top:2px solid var(--ink);padding:11px 0 16px;margin-bottom:12px}
aside .box h3{font-size:15px;margin:0 0 6px;font-weight:700;letter-spacing:.01em}
.ask{list-style:none;margin:6px 0 0;padding:0;counter-reset:ask}
.ask li{counter-increment:ask;position:relative;padding:8px 0 8px 28px;border-bottom:1px solid var(--rule2);font-size:14.5px;line-height:1.5}
.ask li:before{content:counter(ask,decimal-leading-zero);position:absolute;left:0;top:9px;font-size:11px;font-weight:700;color:var(--ink3);letter-spacing:.06em}
.srclist{list-style:none;margin:4px 0 0;padding:0}
.srclist li{padding:6px 0;border-bottom:1px solid var(--rule2);font-size:13px;line-height:1.45}
.srclist li b{font-weight:600}
.srclist .sn{float:right;font-variant-numeric:tabular-nums}
.srclist .st{color:var(--ink3);margin-left:6px;font-size:11.5px}
.srclist .sm{display:block;font-size:11.5px;color:var(--ink3)}
.hist-table{width:100%;border-collapse:collapse;font-size:12px;margin-top:6px}
.hist-table th,.hist-table td{padding:4px 2px;text-align:center;border-bottom:1px solid var(--rule2);font-variant-numeric:tabular-nums;white-space:nowrap}
.hist-table th:first-child,.hist-table td:first-child{text-align:left;max-width:104px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.hist-table th{font-weight:600;color:var(--ink3);font-size:11px}
.hist-table td.z{color:var(--ink3)}

table.pm{width:100%;border-collapse:collapse;font-size:13.5px;margin-top:8px}
table.pm th,table.pm td{border-bottom:1px solid var(--rule2);padding:7px 6px;text-align:left}
table.pm td.n,table.pm th.n{text-align:right;font-variant-numeric:tabular-nums}
.table-wrap{overflow-x:auto}

/* ── 업체 검증 카드 ── */
.verdict-bar{display:flex;gap:12px 16px;flex-wrap:wrap;align-items:baseline;border:1px solid var(--ink);background:var(--sheet);padding:15px 18px;margin:18px 0 0}
.verdict-bar.v-danger{border-color:var(--danger)}
.verdict-bar.v-warn{border-color:var(--warn)}
.verdict-bar p{margin:0;font-size:15px;color:var(--ink2);flex:1 1 320px}
.verdict-bar p b{color:var(--ink)}
.card-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border-top:2px solid var(--ink);border-bottom:1px solid var(--rule);margin:20px 0 0}
.card-grid>div{padding:13px 16px 12px;border-left:1px solid var(--rule2)}
.card-grid>div:first-child{border-left:0;padding-left:0}
.card-grid .cl{font-size:11.5px;font-weight:700;letter-spacing:.1em;color:var(--ink3);display:block}
.card-grid .cv{font-family:"Myeongjo",serif;font-weight:800;font-size:22px;line-height:1.25;display:block;margin-top:3px}
.card-grid .cs{font-size:12px;color:var(--ink2);display:block}
@media(max-width:800px){.card-grid{grid-template-columns:repeat(2,minmax(0,1fr))}
 .card-grid>div:nth-child(3){border-left:0;padding-left:0}
 .card-grid>div:nth-child(n+3){border-top:1px solid var(--rule2)}}
@media(max-width:359px){.card-grid{grid-template-columns:1fr}.card-grid>div{border-left:0;padding-left:0}}

/* ── 푸터 ── */
footer.foot{margin-top:70px;border-top:2px solid var(--ink);padding:20px 0 46px;font-size:12.5px;color:var(--ink2)}
.foot-grid{display:grid;grid-template-columns:minmax(0,.8fr) minmax(0,1.2fr);gap:14px 44px}
.foot-brand{font-family:"Myeongjo",serif;font-weight:800;font-size:19px;color:var(--ink);margin:0 0 6px}
footer.foot p{margin:4px 0;line-height:1.65}
footer.foot a{color:var(--ink2)}
.foot-links{display:flex;flex-wrap:wrap;gap:4px 16px;margin-top:8px}
.src-note{font-size:12px;color:var(--ink3)}
@media(max-width:720px){.foot-grid{grid-template-columns:1fr}}
.hidden{display:none}
.ics a{font-weight:600}
pre.code{overflow:auto;padding:14px 16px;border:1.5px solid #c4baa6;background:#f7f2e6;font:13px/1.65 ui-monospace,Menlo,Consolas,monospace;color:#181612;white-space:pre}
.fetchwarn{margin:10px 0;padding:10px 14px;border:1.5px solid #9b2317;background:#fbf3ef;color:#5c1f16;font-size:14px}

/* ── 첫 화면 빠른 찾기 (히어로 최상단) ── */
.quickfind{margin:0;border:2px solid var(--ink);background:var(--sheet);padding:16px 20px 14px}
.qf-label{display:flex;flex-wrap:wrap;align-items:baseline;gap:4px 10px;font-size:13.5px;font-weight:700;letter-spacing:.06em;color:var(--ink);margin:0 0 8px}
.qf-label .small{font-weight:400;letter-spacing:0}
.qf-row{display:flex;gap:8px;align-items:stretch}
#catsearch{flex:1 1 auto;min-width:0;width:100%;max-width:760px;min-height:52px;padding:12px 16px;font:500 18px/1.4 "Plex",system-ui,sans-serif;border:2px solid var(--ink);background:#fffdf7;color:var(--ink);border-radius:0;-webkit-appearance:none;appearance:none}
#catsearch::-webkit-search-cancel-button,#catsearch::-webkit-search-decoration{-webkit-appearance:none;display:none}
#catsearch::placeholder{color:var(--ink3)}
#catsearch:focus{outline:3px solid var(--ink);outline-offset:2px}
.qf-clear{appearance:none;border:2px solid var(--ink);background:var(--ink);color:var(--paper);font:700 14px/1 "Plex",sans-serif;padding:0 16px;min-height:52px;cursor:pointer;white-space:nowrap}
.qf-chips{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:10px 0 0}
.qf-chips .ql{font-size:12px;font-weight:700;letter-spacing:.1em;color:var(--ink3);margin-right:2px}
.chip{display:inline-flex;align-items:center;min-height:36px;padding:0 12px;border:1px solid var(--ink2);background:transparent;color:var(--ink);font-size:13.5px;font-weight:600;text-decoration:none;white-space:nowrap}
.chip:hover,.chip:focus{background:var(--ink);color:var(--paper)}
.qf-status{margin:10px 0 0;font-size:12.5px;color:var(--ink2);min-height:1.4em}
.qf-status.is-slow,.qf-status.is-warn{color:var(--danger);font-weight:600}
.qf-results{list-style:none;margin:8px 0 0;padding:0;border-top:1px solid var(--ink)}
.qf-results li{border-bottom:1px solid var(--rule2)}
.qf-results a{display:flex;align-items:baseline;justify-content:space-between;gap:4px 12px;padding:9px 2px;text-decoration:none;font-size:14px;line-height:1.45}
.qf-results a:hover,.qf-results a:focus{background:var(--paper)}
.qf-results b{font-weight:700}
.qf-results .rmeta{color:var(--ink2);font-size:12px;text-align:right}
.qf-count{margin:8px 0 0}
.qf-more{margin:6px 0 0;font-size:12.5px}
.qf-next{margin:8px 0 0;font-size:12.5px;color:var(--ink2)}
.qf-scene{margin:10px 0 0;font-size:12.5px;color:var(--ink2);line-height:1.55}
.datastatus{margin:8px 0 0;font-size:12px;color:var(--ink2)}
.datastatus.is-slow,.datastatus.is-warn{color:var(--danger);font-weight:600}

/* ── 모바일 터치 타깃 44px · 360px 대응 ── */
@media(max-width:720px){
  .quickfind{padding:12px 12px 12px}
  #catsearch{font-size:16px;min-height:48px;padding:10px 12px}
  .qf-clear{min-height:48px;padding:0 12px}
  .chip{min-height:44px;padding:0 13px;font-size:14px}
  .qf-results a{padding:10px 2px;min-height:44px}
  .qf-results .rmeta{text-align:left}
  .fbtn{min-height:44px;padding:10px 13px;font-size:13.5px}
  .logo{display:inline-flex;align-items:center;min-height:44px}
  .nav a{display:inline-flex;align-items:center;justify-content:center;min-height:44px;min-width:44px;padding-bottom:0}
  .ent .elinks{display:flex;flex-wrap:wrap;gap:0 14px}
  .ent .elinks a{display:inline-flex;align-items:center;min-height:44px;margin-right:0}
  .ent h3 a{display:inline-flex;align-items:center;min-height:44px}
  .facts .fv a,table.pm a,main p.lead a{display:inline-flex;align-items:center;min-height:44px}
  .story .links a{display:inline-flex;align-items:center;min-height:44px}
  .cnamecell{flex-direction:row;flex-wrap:wrap;align-items:center;gap:0 10px}
  .catrow .cname,.catrow .cgen{display:inline-flex;align-items:center;min-height:44px}
  .catrow .cname{min-width:44px}
  aside .box a,.callout .call-go a,main p.small a{display:inline-flex;align-items:center;min-height:44px}
  .foot-links a{display:inline-flex;align-items:center;min-height:44px;min-width:44px}
  .ics a,.crumb a{display:inline-flex;align-items:center;min-height:44px;min-width:44px}
  .qf-next a,.qf-more a{display:inline-flex;align-items:center;min-height:44px}
  .mast-strip{flex-wrap:wrap;row-gap:2px}
}
@media(max-width:390px){
  .wrap{padding:0 14px}
  .qf-chips{gap:6px}
  .chip{font-size:13.5px;padding:0 11px}
  h1{font-size:30px}
  .kpi b{font-size:24px}
  .catrow .cgen{white-space:normal}
}

/* ── v4: 접근성 기본값 — 포커스 링·모션 최소화·스크린리더 전용 ── */
:focus-visible{outline:3px solid var(--ink);outline-offset:2px}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap;border:0}
@media (prefers-reduced-motion:reduce){
  html{scroll-behavior:auto}
  *,*::before,*::after{transition:none!important;animation:none!important}
}

/* ── v4: 실행 카드 — 오늘 바로 전화·방문 확인 기록(.ics · localStorage) ── */
.act{margin:22px 0 0;border:2px solid var(--ink);background:var(--sheet);padding:16px 18px 14px}
.act h2{font-family:"Myeongjo",serif;font-weight:800;font-size:clamp(20px,2.2vw,25px);line-height:1.25;letter-spacing:-.01em;margin:0}
.act h3{font-family:"Plex",system-ui,sans-serif;font-weight:700;font-size:14.5px;line-height:1.4;letter-spacing:.01em;margin:0 0 8px}
.act-now{margin:6px 0 0;font-size:13.5px;font-weight:600;line-height:1.5;color:var(--ink)}
.act-claim{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;margin:10px 0 0;padding:8px 0 0;border-top:1px solid var(--rule);font-size:13.5px;color:var(--ink2)}
.act-claim .act-k{font-size:11.5px;font-weight:700;letter-spacing:.1em;color:var(--ink3)}
.act-claim b{color:var(--ink)}
.act-grid{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:14px 24px;margin:12px 0 0}
@media(max-width:760px){.act-grid{grid-template-columns:1fr}}
.act-box{border-top:1px solid var(--ink);padding:10px 0 0;min-width:0}
.act-qs{list-style:none;margin:0;padding:0}
.act-q{display:flex;align-items:flex-start;gap:10px;min-height:44px;padding:8px 0;border-bottom:1px solid var(--rule2);font-size:14.5px;line-height:1.45;cursor:pointer}
.act-q:last-child{border-bottom:0}
.act-q input{flex:0 0 auto;width:22px;height:22px;margin:1px 0 0;accent-color:var(--ink)}
.act-q .qn{display:block;font-size:11px;font-weight:700;letter-spacing:.08em;color:var(--ink3)}
.act-q input:checked + span{color:var(--ink2);text-decoration:line-through}
.act-btns{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0 0}
.btn{display:inline-flex;align-items:center;justify-content:center;min-height:44px;padding:0 14px;border:2px solid var(--ink);background:transparent;color:var(--ink);font:600 14px/1.25 "Plex",system-ui,sans-serif;text-align:center;text-decoration:none;cursor:pointer;-webkit-appearance:none;appearance:none}
.btn:hover,.btn:focus{background:var(--ink);color:var(--paper)}
.btn-ics{border-color:var(--ok);color:var(--ok)}
.btn-ics:hover,.btn-ics:focus{background:var(--ok);border-color:var(--ok);color:var(--paper)}
.act-res{border:0;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 10px}
@media(max-width:420px){.act-res{grid-template-columns:1fr}}
.act-r{display:flex;align-items:center;gap:8px;min-height:44px;padding:6px 10px;border:1px solid var(--rule);background:#fffdf7;font-size:14px;font-weight:600;color:var(--ink);cursor:pointer}
.act-r:hover{border-color:var(--ink)}
.act-r input{width:20px;height:20px;margin:0;flex:0 0 auto;accent-color:var(--ink)}
.act-r:has(input:checked){background:var(--ink);border-color:var(--ink);color:var(--paper)}
.act-memo-l{display:block;margin:10px 0 4px;font-size:12px;font-weight:700;letter-spacing:.04em;color:var(--ink2)}
.act-memo{display:block;width:100%;min-height:64px;padding:10px 12px;border:1.5px solid var(--ink2);background:#fffdf7;color:var(--ink);font:400 16px/1.5 "Plex",system-ui,sans-serif;resize:vertical}
.act-memo:focus{outline:3px solid var(--ink);outline-offset:1px}
.act-verdict{margin:10px 0 0;padding:8px 10px;border-left:4px solid var(--rule);background:var(--paper);font-size:13.5px;line-height:1.5;color:var(--ink2)}
.act-verdict b{color:var(--ink)}
.act-verdict.is-match{border-left-color:var(--ok)}
.act-verdict.is-match b{color:var(--ok)}
.act-verdict.is-mismatch{border-left-color:var(--danger)}
.act-verdict.is-mismatch b{color:var(--danger)}
.act-saved{margin:6px 0 0;color:var(--ink3)}
.act-foot{margin:10px 0 0;color:var(--ink3)}
.mybadge{display:inline-block;font-size:11.5px;font-weight:700;line-height:1.55;letter-spacing:.02em;padding:2px 7px;border:1px solid var(--ok);color:var(--ok);white-space:nowrap}
.mybadge.is-mismatch{border-color:var(--danger);color:var(--danger)}
.act-cat{margin:18px 0 0;display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 18px;align-items:center}
@media(max-width:700px){.act-cat{grid-template-columns:1fr}}
.act-cat h2{grid-column:1 / -1;font-size:clamp(19px,2vw,22px)}
.act-cat .act-now,.act-cat .act-desc{grid-column:1 / -1}
.act-cat .act-desc{margin:2px 0 0;font-size:13.5px;line-height:1.55;color:var(--ink2)}
.act-cat .act-desc b{color:var(--ink)}
.act-cat .act-btns{margin:6px 0 0}
.act-cat .act-summary{grid-column:1 / -1;margin:8px 0 0;padding:8px 0 0;border-top:1px solid var(--rule);font-size:13.5px;line-height:1.55;color:var(--ink2)}
.act-cat .act-summary b{color:var(--ink)}

/* ── v4: 좁은 화면(≤560px) 표 → 카드 리플로우 ── */
@media(max-width:560px){
  table.pm,table.pm tbody,table.pm tr,table.pm td{display:block}
  table.pm tr:first-child{display:none}
  table.pm tr{border:1px solid var(--rule);background:var(--sheet);padding:8px 10px;margin:0 0 8px}
  table.pm td{border:0;padding:2px 0;text-align:left}
  table.pm td.n{text-align:left}
  table.pm td:first-child{font-weight:700;font-size:15px}
  table.pm td[data-label]::before{content:attr(data-label);display:block;margin-top:6px;font-size:11.5px;font-weight:700;letter-spacing:.08em;color:var(--ink3)}
  table.pm td:first-child[data-label]::before{display:none}
  table.pm a{display:inline-flex;align-items:center;min-height:44px;min-width:44px}
  table.hist-table,table.hist-table tbody,table.hist-table tr,table.hist-table td{display:block}
  table.hist-table tr:first-child{display:none}
  table.hist-table tr{border:1px solid var(--rule);background:var(--sheet);padding:8px 10px;margin:0 0 8px}
  table.hist-table td{border:0;display:flex;justify-content:space-between;gap:12px;text-align:left;padding:3px 0;max-width:none;white-space:normal}
  table.hist-table td:first-child{font-weight:700;font-size:15px;margin-bottom:4px}
  table.hist-table td[data-label]::before{content:attr(data-label);flex:0 0 auto;font-size:12px;color:var(--ink3);order:-1}
}

"""

JS = r"""
(function(){
  var $=function(s,c){return (c||document).querySelector(s)};
  var $$=function(s,c){return [].slice.call((c||document).querySelectorAll(s))};
  var STATUS_KO={danger:'종료 의심',warn:'변동 주의',note:'예약제',ok:'안심'};

  /* ── 1. 업종 페이지 상태 필터 ── */
  var bar=$('[data-filterbar]');
  if(bar){
    var btns=$$('.fbtn',bar);
    var rows=$$('[data-status]');
    var cnt=$('[data-fcount]');
    var apply=function(f){
      var shown=0;
      rows.forEach(function(r){
        var ok=(f==='all'||r.getAttribute('data-status')===f);
        r.classList.toggle('is-hidden', !ok);
        if(ok) shown++;
      });
      btns.forEach(function(b){ b.setAttribute('aria-pressed', b.getAttribute('data-filter')===f?'true':'false'); });
      if(cnt) cnt.textContent='표시 중 '+shown+'곳'+(shown?'':' — 이 조건에 해당하는 업체가 없습니다. ‘전체’를 눌러 보세요.');
    };
    btns.forEach(function(b){ b.addEventListener('click', function(){ apply(b.getAttribute('data-filter')); }); });
    apply('all');
  }

  /* ── 2. 첫 화면 업종·업체 찾기 (v4) ──
     · 업종 60개 + 대표 업체 60곳(4주 1위)은 첫 HTML에서 즉시 검색
     · 업체 3,030곳 전체 색인은 경량 형식(약 105KB)을 조용히 불러와 도착하면 자동으로 덧붙임
     · 응답 지연 경고 문구를 띄우지 않는다 */
  var q=$('#catsearch');
  if(q){
    var crows=$$('#fields .catrow');
    var ccnt=$('#catcount'), st=$('#qfstatus'), res=$('#qfresults'), more=$('#qfmore'), clear=$('#qfclear');
    var catsDom=crows.map(function(r){
      var a=r.querySelector('.cname'), tb=r.querySelector('.ctop b'), cn=r.querySelector('.ctop .cn');
      return {n:a?a.textContent:'', u:a?a.getAttribute('href'):'',
              top:tb?tb.textContent:'', tu:r.getAttribute('data-top-href')||'', ts:r.getAttribute('data-top-status')||'',
              cn:cn?cn.textContent:''};
    });
    var norm=function(s){ return (s||'').toLowerCase().replace(/\s+/g,''); };
    var setStatus=function(txt,cls){ if(!st) return; st.textContent=txt||''; st.className='qf-status'+(cls?' '+cls:''); };
    var IDLE_HINT='업종 이름 60개는 지금 바로 거릅니다 — 대표 업체 60곳도 바로 나오고, 업체 3,030곳 전체 색인은 준비되는 대로 자동으로 붙습니다.';
    var index=null, ents=null, indexState='idle';
    var flat=function(j){
      var arr=[], gs=(j&&j.g)||[];
      for(var gi=0;gi<gs.length;gi++){
        var g=gs[gi], key=g.k||'', rws=g.e||[];
        for(var i=0;i<rws.length;i++){
          var r=rws[i], nm=r[0], link=r[1]||'', code=r[2], url;
          if(link==='e') url='e/'+nm.replace(/ /g,'-')+'-gg-bucheon/index.html';
          else if(link.indexOf('e:')===0) url='e/'+link.slice(2)+'/index.html';
          else if(link==='a') url='c/'+key+'/index.html#'+nm.replace(/ /g,'-')+'-gg-bucheon';
          else if(link.indexOf('a:')===0) url='c/'+key+'/index.html#'+link.slice(2);
          else url='c/'+key+'/index.html';
          arr.push([nm, gi, url, (typeof code==='number')?code:0]);
        }
      }
      return arr;
    };
    var li=function(href,title,meta){
      var el=document.createElement('li');
      var a=document.createElement('a'); a.setAttribute('href',href);
      var b=document.createElement('b'); b.textContent=title;
      var m=document.createElement('span'); m.className='rmeta'; m.textContent=meta;
      a.appendChild(b); a.appendChild(m); el.appendChild(a); return el;
    };
    var slowT=null;
    var startLoad=function(){
      if(indexState!=='idle') return;
      indexState='loading';
      slowT=setTimeout(function(){
        if(indexState==='loading'){
          indexState='slow';
          if((q.value||'').trim()) run();
          else setStatus(IDLE_HINT);
        }
      }, 8000);
      fetch(q.getAttribute('data-index')||'assets/search-index.json')
        .then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); })
        .then(function(j){
          clearTimeout(slowT);
          index=j; ents=flat(j); indexState='ready';
          if((q.value||'').trim()) run();
          else setStatus('업체 '+(j.n||ents.length).toLocaleString()+'곳 색인 준비됨 — 업종 60개와 함께 이름으로 바로 찾습니다.');
        })
        .catch(function(e){
          clearTimeout(slowT);
          indexState='error';
          var why=(e&&e.name==='AbortError')?'응답 시간 초과':((e&&e.message)||'네트워크 오류');
          if((q.value||'').trim()) run();
          else setStatus('업체 색인을 불러오지 못했습니다('+why+') — 업종 이름 60개는 그대로 검색되고, 아래 목록에서 업체를 찾을 수 있습니다.','is-warn');
        });
    };
    var run=function(){
      var raw=(q.value||'').trim(), t=norm(raw);
      if(clear) clear.hidden=!raw;
      var n=0;
      crows.forEach(function(r){
        var hay=norm(r.getAttribute('data-q')||r.textContent);
        var ok=!t||hay.indexOf(t)>-1;
        r.classList.toggle('is-hidden',!ok); if(ok) n++;
      });
      $$('#fields .group').forEach(function(g){ g.classList.toggle('is-hidden', !g.querySelector('.catrow:not(.is-hidden)')); });
      if(ccnt) ccnt.textContent=(raw?'목록에서 걸러진 업종 ':'전체 ')+n+'개 업종'+(raw&&!n?' — 다른 낱말로 찾아보세요':'');
      if(!res) return;
      while(res.firstChild) res.removeChild(res.firstChild);
      if(more) more.textContent='';
      if(!t){
        res.hidden=true;
        if(indexState==='ready') setStatus('업체 '+(index.n||0).toLocaleString()+'곳 색인 준비됨 — 업종 60개와 함께 이름으로 바로 찾습니다.');
        else if(indexState==='error') setStatus('업체 색인을 불러오지 못했습니다 — 업종 이름 60개는 그대로 검색되고, 아래 목록에서 업체를 찾을 수 있습니다.','is-warn');
        else setStatus(IDLE_HINT);
        return;
      }
      res.hidden=false;
      var shown=0;
      catsDom.forEach(function(c){ if(shown<6 && norm(c.n).indexOf(t)>-1){ res.appendChild(li(c.u,c.n,'업종')); shown++; } });
      var eShown=0;
      if(ents){
        for(var i=0;i<ents.length && eShown<12;i++){
          var e=ents[i];
          if(norm(e[0]).indexOf(t)>-1){
            res.appendChild(li(e[2], e[0], (catsDom[e[1]]?catsDom[e[1]].n:'')+(STATUS_KO[e[3]]?(' · '+STATUS_KO[e[3]]):'')));
            eShown++;
          }
        }
      } else {
        for(var k=0;k<catsDom.length && eShown<12;k++){
          var c=catsDom[k];
          if(c.top && norm(c.top).indexOf(t)>-1){
            res.appendChild(li(c.tu||c.u, c.top, c.n+' · 대표 1위'+(STATUS_KO[c.ts]?(' · '+STATUS_KO[c.ts]):'')));
            eShown++;
          }
        }
      }
      if(more && n) more.innerHTML='<a href="#fields">아래 60개 업종 목록에서 '+n+'개 업종 보기 ↓</a>';
      if(indexState==='ready'){
        if(!shown && !eShown) setStatus('‘'+raw+'’에 해당하는 업종·업체가 없습니다. 다른 낱말로 찾아보세요 (예: 캠핑장, 소아과, 꽃집).','is-warn');
        else setStatus('‘'+raw+'’ 검색 결과 — 업종 '+shown+'개 · 업체 '+eShown+'곳');
      } else if(indexState==='error'){
        if(!shown && !eShown) setStatus('‘'+raw+'’에 해당하는 업종·대표 업체가 없습니다. 업체 색인을 불러오지 못해 전체 업체 이름은 찾지 못했습니다.','is-warn');
        else setStatus('‘'+raw+'’ 검색 결과 — 업종 '+shown+'개 · 대표 업체 '+eShown+'곳 (전체 색인은 불러오지 못했습니다)','is-warn');
      } else if(indexState==='slow' || indexState==='loading'){
        if(!shown && !eShown) setStatus('‘'+raw+'’에 해당하는 업종이 목록에 없습니다. 대표 업체 60곳에도 없습니다 — 전체 업체 색인이 붙으면 자동으로 다시 찾아 드립니다.');
        else setStatus('‘'+raw+'’ 검색 결과 — 업종 '+shown+'개 · 대표 업체 '+eShown+'곳 (전체 3,030곳 색인이 붙으면 자동으로 더 찾아 드립니다)');
      } else {
        if(!shown && !eShown) setStatus('‘'+raw+'’에 해당하는 업종·업체가 없습니다. 다른 낱말로 찾아보세요 (예: 캠핑장, 소아과, 꽃집).','is-warn');
        else setStatus('‘'+raw+'’ 검색 결과 — 업종 '+shown+'개 · 업체 '+eShown+'곳');
      }
    };
    q.addEventListener('input', function(){ startLoad(); run(); });
    q.addEventListener('focus', function(){ startLoad(); });
    if(clear) clear.addEventListener('click', function(){ q.value=''; run(); q.focus(); });
    if((q.value||'').trim()){ startLoad(); run(); } else { setStatus(IDLE_HINT); }
    startLoad();
  }

  /* ── 3. 자료 상태(fetch_status.json) — 조용한 확인·실패 안내 ── */
  var ds=$$('[data-fetchstatus]');
  if(ds.length && typeof fetch==='function'){
    var week=ds[0].getAttribute('data-week')||'';
    var url=ds[0].getAttribute('data-status-url')||'data/fetch_status.json';
    var base='마지막으로 받은 판('+week+') 기준 화면을 그대로 보여 줍니다.';
    var fmt=function(s){ if(!s) return '기록 없음'; return String(s).replace('T',' ').replace(/\+\d\d:\d\d$|Z$/,'')+' UTC'; };
    var render=function(txt,cls){ ds.forEach(function(el){ el.textContent=txt; el.className='datastatus'+(cls?' '+cls:''); }); };
    var sT=setTimeout(function(){ render('자료 상태 확인이 늦어지고 있습니다. '+base,'is-slow'); }, 8000);
    var ctrl2=(typeof AbortController!=='undefined')?new AbortController():null;
    var rT=setTimeout(function(){ if(ctrl2) ctrl2.abort(); }, 12000);
    fetch(url, ctrl2?{signal:ctrl2.signal}:undefined)
      .then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); })
      .then(function(j){
        clearTimeout(sT); clearTimeout(rT);
        if(j && j.ok===false){
          render('주의 — GenRank.com API에서 새 자료를 받지 못해 '+base+' (오류: '+(j.error||'응답 없음')+')','is-warn');
        } else {
          render('자료 상태 정상 · '+(j.week_start||week)+' 판 · 마지막 갱신 '+fmt(j.last_success)+' (data/fetch_status.json)');
        }
      })
      .catch(function(e){
        clearTimeout(sT); clearTimeout(rT);
        var why=(e&&e.name==='AbortError')?'응답 시간 초과(12초)':((e&&e.message)||'네트워크 오류');
        render('자료 상태 파일(data/fetch_status.json)을 확인하지 못했습니다('+why+'). '+base,'is-warn');
      });
  }

  /* ── 4. v4 실행 카드 — 직접 확인 기록(localStorage) · 캘린더(.ics) ── */
  var actData=null;
  var adEl=$('#actdata');
  if(adEl){ try{ actData=JSON.parse(adEl.textContent); }catch(e){ actData=null; } }
  var KSB='grb.v4.check.';
  var storeOK=true;
  var storeGet=function(k){ try{ var s=localStorage.getItem(k); return s?JSON.parse(s):null; }catch(e){ storeOK=false; return null; } };
  var storeSet=function(k,v){ try{ localStorage.setItem(k, JSON.stringify(v)); return true; }catch(e){ storeOK=false; return false; } };
  var pad2=function(n){ return (n<10?'0':'')+n; };
  var hhmm=function(d){ return pad2(d.getHours())+':'+pad2(d.getMinutes()); };
  var nowHint=function(){
    var d=new Date(), day=d.getDay(), h=d.getHours();
    var t='지금 '+hhmm(d)+' · ';
    if(day===0) return t+'일요일 — 오늘은 대부분 휴무입니다. 내일(월) 오전 9시 알림으로 받아 두세요.';
    if(day===6){
      if(h<9) return t+'토요일 오전 9시 전 — 토요일 진료·영업 여부를 먼저 확인하세요.';
      if(h<18) return t+'토요일 — 주말 영업·진료 시간이 평일과 다를 수 있습니다. 첫 질문은 ‘토요일·일요일에 진료하나요?’입니다.';
      return t+'토요일 저녁 6시 이후 — 영업이 끝났을 수 있습니다. 월요일 오전 9시 알림으로 받아 두세요.';
    }
    if(h<9) return t+'오전 9시 전 — 이른 시간이라 연결이 어려울 수 있습니다. 9시 이후에 다시 걸어 보세요.';
    if(h>=18) return t+'저녁 6시 이후 — 영업시간이 끝났을 수 있습니다. 내일 오전 9시 알림으로 받아 두세요.';
    return t+'전화하기 좋은 시간대입니다 — 질문 3개를 순서대로 물어보세요.';
  };
  var nextCallSlot=function(){
    var d=new Date();
    var c=new Date(d.getFullYear(), d.getMonth(), d.getDate(), 9, 0, 0, 0);
    if(c.getDay()!==0 && d.getHours()<8) return c;
    for(var i=0;i<7;i++){
      c.setDate(c.getDate()+1);
      if(c.getDay()!==0) return c;
    }
    return c;
  };
  var icsEsc=function(s){ return String(s==null?'':s).replace(/\\/g,'\\\\').replace(/\r?\n/g,'\\n').replace(/;/g,'\\;').replace(/,/g,'\\,'); };
  var icsFold=function(line){
    var out=[], cur=String(line), first=true;
    while(cur.length){
      var limit=first?75:74, bytes=0, i=0;
      for(; i<cur.length; i++){
        var cc=cur.charCodeAt(i);
        var b=cc<128?1:(cc<2048?2:3);
        if(bytes+b>limit) break;
        bytes+=b;
      }
      if(i===0) i=1;
      out.push((first?'':' ')+cur.slice(0,i));
      cur=cur.slice(i); first=false;
    }
    return out.join('\r\n');
  };
  var icsStamp=function(d){
    return d.getUTCFullYear()+pad2(d.getUTCMonth()+1)+pad2(d.getUTCDate())+'T'+pad2(d.getUTCHours())+pad2(d.getUTCMinutes())+pad2(d.getUTCSeconds())+'Z';
  };
  var buildIcs=function(o, slot){
    var end=new Date(slot.getTime()+30*60000);
    var desc=['부천 '+o.cat+(o.name?(' · '+o.name):'')+(o.label?(' · AI 주장: '+o.label):''), '전화로 물어볼 것:'];
    (o.qs||[]).forEach(function(x,i){ desc.push((i+1)+') '+x); });
    if(o.url) desc.push('검증 페이지: '+o.url);
    if(o.week) desc.push('자료: GenRank.com '+o.week+' 측정');
    var lines=[
      'BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//ai-verify-bucheon//v4 KO','CALSCALE:GREGORIAN','METHOD:PUBLISH',
      'BEGIN:VEVENT',
      'UID:'+(o.uid||('grb-'+Date.now()))+'@ai-verify-bucheon',
      'DTSTAMP:'+icsStamp(new Date()),
      'DTSTART:'+icsStamp(slot),
      'DTEND:'+icsStamp(end),
      'SUMMARY:'+icsEsc('전화 확인 — '+(o.name||('부천 '+o.cat))),
      'DESCRIPTION:'+icsEsc(desc.join('\n')),
      'BEGIN:VALARM','ACTION:DISPLAY','DESCRIPTION:'+icsEsc('전화로 물어볼 것 3개 — '+(o.name||o.cat)),'TRIGGER:PT0M','END:VALARM',
      'END:VEVENT','END:VCALENDAR'
    ];
    return lines.map(icsFold).join('\r\n')+'\r\n';
  };
  var downloadIcs=function(ics, filename){
    try{
      var blob=new Blob([ics],{type:'text/calendar;charset=utf-8'});
      var url=URL.createObjectURL(blob);
      var a=document.createElement('a');
      a.href=url; a.download=filename; document.body.appendChild(a); a.click();
      setTimeout(function(){ URL.revokeObjectURL(url); if(a.parentNode) a.parentNode.removeChild(a); }, 1500);
      return true;
    }catch(e){ return false; }
  };
  var act=$('[data-act="entity"]');
  if(act && actData && actData.kind==='entity'){
    var slug=actData.slug, key=KSB+slug;
    var qBoxes=$$('[data-qc]', act), radios=$$('input[name="actres"]', act), memo=$('[data-act-memo]', act);
    var verdict=$('[data-act-verdict]', act), saved=$('[data-act-saved]', act), nowEl=$('[data-act-now]', act);
    if(nowEl) nowEl.textContent=nowHint();
    var state=storeGet(key)||{};
    var applyState=function(){
      qBoxes.forEach(function(b,i){ b.checked=!!(state.c&&state.c[i]); });
      radios.forEach(function(r){ r.checked=(state.r===r.value); });
      if(memo) memo.value=state.m||'';
    };
    var verdictFor=function(){
      var ai=actData.status, r=state.r, cls='is-wait', html='';
      if(!r && !(state.c&&state.c.some(Boolean)) && !state.m){
        if(verdict){ verdict.className='act-verdict is-wait'; verdict.innerHTML='<b>아직 기록 없음</b> — 통화 후 결과를 고르면 AI 주장과 나란히 비교해 드립니다.'; }
        if(saved) saved.textContent='';
        return;
      }
      if(!r){ cls='is-wait'; html='<b>질문 체크·메모만 저장됨</b> — 통화 결과(운영 중 / 휴무·변경 등)를 고르면 AI 주장과 비교합니다.'; }
      else if(r==='changed'){
        if(ai==='danger'||ai==='warn'){ cls='is-match'; html='<b>AI 의심과 일치</b> — AI 주장 ‘'+actData.label+'’ · 직접 확인 ‘휴무·종료·변경 확인’'; }
        else { cls='is-mismatch'; html='<b>AI와 다름</b> — AI 주장은 ‘'+actData.label+'’이었지만 직접 확인 결과는 ‘휴무·종료·변경 확인’입니다.'; }
      } else if(r==='open'){
        if(ai==='danger'){ cls='is-mismatch'; html='<b>AI와 다름</b> — AI 답변은 ‘운영 종료’를 언급했지만 직접 확인 결과는 ‘운영 중’입니다.'; }
        else if(ai==='warn'){ cls='is-match'; html='<b>직접 확인: 운영 중</b> — AI 주장 ‘변동 주의’. 지금은 열려 있으니 휴무·예약 조건은 그대로 확인하세요.'; }
        else { cls='is-match'; html='<b>AI 주장과 일치</b> — AI ‘'+actData.label+'’ · 직접 확인 ‘운영 중’'; }
      } else if(r==='booking'){
        cls=(ai==='note')?'is-match':'is-wait';
        html=(ai==='note')?'<b>AI 주장과 일치</b> — AI ‘예약제’ · 직접 확인 ‘예약 필요’':'<b>직접 확인: 예약 필요</b> — AI 주장 ‘'+actData.label+'’. 예약하고 방문하세요.';
      } else if(r==='nocall'){
        cls='is-wait'; html='<b>연결 안 됨</b> — 영업시간 안에 다시 걸어 보세요. ‘캘린더 알림 받기(.ics)’를 받아 두면 편합니다.';
      }
      if(verdict){ verdict.className='act-verdict '+cls; verdict.innerHTML=html; }
      if(saved){
        saved.textContent=state.t?('이 브라우저에 저장됨 · '+new Date(state.t).toLocaleString('ko-KR',{month:'numeric',day:'numeric',hour:'2-digit',minute:'2-digit'})):'';
        if(!storeOK) saved.textContent='브라우저 저장이 막혀 있어 이 화면을 닫으면 기록이 사라집니다.';
      }
    };
    var save=function(){
      state.c=qBoxes.map(function(b){ return b.checked?1:0; });
      state.t=Date.now();
      storeSet(key, state);
      verdictFor();
    };
    qBoxes.forEach(function(b){ b.addEventListener('change', save); });
    radios.forEach(function(r){ r.addEventListener('change', function(){ state.r=r.value; save(); }); });
    var memoT=null;
    if(memo) memo.addEventListener('input', function(){ state.m=memo.value; if(memoT) clearTimeout(memoT); memoT=setTimeout(save, 300); });
    applyState(); verdictFor();
    var copyBtn=$('[data-act-copy]', act);
    if(copyBtn) copyBtn.addEventListener('click', function(){
      var txt=(actData.name||('부천 '+actData.cat))+' — 부천 '+actData.cat+' 전화로 물어볼 것\n'
        +(actData.qs||[]).map(function(s,i){ return (i+1)+') '+s; }).join('\n')
        +(actData.week?('\n(AI 추천 검증실 · 부천 · GenRank.com '+actData.week+' 측정)'):'');
      var done=function(ok){ copyBtn.textContent=ok?'복사됨':'복사 실패 — 질문을 길게 눌러 선택하세요'; setTimeout(function(){ copyBtn.textContent='질문 3개 복사'; }, 2200); };
      if(navigator.clipboard && navigator.clipboard.writeText){
        navigator.clipboard.writeText(txt).then(function(){ done(true); }, function(){ done(false); });
      } else { done(false); }
    });
    var icsBtn=$('[data-act-ics]', act);
    if(icsBtn) icsBtn.addEventListener('click', function(ev){
      var ics=buildIcs({uid:'grb-'+slug, name:actData.name, cat:actData.cat, label:actData.label, qs:actData.qs, url:actData.url, week:actData.week}, nextCallSlot());
      var fn=('부천-'+actData.cat+'-'+(actData.name||'')+'-전화확인.ics').replace(/[\\\/:*?"<>|]/g,'').replace(/\s+/g,'-');
      if(downloadIcs(ics, fn)) ev.preventDefault();
    });
  }
  var catAct=$('[data-act="category"]');
  if(catAct && actData && actData.kind==='category'){
    var cnow=$('[data-act-now]', catAct);
    if(cnow) cnow.textContent=nowHint();
    var erows=$$('.ent[id]');
    var labels={open:'운영 중',changed:'휴무·종료·변경',booking:'예약 필요',nocall:'연결 안 됨'};
    var rsMap=actData.rowStatus||{};
    var nChecked=0, nMismatch=0, names=[];
    erows.forEach(function(row){
      var s=storeGet(KSB+row.id);
      if(!s || (!s.r && !(s.c&&s.c.some(Boolean)) && !s.m)) return;
      nChecked++;
      var txt=labels[s.r]||'기록 있음', ai=rsMap[row.id];
      var mis=(s.r==='changed' && ai!=='danger' && ai!=='warn') || (s.r==='open' && ai==='danger');
      if(mis) nMismatch++;
      var h=row.querySelector('.ehead');
      if(h){
        var b=document.createElement('span');
        b.className='mybadge'+(mis?' is-mismatch':'');
        b.textContent='내 확인 · '+txt;
        h.appendChild(b);
      }
      if(names.length<4){
        var hn=row.querySelector('h3');
        names.push((hn?hn.textContent:'')+'('+txt+(mis?', AI와 다름':'')+')');
      }
    });
    var sum=$('[data-cat-summary]', catAct);
    if(sum){
      if(!nChecked) sum.innerHTML='<b>내 직접 확인 기록</b> — 아직 없습니다. 목록에서 업체를 열어 ‘전화로 확인한 결과’를 고르면 여기에 쌓이고, 각 줄에 표시됩니다.';
      else sum.innerHTML='<b>내 직접 확인 기록</b> — 이 목록 '+erows.length+'곳 중 <b>'+nChecked+'곳</b> 확인'+(nMismatch?(' · AI와 다른 기록 <b>'+nMismatch+'곳</b>'):' · AI 주장과 다른 기록 없음')+' · '+names.join(' · ')+(nChecked>4?' 등':'');
    }
    var icsBtn2=$('[data-act-ics]', catAct);
    if(icsBtn2) icsBtn2.addEventListener('click', function(ev){
      var ics=buildIcs({uid:'grb-cat-'+actData.catKey, name:actData.top, cat:actData.cat, label:actData.label, qs:actData.qs, url:actData.url, week:actData.week}, nextCallSlot());
      var fn=('부천-'+actData.cat+'-전화확인.ics').replace(/[\\\/:*?"<>|]/g,'').replace(/\s+/g,'-');
      if(downloadIcs(ics, fn)) ev.preventDefault();
    });
  }
})();
"""


def page(title, desc, rel, body, og=None, canonical=None, extra_head="", js=False):
    og_url = f"{SITE_URL}/{og}" if og else f"{SITE_URL}/og/home.png"
    canonical = canonical or ""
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
{body}
<script src="{rel}assets/app.js"></script>
</body>
</html>
"""


def header(rel, cur=""):
    def a(href, label, code):
        return f'<a href="{rel}{href}"{" class=\"on\"" if cur == code else ""}>{label}</a>'
    return f"""<header class="mast">
<div class="wrap">
<div class="mast-strip"><span>부천시 · {WEEK_LABEL} · {WEEK_START} 측정 · 생활 밀착 60개 업종</span><span class="ms-r">데이터 출처 <b>GenRank.com</b> · API v2</span></div>
{f'<p class="fetchwarn">⚠ GenRank.com API에서 새 자료를 받지 못해 마지막으로 받은 판({FETCH_STATUS.get("week_start") or WEEK_START})을 보여 줍니다. ({esc(str(FETCH_STATUS.get("error") or "응답 없음"))})</p>' if not FETCH_STATUS.get("ok", True) else ''}
<div class="mast-main">
<a class="logo" href="{rel}index.html">AI 추천 검증실<span class="city">부천</span></a>
<nav class="nav">{a("index.html#fields", "분야별 60개 업종", "fields")}{a("about/index.html", "검증 규칙", "about")}{a("runs/index.html", "측정 주", "runs")}<a href="https://www.genrank.com/ko-kr/r/{REGION_SLUG}" rel="noopener">GenRank 부천 지수</a></nav>
</div>
</div>
</header>"""


def footer(rel):
    return f"""<footer class="foot">
<div class="wrap">
<div class="foot-grid">
<div>
<p class="foot-brand">AI 추천 검증실 · 부천</p>
<p>{SITE_TAG}. AI 6곳(네이버 AI 브리핑 · GPT · 클로드 · 구글 AI · 제미나이 · 네이버 AI탭)의 답변 원문에서 종료·변동 신호를 찾고, 합의 강도와 방문 전 확인 질문을 붙입니다.</p>
</div>
<div>
<p><b>출처: GenRank.com</b> — 이 화면의 AI 추천·4주 호명 수·인용 문장은 GenRank.com API v2 응답({WEEK_LABEL} · {WEEK_START} 측정, 4주 창 {WIN_FROM}~{WIN_TO})에서 가져왔습니다.</p>
<p>4주 호명 수(6곳×4주=24칸)는 GenRank.com 공식 순위 점수와 다른 숫자입니다. AI 추천은 품질·판매 순위가 아니며, 이 화면의 배지는 GenRank.com 공식 지표가 아닙니다. 방문 전에 전화로 확인하세요.</p>
<div class="foot-links"><a href="{rel}about/index.html">검증 규칙</a><a href="{rel}runs/index.html">측정 주</a><a href="{rel}next-edition.ics">다음 판(2026-12-27) 캘린더에 넣기 (.ics)</a><a href="https://www.genrank.com/ko-kr/r/{REGION_SLUG}" rel="noopener">GenRank 부천 지역 지수</a><a href="https://www.genrank.com/ko-kr/contest" rel="noopener">GenRank.com 공모전 2027</a></div>
<p class="datastatus" data-fetchstatus data-status-url="{rel}data/fetch_status.json" data-week="{WEEK_START}">자료 상태 확인 중… (마지막으로 받은 판 {WEEK_START})</p>
<p class="src-note">데이터 출처: GenRank.com (https://www.genrank.com). 이 사이트는 주최사와 별개이며, GenRank.com이 추천 업체를 보증하지 않습니다.</p>
</div>
</div>
</div>
</footer>"""


# ───────────────────────── 홈 ─────────────────────────
def build_home(site):
    T = site["totals"]
    cats = site["categories"]
    by_key = {c["key"]: c for c in cats}

    # ── 스토리 1: 캠핑장 (가장 강한 위험 탐지 사례)
    camp = by_key["places-campsites"]
    danger_ents = [e for e in camp["entities"] if e["status"] == "danger"]
    d_names = ", ".join(e["name"] for e in danger_ents)
    q_entries = []
    for e in danger_ents:
        for q in e["flags"].get("closure", [])[:2]:
            q_entries.append((q["model"], q["quote"]))
    # 종료를 말한 AI 수 (업종 답변 전체 기준)
    closure_models = []
    for e in danger_ents:
        for q in e["flags"].get("closure", []):
            if q["model"] not in closure_models:
                closure_models.append(q["model"])
    hist = camp.get("history")
    hist_txt = ""
    if hist:
        w = hist["weeks"]
        rows = []
        for e in danger_ents:
            s = hist["by_name"].get(e["name"]) or e.get("history")
            if s:
                rows.append(f"{e['name']} {len([x for x in s.values() if x > 0])}/{len(w)}주")
        if rows:
            hist_txt = f" GenRank.com 6주 이력에서도 두 곳은 {' · '.join(rows)} 빠짐없이 불렸습니다."
    latest_txt = ""
    if danger_ents:
        parts = []
        for e in danger_ents:
            if e["latest_models"]:
                ranks = []
                for mid in e["latest_models"]:
                    r = e["per_model"][mid].get("latest_rank")
                    ranks.append(f"{MODEL_SHORT.get(mid, mid)} {r}순위" if r else MODEL_SHORT.get(mid, mid))
                parts.append(f"{josa(e['name'], ('은', '는'))} {', '.join(ranks)}로 꼽혔습니다")
        if parts:
            latest_txt = " 반대로 이번 주 답변에서도 " + " / ".join(parts) + "."
    story1_body = (
        f"부천 캠핑장 및 글램핑 질문의 4주 호명 1·2위는 {d_names}입니다"
        + "".join(f"({e['name']} {e['mentions']}/24 · AI {e['models_named']}곳)" for e in danger_ents)
        + f". 그런데 같은 AI 답변 안에서 {len(closure_models)}곳({', '.join(closure_models)})이 이 두 곳을 ‘폐장·운영 종료’라고 씁니다.{hist_txt}{latest_txt} 지금 캠핑을 가려면 이 두 곳을 먼저 빼고 봐야 합니다."
    )
    story1_head = (("6주 연속 매주 불린 " if hist_txt else "") +
                   f"부천 캠핑장 1·2위 — AI {len(closure_models)}곳은 ‘폐장·운영 종료’라고 말했다")
    story1_quotes = "".join(quote_html(m, q) for m, q in q_entries[:3])
    story1_links = f'<a href="c/places-campsites/index.html">캠핑장 및 글램핑 검증 페이지 →</a>' + "".join(
        f'<a href="e/{esc(e["slug"])}/index.html">{esc(e["name"])} 검증 카드 →</a>' for e in danger_ents)

    # ── 스토리 2: 합의 분열 vs 만장일치
    split_cats = [c for c in cats if c["consensus"]["class"] == "split"]
    unanim_cats = [c for c in cats if c["consensus"]["class"] == "unanim"]
    split_sorted = sorted(split_cats, key=lambda c: (c["consensus"]["models"], -c["entities"][0]["mentions"]))
    low = split_sorted[0] if split_sorted else None
    low2_list = [c for c in split_sorted if c["consensus"]["models"] == 2] or split_sorted[1:2]
    high = sorted(unanim_cats, key=lambda c: -c["entities"][0]["mentions"])[0] if unanim_cats else None
    pedi = by_key.get("services-health-pediatrics")
    story2_head = story2_body = story2_links = ""
    if low and high:
        low_e = low["entities"][0]
        story2_head = f"{low['name']} 1위는 AI {low['consensus']['models']}곳만 꼽았다 — 소아과·{high['name']} 1위는 6곳 모두"
        others = [c["name"] for c in low2_list if c["key"] != low["key"]]
        story2_body = (
            f"부천 60개 업종 중 {T['unanim']}개는 4주 1위를 AI 6곳이 모두 같은 이름으로 댔습니다. 가장 많이 불린 곳은 {high['name']} {high['entities'][0]['name']}({high['entities'][0]['mentions']}/24 · 6/6곳)"
            + (f", 소아과 {pedi['entities'][0]['name']}({pedi['entities'][0]['mentions']}/24 · 6/6곳)" if pedi else "")
            + f"입니다. 반대로 {T['split']}개 업종은 3곳 이하만 1위를 말했습니다. {josa(low['name'], ('은', '는'))} {low['consensus']['models']}곳만 {josa(low_e['name'], ('을', '를'))} 1위로 꼽았고(4주 {low_e['mentions']}/24)"
            + (f", {', '.join(others)}도 {low['consensus']['models']}/6입니다" if others else "")
            + ". AI가 같은 이름을 몇 곳이나 댔는지부터 보고, 2~3곳만 말한 업종은 전화로 더 꼼꼼히 확인하세요."
        )
        story2_links = "".join(
            f'<a href="c/{esc(c["key"])}/index.html">{esc(c["name"])} ({c["consensus"]["models"]}/6) →</a>' for c in split_sorted[:4]
        ) + f'<a href="c/{esc(high["key"])}/index.html">{esc(high["name"])} ({high["consensus"]["models"]}/6) →</a>'

    # ── 스토리 3: AI도 스스로 확인을 권한다
    stale_pct = round(100 * T["stale"] / T["answers"]) if T["answers"] else 0
    story3_head = f"AI 답변 {T['answers']}개 중 {T['stale']}개({stale_pct}%)가 스스로 ‘오래된 자료·확인 필요’라고 말합니다"
    story3_body = (
        f"60개 업종 × AI 6곳 = {T['cells']}칸 중 답변이 있는 {T['answers']}개를 훑으면 {T['stale']}개가 ‘오래된 자료’, ‘영업 여부를 확인’, ‘변동이 있을 수 있다’처럼 스스로 확인을 권합니다. "
        f"‘예약제’라는 말은 {T['booking_answers']}개 답변에서 {T['booking_hits']}번 나옵니다. 그래서 이 검증실은 업종마다 방문 전 전화로 물어볼 것 3가지를, 업체마다 AI가 실제로 인용한 출처를 붙였습니다."
    )

    # ── KPI
    kpi = [
        ("60", "개 업종", "부천 공개 업종 전부", ""),
        (f"{T['entities']:,}", "개 업체", "4주 동안 AI가 이름을 댄 부천 업체", ""),
        (f"{T['answers']}", "개 AI 답변", f"60개 업종 × AI 6곳 {T['cells']}칸 중", ""),
        (f"{T['danger']}", "곳 종료 의심", "AI가 운영 종료·폐장을 말한 업체", "is-danger"),
        ("19", "개 업종 만장일치", "1위를 AI 6곳이 모두 말함", ""),
        (f"{T['split']}", "개 업종 의견 분열", "1위를 AI 3곳 이하만 말함", "is-warn"),
    ]
    kpi[4] = (f"{T['unanim']}", kpi[4][1], kpi[4][2], "")
    kpi_html = "".join(f'<div class="{cls}"><b>{n}</b><span>{esc(lbl)}<br>{esc(sub)}</span></div>' for n, lbl, sub, cls in kpi)

    # ── 분야별 목차
    group_html = []
    for gi, g in enumerate(site["groups"], 1):
        gcats = [by_key[k] for k in g["keys"] if k in by_key]
        rows = []
        for c in gcats:
            top = c["entities"][0]
            n_d, n_w = c["counts"]["danger"], c["counts"]["warn"]
            if n_d:
                flag = f'<span class="badge b-danger">종료 의심 {n_d}</span>' if n_d > 1 else '<span class="badge b-danger">종료 의심</span>'
            elif n_w:
                flag = f'<span class="badge b-warn">변동 주의 {n_w}</span>' if n_w > 1 else '<span class="badge b-warn">변동 주의</span>'
            elif c["consensus"]["class"] == "split":
                flag = f'<span class="badge b-split">의견 분열 {c["consensus"]["models"]}/6</span>'
            elif c["consensus"]["class"] == "unanim":
                flag = '<span class="badge b-unanim">만장일치 6/6</span>'
            else:
                flag = f'<span class="badge b-major">다수 합의 {c["consensus"]["models"]}/6</span>'
            qhay = esc(f"{c['name']} {top['name']} {g['name']}")
            rows.append(
                f'<li class="catrow" data-q="{qhay}" data-top-href="e/{esc(top["slug"])}/index.html" data-top-status="{esc(top["status"])}"><span class="cnamecell"><a class="cname" href="c/{esc(c["key"])}/index.html">{esc(c["name"])}</a>'
                f'<a class="cgen" href="{esc(c["genrank_category_url"])}" rel="noopener" target="_blank" title="GenRank.com 공식 부천 {esc(c["name"])} 순위 페이지">GenRank.com {esc(c["name"])} 순위 ↗</a></span>'
                f'<span class="ctop"><b>{esc(top["name"])}</b><span class="cn">{top["mentions"]}/24</span></span>'
                f'<span class="cvotes">{votes_html(top["models_named"], cls="split" if top["models_named"] <= 3 else "")}</span>'
                f'<span class="cflag">{flag}</span></li>')
        group_html.append(f'''<div class="group" id="g-{g['code']}">
<div class="group-head"><span class="gno">{gi:02d}</span><h3>{esc(g['name'])}</h3><span class="gmeta">{len(gcats)}개 업종 · {esc(g['desc'])}</span></div>
<ol class="catlist">{''.join(rows)}</ol>
</div>''')

    legend = f'''
<div class="legend">
<div><span class="badge b-danger">종료 의심</span><p>AI 답변 원문에 ‘운영 종료·폐장·폐업’ 같은 문장이 있는 곳. 인용 문장을 그대로 보여 줍니다.</p></div>
<div><span class="badge b-warn">변동 주의</span><p>동절기·시즌 휴무, 공사·리모델링처럼 지금 상태가 바뀔 수 있다는 문장이 있는 곳.</p></div>
<div><span class="badge b-note">예약제</span><p>‘100% 예약제·예약 필수’처럼 방문 전에 예약이 필요한지 확인해야 하는 곳.</p></div>
<div><span class="badge b-ok">안심</span><p>AI 원문에서 종료·변동 문장이 발견되지 않은 곳. 영업을 보증하지는 않습니다.</p></div>
</div>
<p class="small" style="margin-top:10px">합의 미터(▮▮▮▮▯▯ 4/6)는 4주 동안 AI 6곳 중 몇 곳이 그 이름을 댔는지입니다. 6/6이면 만장일치, 3곳 이하면 의견 분열로 봅니다.</p>'''

    chips_html = "".join(
        f'<a class="chip" href="c/{esc(k)}/index.html">{esc(lbl)}</a>' for k, lbl in QUICK_CHIPS if k in by_key
    )
    body = f"""{header('', '')}
<main class="wrap">
<section class="hero">
<div class="quickfind" id="quickfind" role="search" aria-label="업종·업체 찾기">
<label class="qf-label" for="catsearch">업종·업체 찾기 <span class="small">부천 60개 업종 · {T['entities']:,}곳 — 업종이나 업체 이름을 넣으면 바로 열립니다</span></label>
<div class="qf-row">
<input id="catsearch" type="search" placeholder="예: 캠핑장, 소아과, 꽃집, 여월농업공원" aria-label="업종·업체 이름으로 찾기" autocomplete="off" enterkeyhint="search" data-index="assets/search-index.json">
<button type="button" id="qfclear" class="qf-clear" hidden>지우기</button>
</div>
<div class="qf-chips" aria-label="빠른 업종"><span class="ql">빠른 업종</span>{chips_html}</div>
<p class="qf-status" id="qfstatus" role="status" aria-live="polite">업종 이름 60개는 지금 바로 거릅니다 — 대표 업체 60곳도 바로 나오고, 업체 {T['entities']:,}곳 전체 색인은 준비되는 대로 자동으로 붙습니다.</p>
<ul class="qf-results" id="qfresults" aria-label="검색 결과" hidden></ul>
<p class="qf-more" id="qfmore"></p>
<p class="small qf-count" id="catcount">전체 60개 업종</p>
<p class="qf-scene"><b>여는 순간</b> — 주말에 아이와 갈 캠핑장·소아과·학원을 고르는 부모가, 지도 앱에서 찾은 곳을 예약·방문하기 전날 밤. 업체를 누르면 AI 원문 근거와 <b>전화로 물어볼 것 3개</b>, <b>직접 확인한 결과 기록·AI 주장과 비교</b>, <b>캘린더 알림(.ics)</b>, <b>네이버 지도에서 찾기</b>가 이어집니다.</p>
<p class="qf-next">다음 판은 2026-12-27(일) 00:00 KST — <a href="next-edition.ics">새 판 나오면 다시 보기: 캘린더에 넣기 (.ics)</a> · <a href="#fields">60개 업종 목록으로 건너뛰기 ↓</a></p>
<p class="datastatus" data-fetchstatus data-status-url="data/fetch_status.json" data-week="{WEEK_START}">자료 상태 확인 중… (마지막으로 받은 판 {WEEK_START})</p>
<noscript><p class="qf-status">JavaScript를 꺼 두어도 아래 60개 업종 목록과 업종별 GenRank.com 링크·검증 내용은 그대로 보입니다. 검색 대신 브라우저 찾기(Ctrl+F)를 쓰세요.</p></noscript>
</div>
<p class="kicker">부천시 · {WEEK_LABEL} ({WEEK_START} 측정) · AI 6곳</p>
<h1>AI가 추천한 우리 동네,<br>가기 전에 <em>팩트체크</em>.</h1>
<div class="hero-cols">
<p class="lead">AI 6곳이 4주 동안 부천 업체 {T['entities']:,}곳을 불렀습니다. 그중 <b>지금도 영업 중인지</b>, <b>AI들 말이 맞는지</b>, <b>뭘 물어보고 가야 하는지</b>를 GenRank.com API v2 응답의 원문 문장으로 검증했습니다.</p>
<ol class="axes">
<li><span class="ax-no">01</span><span><b>폐업·영업 변동 위험 탐지</b>“운영 종료”, “폐장”, “동절기 휴무” 같은 문장을 AI 답변에서 찾아 출처 AI와 함께 표시</span></li>
<li><span class="ax-no">02</span><span><b>AI 합의 강도 진단</b>6곳 중 몇 곳이 같은 이름을 댔는지 — 만장일치 6/6부터 의견 분열 3/6 이하까지</span></li>
<li><span class="ax-no">03</span><span><b>전화 확인 → 직접 기록 비교 · 캘린더 알림</b>전화 질문 3개를 체크리스트로, 직접 확인한 결과를 기록해 AI 주장과 비교하고 .ics로 캘린더 알림</span></li>
</ol>
</div>
<div class="kpi">{kpi_html}</div>
</section>

<section class="sec">
<div class="sec-head"><h2>이번 주 검증 헤드라인</h2><span class="sec-note">{WEEK_START} 측정 · 4주 집계 {WIN_FROM}~{WIN_TO}</span></div>
<article class="story">
<div class="story-no">01</div>
<div>
<p class="tagline">캠핑장 및 글램핑 · 종료 의심 {len(danger_ents)}곳</p>
<h3><a href="c/places-campsites/index.html">{esc(story1_head)}</a></h3>
<p class="body">{esc(story1_body)}</p>
<div class="q-list">{story1_quotes}</div>
<div class="links">{story1_links}</div>
</div>
</article>
<article class="story">
<div class="story-no">02</div>
<div>
<p class="tagline t-warn">AI 합의 강도 · 만장일치 {T['unanim']}개 vs 의견 분열 {T['split']}개 업종</p>
<h3>{f'<a href="c/{low["key"]}/index.html">{esc(story2_head)}</a>' if low else ''}</h3>
<p class="body">{esc(story2_body)}</p>
<div class="links">{story2_links}</div>
</div>
</article>
<article class="story">
<div class="story-no">03</div>
<div>
<p class="tagline t-ok">방문 전 체크리스트 · 인용 출처</p>
<h3>{esc(story3_head)}</h3>
<p class="body">{esc(story3_body)}</p>
<div class="links"><a href="about/index.html">검증 규칙 자세히 →</a><a href="runs/index.html">측정 주 보기 →</a></div>
</div>
</article>
</section>

<section class="sec" id="fields">
<div class="sec-head"><h2>생활 분야별 60개 업종</h2><span class="sec-note">업종을 누르면 검증 목록 · 전화 질문 · 인용 출처가 열립니다</span></div>
<p class="small" style="margin:0 0 4px">각 줄은 왼쪽부터 업종 · 4주 호명 1위(6곳×4주=24칸 중 호명 횟수) · 합의 미터 · 대표 신호입니다. 업종 이름 아래 <b>GenRank.com ○○ 순위 ↗</b>는 그 업종의 GenRank.com 공식 부천 순위 페이지로 바로 가는 링크입니다. 실시간 순위 차트가 아니라 “가기 전에 무엇을 확인해야 하는지”의 목차입니다. <a href="#quickfind">맨 위 ‘업종·업체 찾기’로 돌아가기 ↑</a></p>
{''.join(group_html)}
</section>

<section class="sec">
<div class="sec-head"><h2>검증 상태 읽는 법</h2></div>
{legend}
</section>

<section class="sec">
<div class="sec-head"><h2>이 검증실이 하지 않는 것</h2></div>
<p class="lead">GenRank.com 공식 순위 점수를 다시 그리거나, AI 서비스별 추천을 견주는 화면이 아닙니다. 화면의 배지와 합의 미터는 GenRank.com 공식 지표가 아니라 이 서비스가 API 응답을 가지고 계산한 것이며, 방문 전에 전화로 확인하기 전에는 결정이 아닙니다. 공식 순위는 각 업종 페이지의 GenRank.com 링크에서 보세요.</p>
<p class="small" style="margin-top:14px">다음 판은 2026-12-27(일) 00:00 KST에 나옵니다. <a href="next-edition.ics">캘린더에 넣기 (.ics)</a></p>
</section>
</main>
{footer('')}"""
    (APP / "index.html").write_text(
        page(f"{SITE_NAME} — AI가 추천한 부천, 가기 전에 팩트체크",
             "부천 60개 업종에서 AI 6곳이 추천한 업체의 영업 변동 위험, AI 합의 강도, 방문 전 확인 질문과 인용 출처를 GenRank.com API 원문 문장으로 검증합니다.",
             "", body, og="og/home.png", canonical=f"{SITE_URL}/", js=True), encoding="utf-8")


# ───────────────────────── 업종 페이지 ─────────────────────────
def entity_page_slugs(site):
    out = set()
    for c in site["categories"]:
        for e in c["entities"][:12]:
            out.add(e["slug"])
        for e in c["entities"][12:]:
            if e["status"] in ("danger", "warn"):
                out.add(e["slug"])
    return out


def build_category(site, c):
    key = c["key"]
    ents = c["entities"]
    top = ents[0]
    shown = ents[:15]
    extra = [e for e in ents[15:] if e["status"] in ("danger", "warn") and e not in shown]
    shown_all = shown + extra
    rows = []
    page_slugs = entity_page_slugs(site)
    for i, e in enumerate(shown_all):
        first = " first" if i == 0 else ""
        block = flags_block(e, maxq=1, only=("closure", "season", "works", "booking"))
        if not block:
            pk, pq = primary_quote(e)
            if pq:
                block = quote_html(pq["model"], pq["quote"], extra=f'<span class="q-fl">{esc(FLAG_LABEL.get(pk, pk))}</span>')
        has_page = e["slug"] in page_slugs
        links = ([f'<a href="../../e/{esc(e["slug"])}/index.html">검증 카드</a>'] if has_page else []) + [
            f'<a href="https://www.genrank.com/ko-kr/e/{esc(e["slug"])}" rel="noopener">GenRank.com에서 이 업체 보기</a>',
            f'<a href="{esc(map_url(e["name"]))}" target="_blank" rel="noopener">네이버 지도에서 찾기</a>']
        h3 = (f'<a href="../../e/{esc(e["slug"])}/index.html">{esc(e["name"])}</a>' if has_page
              else f'<span class="noname">{esc(e["name"])}</span>')
        rows.append(f'''<article class="ent{first}" data-status="{e['status']}" id="{esc(e['slug'])}">
<div class="ehead"><span class="eno">{e['order']:02d}</span><h3>{h3}</h3>{badge_html(e['status'])}</div>
<div class="emeta"><span>4주 호명 <b>{e['mentions']}/{e['trials']}</b></span><span>AI {e['models_named']}곳</span>{f'<span>평균 {e["mean_rank"]}위</span>' if e['mean_rank'] else ''}<span class="votes-wrap">{votes_html(e['models_named'], cls="split" if e['models_named'] <= 3 else "")}</span>{'<span>이번 주 답변 등장</span>' if e['latest_models'] else '<span>이번 주 답변 없음</span>'}</div>
{block}
<p class="elinks">{''.join(links)}</p>
</article>''')
    rest = len(ents) - len(shown_all)
    more = (f'<p class="small" style="margin-top:10px">4주 호명이 있는 나머지 {rest}곳은 싣지 않았습니다. 전체는 '
            f'<a href="{esc(c["genrank_category_url"])}" rel="noopener">GenRank.com 부천 {esc(c["name"])} 지수</a>에서 보세요.</p>') if rest > 0 else ""

    # 위험 콜아웃
    danger_e = [e for e in ents if e["status"] == "danger"]
    warn_e = [e for e in ents if e["status"] == "warn"]
    callout = ""
    if danger_e or warn_e:
        ce = (danger_e or warn_e)
        items = []
        for e in ce[:3]:
            fk = "closure" if e["status"] == "danger" else ("season" if "season" in e["flags"] else "works")
            qs = e["flags"].get(fk, [])[:1]
            q = qs[0] if qs else None
            items.append(
                f'<p><b>{esc(e["name"])}</b> — 4주 {e["mentions"]}/24 · AI {e["models_named"]}곳 {badge_html(e["status"])}</p>'
                + (quote_html(q["model"], q["quote"]) if q else ""))
        callout = f'''<div class="callout">
<h3>이 업종에서 먼저 확인할 것</h3>
{''.join(items)}
<p class="call-go"><a href="#{esc(ce[0]['slug'])}">목록에서 {esc(ce[0]['name'])} 보기 →</a></p>
</div>'''

    TYPE_KO = {"directory": "디렉터리", "social": "SNS", "community": "커뮤니티", "portal": "포털", "media": "미디어",
               "shopping": "쇼핑", "reference": "백과·참고", "public": "공공", "other": "기타"}
    src_rows = "".join(
        f'<li><span class="sn">{s["count"]}</span><b>{esc(s["domain"])}</b><span class="st">{esc(TYPE_KO.get(s["type"], s["type"]))}</span><span class="sm">{esc(" · ".join(dict.fromkeys(s["models"])))}</span></li>'
        for s in c["sources"][:8])
    ask_html = "".join(f"<li>{esc(q)}</li>" for q in c["phone_questions"])

    hist_html = ""
    if c.get("history"):
        h = c["history"]; weeks = h["weeks"]
        hrows = []
        for e in ents[:6]:
            s = e.get("history") or h["by_name"].get(e["name"])
            if not s:
                continue
            cells = "".join(f'<td data-label="{w[5:7]}/{w[8:10]}" class="{"" if s.get(w, 0) else "z"}">{s.get(w, 0) or "·"}</td>' for w in weeks)
            hrows.append(f"<tr><td>{esc(e['name'])}</td>{cells}</tr>")
        hist_html = f'''<div class="box">
<h3>주별 호명 추이 (6주)</h3>
<div class="table-wrap"><table class="hist-table"><thead><tr><th>업체</th>{''.join(f'<th>{w[5:7]}/{w[8:10]}</th>' for w in weeks)}</tr></thead><tbody>{''.join(hrows)}</tbody></table></div>
<p class="small" style="margin-top:6px">주별 호명 — AI 6곳 중 그 주에 이 이름을 댄 곳의 수 (11/15~12/20). GenRank.com history 응답(활성 6곳).</p>
</div>'''

    counts = c["counts"]
    filter_bar = f'''<div class="filters" data-filterbar>
<button class="fbtn" type="button" data-filter="all" aria-pressed="true">전체 <span class="cnt">{len(shown_all)}</span></button>
<button class="fbtn" type="button" data-filter="danger" aria-pressed="false">종료 의심 <span class="cnt">{counts['danger']}</span></button>
<button class="fbtn" type="button" data-filter="warn" aria-pressed="false">변동 주의 <span class="cnt">{counts['warn']}</span></button>
<button class="fbtn" type="button" data-filter="note" aria-pressed="false">예약제 <span class="cnt">{counts['note']}</span></button>
<button class="fbtn" type="button" data-filter="ok" aria-pressed="false">안심 <span class="cnt">{counts['ok']}</span></button>
</div>
<p class="fcount" data-fcount>표시 중 {len(shown_all)}곳</p>'''

    g = c["question"].get("gate")
    gate_note = ""
    cat_act_json = json.dumps({
        "kind": "category", "catKey": key, "cat": c["name"], "top": top["name"],
        "label": STATUS_LABEL.get(top["status"], ""), "qs": c["phone_questions"],
        "url": f"{SITE_URL}/c/{key}/", "week": WEEK_START,
        "rowStatus": {e["slug"]: e["status"] for e in shown_all},
    }, ensure_ascii=False).replace("</", "<\\/")
    act_html = f'''<section class="act act-cat" data-act="category" aria-labelledby="acth-{esc(key)}">
<h2 id="acth-{esc(key)}">오늘 바로 하기 — 전화 확인과 기록</h2>
<p class="act-now" data-act-now>지금 시각 기준 안내를 불러오는 중…</p>
<p class="act-desc">4주 1위 <b>{esc(top["name"])}</b> — 전화로 물어볼 것 3개를 확인하고, 목록에서 업체를 열어 직접 확인한 결과를 남기면 AI 주장과 비교해 드립니다.</p>
<div class="act-btns"><a class="btn btn-ics" href="visit.ics" download data-act-ics>이 업종 전화 확인 알림 (.ics)</a><a class="btn" href="../../e/{esc(top["slug"])}/index.html">1위 업체 검증 카드 열기</a></div>
<p class="act-summary" data-cat-summary>내 직접 확인 기록을 확인하는 중…</p>
</section>
<script type="application/json" id="actdata">{cat_act_json}</script>'''
    body = f"""{header('../../', '')}
<main class="wrap">
<p class="crumb"><a href="../../index.html">검증실</a> / <a href="../../index.html#g-{c['gcode']}">{esc(c['group'])}</a> / {esc(c['name'])}</p>
<section class="cat-head">
<p class="kicker">{esc(c['group'])} · 부천시 · {WEEK_LABEL}</p>
<h1>부천 {esc(c['name'])},<br>가기 전에 확인할 것</h1>
<p class="meta-line"><span class="weekbadge">{esc(c['week_start'])} 측정</span>4주 집계 {esc(c['window']['from'])}~{esc(c['window']['to'])} · GenRank.com 질문 “{esc(c['question']['text'])}” · AI 6곳 · 4주 호명 업체 {len(ents)}곳</p>
<div class="facts">
<div><span class="fl">4주 호명 1위</span><span class="fv"><a href="../../e/{esc(top['slug'])}/index.html" style="text-decoration:none">{esc(top['name'])}</a></span><span class="fs">{top['mentions']}/24번 · AI {top['models_named']}곳 · 평균 {top['mean_rank'] if top['mean_rank'] is not None else '—'}위</span></div>
<div><span class="fl">AI 합의 강도</span><span class="fv">{top['models_named']}/6</span><span class="fs">{esc(c['consensus']['label'])} — 1위를 말한 AI 수</span></div>
<div><span class="fl">검증 신호</span><span class="fv">{counts['danger']} · {counts['warn']} · {counts['note']}</span><span class="fs">종료 의심 · 변동 주의 · 예약제 (AI 원문 기준)</span></div>
<div><span class="fl">이번 주 답변</span><span class="fv">{c['latest_week_models']}/6</span><span class="fs">이번 주 답변에 이 업종 이름을 댄 AI</span></div>
</div>
{callout}
</section>
{act_html}

<div class="layout">
<div>
<div class="subhead"><h2>업체별 검증 목록</h2><span class="sec-note">4주 호명 순 · 상태 배지는 AI 답변 원문 근거</span></div>
{filter_bar}
{''.join(rows)}
{more}
<p class="small" style="margin-top:12px">점 6칸은 AI 6곳(네이버 브리핑 · GPT · 클로드 · 구글 AI · 제미나이 · 네이버 AI탭)입니다. 어두운 칸 = 지난 4주 동안 그 AI가 이 이름을 댔음. 합의 미터에서 3곳 이하는 붉게 표시합니다.</p>
</div>
<aside>
<div class="box"><h3>방문 전 전화로 물어볼 것</h3><ol class="ask">{ask_html}</ol><p class="small" style="margin-top:8px">AI 답변은 4주 전~이번 주 것이고, 영업시간·휴무·요금은 바뀝니다. 방문 전에 전화로 확인하세요.</p></div>
{hist_html}
<div class="box"><h3>이 질문에 AI가 인용한 출처</h3><ul class="srclist">{src_rows}</ul><p class="small" style="margin-top:8px">숫자는 이 출처를 인용한 AI 답변 수. GenRank.com API가 답변마다 밝힌 인용 출처(활성 6곳)이며, GenRank.com 자체 인용은 뺐습니다.</p></div>
<div class="box"><h3>GenRank.com에서 보기</h3>
<p class="small"><a href="{esc(c['genrank_category_url'])}" rel="noopener">부천 {esc(c['name'])} 지역 지수 (공식 순위·점수)</a><br>
<a href="https://www.genrank.com/ko-kr/r/{REGION_SLUG}" rel="noopener">부천 지역 지수 전체</a></p>
<p class="small">질문: “{esc(c['question']['text'])}”</p>
</div>
</aside>
</div>
</main>
{footer('../../')}"""
    (APP / "c" / key).mkdir(parents=True, exist_ok=True)
    (APP / "c" / key / "visit.ics").write_text(visit_ics("cat-" + key, top["name"], c["name"], STATUS_LABEL.get(top["status"], ""), c["phone_questions"], f"{SITE_URL}/c/{key}/"), encoding="utf-8")
    out = APP / "c" / key / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    title = f"부천 {c['name']} — 가기 전 검증 | {SITE_NAME}"
    desc = f"부천 {c['name']}: AI 6곳이 4주 동안 {top['name']}을(를) {top['mentions']}번 불렀습니다(AI {top['models_named']}곳). 종료 의심 {counts['danger']} · 변동 주의 {counts['warn']} · 전화 확인 질문 3개 · 출처: GenRank.com"
    out.write_text(page(title, desc, "../../", body, og=f"og/c-{key}.png", canonical=f"{SITE_URL}/c/{key}/", js=True), encoding="utf-8")
    return out


# ───────────────────────── 질문 페이지 ─────────────────────────
def build_question(site, c):
    key = c["key"]; slug = c["question"]["slug"]; q = c["question"]
    top = c["entities"][0]
    top5 = c["entities"][:5]
    rows = "".join(
        f'<tr><td data-label="#">{e["order"]}</td><td data-label="업체"><a href="../../e/{esc(e["slug"])}/index.html">{esc(e["name"])}</a></td><td class="n" data-label="4주 호명">{e["mentions"]}/{e["trials"]}</td><td class="n" data-label="AI 합의">{e["models_named"]}/6</td><td data-label="상태">{badge_html(e["status"])}</td></tr>'
        for e in top5)
    score_row = ""
    if q.get("score") is not None:
        score_row = f"<tr><td data-label=\"항목\">검색 점수(rank.score)</td><td data-label=\"값\"><b>{q['score']}</b></td><td data-label=\"뜻\">GenRank가 질문에 매긴 검색 수요 점수(0~100, basis {esc(str(q.get('basis')))})</td></tr>"
    gate_row = ""
    if q.get("gate"):
        gate_row = (f"<tr><td data-label=\"항목\">공개 게이트</td><td data-label=\"값\"><b>{'열림' if q['gate'].get('published') else '닫힘'}</b></td><td data-label=\"뜻\">GenRank.com 공개 페이지에 이 지역·업종 쌍이 보이는지</td></tr>"
                    f"<tr><td data-label=\"항목\">언급 업체</td><td data-label=\"값\"><b>{q['gate'].get('entities')}</b></td><td data-label=\"뜻\">이 질문의 답변에 나온 부천 업체 수 (GenRank 공개 게이트)</td></tr>")
    body = f"""{header('../../', '')}
<main class="wrap">
<p class="crumb"><a href="../../index.html">검증실</a> / <a href="../../c/{esc(key)}/index.html">{esc(c['name'])}</a> / 질문</p>
<p class="kicker">GenRank.com 질문 · 부천시 · {WEEK_LABEL}</p>
<h1>“{esc(q['text'])}”</h1>
<p class="meta-line"><span class="weekbadge">{esc(c['week_start'])} 측정</span>질문 슬러그 <code>{esc(slug)}</code></p>
<div class="card-grid">
<div><span class="cl">4주 호명 1위</span><span class="cv"><a href="../../e/{esc(top['slug'])}/index.html" style="text-decoration:none">{esc(top['name'])}</a></span><span class="cs">{top['mentions']}/24번 · AI {top['models_named']}곳</span></div>
<div><span class="cl">AI 합의 강도</span><span class="cv">{top['models_named']}/6</span><span class="cs">{esc(c['consensus']['label'])}</span></div>
<div><span class="cl">4주 호명 업체</span><span class="cv">{len(c['entities'])}곳</span><span class="cs">종료 의심 {c['counts']['danger']} · 변동 주의 {c['counts']['warn']}</span></div>
<div><span class="cl">측정 주</span><span class="cv">{esc(c['question'].get('weeks_measured') or '—')}주</span><span class="cs">{esc(c['window']['from'])}~{esc(c['window']['to'])}</span></div>
</div>
<h2 style="margin-top:36px">이 질문의 측정값</h2>
<div class="table-wrap"><table class="pm">
<tr><th>항목</th><th>값</th><th>뜻</th></tr>
{score_row}
{gate_row}
<tr><td data-label="항목">4주 호명 업체</td><td data-label="값"><b>{len(c['entities'])}</b></td><td data-label="뜻">4주(6곳×4주=24칸) 동안 한 번이라도 불린 업체 수</td></tr>
<tr><td data-label="항목">측정 주 수</td><td data-label="값"><b>{esc(str(q.get('weeks_measured') or '—'))}</b></td><td data-label="뜻">첫 측정 {esc(str(q.get('first_measured_week') or '—'))}</td></tr>
</table></div>
<h2 style="margin-top:36px">4주 호명 상위 5곳</h2>
<div class="table-wrap"><table class="pm">
<tr><th class="n">#</th><th>업체</th><th class="n">4주 호명</th><th class="n">AI 합의</th><th>상태</th></tr>
{rows}
</table></div>
<p class="small" style="margin-top:12px"><a href="../../c/{esc(key)}/index.html">이 질문으로 만든 검증 목록 — 부천 {esc(c['name'])} →</a> · <a href="{esc(c['genrank_category_url'])}" rel="noopener">GenRank.com에서 이 지역·업종 보기</a></p>
</main>
{footer('../../')}"""
    out = APP / "q" / slug / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    desc = f"GenRank.com 부천 질문 “{q['text']}” — 4주 호명 1위 {top['name']}({top['mentions']}/24, AI {top['models_named']}곳), 검증 신호와 원문 근거. 출처: GenRank.com"
    out.write_text(page(f"“{q['text']}” — 질문 | {SITE_NAME}", desc, "../../", body, og=f"og/q-{key}.png", canonical=f"{SITE_URL}/q/{slug}/"), encoding="utf-8")


# ───────────────────────── 업체 검증 카드 ─────────────────────────
def entity_og_slugs(c):
    s = {e["slug"] for e in c["entities"][:5]}
    s |= {e["slug"] for e in c["entities"][5:12] if e["status"] in ("danger", "warn")}
    return s


def build_entities(site):
    order_keys = [c["key"] for c in site["categories"]]
    occ = {}
    for c in site["categories"]:
        for e in c["entities"][:12]:
            occ.setdefault(e["slug"], []).append((c, e))
        for e in c["entities"][12:]:
            if e["status"] in ("danger", "warn"):
                occ.setdefault(e["slug"], []).append((c, e))
    made = 0
    for slug, lst in occ.items():
        lst = sorted(lst, key=lambda ce: (-ce[1]["mentions"], order_keys.index(ce[0]["key"])))
        c, e = lst[0]
        key = c["key"]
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
                f'<a href="../../c/{esc(c2["key"])}/index.html">{esc(c2["name"])}</a> — 4주 {e2["mentions"]}번 호명, 집계 {e2["order"]}위'
                for c2, e2 in others) + '</p>'
        st = e["status"]
        status_line = {
            "danger": f"AI 답변 원문에 운영 종료·폐장·폐업 언급이 있습니다. 방문 전에 반드시 전화로 확인하세요.",
            "warn": f"동절기 휴무·시즌 변동·공사처럼 지금 상태가 바뀔 수 있다는 문장이 있습니다.",
            "note": f"답변에 예약제·사전 예약이 언급되어 있습니다. 예약 없이 갈 수 있는지 먼저 확인하세요.",
            "ok": f"AI 원문에서 종료·변동 문장이 발견되지 않았습니다. 조건이 없다는 뜻은 아니므로 전화로 확인하세요.",
        }[st]

        flags_html = flags_block(ef, maxq=2)
        flag_sec = (f'<h2 style="margin-top:22px">AI가 이 업체에 대해 한 말 — 원문 문장</h2>{flags_html}'
                    if flags_html else
                    '<h2 style="margin-top:22px">AI가 이 업체에 대해 한 말</h2><p class="small">이번 주 6곳의 답변에서 이 업체 이름과 함께 확인된 조건·위험 문장이 없습니다. AI가 말하지 않았다는 뜻이며, 조건이 없다는 뜻은 아닙니다.</p>')

        pm_rows = "".join(
            f'<tr><td data-label="AI">{esc(m["short"])}</td><td class="n" data-label="4주 호명/답변">{e["per_model"][m["id"]]["mentions"]} / {e["per_model"][m["id"]]["trials"]}</td><td class="n" data-label="평균 순위">{e["per_model"][m["id"]]["mean_rank"] if e["per_model"][m["id"]]["mean_rank"] is not None else "—"}</td><td class="n" data-label="이번 주 순위">{e["per_model"][m["id"]]["latest_rank"] if e["per_model"][m["id"]]["latest_rank"] else "—"}</td></tr>'
            for m in site["models"])

        hist_html = ""
        if e.get("history") or (c.get("history") and c["history"]["by_name"].get(e["name"])):
            s = e.get("history") or c["history"]["by_name"].get(e["name"])
            h = c["history"]; weeks = h["weeks"]
            cells = "".join(f'<td data-label="{w[5:7]}/{w[8:10]}" class="{"" if s.get(w, 0) else "z"}">{s.get(w, 0) or "·"}</td>' for w in weeks)
            hist_html = f'''<h2 style="margin-top:34px">주별 호명 (6주)</h2>
<div class="table-wrap"><table class="hist-table"><thead><tr><th>업체</th>{''.join(f'<th>{w[5:]} (일)</th>' for w in weeks)}</tr></thead><tbody><tr><td>{esc(e["name"])}</td>{cells}</tr></tbody></table></div>
<p class="small" style="margin-top:6px">그 주에 AI 6곳 중 몇 곳이 이 이름을 댔는지. GenRank.com history 응답(활성 6곳) 기준.</p>'''

        TYPE_KO = {"directory": "디렉터리", "social": "SNS", "community": "커뮤니티", "portal": "포털", "media": "미디어",
                   "shopping": "쇼핑", "reference": "백과·참고", "public": "공공", "other": "기타"}
        src_rows = "".join(
            f'<li><span class="sn">{s["count"]}</span><b>{esc(s["domain"])}</b><span class="st">{esc(TYPE_KO.get(s["type"], s["type"]))}</span><span class="sm">{esc(" · ".join(dict.fromkeys(s["models"])))}</span></li>'
            for s in c["sources"][:6])

        ent_qs = c["phone_questions"]
        ent_act_json = json.dumps({
            "kind": "entity", "slug": slug, "name": e["name"], "cat": c["name"], "catKey": key,
            "status": st, "label": STATUS_LABEL[st], "mentions": f"{e['mentions']}/{e['trials']}",
            "models": e["models_named"], "qs": ent_qs, "url": f"{SITE_URL}/e/{slug}/", "week": WEEK_START,
        }, ensure_ascii=False).replace("</", "<\\/")
        ent_q_items = "".join(
            f'<li><label class="act-q"><input type="checkbox" data-qc="{i}"><span><span class="qn">질문 {i+1}</span>{esc(q)}</span></label></li>'
            for i, q in enumerate(ent_qs))
        act_html = f'''<section class="act" data-act="entity" aria-labelledby="acth">
<h2 id="acth">오늘 해볼 것 — 전화로 확인하고 기록하기</h2>
<p class="act-now" data-act-now>지금 시각 기준 안내를 불러오는 중…</p>
<div class="act-claim"><span class="act-k">AI 주장</span>{badge_html(st)}<span>4주 호명 <b>{e['mentions']}/{e['trials']}</b> · AI <b>{e['models_named']}곳</b>이 이 이름을 댔습니다</span></div>
<div class="act-grid">
<div class="act-box">
<h3>① 전화로 물어볼 것 3개 — 물어본 것을 체크</h3>
<ul class="act-qs">{ent_q_items}</ul>
<div class="act-btns"><button type="button" class="btn" data-act-copy>질문 3개 복사</button><a class="btn btn-ics" href="visit.ics" download data-act-ics>캘린더 알림 받기 (.ics)</a></div>
</div>
<div class="act-box">
<h3>② 직접 확인한 결과 기록 — AI 주장과 비교</h3>
<fieldset class="act-res"><legend class="sr-only">통화·방문 결과</legend>
<label class="act-r"><input type="radio" name="actres" value="open">운영 중 확인</label>
<label class="act-r"><input type="radio" name="actres" value="changed">휴무·종료·변경 확인</label>
<label class="act-r"><input type="radio" name="actres" value="booking">예약 필요</label>
<label class="act-r"><input type="radio" name="actres" value="nocall">연결 안 됨</label>
</fieldset>
<label class="act-memo-l" for="actmemo">메모 (통화 시각·담당자·바뀐 내용)</label>
<textarea class="act-memo" id="actmemo" rows="2" maxlength="400" data-act-memo placeholder="예: 12/28 10시 통화 — 정상 영업, 토요일은 12시까지"></textarea>
<p class="act-verdict is-wait" data-act-verdict role="status" aria-live="polite">아직 기록 없음 — 통화 후 결과를 고르면 AI 주장과 나란히 비교해 드립니다.</p>
<p class="act-saved small" data-act-saved></p>
</div>
</div>
<p class="act-foot small">기록은 이 브라우저(localStorage)에만 저장되고 서버로 보내지 않습니다. AI 주장은 GenRank.com {WEEK_LABEL}({WEEK_START} 측정) 답변 원문 기준입니다.</p>
</section>
<script type="application/json" id="actdata">{ent_act_json}</script>'''
        body = f"""{header('../../', '')}
<main class="wrap">
<p class="crumb"><a href="../../index.html">검증실</a> / <a href="../../c/{esc(key)}/index.html">{esc(c['name'])}</a> / 검증 카드</p>
<p class="kicker">{esc(c['name'])} · 부천시 · 4주 집계 {e['order']}위</p>
<h1>{esc(e['name'])}</h1>
<div class="verdict-bar v-{st}">
{badge_html(st)}
<p><b>{esc(e['name'])}</b>은 4주 동안 AI 6곳 중 <b>{e['models_named']}곳</b>이 <b>{e['mentions']}번</b> 불렀습니다. {esc(status_line)}</p>
</div>
{act_html}
<div class="card-grid">
<div><span class="cl">4주 호명</span><span class="cv">{e['mentions']}/24</span><span class="cs">6곳 × 4주 중 이 이름을 댄 칸</span></div>
<div><span class="cl">AI 합의</span><span class="cv">{e['models_named']}/6</span><span class="cs">{CONSENSUS_KO[consensus_class(e['models_named'])]} · 4주 동안 이 이름을 댄 AI</span></div>
<div><span class="cl">평균 순위</span><span class="cv">{e['mean_rank'] if e['mean_rank'] is not None else '—'}</span><span class="cs">이름을 댄 답변에서의 평균</span></div>
<div><span class="cl">이번 주 답변</span><span class="cv">{e['latest_rank'] if e['latest_rank'] else '—'}</span><span class="cs">{'순위 · ' if e['latest_rank'] else ''}AI {len(e['latest_models'])}곳 등장</span></div>
</div>
<p class="meta-line" style="margin-top:12px"><span class="weekbadge">{esc(c['week_start'])} 측정</span>4주 창 {esc(c['window']['from'])}~{esc(c['window']['to'])} · GenRank.com 질문 “{esc(c['question']['text'])}”</p>
<div style="margin-top:8px">{votes_html(e['models_named'], cls="split" if e['models_named'] <= 3 else "")}</div>
{other_html}
<div class="layout">
<div>
{flag_sec}
{hist_html}
<h2 style="margin-top:34px">AI 6곳별로 몇 번 말했나</h2>
<div class="table-wrap"><table class="pm"><tr><th>AI</th><th class="n">4주 호명/답변</th><th class="n">평균 순위</th><th class="n">이번 주 순위</th></tr>{pm_rows}</table></div>
<p class="small" style="margin-top:6px">GenRank.com API cells_4w(4주 창)와 이번 주 답변의 업체 목록에서 계산했습니다. ‘—’는 그 AI가 이 이름을 한 번도 말하지 않았다는 뜻입니다.</p>
</div>
<aside>
<div class="box"><h3>이 질문에 AI가 인용한 출처</h3><ul class="srclist">{src_rows}</ul></div>
<div class="box"><h3>GenRank.com에서 보기</h3><p class="small"><a href="https://www.genrank.com/ko-kr/e/{esc(e['slug'])}" rel="noopener">GenRank.com에서 이 업체 보기</a><br><a href="{esc(c['genrank_category_url'])}" rel="noopener">부천 {esc(c['name'])} 지역 지수</a></p></div>
<div class="box"><h3>방문 전에 이어서 할 일</h3><p class="small"><a href="{esc(map_url(e['name']))}" target="_blank" rel="noopener">네이버 지도에서 ‘{esc(e['name'])}’ 위치·영업시간 보기</a> — 지도에서 찾은 뒤 바로 위 ‘전화로 물어볼 것’ 3개를 물어보세요.</p></div>
</aside>
</div>
</main>
{footer('../../')}"""
        out = APP / "e" / slug / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        desc = f"부천 {c['name']} {e['name']}: 4주 동안 AI 6곳 중 {e['models_named']}곳이 {e['mentions']}번 호명. 상태: {STATUS_LABEL[st]}. AI 답변 원문 근거와 전화로 확인할 것. 출처: GenRank.com"
        ogp = f"og/e-{slug[:48]}.png" if slug in entity_og_slugs(c) else f"og/c-{key}.png"
        out.write_text(page(f"{e['name']} — 부천 {c['name']} 검증 카드 | {SITE_NAME}", desc, "../../", body, og=ogp, canonical=f"{SITE_URL}/e/{slug}/"), encoding="utf-8")
        (APP / "e" / slug / "visit.ics").write_text(visit_ics("ent-" + slug, e["name"], c["name"], STATUS_LABEL[st], ent_qs, f"{SITE_URL}/e/{slug}/"), encoding="utf-8")
        made += 1
    return made


# ───────────────────────── 검증 규칙 / 측정 주 ─────────────────────────
def build_about(site):
    T = site["totals"]
    body = f"""{header('../', 'about')}
<main class="wrap">
<p class="crumb"><a href="../index.html">검증실</a> / 검증 규칙</p>
<p class="kicker">이 서비스는 어떻게 계산하나</p>
<h1>규칙을 그대로 적습니다</h1>
<p class="lead">이 사이트는 GenRank.com API v2 응답({WEEK_LABEL} · {WEEK_START} 측정, 지역 <code>region_id=gg-bucheon</code>)만 읽어 정적으로 만듭니다. 아래 규칙은 GenRank.com 공식 지표가 아니라 이 서비스가 정한 것입니다.</p>

<h2 style="margin-top:38px">1. 데이터</h2>
<p class="lead">부천시 지역 지수에 공개된 업종 60개(부천시 측정 65개 중 공개 60개, 비공개 식당 5개 제외)의 질문별 결과 응답을 <code>data/</code>에 저장해 두고 씁니다. 각 업종의 질문(예: “부천 캠핑장 추천해 줘”)에 대해 AI 6곳(네이버 AI 브리핑 · GPT-6 Luna · 클로드 하이쿠 · 구글 AI Overviews · 제미나이 · 네이버 AI탭)의 이번 주 원문 답변, 4주 집계 <code>cells_4w</code>, 인용 출처를 받았습니다. 4주 호명이 있는 부천 업체는 {T['entities']:,}곳입니다.</p>

<h2 style="margin-top:38px">2. 4주 호명 수와 합의 미터</h2>
<p class="lead"><code>cells_4w</code>({WIN_FROM}~{WIN_TO})에서 활성 AI 6곳의 <code>mentions</code> 합이 ‘4주 호명 수’입니다(6곳 × 4주 = 24칸). GenRank.com 공개 순위의 가중 점수와는 다른 숫자입니다. 동점이면 4주 평균 순위, 말한 AI 수, 이름 순으로 줄을 세웁니다. 합의 미터 <b>N/6</b>은 그 4주 동안 이 이름을 한 번이라도 댄 AI 수입니다. 6/6이면 만장일치, 4~5곳이면 다수 합의, 3곳 이하면 의견 분열로 봅니다.</p>
<p class="small">GenRank.com 공개 게이트의 <code>models_agreeing</code> 값은 질문 목록 응답에만 있고 14개 업종에서만 받아 둔 값이라, 이 화면의 합의 수치는 60개 업종 모두 같은 규칙(cells_4w에서 이 이름을 댄 AI 수)으로 계산했습니다.</p>

<h2 style="margin-top:38px">3. 검증 상태 4종 (업체 배지)</h2>
<p class="lead">AI 6곳의 이번 주 답변 원문에서 그 업체 이름과 같은 문장·문단에 나온 표현으로만 판정합니다.</p>
<ul class="ask">
<li><span class="badge b-danger">종료 의심</span> &nbsp;“운영 종료”, “폐장”, “폐업”, “폐점”, “운영 중단”, “문을 닫”, “철거 예정”, “이전 예정” 같은 문장.</li>
<li><span class="badge b-warn">변동 주의</span> &nbsp;“동절기 휴무”, “겨울 휴무”, “시즌별”, “임시 휴관”, “공사 중”, “확장 공사”, “리모델링 예정”, “운영시간 변경” 같은 문장.</li>
<li><span class="badge b-note">예약제</span> &nbsp;“예약제”, “예약 필수”, “사전 예약”, “100% 예약”, “당일 예약” 같은 문장.</li>
<li><span class="badge b-ok">안심</span> &nbsp;위 세 가지 문장이 발견되지 않은 곳. 영업을 보증하는 뜻이 아닙니다.</li>
</ul>
<p class="small" style="margin-top:10px">업체 카드에는 여성 전용·남성 전용·야간·일요일·주차·셔틀·체험·성인반 같은 조건 문장도 함께 표시합니다. 규칙은 정규식 기반이라, AI가 다른 이름으로 쓰거나 여러 업체를 한 문장에 나열한 경우 빠질 수 있습니다. 그래서 판정이 아니라 <b>인용한 원문 문장</b>을 먼저 보여 줍니다.</p>

<h2 style="margin-top:38px">4. AI가 스스로 확인을 권하는 답변</h2>
<p class="lead">60개 업종 × AI 6곳 = {T['cells']}칸 중 답변이 있는 {T['answers']}개 가운데 {T['stale']}개가 “오래된 자료”, “영업 여부를 확인”, “변동이 있을 수 있다”처럼 스스로 확인을 권합니다. ‘예약제’는 {T['booking_answers']}개 답변에서 {T['booking_hits']}번 나옵니다. 그래서 업종마다 방문 전 전화로 물어볼 것 3가지를 붙였습니다.</p>

<h2 style="margin-top:38px">5. 측정 주와 갱신</h2>
<p class="lead">GenRank.com 한국어 지수는 매주 일요일 00:00(KST)에 새 판이 나옵니다. 이 사이트의 자료는 {WEEK_LABEL} 판({WEEK_START} 측정)입니다. 다음 판은 2026-12-27(일) 00:00 KST입니다. <a href="../next-edition.ics">다음 판 캘린더에 넣기 (.ics)</a></p>

<h2 style="margin-top:38px">6. API 사용과 자동 갱신</h2>
<p class="lead">모든 수치는 GenRank.com API v2(<code>https://www.genrank.com/api/v2</code>)의 GET 응답을 <code>data/</code>에 저장해 두고 <code>scripts/build_v2.py</code>로 정적 생성합니다. HTTP 요청을 보내는 코드는 저장소 루트의 <code>genrank_fetch.py</code> 한 곳에 있습니다(예전 진입점 <code>scripts/gr_fetch.py</code>는 이 파일을 부릅니다).</p>
<pre class="code">GET https://www.genrank.com/api/v2/questions/{{slug}}/results?language=ko&amp;region_id=gg-bucheon
Authorization: Bearer $GENRANK_API_KEY

# 이 사이트가 쓰는 경로 (전부 GET)
/regions                              지역 목록 (부천 gg-bucheon)
/categories/{{key}}/questions           업종 질문
/questions/{{slug}}/results             이번 주 AI 6곳 답변 원문 · 4주 집계 cells_4w · 인용 출처
/questions/{{slug}}/history?weeks=6     6주 주별 호명
/models                               가중 패널 6곳
/runs?scope=regional&amp;weeks=2          측정 판(week_start · completed) 확인</pre>
<p class="lead"><b>새 판 갱신</b> — 한국어 지수는 매주 일요일 00:00 KST에 새 판이 나옵니다. <code>python3 genrank_fetch.py update</code> 가 <code>/runs</code>로 마지막 완료 판을 확인해, 로컬 <code>data/</code>보다 새로우면 60개 업종의 questions·results·history를 다시 받아 저장하고 <code>scripts/build_v2.py</code>로 사이트를 다시 빌드합니다. <code>python3 genrank_fetch.py status</code> 로 새 판 여부와 남은 API 한도를 확인합니다.</p>
<p class="lead"><b>응답이 없을 때</b> — 갱신이 실패하거나 응답이 비면 마지막으로 받아 둔 판을 그대로 두고 <code>data/fetch_status.json</code>에 실패를 기록하며, 화면 맨 위에 “마지막으로 받은 판” 안내 줄을 띄웁니다. 업종에 4주 호명 업체가 없으면 목록 대신 안내 문구를 보여 줍니다.</p>

<h2 style="margin-top:38px">7. 첫 화면·검색·GenRank.com 업종 링크·로딩 안내</h2>
<p class="lead"><b>첫 화면</b> — 맨 위 ‘업종·업체 찾기’ 입력창(히어로 최상단, 설명보다 위)은 업종 60개와 각 업종 4주 1위(대표 60곳)를 첫 HTML만으로 바로 거릅니다(네트워크 기다림 없음). 업체 3,030곳 전체 색인(<code>assets/search-index.json</code>)은 v4 경량 형식(약 105KB · gzip 약 27KB, v3 311KB)으로 화면을 그린 뒤 조용히 불러와, 도착하면 치고 있던 검색어에 결과를 자동으로 덧붙입니다. ‘소아과·캠핑장·꽃집·안과·치과…’ 빠른 업종 칩은 해당 검증 페이지로 바로 갑니다.</p>
<p class="lead"><b>안내 문구</b> — 열자마자 “업종 이름 60개는 지금 바로 거릅니다 — 대표 업체 60곳도 바로 나오고, 업체 3,030곳 전체 색인은 준비되는 대로 자동으로 붙습니다.”, 색인이 도착하면 “업체 3,030곳 색인 준비됨”, 실패하면 “업체 색인을 불러오지 못했습니다 — 업종 이름 60개는 그대로 검색되고, 아래 목록에서 업체를 찾을 수 있습니다.”로 바꿔 보여 줍니다. v3에서 1.5초 뒤에 뜨던 “색인 응답이 느립니다 — 계속 기다리는 중입니다” 경고는 없앴습니다.</p>
<p class="lead"><b>GenRank.com 업종 링크</b> — 첫 HTML(<code>index.html</code>)의 60개 업종 줄마다 그 업종의 GenRank.com 부천 순위 페이지(<code>https://www.genrank.com/ko-kr/c/&lt;업종키&gt;/r/gg-bucheon</code>) 링크를 직접 넣었습니다. 업종 페이지·업체 카드의 GenRank.com 링크와 같은 주소입니다.</p>
<p class="lead"><b>자료 상태 안내</b> — 화면을 연 뒤 JS가 <code>data/fetch_status.json</code>을 읽어 “자료 상태 정상 · 마지막 갱신 …” 또는 실패 시 “주의 — GenRank.com API에서 새 자료를 받지 못해 마지막으로 받은 판 기준 화면을 보여 줍니다”로 바꿔 보여 줍니다. 필터 결과가 0곳이면 “이 조건에 해당하는 업체가 없습니다. ‘전체’를 눌러 보세요.”를 표시합니다. JS를 꺼도 정적 HTML의 60개 업종·업체 검증 내용·GenRank.com 링크는 그대로 보입니다.</p>

<h2 style="margin-top:38px">8. v4 — 목록을 ‘오늘 할 일’로 (확인 기록·캘린더 알림)</h2>
<p class="lead"><b>실행 카드</b> — 업체 검증 카드 맨 위에 ① 전화로 물어볼 것 3개(체크박스) ② 직접 확인한 결과(운영 중 확인 / 휴무·종료·변경 확인 / 예약 필요 / 연결 안 됨) ③ 메모 입력란을 두었습니다. 고르면 AI 주장(상태 배지)과 나란히 비교해 “AI 주장과 일치 / AI와 다름”을 보여 줍니다.</p>
<p class="lead"><b>기록은 이 브라우저에만</b> — 기록은 <code>localStorage</code>(키 <code>grb.v4.check.{{슬러그}}</code>)에만 저장하고 서버로 보내지 않습니다. 업종 페이지 목록의 각 줄에는 ‘내 확인 · ○○’ 배지가 붙고, 위 요약은 이 목록에서 직접 확인한 곳 수와 AI 주장과 다른 기록 수를 셉니다.</p>
<p class="lead"><b>캘린더(.ics)</b> — 업체·업종 페이지의 ‘캘린더 알림 (.ics)’은 다음 영업일(일요일 제외) 오전 9시 알림에 전화 질문 3개·페이지 주소·출처를 메모로 담은 일정 파일을 만듭니다. JS가 있으면 누른 시점의 기기 시계 기준으로 날짜를 다시 계산해 내려받고, JS가 없으면 미리 만들어 둔 <code>visit.ics</code>를 받습니다. 기기 시계 기준으로 “지금은 영업시간 밖일 수 있음 / 전화하기 좋은 시간” 안내도 바뀝니다.</p>
<p class="lead"><b>좁은 화면(375px)</b> — 560px 이하에서 <code>table.pm</code>·<code>hist-table</code>은 가로 스크롤 대신 항목별 카드로 다시 흘러갑니다(각 칸에 항목 이름 표시). 버튼·체크박스 줄·라디오 줄은 44px 이상 터치 영역이고, 작은 회색 글자는 대비 4.5:1 이상(<code>--ink3 #6e675a</code>)으로 올렸습니다.</p>

<h2 style="margin-top:38px">9. 출처·저작권</h2>
<p class="lead">데이터 출처: GenRank.com. GenRank.com의 이용 조건에 따라 화면마다 출처를 밝히고 해당 GenRank.com 페이지로 링크합니다. 이 사이트는 공식 순위 사이트가 아니며, GenRank.com의 지수를 다시 배포하지 않습니다.</p>
<p class="small" style="margin-top:12px">API 키는 빌드할 때 환경변수로만 쓰고 저장소·화면에 넣지 않습니다. 사이트는 정적 HTML로 생성하며 서버·유료 API가 없습니다.</p>
</main>
{footer('../')}"""
    out = APP / "about" / "index.html"; out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(f"검증 규칙 | {SITE_NAME}", "AI 추천 검증실 · 부천이 4주 호명 수, 합의 미터, 검증 상태 4종을 어떻게 계산하는지와 GenRank.com 공식 지표가 아닌 부분을 적었습니다.", "../", body, og="og/about.png", canonical=f"{SITE_URL}/about/"), encoding="utf-8")


def build_runs(site):
    rows = "".join(
        f'<tr><td data-label="업종 키">{esc(c["key"])}</td><td data-label="이름"><a href="../c/{esc(c["key"])}/index.html">{esc(c["name"])}</a></td><td data-label="분야">{esc(c["group"])}</td><td class="n" data-label="측정 주">{esc(c["week_start"])}</td><td class="n" data-label="4주 호명 업체">{len(c["entities"])}</td><td class="n" data-label="1위 합의">{c["consensus"]["models"]}/6</td></tr>'
        for c in site["categories"])
    r = site["run"]
    body = f"""{header('../', 'runs')}
<main class="wrap">
<p class="crumb"><a href="../index.html">검증실</a> / 측정 주</p>
<p class="kicker">측정 상태</p>
<h1>언제 잰 자료인가</h1>
<p class="lead">GenRank.com 한국어 지역 지수 최신 판: <b>{esc(r['week_start'])}</b> ({esc(str(r['status']))}, 문항 {r['questions_completed']}/{r['questions_total']}, 완료 {esc(str(r['completed_at']))} UTC). 새 판은 매주 일요일 00:00 KST에 나오고, 다음 판은 2026-12-27(일)입니다.</p>
<p class="ics" style="margin-top:12px"><a href="../next-edition.ics">다음 판 날짜를 캘린더에 넣기 (.ics)</a></p>
<p class="small" style="margin-top:8px">마지막 갱신 기록(<code>data/fetch_status.json</code>): {('정상' if FETCH_STATUS.get('ok', True) else '실패 — 마지막으로 받은 판을 보여 주는 중')} · 시도 {esc(str(FETCH_STATUS.get('last_attempt') or '기록 없음'))} · 성공 {esc(str(FETCH_STATUS.get('last_success') or '기록 없음'))} UTC</p>
<h2 style="margin-top:36px">이 사이트가 읽은 60개 업종</h2>
<div class="table-wrap"><table class="pm"><tr><th>업종 키</th><th>이름</th><th>분야</th><th class="n">측정 주</th><th class="n">4주 호명 업체</th><th class="n">1위 합의</th></tr>{rows}</table></div>
<p class="small" style="margin-top:10px">부천시 지역 지수는 업종 65개(공개 60개)를 측정 중입니다. 이 사이트는 공개된 60개 업종을 모두 다룹니다.</p>
</main>
{footer('../')}"""
    out = APP / "runs" / "index.html"; out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(f"측정 주 | {SITE_NAME}", "GenRank.com 부천 지역 지수 최신 측정 주(2026-12-20)와 다음 판 일정, 이 사이트가 읽은 60개 업종.", "../", body, og="og/runs.png", canonical=f"{SITE_URL}/runs/"), encoding="utf-8")
    ics = ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//ai-verify-bucheon//KO\r\nBEGIN:VEVENT\r\n"
           "UID:genrank-bucheon-next-edition-20261227@ai-verify-bucheon\r\n"
           "DTSTAMP:20261225T000000Z\r\nDTSTART:20261226T150000Z\r\nDTEND:20261226T153000Z\r\n"
           "SUMMARY:GenRank 부천 새 판 나오는 날 (2026-53주)\r\n"
           "DESCRIPTION:GenRank.com 한국어 지수 새 판이 일요일 00:00 KST에 나옵니다. AI 추천 검증실 부천 https://www.genrank.com/ko-kr/r/gg-bucheon\r\n"
           "END:VEVENT\r\nEND:VCALENDAR\r\n")
    (APP / "next-edition.ics").write_text(ics, encoding="utf-8")


def build_404():
    body = f"""{header('')}
<main class="wrap">
<p class="kicker">404</p>
<h1>이 주소에는 화면이 없습니다</h1>
<p class="lead">찾는 업종·업체가 아직 이 사이트에 없을 수 있습니다. 부천 지역 지수 공개 60개 업종을 이 사이트에서 다룹니다.</p>
<p style="margin-top:16px"><a href="index.html">검증실로 돌아가기</a> · <a href="https://www.genrank.com/ko-kr/r/{REGION_SLUG}" rel="noopener">GenRank 부천 지역 지수 전체 보기</a></p>
</main>
{footer('')}"""
    (APP / "404.html").write_text(page(f"찾을 수 없음 | {SITE_NAME}", "이 주소에는 화면이 없습니다.", "", body, extra_head='<meta name="robots" content="noindex">'), encoding="utf-8")


def build_search_index(site):
    """v4 경량 색인 — 업종별 묶음·이름·링크 코드·상태 숫자 (v3 311KB → 약 105KB).
    {"v":4,"week_start":…,"n":…,"g":[{"k":업종key,"n":업종명,"e":[[이름,링크코드,상태0~3],…]}]}
    링크코드: "" → c/{key}/ · "e" → e/{이름 공백→-}-gg-bucheon/ · "e:slug" → e/{slug}/ ·
             "a" → c/{key}/#{이름 공백→-}-gg-bucheon · "a:slug" → c/{key}/#{slug}
    """
    page_slugs = entity_page_slugs(site)
    groups, n = [], 0
    for c in site["categories"]:
        ents_c = c["entities"]
        shown_at = {e["slug"] for e in ents_c[:15]} | {e["slug"] for e in ents_c[15:] if e["status"] in ("danger", "warn")}
        rows = []
        for e in ents_c:
            nm = e["name"]
            guess = nm.replace(" ", "-") + "-gg-bucheon"
            if e["slug"] in page_slugs:
                link = "e" if e["slug"] == guess else "e:" + e["slug"]
            elif e["slug"] in shown_at:
                link = "a" if e["slug"] == guess else "a:" + e["slug"]
            else:
                link = ""
            rows.append([nm, link, STATUS_CODE.get(e["status"], 0)])
            n += 1
        groups.append({"k": c["key"], "n": c["name"], "e": rows})
    data = {"v": 4, "week_start": WEEK_START, "n": n, "g": groups}
    out = APP / "assets" / "search-index.json"
    out.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return n

def build_fetch_status_public():
    """공개용 data/fetch_status.json — 화면 JS가 열 때마다 읽어 로딩·느린 응답·실패 안내를 보여 준다."""
    pub = {k: FETCH_STATUS.get(k) for k in ("ok", "week_start", "last_attempt", "last_success", "error")}
    (APP / "data" / "fetch_status.json").write_text(json.dumps(pub, ensure_ascii=False, indent=1), encoding="utf-8")


def build_site_files(site):
    (APP / "robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: " + SITE_URL + "/sitemap.xml\n", encoding="utf-8")
    urls = [f"{SITE_URL}/", f"{SITE_URL}/about/", f"{SITE_URL}/runs/"]
    seen_e = set()
    for c in site["categories"]:
        urls.append(f"{SITE_URL}/c/{c['key']}/")
        urls.append(f"{SITE_URL}/q/{c['question']['slug']}/")
        for e in c["entities"][:12]:
            if e["slug"] not in seen_e:
                seen_e.add(e["slug"])
                urls.append(f"{SITE_URL}/e/{e['slug']}/")
        for e in c["entities"][12:]:
            if e["status"] in ("danger", "warn") and e["slug"] not in seen_e:
                seen_e.add(e["slug"])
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
    PAPER = (242, 237, 225); INK = (24, 22, 18); INK2 = (75, 70, 61); INK3 = (122, 115, 102)
    DANGER = (155, 35, 23); WARN = (138, 86, 6); OK = (30, 90, 65); LINE = (196, 186, 166)

    def wrap(draw, text, font, maxw):
        out, cur = [], ""
        for w in (text.split() if " " in text else list(text)):
            t = (cur + (" " if " " in text and cur else "") + w)
            if draw.textlength(t, font=font) <= maxw:
                cur = t
            else:
                if cur:
                    out.append(cur)
                cur = w
        if cur:
            out.append(cur)
        return out[:3]

    def make(name, kicker, title, sub=None, accent=INK, badge=None):
        img = Image.new("RGB", (1200, 630), PAPER)
        d = ImageDraw.Draw(img)
        f_k = ImageFont.truetype(F_SANS_B, 22)
        f_s = ImageFont.truetype(F_SANS, 27)
        d.rectangle([0, 0, 1200, 12], fill=INK)
        d.text((64, 48), kicker, font=f_k, fill=accent)
        f_t = ImageFont.truetype(F_SERIF, 62)
        lines = wrap(d, title, f_t, 1060)
        size = 62 if len(lines) <= 2 else 48
        f_t = ImageFont.truetype(F_SERIF, size)
        y = 104 if len(lines) <= 2 else 96
        for ln in lines:
            d.text((64, y), ln, font=f_t, fill=INK); y += int(size * 1.26)
        if sub:
            y += 10
            for ln in wrap(d, sub, f_s, 1060)[:2]:
                d.text((64, y), ln, font=f_s, fill=INK2); y += 38
        if badge:
            bw = d.textlength(badge, font=f_k) + 24
            d.rectangle([64, 496, 64 + bw, 536], outline=accent, width=2)
            d.text((76, 503), badge, font=f_k, fill=accent)
        d.line([64, 562, 1136, 562], fill=LINE, width=2)
        d.text((64, 578), "AI 추천 검증실 · 부천  |  출처: GenRank.com  |  " + WEEK_LABEL + " (" + WEEK_START + " 측정)", font=f_s, fill=INK2)
        img.save(og_dir / f"{name}.png", optimize=True)

    T = site["totals"]
    make("home", "부천시 · 생활 밀착 60개 업종 · AI 6곳", "AI가 추천한 우리 동네, 가기 전에 팩트체크",
         f"종료 의심 {T['danger']}곳 · 변동 주의 {T['warn']}곳 · 만장일치 {T['unanim']}개 / 의견 분열 {T['split']}개 업종")
    make("about", "AI 추천 검증실 · 부천 · 검증 규칙", "어떻게 계산하는지 그대로 적었습니다")
    make("runs", "AI 추천 검증실 · 부천 · 측정 주", "언제 잰 자료인가 — 2026-12-20 판")
    for c in site["categories"]:
        top = c["entities"][0]
        st = top["status"]
        acc = {"danger": DANGER, "warn": WARN}.get(st, INK)
        make(f"c-{c['key']}", f"부천 {c['name']} · {c['group']} · AI 6곳", f"부천 {c['name']}, 가기 전에 확인할 것",
             f"4주 1위 {top['name']} ({top['mentions']}/24) · AI {top['models_named']}/6곳 · 종료 의심 {c['counts']['danger']} · 변동 주의 {c['counts']['warn']}",
             accent=acc, badge=("종료 의심" if c["counts"]["danger"] else ("변동 주의" if c["counts"]["warn"] else None)))
        make(f"q-{c['key']}", "GenRank.com 질문 · 부천시", c["question"]["text"],
             f"4주 1위 {top['name']} ({top['mentions']}/24) · 4주 호명 업체 {len(c['entities'])}곳")
        oset = entity_og_slugs(c)
        for e in c["entities"][:12]:
            if e["slug"] not in oset:
                continue
            make(f"e-{e['slug'][:48]}", f"부천 {c['name']} · AI 4주 집계 {e['order']}위", e["name"],
                 f"{STATUS_LABEL[e['status']]} · 4주 {e['mentions']}/24 · AI {e['models_named']}/6곳",
                 accent={"danger": DANGER, "warn": WARN}.get(e["status"], INK))


def main():
    site = analyze()
    if APP.exists():
        shutil.rmtree(APP)
    (APP / "data").mkdir(parents=True, exist_ok=True)
    (APP / "assets").mkdir(parents=True, exist_ok=True)
    build_assets()
    build_home(site)
    for c in site["categories"]:
        build_category(site, c)
        build_question(site, c)
    n_ent = build_entities(site)
    build_about(site); build_runs(site); build_404(); build_site_files(site)
    n_idx = build_search_index(site); build_fetch_status_public()
    build_og(site)
    T = site["totals"]
    print("built categories:", len(site["categories"]), "entity pages:", n_ent, "search index entities:", n_idx)
    print("totals:", json.dumps(T, ensure_ascii=False))
    print("site url:", SITE_URL)


if __name__ == "__main__":
    main()
