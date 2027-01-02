import asyncio
from pathlib import Path

from app.outbox import Outbox, backoff
from app.telegram import SendResult, Status

PHOTO = Path("person.jpg")
SENT = SendResult(Status.SENT)
RETRY = SendResult(Status.RETRY)
FAILED = SendResult(Status.FAILED)


def run_outbox(answers, messages, while_sending=None, **settings):
    """Run the worker with a fake Telegram that gives these answers in order.

    Once the answers run out, everything is sent. Returns the messages it tried to
    send and the waits between them. The clock is fake, so no test really waits.
    """
    answers = list(answers)
    tried, waits = [], []
    now = 0

    def fake_send(message, photo):
        if while_sending and not tried:
            while_sending(outbox)
        tried.append(message)
        return answers.pop(0) if answers else SENT

    async def fake_sleep(seconds):
        nonlocal now
        waits.append(seconds)
        now += seconds

    async def main():
        for message in messages:
            outbox.add(message, PHOTO)
        worker = asyncio.create_task(outbox.run())
        await asyncio.sleep(0.2)
        # A worker that has stopped can never send another alert.
        if worker.done():
            worker.result()
        worker.cancel()

    outbox = Outbox(send=fake_send, sleep=fake_sleep, clock=lambda: now, **settings)
    asyncio.run(main())
    return tried, waits


def test_backoff_doubles_up_to_a_minute():
    assert [backoff(attempt) for attempt in range(6)] == [5, 10, 20, 40, 60, 60]


def test_sends_in_order_and_keeps_running():
    assert run_outbox([], ["a", "b"]) == (["a", "b"], [])


def test_wakes_up_for_an_alert_added_later():
    tried = []

    async def main():
        outbox = Outbox(send=lambda message, photo: tried.append(message) or SENT)
        worker = asyncio.create_task(outbox.run())
        for message in ["a", "b"]:
            await asyncio.sleep(0.1)
            outbox.add(message, PHOTO)
        await asyncio.sleep(0.1)
        worker.cancel()

    asyncio.run(main())
    assert tried == ["a", "b"]


def test_retries_before_moving_on():
    assert run_outbox([RETRY, RETRY], ["a", "b"]) == (["a", "a", "a", "b"], [5, 10])


def test_starts_at_five_seconds_again_after_a_success():
    _, waits = run_outbox([RETRY, RETRY, SENT, RETRY], ["a", "b"])

    assert waits == [5, 10, 5]


def test_does_not_retry_a_permanent_failure():
    assert run_outbox([FAILED], ["a", "b"]) == (["a", "b"], [])


def test_waits_as_long_as_telegram_asks():
    _, waits = run_outbox([SendResult(Status.RETRY, retry_after=90)], ["a"])

    assert waits == [90]


def test_gives_up_on_an_old_alert():
    tried, waits = run_outbox([RETRY] * 10, ["a"], give_up_after_secs=30)

    assert tried == ["a", "a", "a"]
    assert waits == [5, 10, 20]


def test_keeps_only_the_newest_alerts():
    assert run_outbox([], ["a", "b", "c"], queue_max=2) == (["b", "c"], [])


def test_a_retry_does_not_push_out_a_newer_alert():
    def add_newer(outbox):
        outbox.add("b", PHOTO)

    tried, waits = run_outbox([RETRY], ["a"], while_sending=add_newer, queue_max=1)

    assert tried == ["a", "b"]
    assert waits == [5]
