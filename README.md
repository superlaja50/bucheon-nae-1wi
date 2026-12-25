# AI 추천 검증실 · 부천 — AI가 추천한 우리 동네, 가기 전에 팩트체크

> **배포 주소: https://superlaja50.github.io/bucheon-nae-1wi/**
> **시연 영상(71.8초): https://www.instagram.com/reel/DhWtltCSrjF/** (인스타그램 릴스 공개 — 폼이 허용하는 영상 주소)
> GenRank.com **개발 트랙** 2027 출품작 · 정적 사이트(0원 · 서버 없음 · API 키 없음)
>
> **v3 (2026-12-25)**: 첫 화면 맨 위 ‘업종·업체 찾기’ 검색+빠른 업종 칩(히어로 최상단) · 첫 HTML의 60개 업종 줄마다 GenRank.com 업종 순위 링크 · 로딩/느린 응답/실패 안내(fetch_status.json·search-index.json) · 모바일 360/390/414 넘침 0·터치 타깃 44px

<img src="docs/og/home.png" alt="AI 추천 검증실 · 부천 공유 그림" width="720">

ChatGPT에 “부천 캠핑장 추천해 줘”라고 물으면 AI 6곳이 일제히 같은 이름을 댑니다.
그런데 그 1위가 **“현재는 폐장 상태”** 일 수 있습니다. 「AI 추천 검증실 · 부천」은
GenRank.com API v2의 **부천 지역 지수**(2026-52주 · 2026-12-20 측정, 4주 창 11-29~12-20)에서
AI 6곳(네이버 AI 브리핑 · GPT · 클로드 · 구글 AI · 제미나이 · 네이버 AI탭)의 답변 원문과 4주 호명 수·인용 출처를 가져와,
**가기 전에 무엇을 확인해야 하는지**를 검증합니다.

- **데이터 출처: GenRank.com** (https://www.genrank.com) — 화면 곳곳에 `출처: GenRank.com` 표기, 데이터마다 GenRank.com 원문 페이지 링크
- 서버 없음 · 데이터베이스 없음 · 유료 API 없음 · **API 키는 저장소·화면 어디에도 없음** (빌드 스크립트가 환경변수 `GENRANK_API_KEY`로만 읽음)
- 이 앱은 GenRank.com 주최사와 별개이며, GenRank.com이 추천 업체를 보증하지 않습니다.

## GenRank.com API 호출 코드 — 저장소 루트 `genrank_fetch.py`

GenRank.com API v2(`https://www.genrank.com/api/v2`)에 GET 요청을 보내 `data/`에 저장하는 코드는 **저장소 루트의 [`genrank_fetch.py`](genrank_fetch.py)** 한 곳에 있습니다. `scripts/gr_fetch.py`는 같은 구현을 부르는 진입점이고, `scripts/build_v2.py`는 `data/` 캐시만 읽어 정적 HTML을 만듭니다.

```python
# genrank_fetch.py — 실제 HTTP 요청 (Bearer 키는 환경변수 GENRANK_API_KEY 로만 읽음)
BASE = "https://www.genrank.com/api/v2"
req = urllib.request.Request(
    f"{BASE}/questions/{slug}/results?language=ko&region_id=gg-bucheon",
    headers={"Authorization": "Bearer " + os.environ["GENRANK_API_KEY"], "Accept": "application/json"})
body = json.loads(urllib.request.urlopen(req, timeout=40).read().decode("utf-8"))
```

- 쓴 경로(전부 GET): `/regions`, `/categories/{key}/questions`, `/questions/{slug}/results`, `/questions/{slug}/history?weeks=6`, `/models`, `/runs?scope=regional&weeks=2`
- **주간 갱신**: `python3 genrank_fetch.py status` 로 `/runs`의 마지막 완료 판(`week_start`)과 남은 한도를 확인하고, 새 판이 나왔으면 `python3 genrank_fetch.py update` 가 60개 업종을 다시 받아 `data/`를 갱신한 뒤 `scripts/build_v2.py`를 실행합니다.
- **응답이 없을 때**: 갱신이 실패하거나 응답이 비면 마지막으로 받아 둔 판을 그대로 두고 `data/fetch_status.json`에 실패를 기록하며, 화면 맨 위에 “마지막으로 받은 판” 안내 줄을 띄웁니다.

## 첫 화면에서 바로 쓰는 것 (v3)

- **검색이 히어로 최상단** — 설명·제목보다 위에 ‘업종·업체 찾기’ 입력창과 빠른 업종 칩 12개(소아과 · 캠핑장 · 꽃집 · 안과 · 치과 · 정형외과 · 미용실 · 헬스장 · 수학학원 · 부동산 · 변호사 · 동물병원). 칩은 해당 검증 페이지로 바로 가고, 입력창은 60개 업종 목록을 즉시 거르고 업체 3,030곳 색인(`assets/search-index.json`)에서 이름이 맞는 업체를 최대 12곳 보여 줍니다. 빈 결과·지우기 안내 포함.
- **첫 HTML의 GenRank.com 업종 링크** — `docs/index.html`의 60개 업종 줄마다 `https://www.genrank.com/ko-kr/c/<업종키>/r/gg-bucheon` 링크(`GenRank.com ○○ 순위 ↗`)를 직접 넣었습니다(60줄 60링크, 중복 0).
- **로딩·느린 응답·실패 안내** — 화면을 연 뒤 JS가 `data/fetch_status.json`(자료 상태)과 `assets/search-index.json`(업체 색인)을 비동기로 읽습니다. 읽는 동안 “확인 중… / 불러오는 중…”, 지연 시 “응답이 느립니다 — 마지막으로 받은 판(2026-12-20) 기준 화면을 그대로 보여 줍니다 / 색인 응답이 느립니다”, 실패 시 “불러오지 못했습니다 — 아래 60개 업종 목록에서 찾아 주세요 / 브라우저 찾기(Ctrl+F)도 그대로 됩니다”로 바꿔 보여 줍니다. JS를 꺼도 60개 업종·GenRank.com 링크·검증 내용은 정적 HTML 그대로입니다.
- **모바일 360·390·414px** — 가로 넘침 0, 주요 버튼·칩·입력·목록 링크 터치 타깃 44px 이상(`scripts/qa_v3.py`로 측정).

## 무엇을 하나 — 진짜 핵심 가치 3축

| 축 | 내용 |
|---|---|
| ① 폐업·영업 변동 위험 탐지 | AI 답변 **원문 문장**에서 “운영 종료 · 폐장 · 폐업”, “동절기 휴무 · 시즌 변동 · 공사”, “예약제”를 찾아 출처 AI와 함께 표시. 상태 배지 `종료 의심` / `변동 주의` / `예약제` / `안심` |
| ② AI 합의 강도 진단 | 4주 동안 AI 6곳 중 몇 곳이 그 이름을 댔는지 합의 미터(**N/6**). 6/6 만장일치 · 4~5 다수 합의 · 3 이하 의견 분열 — 1위 업체 기준으로 업종마다 판정 |
| ③ 방문 전 체크리스트 · 인용 출처 | 업종마다 전화로 물어볼 것 3가지. AI가 실제로 인용한 출처 도메인·종류 공개. GenRank.com 원문 페이지로 링크 |

## 이번 주 데이터에서 나온 발견 (2026-52주 · 60개 업종)

1. **6주 연속 매주 불린 부천 캠핑장 1·2위 — AI 4곳은 ‘폐장·운영 종료’라고 말했다**
   - 4주 호명 1위 **여월농업공원 캠핑장**(13/24 · AI 4곳) · 2위 **야인시대 캠핑장**(7/24 · AI 3곳)
   - 클로드: “여월농업공원 캠핑장 … 현재는 **폐장** 상태로 표시되어 있습니다.” / 제미나이: “‘야인시대 캠핑장’ … 현재는 **운영이 종료**되었습니다.” / GPT: 두 곳 모두 “지금 운영 중인 곳으로 보면 안 됩니다”
   - 그런데 같은 주에 네이버 AI 브리핑·클로드·제미나이는 여월농업공원을 1~2순위로 꼽았고, 클로드는 야인시대를 1순위로 꼽았습니다.
   - GenRank.com 6주 이력: 여월농업공원 6/6주 · 야인시대 6/6주 매주 호명. 인천대공원 너나들이 캠핑장은 GPT가 “동절기 12월 1일~2월 말 휴무”라고 말해 `변동 주의`.
2. **꽃집 1위는 AI 2곳만 꼽았다 — 소아과·웨딩홀 1위는 6곳 모두**
   - 만장일치 19개 업종 vs 의견 분열 8개 업종. 최다 호명은 웨딩플래너 및 웨딩홀 **소풍컨벤션웨딩**(23/24 · 6/6), 소아과 **부천서울어린이병원**(16/24 · 6/6). 꽃집 **유토아시스**(8/24 · 2/6), 네일샵·부동산 중개업소·냉난방 및 에어컨 설치업체도 2/6.
3. **AI 답변 357개 중 59개(17%)가 스스로 ‘오래된 자료 · 확인 필요’라고 말한다**
   - ‘예약제’는 45개 답변에서 72번. 그래서 업종마다 방문 전 전화 질문 3개를 붙였습니다.

## 수록 범위

- **부천시 공개 업종 60개 전부** (부천시 측정 65개 중 비공개 식당 5개 제외)
  - 의료·건강 15 · 교육·아이 6 · 미용·운동 11 · 주거·생활 19 · 여가·외식·반려동물 9
- 4주 호명이 있는 부천 업체 **3,030곳** · AI 답변 **357개**(60개 업종 × 6곳 = 360칸 중 빈 응답 3개) · AI 6곳
- 6주 주별 호명 추이(history)는 10개 업종(캠핑장 · 치과 · 수학학원 · 꽃집 · 네일샵 · 부동산 중개업소 · 인테리어 · 어린이집 · 헬스장 · 소아과)에 수록
- 정적 페이지 **798쪽**: 홈 1 · 업종 60 · 질문 60 · 업체 검증 카드 674 · 검증 규칙 1 · 측정 주 1 · 404 1

## 시연 영상 (71.8초 · 1920×1080 · 30fps · H.264/AAC · 11.5MB)

`out/v2_시연영상_1080p.mp4` — 데스크톱 16:9 와이드 화면을 헤드리스 Chromium으로 30fps 녹화하고
한국어 TTS 나레이션(`speech`, ko-kr-podcaster-9)과 자막·인트로/엔드 카드를 ffmpeg로 합성했습니다.

1. 홈 — “AI가 추천한 우리 동네, 가기 전에 팩트체크.” + KPI (60개 업종 · 3,030곳 · 357개 답변)
2. 생활 분야별 60개 업종 목차 (의료·건강 / 교육·아이 / 미용·운동 / 주거·생활 / 여가·외식·반려동물)
3. **캠핑장 · 종료 의심** — 클로드·제미나이 원문 인용, `종료 의심 2` 필터로 두 곳만 남김
4. **여월농업공원 캠핑장 검증 카드** — 4주 13번 · AI 4곳, 원문 문장, 주별 호명(6주), AI별 호명표
5. **의견 분열(꽃집 2/6) vs 만장일치(소아과 6/6)**
6. 방문 전 전화 체크리스트 · 인용 출처 · `출처: GenRank.com`

## 저장소 구성

```
genrank_fetch.py         ★ GenRank.com API v2 호출·주간 갱신 스크립트 (루트 — 이 앱의 유일한 API 호출 코드)
docs/                    ← GitHub Pages 로 배포되는 빌드 결과 (798쪽 정적 HTML · 405장 og:image)
├─ index.html            홈 — 헤드라인 3 · KPI 6칸 · 분야별 60개 업종 목차 · 검증 상태 읽는 법
├─ c/<업종키>/           업종 검증 페이지 60쪽   q/<질문슬러그>/  질문 60쪽
├─ e/<업체슬러그>/       업체 검증 카드 674쪽     about/ 검증 규칙 · runs/ 측정 주
├─ assets/{app.css, app.js, search-index.json, fonts/*.ttf}  og/*.png(405장)  404.html · robots.txt · sitemap.xml · next-edition.ics
├─ data/fetch_status.json  자료 갱신 상태(JS가 읽는 공개용 — 로딩·느린 응답·실패 안내)
├─ README.md              이 README 사본
data/                    GenRank API v2 응답 원본 캐시
├─ results/              업종별 결과 60개 (원문 답변 · cells_4w · citations · entities)
├─ questions/            질문 메타 14개(질문 목록 응답이 있던 업종만; 나머지는 results 의 question 사용)
├─ history_*.json        6주 history 10개 업종
└─ categories.json · regions.json · models_regional.json · runs_regional.json
scripts/
├─ gr_fetch.py           genrank_fetch.py 를 부르는 진입점 (예전 명령 호환)
├─ build_v2.py           data/ → docs/ 정적 생성 (API 호출 없음)
├─ subset_fonts.py       쓰인 글자만 남기는 글꼴 서브셋 (14.6MB → 0.9MB)
├─ qa_v2.py              헤드리스 Chromium 로 1280/390 가로 넘침·콘솔 오류 검사 + v2 스크린샷
├─ qa_v3.py              v3 검증 — 60개 GenRank 업종 링크·검색·로딩/느린 응답/실패 안내·360/390/414 넘침·터치 44px·깨진 링크 0·API 키 문자열 0 (+ v3 스크린샷)
├─ record_v2.py          시연 영상용 1920×1080 데스크톱 프레임 기록 (Playwright · CDP)
└─ compose_v2.py         시연 영상 합성(자막 ASS · 나레이션 · 인트로/엔드 카드 · ffmpeg)
fonts/                   원본 글꼴(OFL 1.1): IBM Plex Sans KR 4종 · Nanum Myeongjo ExtraBold
```

- 정적 생성: **화면 내용이 첫 HTML에 들어 있음**. `app.js`는 업종 페이지의 상태 필터(전체/종료 의심/변동 주의/예약제/안심), 첫 화면 검색(업종 필터 + 업체 색인), 자료 상태·색인 로딩 안내를 담당 — JS 없이도 목록·근거·GenRank.com 링크가 읽힘.
- 페이지마다 title · meta description · og:image(1200×630) · canonical, `sitemap.xml`, `robots.txt` 허용(404만 noindex).
- 업종·질문·업체마다 따로 열리는 주소: `/c/{key}/`, `/q/{slug}/`, `/e/{slug}/`.
- 데이터 옆에 측정 주(`2026-12-20 측정 (2026-52주)`, 4주 창 `2026-11-29~12-20`)와 GenRank.com 원문 페이지 링크.

## 쓴 GenRank.com API v2 경로

| 경로 | 쓰임 |
|---|---|
| `GET /regions?language=ko` | 부천시(`gg-bucheon`) 65개 업종 목록·공개 여부 |
| `GET /categories?language=ko` | 업종 key → 한국어 이름 (62 key 사용) |
| `GET /categories/{key}/questions?language=ko&region_id=gg-bucheon` | 질문 메타(검색 점수·공개 게이트·측정 주) — 먼저 수집한 14개 업종 |
| `GET /questions/results?slugs=…&language=ko&region_id=gg-bucheon` | 업종별 이번 주 원문 답변 · `cells_4w`(4주 호명) · 인용 출처 · 업체 목록 (60개 업종) |
| `GET /questions/{slug}/history?language=ko&region_id=gg-bucheon&weeks=6` | 주별 호명 추이 (10개 업종) |
| `GET /models?language=ko&scope=regional` · `GET /runs?language=ko&scope=regional&weeks=4` | 활성 AI 6곳 가중 패널 · 최신 판 상태 |

모든 호출은 GET · `language=ko` · 서버(빌드 전 수집 스크립트)에서만. **일일 한도(기본 100회/일) 안에서만 수집**했고, 키는 환경변수로만 읽습니다.

## 실행 방법

```bash
# 1. 화면 보기 (빌드 결과를 그대로)
python3 -m http.server 8000 -d docs      # → http://localhost:8000/

# 2. 다시 빌드 (API 호출 없음, data/ 캐시만 사용)
pip install pillow                            # og:image 생성용
python3 scripts/build_v2.py                   # APP_DIR=docs 로 docs/ 에 바로 쓸 수 있음
python3 scripts/subset_fonts.py               # 글꼴 서브셋

# 3. 화면 검사 + 스크린샷 (헤드리스 Chromium/Playwright 필요)
python3 scripts/qa_v2.py                      # 1280·390 가로 넘침 0 · 콘솔 오류 0 확인 → out/v2_스크린샷/
python3 scripts/qa_v3.py                      # v3: 첫 HTML GenRank 업종 링크 60 · 검색 · 로딩/지연/실패 안내 · 360/390/414 넘침 0 · 터치 44px · 깨진 링크 0 · API 키 문자열 0 → out/v3_스크린샷/

# 4. GenRank.com API v2 호출·주간 갱신 — 환경변수 GENRANK_API_KEY 필요 (키는 환경변수로만)
python3 genrank_fetch.py status                # /runs 로 새 판·남은 한도 확인
python3 genrank_fetch.py update                # 새 판이면 60개 업종 다시 받기 → data/ 갱신 → build_v2.py 재빌드
python3 genrank_fetch.py results <slug…>       # 특정 업종만 다시 받기
```

## 검증 규칙 (요약 — 화면 `검증 규칙` 참고)

- **4주 호명 수**: `cells_4w`(2026-11-29~12-20)에서 활성 AI 6곳 `mentions` 합(6곳×4주=24칸). GenRank.com 공식 순위 가중 점수와 다른 숫자.
- **합의 미터 N/6**: 4주 동안 이 이름을 한 번이라도 댄 AI 수. 6/6 만장일치 · 4~5 다수 합의 · 3 이하 의견 분열.
- **상태 배지 4종**(AI 답변 원문에서 업체 이름과 같은 문장·문단에 나온 표현만):
  `종료 의심` — 운영 종료·폐장·폐업·폐점·운영 중단·문을 닫·철거 예정·이전 예정 / `변동 주의` — 동절기 휴무·겨울 휴무·시즌별·임시 휴관·공사 중·확장 공사·리모델링 예정·운영시간 변경 / `예약제` — 예약제·예약 필수·사전 예약·100% 예약·당일 예약 / `안심` — 위 문장이 발견되지 않은 곳(영업 보증 아님).
- 규칙은 정규식 기반이라 AI가 다른 이름으로 쓰거나 여러 업체를 한 문장에 나열하면 빠질 수 있습니다. 그래서 판정이 아니라 **인용한 원문 문장**을 먼저 보여 줍니다.
- 화면의 배지·합의 미터는 GenRank.com 공식 지표가 아닙니다.

## 정직하게 밝히는 한계

- 4주 호명 수(24칸)는 GenRank.com 공개 순위 점수(가중합)와 다른 숫자이며, 공식 순위는 업종 페이지의 GenRank.com 링크로 보냅니다.
- GenRank.com 공개 게이트 `models_agreeing` 은 질문 목록 응답에만 있고 14개 업종에서만 받아 둔 값이라, 합의 수치는 60개 업종 모두 같은 규칙(cells_4w에서 이 이름을 댄 AI 수)으로 계산했습니다.
- 부천시 측정 65개 업종 중 비공개 5개(식당 계열)는 GenRank.com 공개 지수에도 없어 제외했습니다.
- 6주 history 는 API가 업종당 상위 10곳만 돌려주므로 10개 업종에만 있습니다.

## 공모전 ‘이미 많이 나온 형식’ 회피

| 공식 금지 예시 | 이 작품 |
|---|---|
| 브랜드 이름을 넣어 언급률·인용 출처를 점검하는 리포트 | 브랜드 입력 칸 없음. 업종 목차 → 검증 목록. **원문 문장 인용**이 중심 |
| 순위를 표·차트·지도·대시보드로 다시 보여 주기 | 공식 점수 순위를 그리지 않음. “가기 전에 무엇을 확인해야 하는지”의 상태 배지·합의 미터·체크리스트 |
| AI 서비스마다 추천이 같은지 다른지 견주는 화면 | AI별 비교 화면 없음. 합의 미터는 “이 이름을 몇 곳이 댔는지”라는 **근거의 두께** 표시이며, 핵심은 폐업·변동 위험 탐지 |
| API 위에 붙인 챗봇·검색창 | 챗봇 없음. 첫 화면의 ‘업종·업체 찾기’는 60개 업종 목록과 업체 이름 색인(3,030곳)을 거르는 **찾기(필터)**일 뿐이고, 화면 내용은 정적 HTML 798쪽에 그대로 들어 있음(JS 없이도 목록·GenRank.com 링크가 보임) |

## 쓴 AI 도구와 범위

- **Anthropic Claude (AI 코딩 어시스턴트)**: 데이터 수집·분석, 파이썬 빌드 스크립트(`build_v2.py` 등), HTML/CSS/JS 템플릿, 검증·녹화·합성 스크립트, 문서 초안.
- **사람이 정한 것**: 작품 이름, 검증 축(위험 탐지·합의 강도·체크리스트), 상태 4종 규칙, 분야 5개 분류, 전화 질문 3개, 문구·톤, 제출 여부.
- **나레이션**: AI 음성 합성(TTS, ko-kr-podcaster-9). 화면 캡처는 헤드리스 Chromium(Playwright), 편집은 ffmpeg.
- **오픈소스·무료**: 파이썬 표준 라이브러리, Pillow, Playwright, ffmpeg, 글꼴 IBM Plex Sans KR · Nanum Myeongjo(SIL OFL 1.1, 서브셋해 동봉).
- **안 쓴 것**: 이미지 생성 AI 0건, 음원·음악 생성 0건, 유료 API·카드 결제 0건(총지출 0원), 다른 사이트 데이터 수집 0건.

## 라이선스·출처

- 데이터 출처: **GenRank.com** (https://www.genrank.com) · API v2. 응답을 제품에 쓸 수 있도록 허용된 조건에서 조건 판정·근거 인용만 하고, 지수 전체를 재배포하지 않으며 데이터마다 GenRank.com 페이지로 링크합니다.
- 글꼴: IBM Plex Sans KR · Nanum Myeongjo — SIL Open Font License 1.1 (`fonts/OFL-IBMPlexSansKR.txt`).
- 이 앱은 GenRank.com 주최사와 별개입니다. AI 추천은 품질·판매 순위가 아닙니다. 방문 전에 전화로 확인하세요.
