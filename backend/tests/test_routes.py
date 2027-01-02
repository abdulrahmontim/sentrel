import importlib
import sys
import threading
import time
from types import SimpleNamespace

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient

from app import alerts
from app.telegram import SendResult, Status

PERSON = {"label": "person", "confidence": 0.9, "box": [1, 2, 30, 40]}
DOG = {"label": "dog", "confidence": 0.8, "box": [5, 6, 20, 25]}


@pytest.fixture
def camera(monkeypatch, tmp_path):
    """The real app, with a fake detector, a fake clock and a temporary snapshot folder.

    Tests choose what is "seen" with camera.detections and the time with camera.now.
    """
    camera = SimpleNamespace(detections=[], now=0)

    # Importing the real app.detection loads YOLO, so put a stand-in there first.
    fake_detection = SimpleNamespace(detect=lambda frame: camera.detections)
    monkeypatch.setitem(sys.modules, "app.detection", fake_detection)
    monkeypatch.setattr(alerts, "SNAPSHOT_DIR", tmp_path)

    # Reloading gives each test a new AlertManager and serves this test's folder.
    import app.main
    import app.routes.stream

    stream = importlib.reload(app.routes.stream)
    main = importlib.reload(app.main)
    monkeypatch.setattr(stream, "time", SimpleNamespace(monotonic=lambda: camera.now))

    camera.client = TestClient(main.app)
    camera.outbox = stream.outbox
    return camera


def make_jpeg():
    frame = np.zeros((48, 64, 3), dtype=np.uint8)
    ok, jpeg = cv2.imencode(".jpg", frame)
    assert ok
    return jpeg.tobytes()


def send_frame(camera, ws, now):
    """Send one frame at the given time and return the reply."""
    camera.now = now
    ws.send_bytes(make_jpeg())
    return ws.receive_json()


def test_health(camera):
    response = camera.client.get("/stream/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_config_returns_the_smoothness_setting(camera, monkeypatch):
    monkeypatch.setenv("SMOOTH_PLAYBACK", "0.5")

    response = camera.client.get("/stream/config")

    assert response.status_code == 200
    assert response.json() == {"smoothness": 0.5}


def test_ws_replies_with_the_detections(camera):
    camera.detections = [PERSON]

    with camera.client.websocket_connect("/stream/ws") as ws:
        assert send_frame(camera, ws, now=0) == {"detections": [PERSON], "alerts": []}


def test_ws_replies_to_unreadable_bytes_and_keeps_working(camera):
    camera.detections = [PERSON]

    with camera.client.websocket_connect("/stream/ws") as ws:
        ws.send_bytes(b"this is not a jpeg")
        assert ws.receive_json() == {"detections": [], "alerts": []}

        assert send_frame(camera, ws, now=0)["detections"] == [PERSON]


def test_ws_replies_to_an_empty_message(camera):
    with camera.client.websocket_connect("/stream/ws") as ws:
        ws.send_bytes(b"")
        assert ws.receive_json() == {"detections": [], "alerts": []}


def test_person_kept_in_view_gives_one_alert(camera):
    camera.detections = [PERSON]

    with camera.client.websocket_connect("/stream/ws") as ws:
        replies = [send_frame(camera, ws, now=second) for second in range(6)]

    alerts_per_reply = [len(reply["alerts"]) for reply in replies]
    assert alerts_per_reply == [0, 0, 1, 0, 0, 0]
    assert replies[2]["alerts"][0]["message"].startswith("Person detected at ")


def test_alert_image_can_be_downloaded(camera):
    camera.detections = [PERSON]

    with camera.client.websocket_connect("/stream/ws") as ws:
        send_frame(camera, ws, now=0)
        send_frame(camera, ws, now=1)
        alert = send_frame(camera, ws, now=2)["alerts"][0]

    assert alert["image"].startswith("/snapshots/")
    response = camera.client.get(alert["image"])
    assert response.status_code == 200
    assert response.headers["content-type"] == "image/jpeg"
    image = cv2.imdecode(np.frombuffer(response.content, np.uint8), cv2.IMREAD_COLOR)
    assert image.shape == (48, 64, 3)


def test_person_and_dog_each_get_an_alert(camera):
    camera.detections = [DOG, PERSON]

    with camera.client.websocket_connect("/stream/ws") as ws:
        send_frame(camera, ws, now=0)
        send_frame(camera, ws, now=1)
        reply = send_frame(camera, ws, now=2)

    messages = [alert["message"] for alert in reply["alerts"]]
    assert len(messages) == 2
    assert messages[0].startswith("Person detected")
    assert messages[1].startswith("Animal detected")


def test_reconnecting_does_not_repeat_a_recent_alert(camera):
    camera.detections = [PERSON]

    with camera.client.websocket_connect("/stream/ws") as ws:
        send_frame(camera, ws, now=0)
        send_frame(camera, ws, now=1)
        assert len(send_frame(camera, ws, now=2)["alerts"]) == 1

    with camera.client.websocket_connect("/stream/ws") as ws:
        send_frame(camera, ws, now=3)
        send_frame(camera, ws, now=4)
        assert send_frame(camera, ws, now=5)["alerts"] == []


def test_alert_is_sent_by_the_worker(camera):
    camera.detections = [PERSON]
    sent = []
    arrived = threading.Event()

    def fake_send(message, photo):
        sent.append((message, photo.exists()))
        arrived.set()
        return SendResult(Status.SENT)

    camera.outbox.send = fake_send

    # Entering the client runs the app's startup, which starts the worker.
    with camera.client, camera.client.websocket_connect("/stream/ws") as ws:
        replies = [send_frame(camera, ws, now=second) for second in range(3)]
        assert arrived.wait(timeout=5)

    assert sent == [(replies[2]["alerts"][0]["message"], True)]


def read_metric(camera, name):
    response = camera.client.get("/metrics/")
    assert response.status_code == 200
    for line in response.text.splitlines():
        if line.startswith(f"{name} "):
            return float(line.split()[1])
    raise AssertionError(f"{name} is not in /metrics")


def test_metrics_record_each_picture(camera):
    # Metrics are shared by every test, so compare with the values from before.
    started_at = time.time()
    count_before = read_metric(camera, "sentrel_detection_seconds_count")

    with camera.client.websocket_connect("/stream/ws") as ws:
        send_frame(camera, ws, now=0)

    count_after = read_metric(camera, "sentrel_detection_seconds_count")
    assert count_after == count_before + 1
    assert read_metric(camera, "sentrel_last_picture_timestamp_seconds") >= started_at
    assert read_metric(camera, "sentrel_waiting_alerts") == 0


@pytest.mark.parametrize("status", ["sent", "retry", "failed"])
def test_metrics_list_every_telegram_status_from_the_start(camera, status):
    # Prometheus misses the first failure if the count does not start at zero.
    assert (
        read_metric(camera, f'sentrel_telegram_tries_total{{status="{status}"}}') >= 0
    )
