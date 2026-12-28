"""테스트용 가짜 ffmpeg. `ffmpeg -i`처럼 stderr에 미디어 정보를 쓴다.

정보 줄 앞에 어떤 인코딩으로도 읽을 수 없는 바이트(0xFF)를 섞는다.
Windows에서 한글 파일 이름이 든 ffmpeg 출력을 시스템 기본 인코딩(cp949)으로 읽다
실패하는 경우를, 운영체제·인코딩 설정과 상관없이 다시 만든다.
"""

import sys

sys.stderr.buffer.write(
    b"Input #0, mov,mp4,m4a,3gp,3g2,mj2, from '\xff\xfe \xed\x95\x9c\xea\xb8\x80.mp4':\n"
    b"  Duration: 00:01:05.50, start: 0.000000, bitrate: 1000 kb/s\n"
    b"At least one output file must be specified\n"
)
sys.exit(1)
