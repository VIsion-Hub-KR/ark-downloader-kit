from ytdown.settings import Settings, load_settings, save_settings


def test_load_settings_defaults_and_repair(tmp_path):
    p = tmp_path / "s.json"
    p.write_text('{"mp3_bitrate": 999, "concurrency": 9}')
    s = load_settings(p, tmp_path / "Desktop")
    assert s.mp3_bitrate == 192 and s.concurrency == 5 and s.save_dir == str(tmp_path / "Desktop")
    assert s.compat_transcode is False and s.cookie_browser is None


def test_missing_and_corrupt_files_give_defaults(tmp_path):
    assert load_settings(tmp_path / "none.json", tmp_path).concurrency == 3
    bad = tmp_path / "bad.json"
    bad.write_text("{oops")
    assert load_settings(bad, tmp_path).mp3_bitrate == 192


def test_roundtrip(tmp_path):
    p = tmp_path / "dir" / "s.json"
    save_settings(Settings(save_dir="/x", mp3_bitrate=320, concurrency=2, compat_transcode=True,
                           cookie_browser="chrome", cookie_profile="Profile 1"), p)
    s = load_settings(p, tmp_path)
    assert (s.save_dir, s.mp3_bitrate, s.concurrency, s.compat_transcode, s.cookie_profile) == ("/x", 320, 2, True, "Profile 1")


def test_roundtrip_korean_and_emoji_folder(tmp_path):
    # 저장 폴더 이름에 한글·이모지가 있어도 다시 읽는다. Windows 기본 인코딩(cp949)은 이모지를 쓰지 못한다.
    p = tmp_path / "s.json"
    folder = str(tmp_path / "한글 제목 🎵")
    save_settings(Settings(save_dir=folder, cookie_profile="프로필 🎵"), p)
    s = load_settings(p, tmp_path)
    assert (s.save_dir, s.cookie_profile) == (folder, "프로필 🎵")
    p.read_bytes().decode("utf-8")
