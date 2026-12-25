#!/usr/bin/env python3
"""app/assets/fonts/*.ttf 를 사이트에 실제로 쓰인 글자만 남기도록 서브셋한다 (OFL 글꼴 원본은 그대로)."""
import pathlib, subprocess, sys, tempfile, os
ROOT = pathlib.Path(__file__).resolve().parent.parent
APP = pathlib.Path(os.environ.get("APP_DIR", str(ROOT / "app")))
chars = set(" 0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,:;·…—–-()[]{}<>\"'“”‘’%/\\+~=*?!@#&$^_|")
for f in list(APP.rglob("*.html")) + [p for p in (APP/"assets"/"app.js", APP/"data"/"bucheon.json") if p.exists()]:
    chars |= set(f.read_text(encoding="utf-8"))
txt = "".join(sorted(chars))
with tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8") as t:
    t.write(txt); tf = t.name
for fp in sorted((APP/"assets"/"fonts").glob("*.ttf")):
    before = fp.stat().st_size
    out = fp.with_suffix(".sub.ttf")
    subprocess.run([sys.executable, "-m", "fontTools.subset", str(fp), f"--text-file={tf}", f"--output-file={out}", "--layout-features=*", "--no-hinting", "--drop-tables+=DSIG"], check=True, stdout=subprocess.DEVNULL)
    out.replace(fp)
    print(fp.name, round(before/1e6,2), "→", round(fp.stat().st_size/1e6,2), "MB")
os.unlink(tf)
