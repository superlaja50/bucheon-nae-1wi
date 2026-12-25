#!/usr/bin/env python3
"""GenRank.com API v2 호출 — 구현은 저장소 루트의 genrank_fetch.py 에 있습니다.

이 파일은 예전 명령(`python3 scripts/gr_fetch.py questions <key…>`)을 그대로 쓰기 위한 얇은 진입점입니다.
실제 HTTP 요청(`GET https://www.genrank.com/api/v2/...`, Authorization: Bearer $GENRANK_API_KEY)은
루트의 genrank_fetch.py `get()` 함수에 있습니다. 주간 갱신은 `python3 genrank_fetch.py update`.
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from genrank_fetch import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
