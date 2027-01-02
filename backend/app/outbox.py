import asyncio
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path

from app.metrics import TELEGRAM_TRIES
from app.telegram import Status, send_telegram


@dataclass
class Alert:
    message: str
    photo: Path
    created_at: float


def backoff(attempt: int) -> float:
    return min(5 * (2**attempt), 60)


class Outbox:
    def __init__(
        self,
        queue_max: int = 20,
        clock=time.monotonic,
        send=send_telegram,
        sleep=asyncio.sleep,
        give_up_after_secs: float = 3600,
    ):
        self.clock = clock
        self.queue: deque[Alert] = deque(maxlen=queue_max)
        self.has_alerts = asyncio.Event()
        self.send = send
        self.sleep = sleep
        self.give_up_after_secs = give_up_after_secs
        self.queue_max = queue_max

    def add(self, message: str, photo: Path) -> None:
        alert = Alert(message, photo, self.clock())
        self.queue.append(alert)
        self.has_alerts.set()

    async def run(self) -> None:
        attempt = 0
        while True:
            if len(self.queue) == 0:
                self.has_alerts.clear()
                await self.has_alerts.wait()

            alert = self.queue.popleft()

            if (self.clock() - alert.created_at) > self.give_up_after_secs:
                print(f"Gave up on: {alert.message}")
                continue

            result = await asyncio.to_thread(self.send, alert.message, alert.photo)

            TELEGRAM_TRIES.labels(result.status.value).inc()

            if result.status is not Status.RETRY:
                attempt = 0
                continue

            if len(self.queue) < self.queue_max:
                self.queue.appendleft(alert)

            await self.sleep(max(backoff(attempt), result.retry_after))
            attempt += 1
