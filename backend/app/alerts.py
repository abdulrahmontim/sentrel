class AlertManager:
    def __init__(self, alert_gap_secs: float = 30):
        self.alert_gap_secs = alert_gap_secs
        self.last_alert: dict[str, float] = {}

    def trigger(self, label: str, message: str, now: float) -> bool:
        if label in self.last_alert and now - self.last_alert[label] < self.alert_gap_secs:
            return False
        self.last_alert[label] = now
        print(f"ALERT: {message}")
        return True
