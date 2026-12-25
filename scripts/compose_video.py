#!/usr/bin/env python3
"""「부천 내 순위」 시연 영상 합성 — 카드·자막(ASS)·나레이션·폰 프레임을 ffmpeg 로 합쳐 MP4 로 만든다.

입력: [작업폴더]/segments.json·timeline.json·frames/*.jpg (record_demo.py 산출),
      [작업폴더]/audio/s1..s5.mp3 (speech 명령으로 만든 한국어 나레이션)
출력: out/부천내순위_시연영상.mp4, out/부천내순위_시연영상_경량.mp4, out/스틸/*.png
사용:  python3 scripts/compose_video.py [작업폴더]
"""
import json, os, pathlib, subprocess, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
WORK = pathlib.Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "video_work"
OUT = ROOT / "out"
AUDIO = WORK / "audio"
INTRO_DUR = 2.2
END_DUR = 3.6
W, H = 1080, 1920

# 화면 팔레트(사이트와 같음)
PAPER = (0xf2, 0xed, 0xe1); SHEET = (0xfa, 0xf6, 0xec); INK = (0x1b, 0x1a, 0x17)
INK2 = (0x57, 0x52, 0x4a); INK3 = (0x7c, 0x76, 0x6a); LINE = (0xc8, 0xbf, 0xad)
SEAL = (0xae, 0x37, 0x2b); PASS = (0x2e, 0x5a, 0x43)

from PIL import Image, ImageDraw, ImageFont

APP_FONTS = ROOT / "app" / "assets" / "fonts"
_serif = ROOT / "fonts" / "NanumMyeongjo-ExtraBold.ttf"
F_SERIF = str(_serif if _serif.exists() else APP_FONTS / "NanumMyeongjo-ExtraBold.ttf")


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


def make_cards():
    # ── 배경 캔버스(폰 프레임 + 브랜드) ──────────────────────
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    d.text((56, 36), "부천 내 순위", font=font(F_SERIF, 68), fill=INK)
    d.rectangle([56, 134, W - 56, 137], fill=INK)
    # 폰 프레임
    d.rectangle([184, 144, 896, 1670], fill=SHEET, outline=INK, width=3)
    im.save(WORK / "canvas.png")

    # ── 인트로 카드 ──────────────────────────────────────────
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 14], fill=INK); d.rectangle([0, H - 14, W, H], fill=INK)
    d.text((W // 2, 560), "GenRank.com 개발 트랙 2027 · 시연 영상", font=font(F_SB, 40), fill=INK2, anchor="mm")
    d.text((W // 2, 690), "부천 내 순위", font=font(F_SERIF, 158), fill=INK, anchor="mm")
    d.rectangle([300, 800, W - 300, 803], fill=INK)
    d.text((W // 2, 876), "AI가 1위라고 한 곳, 내가 갈 수 있는 곳인가.", font=font(F_SB, 48), fill=INK, anchor="mm")
    d.text((W // 2, 960), "GenRank.com API v2 · 부천 지역 지수 2026-52주 · AI 6곳", font=font(F_R, 34), fill=INK2, anchor="mm")
    d.text((W // 2, 1660), "데이터 출처: GenRank.com", font=font(F_B, 44), fill=INK, anchor="mm")
    d.text((W // 2, 1720), "https://www.genrank.com", font=font(F_R, 32), fill=INK2, anchor="mm")
    im.save(WORK / "intro.png")

    # ── 엔드 카드 ────────────────────────────────────────────
    im = Image.new("RGB", (W, H), PAPER); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 14], fill=INK); d.rectangle([0, H - 14, W, H], fill=INK)
    d.text((W // 2, 480), "부천 내 순위", font=font(F_SERIF, 140), fill=INK, anchor="mm")
    d.text((W // 2, 600), "AI가 1위라고 한 곳, 내가 갈 수 있는 곳인가.", font=font(F_SB, 44), fill=INK2, anchor="mm")
    d.rectangle([90, 720, W - 90, 900], fill=SHEET, outline=INK, width=3)
    d.text((W // 2, 772), "지금 열어 보기", font=font(F_M, 32), fill=INK2, anchor="mm")
    d.text((W // 2, 838), "superlaja50.github.io/bucheon-nae-1wi", font=font(F_B, 46), fill=INK, anchor="mm")
    d.text((W // 2, 960), "GitHub · superlaja50/bucheon-nae-1wi", font=font(F_R, 34), fill=INK2, anchor="mm")
    d.rectangle([200, 1040, W - 200, 1043], fill=LINE)
    d.text((W // 2, 1110), "데이터 출처: GenRank.com (API v2 · 2026-52주)", font=font(F_B, 42), fill=INK, anchor="mm")
    d.text((W // 2, 1176), "부천 지역 지수 14개 업종 · 196쪽 정적 생성 · 0원", font=font(F_R, 34), fill=INK2, anchor="mm")
    d.text((W // 2, 1280), "AI 6곳(네이버 AI 브리핑 · GPT · 클로드 · 구글 AI · 제미나이 · 네이버 AI탭)의", font=font(F_R, 28), fill=INK3, anchor="mm")
    d.text((W // 2, 1322), "답변 문장과 4주 호명(6곳×4주=24칸)을 내 조건으로 다시 세웁니다.", font=font(F_R, 28), fill=INK3, anchor="mm")
    d.text((W // 2, 1770), "이 앱은 GenRank.com 주최사와 별개이며, GenRank.com이 추천 업체를 보증하지 않습니다.", font=font(F_R, 24), fill=INK3, anchor="mm")
    im.save(WORK / "endcard.png")


# 나레이션 대본(문장 단위 자막) — audio/s1..s5.mp3 와 같은 말
CHUNKS = {
    "s1": ["AI가 1위라고 한 곳,", "내가 갈 수 있는 곳인가.", "부천에서 AI 여섯 곳이", "추천한 업체를,", "내 조건으로 다시 세어 봅니다."],
    "s2": ["성인 남으로 헬스장을 열면,", "여성 전용 세 곳이", "해당 없음으로 빠지고,", "스탠다드 피트니스 부천상동점이", "나의 1위로 남습니다.", "빠진 이유와 근거 문장도", "그대로 보여 줍니다."],
    "s3": ["소아과는 성인 남에게는", "갈 수 있는 곳이 없습니다.", "아이 초등으로 바꾸면,", "그 자리에서", "부천서울어린이병원이", "1위로 나타납니다."],
    "s4": ["캠핑장에서는 AI가", "일곱 번이나 부른", "야인시대 캠핑장에", "확인 필요 표시가 붙습니다.", "제미나이가 운영이", "종료됐다고 답했기 때문입니다."],
    "s5": ["가기 전에 전화로 물어볼", "세 가지도 업종마다 알려 줍니다.", "데이터 출처는 GenRank.com.", "부천 내 순위."],
}

# 장 시작(녹화 시각) + 나레이션 시작 지연 + 상단 라벨
CHAPTERS = [
    ("s1", 0.45, "① 홈 — AI가 1위라고 한 곳"),
    ("s2", 0.55, "② 헬스장 · 성인 남"),
    ("s3", 0.55, "③ 소아과 · 아이 · 초등"),
    ("s4", 0.45, "④ 캠핑장 · 확인 필요"),
    ("s5", 0.40, "⑤ 전화 질문 3개 · 출처"),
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
    lines = []
    lines.append("[Script Info]")
    lines.append("ScriptType: v4.00+")
    lines.append(f"PlayResX: {W}")
    lines.append(f"PlayResY: {H}")
    lines.append("WrapStyle: 2")
    lines.append("ScaledBorderAndShadow: yes")
    lines.append("")
    lines.append("[V4+ Styles]")
    lines.append("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding")
    # 자막: 종이색 상자(BorderStyle 3) + 먹색 글씨
    lines.append(f"Style: Sub,IBM Plex Sans KR,46,{ass_colour(INK)},{ass_colour(INK)},{ass_colour(PAPER)},{ass_colour(PAPER)},-1,0,0,0,100,100,0,0,3,16,0,2,70,70,58,1")
    lines.append(f"Style: Label,IBM Plex Sans KR,34,{ass_colour(INK2)},{ass_colour(INK2)},{ass_colour(PAPER)},{ass_colour(PAPER)},-1,0,0,0,100,100,0,0,1,0,0,9,56,56,48,1")
    lines.append("")
    lines.append("[Events]")
    lines.append("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")

    # 자막
    for key, delay, _ in CHAPTERS:
        mp3 = AUDIO / f"{key}.mp3"
        d = probe_dur(mp3)
        start = INTRO_DUR + ev_map[key] + delay
        chunks = CHUNKS[key]
        weights = [max(1, len(c.replace(" ", ""))) for c in chunks]
        tot = sum(weights)
        t = start
        for c, w in zip(chunks, weights):
            dur = d * w / tot
            lines.append(f"Dialogue: 1,{ts(t)},{ts(t + dur)},Sub,,0,0,0,,{c}")
            t += dur

    # 장 라벨(상단 오른쪽)
    keys = [c[0] for c in CHAPTERS]
    for i, (key, delay, label) in enumerate(CHAPTERS):
        st = INTRO_DUR + ev_map[key] - 0.05
        en = INTRO_DUR + (ev_map[keys[i + 1]] - 0.05 if i + 1 < len(keys) else rec_dur)
        lines.append(f"Dialogue: 2,{ts(max(st, 0.05))},{ts(en)},Label,,0,0,0,,{label.replace(' ', '\\h')}")
    # 엔드 카드 라벨
    endlabel = "GenRank.com API v2 · 2026-52주".replace(" ", "\\h")
    lines.append(f"Dialogue: 2,{ts(INTRO_DUR + rec_dur)},{ts(INTRO_DUR + rec_dur + END_DUR)},Label,,0,0,0,,{endlabel}")
    (WORK / "subs.ass").write_text("\n".join(lines) + "\n", encoding="utf-8")


def make_rec_video(segs):
    # 세그먼트 표시 시간 → 30fps 프레임 수로 바꿔 병목 없는 CFR 목록을 만든다(시간 오차 0)
    lst = WORK / "concat.txt"
    out = ["ffconcat version 1.0"]
    n = 0
    total_frames = int(round(sum(s["dur"] for s in segs) * 30))
    seg_ends = []
    acc = 0.0
    for s in segs:
        acc += s["dur"]; seg_ends.append(acc)
    si = 0
    for k in range(total_frames):
        t = (k + 0.5) / 30.0
        while si < len(seg_ends) - 1 and t > seg_ends[si]:
            si += 1
        out.append(f"file 'frames/{segs[si]['path']}'")
    lst.write_text("\n".join(out) + "\n", encoding="utf-8")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-r", "30", "-i", str(lst),
                    "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14",
                    str(WORK / "rec.mp4")], check=True)
    return probe_dur(WORK / "rec.mp4")


def main():
    segs = json.loads((WORK / "segments.json").read_text())
    tl = json.loads((WORK / "timeline.json").read_text())
    make_cards()
    make_ass(tl["events"], tl["duration"])
    rec_dur = make_rec_video(segs)
    TOT = round(INTRO_DUR + rec_dur + END_DUR, 3)
    print("rec_dur", rec_dur, "total", TOT)

    ev = {e["name"]: e["t"] for e in tl["events"]}
    # 나레이션 입력 4..8
    inputs = ["-loop", "1", "-t", str(INTRO_DUR), "-i", str(WORK / "intro.png"),
              "-loop", "1", "-t", str(rec_dur), "-i", str(WORK / "canvas.png"),
              "-loop", "1", "-t", str(END_DUR), "-i", str(WORK / "endcard.png"),
              "-i", str(WORK / "rec.mp4")]
    adelay = []
    for i, (key, delay, _) in enumerate(CHAPTERS):
        inputs += ["-i", str(AUDIO / f"{key}.mp3")]
        ms = int(round((INTRO_DUR + ev[key] + delay) * 1000))
        adelay.append(f"[{4 + i}:a]aresample=44100,adelay={ms}:all=1[a{i + 1}]")

    fc = []
    fc.append(f"[0:v]fps=30,scale={W}:{H},setsar=1,format=yuv420p,trim=duration={INTRO_DUR},setpts=PTS-STARTPTS[v0]")
    fc.append(f"[1:v]fps=30,scale={W}:{H},setsar=1,format=yuv420p,trim=duration={rec_dur},setpts=PTS-STARTPTS[bg]")
    fc.append(f"[3:v]fps=30,scale=700:1514:flags=lanczos,setsar=1,format=yuv420p,trim=duration={rec_dur},setpts=PTS-STARTPTS[scr]")
    fc.append("[bg][scr]overlay=190:150:shortest=1,trim=duration=" + str(rec_dur) + ",setpts=PTS-STARTPTS[m0]")
    fc.append(f"[2:v]fps=30,scale={W}:{H},setsar=1,format=yuv420p,trim=duration={END_DUR},setpts=PTS-STARTPTS[v2]")
    fc += adelay
    fc.append("[a1][a2][a3][a4][a5]amix=inputs=5:normalize=0:dropout_transition=0,apad=whole_dur=" + str(TOT) + f",atrim=0:{TOT},asetpts=PTS-STARTPTS[au]")
    fc.append("[v0][m0][v2]concat=n=3:v=1:a=0,fps=30,setsar=1,format=yuv420p[cv]")
    fc.append(f"[cv]ass={WORK / 'subs.ass'}:fontsdir={ROOT / 'fonts'}[vout]")
    script = WORK / "filter.txt"
    script.write_text(";\n".join(fc), encoding="utf-8")

    OUT.mkdir(parents=True, exist_ok=True)
    main_mp4 = OUT / "부천내순위_시연영상.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", script.read_text(encoding="utf-8"),
                    "-map", "[vout]", "-map", "[au]", "-t", str(TOT),
                    "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-profile:v", "high", "-level", "4.2",
                    "-pix_fmt", "yuv420p", "-r", "30", "-g", "60",
                    "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
                    "-movflags", "+faststart", str(main_mp4)], check=True)

    lite_mp4 = OUT / "부천내순위_시연영상_경량.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(main_mp4),
                    "-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-preset", "medium", "-crf", "27",
                    "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "96k", "-ac", "2",
                    "-movflags", "+faststart", str(lite_mp4)], check=True)

    # 스틸 3장(+1) — 최종 영상에서 뽑기
    stills = OUT / "스틸"; stills.mkdir(exist_ok=True)
    marks = [("1_헬스장_성인남_나의1위", INTRO_DUR + ev["s2"] + 4.2),
             ("2_소아과_아이초등", INTRO_DUR + ev["s3_kid"] + 2.2),
             ("3_캠핑장_야인시대_확인필요", INTRO_DUR + ev["s4"] + 7.6),
             ("4_전화질문3개_출처GenRank", INTRO_DUR + ev["s5"] + 6.2)]
    for name, t in marks:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", str(main_mp4),
                        "-frames:v", "1", str(stills / f"시연스틸_{name}.png")], check=True)

    for p in [main_mp4, lite_mp4]:
        print(p.name, probe_dur(p), "s", round(p.stat().st_size / 1e6, 2), "MB")
    d = probe_dur(main_mp4)
    print("video stream:", subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                           "-show_entries", "stream=width,height,r_frame_rate,codec_name",
                                           "-of", "csv=p=0", str(main_mp4)], capture_output=True, text=True).stdout.strip())
    print("audio stream:", subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0",
                                           "-show_entries", "stream=codec_name,sample_rate,channels",
                                           "-of", "csv=p=0", str(main_mp4)], capture_output=True, text=True).stdout.strip())
    print("total", d)


if __name__ == "__main__":
    main()
