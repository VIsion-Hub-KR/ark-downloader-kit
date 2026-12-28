"""테스트용 가짜 yt-dlp. 실제 엔진 대신 정해진 출력을 낸다.

환경 변수
- FAKE_FAIL=bot|outdated : 해당 오류 문구를 stderr에 쓰고 종료 코드 1
- FAKE_SLEEP=<초>        : 진행 중간에 대기(취소 시험용). 대기 동안 <이름>.part 파일이 있다
- FAKE_INFO=<파일 이름>   : -J 출력에 쓸 fixtures 파일(기본 info_bbb.json)
"""

import json
import os
import sys
import time
from pathlib import Path

FIX = Path(__file__).resolve().parent.parent / "fixtures"
ERRORS = {
    "bot": "ERROR: [youtube] abc: Sign in to confirm you’re not a bot. Use --cookies-from-browser",
    "outdated": "ERROR: [youtube] abc: Unable to extract nsig function code",
}


def arg_after(args, flag, default=None):
    return args[args.index(flag) + 1] if flag in args else default


def progress(done, total, tmp=None):
    print("YTDL " + json.dumps({"status": "finished" if done >= total else "downloading",
                                "downloaded_bytes": done, "total_bytes": total, "eta": 1, "speed": 100.0,
                                "tmpfilename": str(tmp) if tmp else None}),
          flush=True)


def main(args):
    if "--version" in args:
        print("2026.11.23")
        return 0
    if "-J" in args:
        fail = os.environ.get("FAKE_FAIL")
        if fail:
            print(ERRORS[fail], file=sys.stderr, flush=True)
            return 1
        url = args[-1]
        default = "playlist_flat.json" if "/playlist" in url else "info_bbb.json"
        print((FIX / os.environ.get("FAKE_INFO", default)).read_text(encoding="utf-8"))
        return 0
    out_dir = Path(arg_after(args, "-P", "."))
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "args.json").write_text(json.dumps(args, ensure_ascii=False), encoding="utf-8")
    fail = os.environ.get("FAKE_FAIL")
    if fail:
        print(ERRORS[fail], file=sys.stderr, flush=True)
        return 1
    is_mp3 = "-x" in args
    final = out_dir / ("fake.mp3" if is_mp3 else "fake.mp4")
    part = final.with_name(final.name + ".part")
    for _ in range(1 if is_mp3 else 2):
        part.write_bytes(b"partial")
        progress(50, 100, part)
        sleep = float(os.environ.get("FAKE_SLEEP", "0"))
        if sleep:
            time.sleep(sleep)
        progress(100, 100)
    part.unlink(missing_ok=True)
    final.write_bytes(b"fake media")
    print("YTDONE " + json.dumps(str(final)), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
