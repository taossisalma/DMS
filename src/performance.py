"""Mesures légères de performance pour le flux webcam."""
from collections import deque
import math


class FPSMeter:
    def __init__(self, max_samples=30):
        if max_samples < 2:
            raise ValueError("max_samples doit être au moins égal à 2")
        self.timestamps = deque(maxlen=max_samples)

    def update(self, timestamp):
        timestamp = float(timestamp)
        if not math.isfinite(timestamp):
            raise ValueError("timestamp doit être fini")
        if self.timestamps and timestamp <= self.timestamps[-1]:
            raise ValueError("timestamp doit augmenter à chaque mesure")
        self.timestamps.append(timestamp)
        if len(self.timestamps) < 2:
            return 0.0
        elapsed = self.timestamps[-1] - self.timestamps[0]
        return (len(self.timestamps) - 1) / elapsed
