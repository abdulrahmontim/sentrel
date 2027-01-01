from dataclasses import dataclass
from enum import Enum
from pathlib import Path

import httpx

from app.config import Settings


class Status(Enum):
    SENT = "sent"
    RETRY = "retry"
    FAILED = "failed"


@dataclass
class SendResult:
    status: Status
    retry_after: float = 0


def read_result(res: httpx.Response) -> SendResult:
    if res.status_code == 200:
        return SendResult(Status.SENT)

    elif res.status_code == 429:
        retry_after = res.json().get("parameters", {}).get("retry_after", 0)
        return SendResult(Status.RETRY, retry_after)

    elif res.status_code >= 500:
        return SendResult(Status.RETRY)

    else:
        print(f"FAILED: Status code: {res.status_code}")
        return SendResult(Status.FAILED)


def send_telegram(message: str, photo: Path) -> SendResult:
    settings = Settings()
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        return SendResult(Status.FAILED)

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
        return SendResult(Status.RETRY)

    except OSError:
        print(f"Could not read {photo.name}")
        return SendResult(Status.FAILED)

    return read_result(res)
