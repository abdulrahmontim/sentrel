from prometheus_client import Counter, Gauge, Histogram

from app.telegram import Status

TELEGRAM_TRIES = Counter(
    "sentrel_telegram_tries", "Tries to send an alert to Telegram", ["status"]
)
for status in Status:
    TELEGRAM_TRIES.labels(status.value)

ALERTS_WAITING = Gauge(
    "sentrel_waiting_alerts",
    "Alerts waiting on queue to be sent",
)

DETECTION_TIME = Histogram(
    "sentrel_detection_seconds", "Time taken to run detection on one picture"
)

LAST_PICTURE = Gauge(
    "sentrel_last_picture_timestamp_seconds", "When the last readable picture arrived"
)
