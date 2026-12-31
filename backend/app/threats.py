WATCHED_GROUPS = {
    "person": ["person"],
    "vehicle": ["car", "truck", "motorcycle", "bus", "bicycle"],
    "bag": ["backpack", "handbag", "suitcase"],
    "animal": ["dog", "cat", "cow", "sheep", "horse"],
}


class ThreatDetector:
    def __init__(self, trigger_after_secs: float = 2, forget_after_secs: float = 1):
        self.trigger_after_secs = trigger_after_secs
        self.forget_after_secs = forget_after_secs
        self.first_seen: dict[str, float] = {}
        self.last_seen: dict[str, float] = {}

    def update(self, detections: list[dict], now: float) -> list[str]:
        labels = {detection["label"] for detection in detections}
        for group, names in WATCHED_GROUPS.items():
            if labels.intersection(names):
                last_seen = self.last_seen.get(group)
                if last_seen is None or now - last_seen > self.forget_after_secs:
                    self.first_seen[group] = now
                self.last_seen[group] = now

        threats = []
        for group in WATCHED_GROUPS:
            if group not in self.first_seen:
                continue

            if now - self.last_seen[group] > self.forget_after_secs:
                del self.first_seen[group]
                del self.last_seen[group]
            elif now - self.first_seen[group] >= self.trigger_after_secs:
                threats.append(group)

        return threats
