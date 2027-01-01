from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).parents[1] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    smooth_playback: float = Field(default=1, ge=0, le=1)
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
