#!/usr/bin/env python3
"""「AI 추천 검증실 · 부천」 v2 시연 영상 합성 — 1920×1080 (16:9) · 30fps · CRF 18 · 나레이션·자막·인트로·엔드카드.

입력: video_v2/segments.json·timeline.json·frames/*.jpg (record_v2.py),
      video_v2/audio/s1..s6.mp3 (speech TTS)
출력: out/v2_시연영상_1080p.mp4, out/v2_스틸/*.png
사용:  python3 scripts/compose_v2.py [작업폴더]
"""
import json, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "video_v2"
OUT = ROOT / "out"
AUDIO = WORK / "audio"
INTRO_DUR = 3.0
END_DUR = 3.6
W, H = 1920, 1080

PAPER = (0xf2, 0xed, 0xe1); SHEET = (0xfa, 0xf7, 0xee); INK = (0x18, 0x16, 0x12)
INK2 = (0x4b, 0x46, 0x3d); INK3 = (0x7a, 0x73, 0x66); LINE = (0xc4, 0xba, 0xa6)
DANGER = (0x9b, 0x23, 0x17); OK = (0x1e, 0x5a, 0x41)

from PIL import Image, ImageDraw, ImageFont

_serif = ROOT / "fonts" / "NanumMyeongjo-ExtraBold.ttf"
F_SERIF = str(_serif)


def _font_path(name):
    for c in (ROOT / "fonts" / name, pathlib.Path("/workspace/.fonts") / name):
        if c.exists():
            return str(c)
    return "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"


F_B = _font_path("IBMPlexSansKR-Bold.ttf")
F_SB = _font_path("IBMPlexSansKR-SemiBold.ttf")
F_M = _font_path("IBMPlexSansKR-Medium.ttf")
F_R = _font_path("IBMPlexSansKR-Regular.ttf")


def font(path, size):
    return ImageFont.truetype(path, size)


def probe_dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                       capture_output=True, text=True)
    return round(float(r.stdout.strip()), 3)


def make_cards(site):
    # ── 인트로 카드 ──────────────────────────────────────────
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 18], fill=INK); d.rectangle([0, H - 18, W, H], fill=INK)
    d.text((W // 2, 196), "GenRank.com 개발 트랙 2027 · 시연 영상", font=font(F_SB, 34), fill=INK2, anchor="mm")
    d.text((W // 2, 330), "AI 추천 검증실", font=font(F_SERIF, 168), fill=INK, anchor="mm")
    # 부천 칩
    bw = d.textlength("부천", font=font(F_B, 44)) + 44
    d.rectangle([W // 2 - bw / 2, 430, W // 2 + bw / 2, 500], outline=INK, width=3)
    d.text((W // 2, 464), "부천", font=font(F_B, 44), fill=INK, anchor="mm")
    d.line([460, 548, W - 460, 548], fill=INK, width=2)
    d.text((W // 2, 612), "AI가 추천한 우리 동네, 가기 전에 팩트체크.", font=font(F_SB, 52), fill=INK, anchor="mm")
    d.text((W // 2, 690), "폐업·영업 변동 위험 탐지  ·  AI 합의 강도 진단  ·  방문 전 체크리스트와 인용 출처", font=font(F_M, 34), fill=INK2, anchor="mm")
    d.text((W // 2, 822), f"부천 공개 {site['totals']['cats']}개 업종  ·  4주 호명 업체 {site['totals']['entities']:,}곳  ·  AI 답변 {site['totals']['answers']}개  ·  AI 6곳", font=font(F_M, 34), fill=INK2, anchor="mm")
    d.text((W // 2, 940), "데이터 출처: GenRank.com", font=font(F_B, 44), fill=INK, anchor="mm")
    d.text((W // 2, 994), "GenRank.com API v2 · 부천 지역 지수 2026-52주 (2026-12-20 측정)", font=font(F_R, 28), fill=INK3, anchor="mm")
    im.save(WORK / "intro.png")

    # ── 엔드 카드 ────────────────────────────────────────────
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 18], fill=INK); d.rectangle([0, H - 18, W, H], fill=INK)
    d.text((W // 2, 190), "AI 추천 검증실 · 부천", font=font(F_SERIF, 120), fill=INK, anchor="mm")
    d.text((W // 2, 290), "AI가 추천한 우리 동네, 가기 전에 팩트체크.", font=font(F_SB, 42), fill=INK2, anchor="mm")
    d.rectangle([260, 372, W - 260, 498], fill=SHEET, outline=INK, width=3)
    d.text((W // 2, 414), "지금 열어 보기", font=font(F_M, 28), fill=INK2, anchor="mm")
    d.text((W // 2, 458), "superlaja50.github.io/bucheon-nae-1wi", font=font(F_B, 48), fill=INK, anchor="mm")
    d.text((W // 2, 528), "GitHub · superlaja50/bucheon-nae-1wi", font=font(F_R, 30), fill=INK2, anchor="mm")
    d.rectangle([460, 590, W - 460, 592], fill=LINE)
    d.text((W // 2, 654), "데이터 출처: GenRank.com (API v2 · 2026-52주 · 2026-12-20 측정)", font=font(F_B, 40), fill=INK, anchor="mm")
    d.text((W // 2, 718), f"부천 공개 {site['totals']['cats']}개 업종 · 4주 호명 업체 {site['totals']['entities']:,}곳 · AI 답변 {site['totals']['answers']}개 · 정적 페이지 {site['pages']}쪽 · 0원", font=font(F_R, 32), fill=INK2, anchor="mm")
    T = site["totals"]
    d.text((W // 2, 782), f"종료 의심 {T['danger']}곳 · 변동 주의 {T['warn']}곳 · 만장일치 {T['unanim']}개 업종 · 의견 분열 {T['split']}개 업종", font=font(F_R, 30), fill=INK2, anchor="mm")
    d.text((W // 2, 878), "AI 6곳(네이버 AI 브리핑 · GPT · 클로드 · 구글 AI · 제미나이 · 네이버 AI탭)의 답변 문장과 4주 호명(6곳×4주=24칸)을 원문 그대로 검증합니다.", font=font(F_R, 26), fill=INK3, anchor="mm")
    d.text((W // 2, 918), "화면의 배지와 합의 미터는 GenRank.com 공식 지표가 아닙니다. 방문 전에 전화로 확인하세요.", font=font(F_R, 26), fill=INK3, anchor="mm")
    d.text((W // 2, 1000), "이 앱은 GenRank.com 주최사와 별개이며, GenRank.com이 추천 업체를 보증하지 않습니다.", font=font(F_R, 24), fill=INK3, anchor="mm")
    im.save(WORK / "endcard.png")


# 나레이션 대본(문장 단위 자막) — audio/s1..s6.mp3 와 같은 말
CHUNKS = {
    "s1": ["AI가 추천한 우리 동네,", "가기 전에 팩트체크.", "부천 60개 업종을 AI 여섯 곳의", "답변 원문으로 검증했습니다."],
    "s2": ["의료와 건강, 교육과 아이,", "미용과 운동, 주거와 생활,", "여가와 외식.", "생활 밀착 60개 업종입니다."],
    "s3": ["가장 강한 경고는 캠핑장입니다.", "6주 연속 불린 1위 여월농업공원 캠핑장과", "2위 야인시대 캠핑장을,", "AI 네 곳은 폐장과 운영 종료라고 말합니다."],
    "s4": ["여월농업공원 캠핑장 검증 카드.", "4주 동안 AI 네 곳이 13번 불렀고,", "클로드는 현재 폐장 상태로", "표시돼 있다고 답했습니다."],
    "s5": ["반대로 꽃집 1위 유토아시스는", "AI 두 곳만 꼽았고,", "소아과 부천서울어린이병원은", "여섯 곳 모두가 꼽았습니다."],
    "s6": ["방문 전 전화로 물어볼 세 가지와", "AI가 인용한 출처를 함께 붙였습니다.", "데이터 출처는 GenRank.com."],
}
# 장 시작(녹화 시각) + 나레이션 시작 지연 + 자막·꼬리표
CHAPTERS = [
    ("s1", 0.45, "① 홈 — 헤드라인"),
    ("s2", 0.45, "② 분야별 60개 업종"),
    ("s3", 0.45, "③ 캠핑장 · 종료 의심"),
    ("s4", 0.45, "④ 검증 카드 — 여월농업공원 캠핑장"),
    ("s5", 0.45, "⑤ 의견 분열 vs 만장일치"),
    ("s6", 0.45, "⑥ 체크리스트 · 출처"),
]


def ts(t):
    h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def ass_colour(rgb, alpha=0):
    return f"&H{alpha:02X}{rgb[2]:02X}{rgb[1]:02X}{rgb[0]:02X}"


def make_ass(ev, rec_dur):
    ev_map = {}
    for e in ev:
        ev_map.setdefault(e["name"], e["t"])
    L = []
    L.append("[Script Info]")
    L.append("ScriptType: v4.00+")
    L.append(f"PlayResX: {W}")
    L.append(f"PlayResY: {H}")
    L.append("WrapStyle: 2")
    L.append("ScaledBorderAndShadow: yes")
    L.append("")
    L.append("[V4+ Styles]")
    L.append("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding")
    L.append(f"Style: Sub,IBM Plex Sans KR,46,{ass_colour(INK)},{ass_colour(INK)},{ass_colour(PAPER)},{ass_colour(PAPER)},-1,0,0,0,100,100,0,0,3,18,0,2,120,120,54,1")
    L.append(f"Style: Tag,IBM Plex Sans KR,26,{ass_colour(SHEET)},{ass_colour(SHEET)},{ass_colour(INK)},{ass_colour(INK)},-1,0,0,0,100,100,0,0,3,10,0,3,60,44,52,1")
    L.append("")
    L.append("[Events]")
    L.append("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")
    for key, delay, _ in CHAPTERS:
        mp3 = AUDIO / f"{key}.mp3"
        dur = probe_dur(mp3)
        start = INTRO_DUR + ev_map[key] + delay
        chunks = CHUNKS[key]
        weights = [max(1, len(c.replace(" ", ""))) for c in chunks]
        tot = sum(weights)
        t = start
        for c, w in zip(chunks, weights):
            d = dur * w / tot
            L.append(f"Dialogue: 1,{ts(t)},{ts(t + d)},Sub,,0,0,0,,{c}")
            t += d
    keys = [c[0] for c in CHAPTERS]
    for i, (key, delay, label) in enumerate(CHAPTERS):
        st = INTRO_DUR + ev_map[key] - 0.02
        en = INTRO_DUR + (ev_map[keys[i + 1]] - 0.02 if i + 1 < len(keys) else rec_dur)
        L.append(f"Dialogue: 2,{ts(st)},{ts(en)},Tag,,0,0,0,,{label.replace(' ', '\\h')}")
    L.append(f"Dialogue: 2,{ts(INTRO_DUR + rec_dur)},{ts(INTRO_DUR + rec_dur + END_DUR)},Tag,,0,0,0,,{'GenRank.com\\hAPI\\hv2\\h·\\h2026-52주'}")
    (WORK / "subs.ass").write_text("\n".join(L) + "\n", encoding="utf-8")


def make_rec_video(segs, fps=30):
    lst = WORK / "concat.txt"
    out = ["ffconcat version 1.0"]
    total_frames = int(round(sum(s["dur"] for s in segs) * fps))
    seg_ends, acc = [], 0.0
    for s in segs:
        acc += s["dur"]; seg_ends.append(acc)
    si = 0
    for k in range(total_frames):
        t = (k + 0.5) / fps
        while si < len(seg_ends) - 1 and t > seg_ends[si]:
            si += 1
        out.append(f"file 'frames/{segs[si]['path']}'")
    lst.write_text("\n".join(out) + "\n", encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-r", str(fps), "-i", str(lst),
                    "-vf", f"fps={fps},scale={W}:{H}:in_range=full:out_range=tv,format=yuv420p",
                    "-color_range", "tv", "-c:v", "libx264", "-preset", "veryfast", "-crf", "12",
                    str(WORK / "rec.mp4")], check=True)
    return probe_dur(WORK / "rec.mp4")


def main():
    site = json.loads((WORK / "site.json").read_text(encoding="utf-8")) if (WORK / "site.json").exists() else {"totals": {"cats": 60, "entities": 3030, "answers": 357}, "pages": 795}
    segs = json.loads((WORK / "segments.json").read_text())
    tl = json.loads((WORK / "timeline.json").read_text())
    make_cards(site)
    make_ass(tl["events"], tl["duration"])
    rec_dur = make_rec_video(segs)
    TOT = round(INTRO_DUR + rec_dur + END_DUR, 3)
    print("rec_dur", rec_dur, "total", TOT)

    ev = {e["name"]: e["t"] for e in tl["events"]}
    inputs = ["-loop", "1", "-t", str(INTRO_DUR), "-i", str(WORK / "intro.png"),
              "-i", str(WORK / "rec.mp4"),
              "-loop", "1", "-t", str(END_DUR), "-i", str(WORK / "endcard.png")]
    adelay = []
    for i, (key, delay, _) in enumerate(CHAPTERS):
        inputs += ["-i", str(AUDIO / f"{key}.mp3")]
        ms = int(round((INTRO_DUR + ev[key] + delay) * 1000))
        adelay.append(f"[{3 + i}:a]aresample=44100,adelay={ms}:all=1[a{i + 1}]")

    fc = []
    fc.append(f"[0:v]fps=30,scale={W}:{H},setsar=1,format=yuv420p,trim=duration={INTRO_DUR},setpts=PTS-STARTPTS[v0]")
    fc.append(f"[1:v]fps=30,scale={W}:{H},setsar=1,format=yuv420p,trim=duration={rec_dur},setpts=PTS-STARTPTS[v1]")
    fc.append(f"[2:v]fps=30,scale={W}:{H},setsar=1,format=yuv420p,trim=duration={END_DUR},setpts=PTS-STARTPTS[v2]")
    fc += adelay
    fc.append("[a1][a2][a3][a4][a5][a6]amix=inputs=6:normalize=0:dropout_transition=0,apad=whole_dur=" + str(TOT) + f",atrim=0:{TOT},asetpts=PTS-STARTPTS[au]")
    fc.append("[v0][v1][v2]concat=n=3:v=1:a=0,fps=30,setsar=1,format=yuv420p[cv]")
    fc.append(f"[cv]ass={WORK / 'subs.ass'}:fontsdir={ROOT / 'fonts'}[vout]")
    script = WORK / "filter.txt"
    script.write_text(";\n".join(fc), encoding="utf-8")

    OUT.mkdir(parents=True, exist_ok=True)
    main_mp4 = OUT / "v2_시연영상_1080p.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", script.read_text(encoding="utf-8"),
                    "-map", "[vout]", "-map", "[au]", "-t", str(TOT),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high", "-level", "4.2",
                    "-pix_fmt", "yuv420p", "-color_range", "tv", "-r", "30", "-g", "60",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
                    "-movflags", "+faststart", str(main_mp4)], check=True)

    # 대표 스틸 4장 (최종 영상에서 추출)
    stills = OUT / "v2_스틸"; stills.mkdir(exist_ok=True)
    for f in stills.glob("*.png"):
        f.unlink()
    marks = [
        ("1_캠핑장_종료의심_원문인용", INTRO_DUR + ev["s3"] + 3.4),
        ("2_여월농업공원캠핑장_검증카드", INTRO_DUR + ev["s4"] + 4.6),
        ("3_꽃집_의견분열_2of6", INTRO_DUR + ev["s5"] + 2.8),
        ("4_소아과_만장일치_6of6", INTRO_DUR + ev["s5b"] + 1.2),
        ("5_출처_GenRankcom", INTRO_DUR + ev["s6"] + 5.2),
    ]
    for name, t in marks:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(main_mp4),
                        "-frames:v", "1", str(stills / f"v2_시연스틸_{name}.png")], check=True)

    print(main_mp4.name, probe_dur(main_mp4), "s", round(main_mp4.stat().st_size / 1e6, 2), "MB")
    print("video:", subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                     "stream=width,height,r_frame_rate,codec_name,pix_fmt", "-of", "csv=p=0", str(main_mp4)],
                                    capture_output=True, text=True).stdout.strip())
    print("audio:", subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                                     "stream=codec_name,sample_rate,channels", "-of", "csv=p=0", str(main_mp4)],
                                    capture_output=True, text=True).stdout.strip())


if __name__ == "__main__":
    main()
