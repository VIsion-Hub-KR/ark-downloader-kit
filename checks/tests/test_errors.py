import pytest

from ytdown.errors import ErrorKind, classify, message


@pytest.mark.parametrize("text,kind", [
    ("ERROR: [youtube] x: Sign in to confirm you’re not a bot", ErrorKind.BOT_CHECK),
    ("ERROR: Unable to extract nsig", ErrorKind.OUTDATED_ENGINE),
    ("ERROR: unable to download video data: HTTP Error 403: Forbidden", ErrorKind.OUTDATED_ENGINE),
    ("urlopen error [Errno 8] nodename nor servname provided", ErrorKind.NETWORK),
    ("ERROR: Join this channel to get access to members-only content", ErrorKind.NOT_SUPPORTED),
    ("ERROR: [youtube] x: Private video. Sign in if you've been granted access", ErrorKind.NOT_SUPPORTED),
    ("ERROR: Video unavailable", ErrorKind.UNAVAILABLE),
    ("something else", ErrorKind.UNKNOWN),
])
def test_classify(text, kind):
    assert classify(text) is kind


def test_messages_name_buttons():
    assert "로그인 상태로 다시 시도" in message(ErrorKind.BOT_CHECK)
    assert "엔진 업데이트" in message(ErrorKind.OUTDATED_ENGINE)
    assert all(message(k) for k in ErrorKind)
