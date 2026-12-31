import pytest
from pydantic import ValidationError

from app.config import Settings


def test_smooth_playback_is_1_by_default():
    assert Settings().smooth_playback == 1


@pytest.mark.parametrize("value", ["0", "0.5", "1"])
def test_values_from_0_to_1_are_accepted(monkeypatch, value):
    monkeypatch.setenv("SMOOTH_PLAYBACK", value)

    assert Settings().smooth_playback == float(value)


@pytest.mark.parametrize("value", ["-0.1", "1.1", "fast"])
def test_other_values_are_rejected(monkeypatch, value):
    monkeypatch.setenv("SMOOTH_PLAYBACK", value)

    with pytest.raises(ValidationError):
        Settings()


def test_value_is_read_from_an_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("SMOOTH_PLAYBACK=0.3\n")

    assert Settings(_env_file=env_file).smooth_playback == 0.3
