# SPEC — Ark Downloader 설계

이 문서는 키트로 만드는 앱의 설계입니다. Codex는 단계마다 이 문서의 해당 절을 읽습니다.

- **정본 순서**: `checks/tests/`의 테스트 → 이 문서 → 단계 파일.
- 이름(모듈·함수·인수·objectName)은 테스트가 그대로 import합니다. 이름을 바꾸지 않습니다.
- 사용자에게 보이는 문구는 한국어 존댓말, 짧은 문장으로 씁니다.

## 1. 앱이 하는 일

- 유튜브 링크를 붙여 넣으면 제목·썸네일·길이·받을 수 있는 해상도를 보여 줍니다.
- 두 가지로 받습니다.
  - **편집용 영상 (MP4)**: 고른 해상도로 받습니다. 음성은 원본 AAC를 다시 압축하지 않습니다.
  - **MP3 (Plaud용)**: 음성만 MP3로 받습니다. 기본 192kbps입니다.
- 저장 폴더를 고릅니다. 기본값은 바탕화면입니다.
- 진행률을 보여 줍니다. 처음 만들 때(10번 프롬프트)는 숫자로, 12번 프롬프트부터 색 막대로 보여 줍니다. 여러 개를 동시에 받습니다(기본 3개).
- 취소·재시도, 다운로드 기록, 완료 알림이 있습니다.
- 영상 파일 여러 개를 한 번에 MP3로 바꿉니다. 처음 만들 때는 다운로드 화면의 [MP3로 변환]과 창에 끌어 놓기로, 13번 프롬프트부터 [to MP3] 탭에서 바꿉니다.
- 재생목록 링크는 영상 목록을 보여 주고 고른 영상을 받습니다.
- 1440p·2160p 영상을 편집 프로그램용 H.264로 바꿀 수 있습니다.
- "봇이 아님을 확인" 오류가 나면 로그인 상태로 다시 시도합니다.
- [엔진 업데이트] 버튼 하나로 다운로드 엔진을 최신으로 바꿉니다.
- 개수 제한, 광고, 사용 통계 전송이 없습니다.
- **만들지 않는 것**: 멤버십 영상, 자막, 구독, 브라우저 확장, Linux, 다운로드 뒤 자동화.

## 2. 기술과 고정값

- Python 3.12, uv, `PySide6==6.9.*`, `deno>=2.9,<3`, `imageio-ffmpeg>=0.8,<0.9`, `truststore>=0.10,<1`.
- 개발용(dev 그룹): `pytest>=8`, `pytest-qt>=4.4`, `pyinstaller>=6.20`.
- 패키지 이름 `ytdown`. `python -m ytdown`으로 실행합니다.
- 앱 이름과 창 제목 `Ark Downloader`. 13번 프롬프트에서 탭을 만들면 첫 번째 탭 이름은 `유튜브 다운로더`입니다. 앱 데이터 폴더 이름 `ArkDownloader`. 앱 파일 이름 `ArkDownloader`.
- 다운로드 엔진은 **yt-dlp 폴더형 배포판**입니다. 앱이 처음 실행될 때 받습니다.
  - Mac: `https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp_macos.zip`
  - Windows: `https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp_win.zip` (ARM Windows도 이 파일)
  - 앱 데이터 폴더의 `engine/ytdlp/`에 풉니다. 한 파일형은 실행마다 12초 넘게 걸려 쓰지 않습니다.
- yt-dlp를 실행할 때 항상 `--no-config --js-runtimes deno:<deno 경로> --ffmpeg-location <엔진 폴더>`를 넣습니다.
- 프로세스는 셸을 거치지 않고 인수 목록으로 실행합니다(`QProcess`, `subprocess`의 리스트 인수).
- ffprobe는 쓰지 않습니다. 영상 길이는 `ffmpeg -i`의 출력에서 읽습니다.
- 고정값
  - MP3 비트레이트 {128, 192, 320}, 기본 192.
  - 동시 다운로드 기본 3, 범위 1~5.
  - 재생목록 영상 사이 시작 간격 5초.
  - 엔진 오래됨 기준 90일.
  - 편집 호환 변환 기본값 꺼짐.
  - 기록 최대 500건.
- 파일 이름
  - 영상 `%(title).150B [%(id)s] (%(height)sp).%(ext)s`
  - MP3 `%(title).150B [%(id)s].%(ext)s`
  - 편집 호환 변환본: 원본 이름 + ` (편집 호환).mp4`
  - 일괄 변환 MP3: 원본과 같은 폴더·같은 이름의 `.mp3`. 이미 있으면 건너뜁니다.
- 테스트는 `QT_QPA_PLATFORM=offscreen`에서 돌립니다. 인터넷이 필요한 테스트는 `@pytest.mark.network`입니다.

## 3. 파일 구조

```
app/
├─ pyproject.toml, uv.lock, .python-version(3.12)
├─ 실행.command (Mac), 실행.bat (Windows)
├─ packaging/ArkDownloader.spec, packaging/launch.py
├─ scripts/build_app.py
└─ ytdown/
   ├─ __init__.py, __main__.py, app.py
   ├─ paths.py, engine.py, engine_worker.py
   ├─ formats.py, info_fetcher.py, playlist.py
   ├─ commands.py, progress.py, errors.py
   ├─ settings.py, jobs.py, history.py, convert.py, cookies.py
   ├─ osutil.py, notify.py
   └─ ui/ __init__.py, main_window.py, job_model.py, playlist_dialog.py, settings_dialog.py, mp3_tab.py(13번에서)
```

- `app/tests/` 폴더는 만들지 않습니다. 확인 테스트는 `checks/tests/`에 있습니다. 이름이 겹치면 확인이 깨집니다.

## 4. 단계별 내용

### 첫 제작

10번 프롬프트에서 아래 10-1 ~ 10-7을 차례로 만듭니다(10-0은 환경 확인). 이 상태의 앱은 진행률이 숫자이고, 탭이 하나이고, 다운로드 화면에 [MP3로 변환]이 있습니다.

#### 10-1 첫 화면

- `ytdown/app.py`: `main(argv: list[str] | None = None) -> int`.
  - `--self-test`면 창을 띄우지 않습니다. 창을 만들고 엔진 상태를 확인한 뒤 `SELF_TEST_OK`를 출력하고 0을 반환합니다.
  - 환경 변수 `YTDOWN_SELF_TEST_FILE`이 있으면 같은 결과를 그 파일에도 씁니다(묶은 앱은 화면 출력이 없을 수 있음).
- `ytdown/__main__.py`: `raise SystemExit(main())`.
- `ytdown/ui/main_window.py`: `MainWindow(QMainWindow)`. 인수 없이도 만들어집니다.
  - 위젯 objectName: `urlEdit`, `fetchButton`(정보 보기), `titleLabel`, `thumbLabel`, `presetCombo`(항목 데이터 `"video"`, `"mp3"`), `resolutionCombo`, `saveDirLabel`, `saveDirButton`(변경), `downloadButton`(받기), `jobTable`, `openFolderButton`(폴더 열기), `cancelButton`(취소), `retryButton`(재시도), `retryLoginButton`(로그인 상태로 다시 시도), `compatButton`(편집 호환으로 변환), `convertButton`(MP3로 변환), `engineLabel`, `engineUpdateButton`(엔진 업데이트), `settingsButton`(설정).
  - 이 단계에서는 배치만 합니다. 동작은 다음 단계에서 연결합니다.

```
┌──────────────────────────────────────────────────────────┐
│ [유튜브 링크를 붙여 넣으세요 ____________] [정보 보기]         │
│ [썸네일]  제목 · 길이                                        │
│ [편집용 영상 (MP4) ▾] [1080p ▾]                  [받기]      │
│ 저장 폴더: 바탕화면                               [변경]      │
│ ┌ 제목 │ 형식 │ 상태 │ 진행률 72% ┐                          │
│ [폴더 열기] [취소] [재시도] [로그인 상태로 다시 시도] [편집 호환으로 변환] [MP3로 변환] │
│ 엔진: yt-dlp 2026.11.23 ✓              [엔진 업데이트] [설정] │
└──────────────────────────────────────────────────────────┘
```

#### 10-2 영상 정보

- `paths.py` (모든 함수의 인수: `platform: str = sys.platform, home: Path | None = None, env: Mapping[str, str] | None = None`)
  - `app_data_dir()`: Mac `~/Library/Application Support/ArkDownloader`, Windows `%APPDATA%\ArkDownloader`.
  - `engine_dir()` = 그 아래 `engine`, `settings_path()` = `settings.json`, `history_path()` = `history.json`.
  - `default_save_dir() -> Path`: `QStandardPaths.writableLocation(DesktopLocation)`.
- `engine.py`
  - `EnginePaths(ytdlp_cmd: list[str], ffmpeg: Path, deno: Path)` (frozen dataclass). 테스트는 `ytdlp_cmd`에 `[python, 가짜 스크립트]`를 넣습니다.
  - `EngineStatus(ytdlp, ytdlp_version, ffmpeg, deno, missing=[])`, 속성 `ok`, 메서드 `paths()`.
  - `YTDLP_URLS`, `YTDLP_DIR = "ytdlp"`, `OUTDATED_DAYS = 90`, `ytdlp_filename(platform)`, `ytdlp_path(engine_dir, platform)`, `ffmpeg_filename(platform)`.
  - `download_file(url, dest)`: `urllib`로 받습니다. 인증서는 `truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)`로 확인합니다(운영체제 방식). 새 Windows는 Python 기본 확인에 필요한 루트 인증서가 아직 없어 `CERTIFICATE_VERIFY_FAILED`가 납니다.
  - `install_ytdlp(engine_dir, platform, fetch=download_file) -> Path`: zip을 임시 폴더에 받아 풀고 `engine/ytdlp/`를 통째로 바꿉니다. Windows가 아니면 실행 권한을 줍니다. [엔진 업데이트]도 이 함수를 씁니다.
  - `ensure_ffmpeg(engine_dir, source=None, platform) -> Path`: `imageio_ffmpeg.get_ffmpeg_exe()`를 엔진 폴더에 `ffmpeg`(`ffmpeg.exe`)로 복사합니다. 이름을 바꿔야 `--ffmpeg-location <폴더>`가 찾습니다.
  - `find_deno() -> Path`: `deno.find_deno_bin()`. 묶은 앱에서는 `Path(sys._MEIPASS)/"bin"/deno(.exe)`.
  - `ytdlp_version(cmd, timeout=60)`: 첫 실행은 20초 넘게 걸릴 수 있습니다. 시간 안에 안 끝나면 "있음, 버전 모름"으로 봅니다. 실행 자체가 안 되면 없음으로 봅니다.
  - `find_engine(engine_dir, platform, version_timeout=60) -> EngineStatus`.
  - `is_outdated(version, today, days=90) -> bool`: `"2026.11.23"`, `"2026.11.23.1"`을 읽습니다. 못 읽으면 False.
- `formats.py`
  - `VideoInfo(id, title, duration, thumbnail, heights, is_live, webpage_url)`.
  - `parse_info(data)`: `heights`는 영상이 있는 형식의 높이를 중복 없이 내림차순. 라이브·예정 영상은 `is_live=True`.
  - `resolution_label(height)`: 1080 이하 `"1080p"`, 초과 `"2160p · 일부 편집 프로그램에서 안 열릴 수 있음"`.
  - `format_selector(height)`, `MP3_SELECTOR = "ba[ext=m4a]/ba"`, `EDIT_SAFE_MAX_HEIGHT = 1080`, `format_duration(seconds)`.
    - 1080 이하는 H.264(avc1)+m4a를 먼저 고르고, 없으면 낮은 해상도로 대체합니다.
    - 1080 초과는 AV1, VP9 순서이고, 그 해상도가 없으면 1080 이하 규칙으로 넘어갑니다.
  - `is_playlist_url(url)`: 경로가 `/playlist`일 때만 True입니다. `watch?v=…&list=…`는 영상 하나입니다.
- `info_fetcher.py`: `InfoFetcher(QObject)`, `__init__(engine, process_factory=QProcess, parent=None)`, `fetch(url, cookies=None)`.
  - 신호: `info_ready(object)`, `playlist_ready(object)`, `failed(str)`. 마지막 인수 목록은 `last_args`에 둡니다.
  - 프로그램은 `ytdlp_cmd[0]`입니다. 인수는 `ytdlp_cmd[1:] + --no-config --js-runtimes deno:<경로> -J --flat-playlist <링크>`입니다. 재생목록 링크가 아니면 `--no-playlist`도 넣습니다. `last_args`는 프로그램을 뺀 인수입니다.
  - 항상 `--flat-playlist`를 넣는 이유: 채널 같은 목록 링크를 넣어도 모든 영상을 읽지 않습니다.
- 창: [정보 보기] → 제목·길이·썸네일(`QNetworkAccessManager`, webp 가능)·해상도 목록(데이터 int, 기본 1080p).

#### 10-3 다운로드

- `commands.py`: `base_args(engine)`, `video_download_args(engine, url, height, out_dir, extra=())`, `mp3_download_args(engine, url, out_dir, bitrate, extra=())`, `with_cookies(args, browser, profile)`.
  - 항상 넣는 인수: `--windows-filenames --no-playlist --encoding utf-8 --newline --progress`.
  - 진행률: `--progress-template "download:YTDL %(progress)j"`, `--progress-template "postprocess:YTPP %(progress)j"`.
  - 완료 경로: `--print "after_move:YTDONE %(filepath)j"`(JSON). Windows 한글 경로가 깨지지 않습니다.
  - `--print`만 쓰면 진행률이 숨겨집니다. `--progress`를 꼭 함께 넣습니다.
  - 영상: `-f <format_selector> --merge-output-format mp4`. MP3: `-f ba[ext=m4a]/ba -x --audio-format mp3 --audio-quality <비트레이트>K`.
- `progress.py`: `Progress(stage, percent, eta, speed, finished, tmpfilename=None)`, `Done(path)`, `parse_line(line)`.
- `errors.py`: `ErrorKind`(BOT_CHECK, OUTDATED_ENGINE, NETWORK, UNAVAILABLE, NOT_SUPPORTED, ENGINE_MISSING, UNSUPPORTED_LINK, UNKNOWN), `classify(stderr)`, `message(kind)`.
  - 봇 확인은 "Sign in to confirm"으로만 판정합니다. "Private video. Sign in if…"는 봇 확인이 아닙니다.
  - `message(BOT_CHECK)`는 [로그인 상태로 다시 시도], `message(OUTDATED_ENGINE)`는 [엔진 업데이트]를 이름으로 말합니다.
  - 엔진이 실행되지 않으면(`QProcess.FailedToStart`) `ENGINE_FAILED_MARK`로 실패시켜 ENGINE_MISSING이 되게 합니다.
- `settings.py`: `Settings(save_dir, mp3_bitrate=192, concurrency=3, compat_transcode=False, cookie_browser=None, cookie_profile=None)`, `load_settings(path, default_save_dir)`, `save_settings(settings, path)`.
  - 파일 없음·깨짐·범위 밖 값은 기본값으로 바로잡습니다. 저장은 임시 파일 + `os.replace`입니다.
  - 파일은 `encoding="utf-8"`로 읽고 씁니다. Windows 기본 인코딩(cp949)은 이모지를 쓰지 못합니다.
- `jobs.py`: `JobKind`(video, mp3, convert_mp3, compat), `JobStatus`(queued, running, done, failed, canceled, skipped), `Job`(SPEC 끝의 표), `JobQueue(QObject)`.
  - `JobQueue(engine, settings, process_factory=QProcess, clock=time.monotonic, batch_gap=5)`: `add`, `get`, `jobs`, `has_running`, `shutdown`, 신호 `job_added(str)`, `job_updated(str)`, `job_finished(str)`.
  - 진행률: 영상은 영상·음성을 따로 받아 `parts=2`, MP3는 `parts=1`. 표시 percent = `(min(part, parts-1) × 100 + p.percent) / parts`.
  - 저장 폴더에 쓸 수 없으면 그 작업만 실패합니다(문구에 "저장 폴더").
  - 앱이 끝날 때 `shutdown()`으로 실행 중인 프로세스를 먼저 멈춥니다.
- `osutil.py`: `reveal_command(path, platform)` — Mac `["open","-R",경로]`, Windows 명령줄 문자열 `explorer /select,"경로"`. `reveal(path)`, `no_window_flags(platform)` (Windows `0x08000000`, 검은 창 방지).
- `ui/job_model.py`: `JobTableModel(queue, parent=None)`, 열: 제목·형식·상태·진행률.
  - 진행률 열은 숫자(`72%`, 소수점 없음)로 씁니다. 막대는 12번 프롬프트에서 만듭니다.
- 창: [받기] → 작업 추가. [변경] → 저장 폴더 선택·저장. [폴더 열기] → 선택 항목 보기. 라이브 영상이면 [받기]를 끄고 이유를 보여 줍니다. MP3를 고르면 해상도 목록을 끕니다. 새 링크를 조회하는 동안 이전 영상을 받지 않습니다.

#### 10-4 엔진 업데이트와 실행 파일

- `engine_worker.py`: `EngineWorker(QObject)`, `__init__(engine_dir, fetch=download_file, ffmpeg_source=None, platform, parent=None)`, `prepare()`, `update()`, 신호 `status_changed(object)`, `failed(str)`.
  - 별도 스레드(`threading.Thread`)에서 실행하고 Qt 신호로 결과를 보냅니다. 창이 멈추지 않습니다.
- `engineLabel` 문구: 정상 `엔진: yt-dlp <버전> ✓` / 90일 지남 `엔진: yt-dlp <버전> · 업데이트 권장` / 없음 `엔진 없음 · 인터넷 연결 후 [엔진 업데이트]를 누르세요` / 준비 중 `엔진 준비 중…`.
  - 엔진이 없으면 [정보 보기]·[받기]를 끕니다.
- 오류 안내: 봇 확인이면 [로그인 상태로 다시 시도]를 켭니다. 엔진 오래됨·없음이면 [엔진 업데이트]를 강조합니다(`highlight` 속성 True, 굵은 빨간 글씨). 받는 중에는 [엔진 업데이트]를 끕니다.
- `app.py` 시작 순서: 설정 읽기 → 창 표시("엔진 준비 중…") → `EngineWorker.prepare()` → 엔진이 준비되면 `InfoFetcher`·`JobQueue`를 창에 붙입니다(`MainWindow.attach`).
- `실행.command`(Mac, 실행 권한): `#!/bin/bash`, 자기 폴더로 이동, uv를 `PATH` → `~/.local/bin` → `/opt/homebrew/bin` → `/usr/local/bin` 순서로 찾아 `"$UV" run python -m ytdown`. uv가 없으면 안내 후 Enter를 기다립니다.
- `실행.bat`(Windows, UTF-8): `chcp 65001`, `cd /d "%~dp0"`, uv가 없으면 안내와 `pause`, `uv run python -m ytdown`, 오류면 `pause`.

#### 10-5 대기열과 기록

- `JobQueue`: `set_concurrency(n)`, `cancel(job_id)`, `retry(job_id, use_cookies=False) -> str`, `restore(jobs)`, `PLAYLIST_GAP_SECONDS = 5`.
  - 동시 실행: 실행 중인 수가 `settings.concurrency`보다 적으면 대기 작업을 순서대로 시작합니다.
  - 같은 `batch_id` 작업은 직전 시작에서 5초가 지나야 시작합니다.
  - 취소: 프로세스를 멈추고, 이 작업이 쓰던 임시 파일(진행률의 `tmpfilename`)만 지웁니다.
  - 재시도: 같은 내용의 새 작업(새 id). 저장 폴더가 없으면 현재 설정의 저장 폴더를 씁니다.
  - 같은 작업이 이미 대기·실행 중이면 다시 넣지 않고 기존 id를 돌려줍니다.
- `history.py`: `HistoryEntry`, `load_history(path)`, `save_history(entries, path, limit=500)`, `entry_from_job(job)`, `job_from_entry(entry)`, `save_queue_history(jobs, previous, path)`.
  - 깨진 기록 파일은 `history.json.bak`으로 옮기고 빈 목록으로 시작합니다.
  - 기록 파일은 `encoding="utf-8"`로 읽고 씁니다. 제목에 한글·이모지가 들어갑니다.
  - 기록에 저장 폴더와 원본 경로를 남깁니다.
  - 앱을 다시 열면 기록을 목록에 보여 줍니다. 다시 실행하지는 않습니다.
- `notify.py`: `Notifier(QObject)`, `notify(title, body)`. `QSystemTrayIcon.showMessage`를 쓰고, 트레이가 없으면 아무것도 하지 않습니다.
  - 완료 `notify("다운로드 완료", 제목)`, 실패 `notify("다운로드 실패", 제목)`.

#### 10-6 MP3 일괄 변환

- `convert.py`: `CONVERTIBLE_EXTS = {".mp4", ".mov", ".m4v", ".mkv", ".webm"}`, `ConvertItem(src, dst, action)`(`"convert"`/`"skip_exists"`/`"skip_unsupported"`), `mp3_target(src)`, `plan_batch(paths)`, `mp3_convert_args(ffmpeg, src, dst, bitrate)`, `parse_ffmpeg_progress(line, total_seconds)`, `media_duration_seconds(ffmpeg, src)`.
  - ffmpeg `-progress`의 `out_time_ms` 값은 이름과 달리 마이크로초입니다.
  - ffmpeg 출력은 `encoding="utf-8", errors="replace"`로 읽습니다. Windows 기본 인코딩(cp949)으로 읽으면 한글 파일 이름에서 깨집니다.
  - 변환이 실패하거나 취소되면 만들다 만 MP3를 지웁니다.
- `JobQueue.add_conversions(paths) -> list[str]`: 건너뛰는 파일은 SKIPPED 작업(`"이미 있음"` 또는 `"지원하지 않는 형식"`)으로 보입니다.
- [MP3로 변환](`convertButton`): 목록에서 고른 항목 중 완료된 영상(video 작업)을 변환합니다. 그런 항목이 없으면 꺼집니다.
- `MainWindow.add_files_for_conversion(paths)`: 파일을 변환 작업으로 넣습니다. 창(`setAcceptDrops(True)`) 어디에 놓아도 이 경로로 갑니다. 목록 행을 다시 놓은 것은 무시합니다.
- 변환 작업도 다운로드와 같은 목록에 보입니다.
- 완료 항목 끌어 내보내기: `JobTableModel.mimeData`가 완료 항목의 파일 URL을 담습니다. 완료 항목만 끌 수 있습니다. 표는 `DragOnly`입니다.

#### 10-7 재생목록·고화질 변환·로그인 재시도

- `playlist.py`: `PlaylistEntry(id, title, url, duration)`, `parse_flat_playlist(data)` — url이 없으면 `https://www.youtube.com/watch?v={id}`. `[Private video]`·`[Deleted video]`는 뺍니다.
- 재생목록 링크면 `InfoFetcher`가 `playlist_ready`를 냅니다. 재생목록이 아닌 목록(채널 등)은 `UNSUPPORTED_LINK_MARK`로 실패합니다.
- `ui/playlist_dialog.py`: `PlaylistDialog(QDialog)`, `__init__(entries, parent=None)`, 모두 체크된 목록, `set_checked(row, checked)`, `selected_entries()`. 확인하면 같은 `batch_id`로 추가합니다. 해상도 목록은 `[2160, 1440, 1080, 720, 480, 360]`.
- `convert.py` 편집 호환 변환: `compat_output(src)`, `pick_h264_encoder(encoders_text, platform)`(Mac `h264_videotoolbox`, Windows `h264_nvenc`→`h264_qsv`→`h264_amf`, 없으면 `libx264`), `ffmpeg_encoders(ffmpeg)`, `compat_transcode_args(ffmpeg, src, dst, encoder)`.
  - 음성은 그대로 둡니다(`-c:a copy`). 10비트 AV1이 있어 `-pix_fmt yuv420p`를 넣습니다. `-movflags +faststart -n`.
  - 하드웨어 인코더가 실패하면 `libx264`로 한 번 다시 합니다.
  - 1080 초과 영상이 완료되고 `compat_transcode`가 켜져 있으면 자동으로 변환합니다. [편집 호환으로 변환]은 선택한 완료 영상을 변환합니다.
- `cookies.py`: `chrome_local_state_path`, `chrome_profiles(local_state)`, `firefox_profiles_ini`, `firefox_profiles(ini)`(경로는 절대 경로로), `supported_browsers(platform)`(Mac `["chrome"]`, Windows `["firefox"]`), `profiles_for(browser, platform)`.
- `ui/settings_dialog.py`: `SettingsDialog(QDialog)`, `__init__(settings, platform, parent=None)`, `result_settings()`. 위젯 `bitrateCombo`(128·192·320), `concurrencySpin`(1~5), `compatCheck`, `browserCombo`, `profileCombo`. Mac에서는 키체인 허용 창 안내를 보여 줍니다.
- 로그인 재시도: 정보 조회나 받기가 봇 확인으로 실패하면 [로그인 상태로 다시 시도]를 켭니다. 브라우저가 설정되지 않았으면 설정 창을 먼저 엽니다. 다시 조회한 영상은 받을 때도 로그인 상태를 씁니다(`use_cookies`).

### 12 진행률 막대

- `ui/job_model.py`에 더합니다: 진행률 열(`PROGRESS_COLUMN = 3`)은 `ProgressDelegate`(`QStyledItemDelegate`)가 막대로 그립니다. 데이터 역할 `PROGRESS_ROLE`(0~100 정수), `STATUS_ROLE`.
  - 색: 진행 중 파랑 `#2563eb`, 완료 초록 `#16a34a`, 실패 빨강 `#dc2626`, 대기 회색. 막대 안에 퍼센트를 씁니다.
- `MainWindow`: `jobTable.setItemDelegateForColumn(PROGRESS_COLUMN, ProgressDelegate(jobTable))`.

### 13 to MP3 탭

- 창을 두 탭으로 나눕니다: `mainTabs`(QTabWidget) — "유튜브 다운로더", "to MP3". 엔진 줄과 [설정]은 탭 아래에 둡니다.
  - `JobTableModel(queue, parent=None, kinds=None)`: 다운로드 탭 목록은 video·mp3·compat 작업만, to MP3 탭 목록은 convert_mp3 작업만 보입니다.
- `ui/mp3_tab.py`: `Mp3Tab(QWidget)`, objectName `mp3Tab`. 위젯 `dropLabel`(점선 상자 안내), `addFilesButton`(파일 선택), `convertStatusLabel`, `convertTable`, `convertOpenFolderButton`(폴더 열기), `convertCancelButton`(취소). 메서드 `attach(queue)`, `add_files(paths)`. `convertTable`의 진행률 열도 `ProgressDelegate`로 그립니다.
  - 모듈 함수 `accepts_drop(mime, source) -> bool`: 앱 밖에서 끌어온 로컬 파일만 받습니다. 목록 행을 다시 놓은 것은 무시합니다.
- `MainWindow.add_files_for_conversion(paths)`: to MP3 탭으로 바꾸고 변환합니다. 창 어디에 놓아도 이 경로로 갑니다.
- [MP3로 변환](`convertButton`)은 없앱니다.

### 15 앱 파일로 묶기

- `packaging/launch.py`: `from ytdown.app import main` 후 `raise SystemExit(main())`.
- `packaging/ArkDownloader.spec`(PyInstaller): spec 안의 경로는 `ROOT = Path(SPECPATH).parent`(= `app/`) 기준으로 씁니다. `packaging/packaging/launch.py`처럼 두 번 붙지 않게 합니다. 폴더형(onedir), 창 앱(`console=False`), deno 실행 파일을 `bin/`에, `imageio_ffmpeg` 바이너리를 함께 넣습니다. Mac은 `ArkDownloader.app`, `bundle_identifier`를 넣습니다.
- `scripts/build_app.py`: `uv run python scripts/build_app.py` → Mac `dist/ArkDownloader.app`, Windows `dist/ArkDownloader/ArkDownloader.exe`. 성공하면 `BUILD_OK <경로>`를 출력합니다.
  - `needs_staging(path) -> bool`: 경로에 `[ ] * ?`가 있으면 True. 이때는 그런 문자가 없는 임시 폴더에서 묶고 결과만 가져옵니다.
- 묶은 앱의 `--self-test`가 `SELF_TEST_OK`와 `deno=ok`를 냅니다.

## 5. Job 필드

| 필드 | 형식 | 기본값 |
|---|---|---|
| kind | JobKind | (필수) |
| title | str | (필수) |
| url | str \| None | None |
| height | int \| None | None |
| src_path, out_dir, out_path | Path \| None | None |
| status | JobStatus | QUEUED |
| percent | float | 0.0 |
| eta | int \| None | None |
| part, parts | int | 0, 1 |
| error_kind | ErrorKind \| None | None |
| error_text | str | "" |
| batch_id | str \| None | None |
| use_cookies | bool | False |
| id | str | `uuid4().hex` |
| temp_files | set[str] | 빈 집합 |
| duration | float \| None | None |
| encoder | str \| None | None |
