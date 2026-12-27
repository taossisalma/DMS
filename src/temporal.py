"""Indicateurs temporels calculés à partir des mesures webcam."""
from collections import deque
import math


class PerclosTracker:
    def __init__(self, window_seconds=60.0, ear_closed_threshold=0.20):
        if window_seconds <= 0:
            raise ValueError("window_seconds doit être positif")
        self.window_seconds = float(window_seconds)
        self.ear_closed_threshold = float(ear_closed_threshold)
        self.samples = deque()

    def update(self, ear_value, timestamp):
        timestamp = float(timestamp)
        if not math.isfinite(timestamp):
            raise ValueError("timestamp doit être fini")
        if self.samples and timestamp <= self.samples[-1][0]:
            raise ValueError("timestamp doit augmenter à chaque mesure")

        if ear_value is None or not math.isfinite(float(ear_value)):
            eye_closed = None
        else:
            eye_closed = float(ear_value) < self.ear_closed_threshold
        self.samples.append((timestamp, eye_closed))

        cutoff = timestamp - self.window_seconds
        while len(self.samples) > 1 and self.samples[1][0] <= cutoff:
            self.samples.popleft()
        if len(self.samples) > 1 and self.samples[0][0] < cutoff:
            self.samples[0] = (cutoff, self.samples[0][1])

        observed_seconds = 0.0
        closed_seconds = 0.0
        samples = list(self.samples)
        for (start, closed), (end, _) in zip(samples, samples[1:]):
            duration = end - start
            if closed is None:
                continue
            observed_seconds += duration
            if closed:
                closed_seconds += duration

        perclos = closed_seconds / observed_seconds if observed_seconds else 0.0
        coverage = min(observed_seconds / self.window_seconds, 1.0)
        return perclos, coverage
