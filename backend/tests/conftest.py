import pytest

from app.config import Settings


@pytest.fixture(autouse=True)
def ignore_the_real_settings(monkeypatch):
    """Keep the owner's .env file and environment variables out of every test."""
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.delenv("SMOOTH_PLAYBACK", raising=False)
    monkeypatch.delenv("smooth_playback", raising=False)
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
