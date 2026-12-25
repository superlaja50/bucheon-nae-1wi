# 부천 내 순위 — AI가 1위라고 한 곳, 내가 갈 수 있는 곳인가

> **배포 주소: https://superlaja50.github.io/bucheon-nae-1wi/**
> GenRank.com **개발 트랙**(API로 앱·서비스 만들기) 2027 출품작 · 정적 사이트(0원 · 서버 없음)

<img src="docs/og/home.png" alt="부천 내 순위 공유 그림" width="720">

GenRank.com API v2의 **부천 지역 지수**(2026-52주 · 2026-12-20 측정, 4주 창 11-29~12-20)에서
AI 6곳(네이버 AI 브리핑 · GPT · 클로드 · 구글 AI · 제미나이 · 네이버 AI탭)의 답변 문장·4주 호명 수·인용 출처를 가져와,
**내 조건(성인 남 · 성인 여 · 아이 초등 · 아이 유아)에 맞춰 ‘나의 1위’를 다시 세우고**,
판정 근거가 된 AI 문장과 전화로 확인할 것을 보여 줍니다.

- **데이터 출처: GenRank.com** (https://www.genrank.com) — 화면 곳곳에 `출처: GenRank.com` 표기, 데이터마다 GenRank.com 원문 페이지 링크
- 서버 없음 · 데이터베이스 없음 · 유료 API 없음 · **API 키는 저장소·화면 어디에도 없음** (빌드 스크립트가 환경변수 `GENRANK_API_KEY`로만 읽음)
- 이 앱은 GenRank.com 주최사와 별개이며, GenRank.com이 추천 업체를 보증하지 않습니다.

## 무엇을 하나

| 기능 | 내용 |
|---|---|
| 나의 1위 | 업종별 AI 4주 호명 순에서 내 프로필에 ‘해당 없음’인 곳을 빼고 첫 번째를 보여 줌 |
| 판정 3종 | `해당 없음`(여성 전용 · 남성 전용 · 어린이 소아과) / `확인 필요`(AI가 휴무·종료를 말함) / `후보` |
| 근거 문장 | 조건(여성 전용, 야간, 일요일, 토요일, 주차, 예약, 셔틀, 체험, 성인반, 휴무…)마다 해당 AI 답변의 **원문 문장** 인용 |
| 6점 호명표 | AI 6곳(브리핑·G·클·구·제·탭)이 지난 4주(6곳×4주=24칸) 동안 이 이름을 몇 번 댔는지 점으로 표시 |
| 전화로 물어볼 것 | 업종별 확인 질문 3개 |
| 인용 출처 | 이 질문의 AI 답변이 인용한 도메인과 종류(디렉터리·블로그·포털…) |
| 측정 주 | 데이터 옆에 `2026-12-20 측정 (2026-52주)`, `4주 11-29~12-20`, 다음 판(.ics) |

다루는 업종 14개(부천 지역 지수 65개 중): 헬스장 · PT 스튜디오 · 요가 및 필라테스 스튜디오 · 태권도장 및 무술 도장 · 소아과 · 치과 · 정형외과 · 한의원 · 미술학원 · 수학학원 · 영어학원 · 미용실 · 카페 및 베이커리 · 캠핑장 및 글램핑.

### 시연에서 보이는 것 (시연 영상 68초, 유튜브 공개 예정)

1. 홈 — “AI가 1위라고 한 곳, 내가 갈 수 있는 곳인가.”
2. **성인 남 → 헬스장**: 상위 8곳 중 여성 전용 3곳(휘트니스피플 우먼 신중동·부천역·상동역)이 ‘해당 없음’으로 빠지고 **스탠다드 피트니스 부천상동점**이 나의 1위
3. **소아과**: 성인 남은 “갈 수 있는 곳이 없습니다” → `아이 · 초등`을 누르면 그 자리에서 **부천서울어린이병원**(4주 16/24, 6곳이 말함)
4. **캠핑장**: 4주 7번 호명된 **야인시대 캠핑장**에 ‘확인 필요’ — 제미나이 “부지 활용 변경… 현재는 운영이 종료되었습니다”
5. **전화로 물어볼 것 3개** + **출처: GenRank.com**

## 저장소 구성

```
docs/                    ← GitHub Pages 로 배포되는 빌드 결과 (196쪽 정적 HTML)
├─ index.html            홈 — 프로필 4칩 · 업종별 나의 1위 · 이번 주 부천에서 찾은 것 5개
├─ c/<업종키>/           판정표 14쪽      q/<질문슬러그>/  질문 14쪽
├─ e/<업체슬러그>/       업체 164쪽       about/  계산 방법 · runs/  측정 주
├─ assets/{app.css, app.js, fonts/*.ttf}  data/bucheon.json  og/*.png(195장)  404.html · robots.txt · sitemap.xml
data/                    GenRank API v2 응답 원본 캐시 (14개 업종: questions/ · results/ · regions.json · models_· runs_)
scripts/
├─ gr_fetch.py           GenRank API v2 → data/  (키: 환경변수 GENRANK_API_KEY)
├─ build.py              data/ → docs/ 정적 생성 (API 호출 없음)
├─ subset_fonts.py       쓰인 글자만 남기는 글꼴 서브셋 (14.6MB → 0.9MB)
├─ qa_shots.py           헤드리스 Chromium 로 화면·링크·가로 넘침 검사 + 스크린샷
├─ record_demo.py        시연 영상용 폰 화면(390×844·2배) 프레임 기록
└─ compose_video.py      시연 영상 합성(자막 ASS · 나레이션 · 카드 · ffmpeg)
fonts/                   원본 글꼴(OFL 1.1): IBM Plex Sans KR 4종 · Nanum Myeongjo ExtraBold
```

- 정적 생성: **화면 내용이 첫 HTML에 들어 있음**. `app.js`는 프로필 전환·나의 1위 다시 세우기만 담당(JS 없이도 판정표·근거가 읽힘).
- 페이지마다 title · meta description · og:image(1200×630) · canonical, `sitemap.xml`, `robots.txt` 허용(404만 noindex).
- 브랜드·카테고리·질문마다 따로 열리는 주소: `/c/{key}/`, `/q/{slug}/`, `/e/{slug}/`.

## 실행

```bash
# 1) 이미 만든 화면 보기 (빌드 불필요)
cd docs && python3 -m http.server 8765     # → http://127.0.0.1:8765/index.html

# 2) data/ 를 docs/ 로 다시 만들기 (API 호출 없음)
APP_DIR=docs SITE_URL=https://superlaja50.github.io/bucheon-nae-1wi python3 scripts/build.py
APP_DIR=docs python3 scripts/subset_fonts.py

# 3) 자료부터 새로 받기 (API 호출 발생 · 키는 환경변수로만)
export GENRANK_API_KEY=grk_…               # 값을 파일·저장소에 쓰지 마세요
python3 scripts/gr_fetch.py questions services-fitness-gyms services-health-pediatrics …
python3 scripts/gr_fetch.py results services-fitness-gyms--gg-bucheon …
APP_DIR=docs python3 scripts/build.py && APP_DIR=docs python3 scripts/subset_fonts.py

# 4) 로컬 검증(헤드리스 Chromium·Playwright)
APP_DIR=docs python3 scripts/qa_shots.py

# 5) 시연 영상 다시 만들기 (record_demo.py → 나레이션 mp3 5개 → compose_video.py)
python3 scripts/record_demo.py video_work && python3 scripts/compose_video.py video_work
```

- 파이썬 표준 라이브러리 + (빌드) Pillow + (검증·녹화) playwright + (영상) ffmpeg 만 사용. Node·번들러·프레임워크 없음.
- Playwright Chromium 은 이 작업 환경에서 `LD_LIBRARY_PATH=/workspace/tmp/sysroot/usr/lib/x86_64-linux-gnu:/workspace/tmp/sysroot/lib/x86_64-linux-gnu` 로 실행합니다(`qa_shots.py`·`record_demo.py` 에 포함).

## 쓴 GenRank.com API v2 경로 (`https://www.genrank.com/api/v2`, 전부 GET, `Authorization: Bearer grk_…`, `language=ko`)

| 경로 | 쓰는 곳 |
|---|---|
| `GET /regions?language=ko` | 부천시(`gg-bucheon`) 지역과 측정 중인 65개 (업종, 지역) 쌍 |
| `GET /categories/{key}/questions?language=ko&region_id=gg-bucheon` | 지역 질문 문장, 검색 점수(`rank.score`), 신호, 공개 게이트(`gate.published/entities/models_agreeing/weeks`) |
| `GET /questions/{slug}/results?language=ko&region_id=gg-bucheon` | 이번 주 AI 6곳 원문 답변(`responses[].response_text`), 답변별 업체 순서(`entities`), 인용 출처(`citations`), 4주 집계(`cells_4w`) |
| `GET /models?language=ko&scope=regional` | 활성 AI 6곳·가중치(0.33/0.18/0.13/0.13/0.12/0.11) |
| `GET /runs?language=ko&scope=regional&weeks=4` | 최신 판 상태(2026-12-20 regional completed, 3,611문항) |
| `GET /entities/{id}/overview?language=ko&region_id=gg-bucheon` | (확인용 1회) 업체 설명·지역 순위 |
| `GET /questions/{slug}/history?language=ko&region_id=gg-bucheon&weeks=6` | (확인용) 주별·모델별 언급·순위 — 확장용 |

- 응답은 `data/` 에 파일로 저장해 두고 빌드는 그 저장본만 읽습니다. 새 주 판(`/runs`의 `completed`)이 나오면 위 3)을 다시 돌립니다(주 1회).
- API 키는 브라우저에서 쓸 수 없게(CORS 없음) 되어 있고, 이 앱은 **정적 생성 시점**에만 키를 씁니다. 저장소·화면·JSON에 키가 없습니다.
- 2026-12-25 현재 이 키로 받은 범위: 부천 14개 업종의 질문 목록 + 질문별 결과(원문 답변·4주 집계). 지수 전체 재배포 없음 — 조건 판정과 근거 인용만 하고, 공식 순위는 GenRank.com 페이지로 보냅니다.

## 계산 규칙 (요약 — 화면 `/about/`에 그대로 적음)

1. **4주 호명 수**: `cells_4w`(2026-11-29~2026-12-20)에서 활성 AI 6곳의 `mentions` 합. 6곳×4주=24칸. **GenRank.com 공개 순위의 가중 점수와 다른 숫자입니다.**
2. **줄 세우기**: 4주 호명 수 ↓, 평균 순위 ↑, 말한 AI 수 ↓, 이름 순.
3. **해당 없음 — 여성 전용**: 이름에 ‘우먼’ 또는 답변 문장에 ‘여성 전용 헬스장·여성 회원만 이용·여성 전문·여성 전용 센터’ 등이 그 업체 이름과 함께. (성인 남 프로필에서 뺌. ‘여성 전용 레이디존’ 같은 구역은 제외)
4. **해당 없음 — 남성 전용**: 답변 문장 근거가 있을 때 성인 여 프로필에서 뺌.
5. **해당 없음 — 어린이 소아과**: 소아과 업종은 성인 프로필에서 뺌.
6. **확인 필요 — 휴무·종료**: 답변 문장에 ‘운영 종료·동절기 휴무’ 등.
7. **근거 문장**: 답변 원문을 문단(업체 단위 덩어리)→문장으로 나눠, 그 문장에 업체 이름(+끝말을 뗀 유일한 변형)과 조건 표현이 함께 있는 문장만. 목록 나열 문장·일반 안내 문장은 제외. **규칙 기반 추출이며 GenRank.com 공식 지표가 아닙니다.**
8. 프로필 선택은 브라우저 localStorage(`bucheon-1wi-profile`)에만 저장(서버 없음).

## 정직하게 밝히는 한계

- 4주 호명 수(24칸)는 **GenRank.com 공개 순위 점수(가중합)와 다른 숫자**입니다. 화면 곳곳에 명시하고 공식 순위는 GenRank 링크로 보냅니다.
- 조건 추출은 **규칙 기반**입니다. AI가 다른 이름으로 적었거나 목록을 나열한 문장은 빠질 수 있어, 문장 원문을 함께 보여 주고 `/about/`에 규칙을 그대로 적습니다. 빠진 경우 “확인된 조건 문장이 없습니다 — 조건이 없다는 뜻은 아닙니다”로 표시합니다.
- 14개 업종만 다룹니다(부천 65개 중). 나머지는 같은 파이프라인으로 추가할 수 있습니다.

## 쓴 AI 도구와 범위

- 코드·화면·문서: **Anthropic Claude** (AI 코딩 어시스턴트) — 데이터 확인, 파이썬 빌드 스크립트·HTML/CSS/JS·문서 초안 작성. 사람이 정한 것: 작품 이름·규칙(무엇을 ‘해당 없음’으로 볼지)·수록 업종·문구.
- 나레이션 음성: **AI 음성 합성(TTS)** 한국어 남성 음성 — 시연 영상 나레이션 5문장. 화면 캡처·편집은 Playwright·ffmpeg 스크립트.
- 외부 라이브러리: 파이썬 표준 라이브러리, Pillow(빌드), Playwright(검증·녹화), ffmpeg(영상) — 모두 무료·오픈소스.
- 글꼴: IBM Plex Sans KR · Nanum Myeongjo (SIL Open Font License 1.1) — 서브셋해 동봉.
- 이미지 생성 AI·음원 생성: 0건. 아이콘: 따로 그린 이미지 없음(글자와 선).
- 데이터: **GenRank.com API v2**만. 다른 사이트 데이터 수집 없음(공개 페이지 자동 수집 0건).

## 라이선스·이용 조건 메모

- GenRank.com API 이용 조건: 제품·서비스에 쓰고 보관 가능, **출처를 GenRank.com으로 밝히고 해당 GenRank.com 페이지로 링크**, 지수를 그대로 옮긴 또 하나의 순위 사이트·데이터 상품·재판매 금지. → 이 앱은 공식 순위를 재배포하지 않고, 조건 판정이라는 다른 일을 하며, 데이터마다 GenRank.com 링크를 답니다.
- 글꼴은 OFL 1.1, 코드는 출품용으로 작성.
