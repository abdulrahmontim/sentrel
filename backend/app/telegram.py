from pathlib import Path

import httpx

from app.config import Settings


def send_telegram(message: str, photo: Path):
    settings = Settings()
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return False

    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendPhoto"
    try:
        res = httpx.post(
            url,
            data={"chat_id": settings.telegram_chat_id, "caption": message},
            files={"photo": (photo.name, photo.read_bytes(), "image/jpeg")},
            timeout=10,
        )

    except httpx.HTTPError as err:
        print(f"Telegram failed: {type(err).__name__}")
        return False

    if res.status_code != 200:
        print(f"Telegram failed: {res.status_code} - {res.text}")
        return False

    return True
