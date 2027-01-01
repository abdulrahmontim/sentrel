from app.threats import ThreatDetector


def seen(*labels):
    """Build a detections list like the one detect() returns."""
    return [
        {"label": label, "confidence": 0.9, "box": [0, 0, 10, 10]} for label in labels
    ]


def make_detector():
    return ThreatDetector(trigger_after_secs=2, forget_after_secs=1)


def test_nothing_before_the_trigger_time():
    detector = make_detector()

    assert detector.update(seen("person"), now=0) == []
    assert detector.update(seen("person"), now=1) == []
    assert detector.update(seen("person"), now=1.9) == []


def test_triggers_exactly_at_the_trigger_time():
    detector = make_detector()

    detector.update(seen("person"), now=0)
    detector.update(seen("person"), now=1)

    assert detector.update(seen("person"), now=2) == ["person"]


def test_a_brief_miss_does_not_restart_the_timer():
    detector = make_detector()

    detector.update(seen("person"), now=0)
    detector.update(seen("person"), now=1)
    detector.update(seen(), now=1.5)

    assert detector.update(seen("person"), now=2) == ["person"]


def test_a_miss_of_exactly_the_forget_time_is_still_remembered():
    detector = make_detector()

    detector.update(seen("person"), now=0)
    detector.update(seen(), now=0.5)
    detector.update(seen("person"), now=1)

    assert detector.update(seen("person"), now=2) == ["person"]


def test_timer_starts_again_after_being_forgotten():
    detector = make_detector()

    detector.update(seen("person"), now=0)
    detector.update(seen(), now=1.5)  # gone for more than 1 second: forgotten

    assert detector.update(seen("person"), now=10) == []
    assert detector.update(seen("person"), now=11) == []
    assert detector.update(seen("person"), now=12) == ["person"]


def test_a_threat_stops_being_reported_after_it_leaves():
    detector = make_detector()

    detector.update(seen("person"), now=0)
    detector.update(seen("person"), now=1)
    assert detector.update(seen("person"), now=2) == ["person"]

    assert detector.update(seen(), now=3.5) == []


def test_timer_starts_again_when_no_frames_arrived_during_the_gap():
    detector = make_detector()

    detector.update(seen("person"), now=0)
    # The camera pauses, so update() is not called again until much later.

    assert detector.update(seen("person"), now=100) == []


def test_each_group_has_its_own_timer():
    detector = make_detector()

    detector.update(seen("person"), now=0)
    detector.update(seen("person", "dog"), now=1)

    assert detector.update(seen("person", "dog"), now=2) == ["person"]
    assert detector.update(seen("person", "dog"), now=3) == ["person", "animal"]


def test_forgetting_one_group_keeps_the_others():
    detector = make_detector()

    detector.update(seen("person", "dog"), now=0)
    detector.update(seen("person"), now=1)

    assert detector.update(seen("person"), now=2) == ["person"]
    assert detector.update(seen("person", "dog"), now=3) == ["person"]


def test_person_is_reported_first():
    detector = make_detector()

    detector.update(seen("dog", "car", "person"), now=0)
    detector.update(seen("dog", "car", "person"), now=1)

    assert detector.update(seen("dog", "car", "person"), now=2) == [
        "person",
        "vehicle",
        "animal",
    ]


def test_car_then_truck_counts_as_one_vehicle():
    detector = make_detector()

    detector.update(seen("car"), now=0)
    detector.update(seen("truck"), now=1)

    assert detector.update(seen("truck"), now=2) == ["vehicle"]


def test_unwatched_labels_are_ignored():
    detector = make_detector()

    detector.update(seen("chair"), now=0)
    detector.update(seen("chair"), now=1)

    assert detector.update(seen("chair"), now=2) == []
