import httpx
import pytest

from app import telegram


@pytest.fixture
def photo(tmp_path, monkeypatch):
    """A small fake photo, with a fake token and chat ID set up to send it."""
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "fake-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "42")
    path = tmp_path / "person.jpg"
    path.write_bytes(b"fake photo")
    return path


def test_sends_the_message_and_photo(photo, monkeypatch):
    sent = {}

    def fake_post(url, **kwargs):
        sent["url"] = url
        sent.update(kwargs)
        return httpx.Response(200)

    monkeypatch.setattr(telegram.httpx, "post", fake_post)

    assert telegram.send_telegram("Person detected", photo) is True
    assert sent["url"] == "https://api.telegram.org/botfake-token/sendPhoto"
    assert sent["data"] == {"chat_id": "42", "caption": "Person detected"}
    assert sent["files"]["photo"] == ("person.jpg", b"fake photo", "image/jpeg")


def test_returns_false_when_telegram_rejects_the_token(photo, monkeypatch):
    def fake_post(url, **kwargs):
        return httpx.Response(401)

    monkeypatch.setattr(telegram.httpx, "post", fake_post)

    assert telegram.send_telegram("Person detected", photo) is False


def test_returns_false_without_internet_and_hides_the_token(photo, monkeypatch, capsys):
    def fake_post(url, **kwargs):
        raise httpx.ConnectError(f"could not reach {url}")

    monkeypatch.setattr(telegram.httpx, "post", fake_post)

    assert telegram.send_telegram("Person detected", photo) is False
    assert "fake-token" not in capsys.readouterr().out


@pytest.mark.parametrize("setting", ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"])
def test_sends_nothing_when_a_setting_is_empty(photo, monkeypatch, setting):
    def fake_post(url, **kwargs):
        pytest.fail("should not send")

    monkeypatch.setenv(setting, "")
    monkeypatch.setattr(telegram.httpx, "post", fake_post)

    assert telegram.send_telegram("Person detected", photo) is False
