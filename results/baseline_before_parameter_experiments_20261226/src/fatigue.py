"""Score heuristique de fatigue à partir des indicateurs temporels."""
from collections import deque
import math


class FatigueScorer:
    def __init__(
        self,
        mar_yawn_threshold,
        ear_closed_threshold=None,
        pose_deviation_degrees=20.0,
        yawn_hold_seconds=1.5,
        eye_closed_hold_seconds=1.0,
        pose_hold_seconds=2.0,
        event_window_seconds=60.0,
        warning_threshold=35.0,
        high_threshold=65.0,
        eye_score_max=60.0,
        yawn_score_max=25.0,
        pose_score_max=15.0,
    ):
        self.mar_yawn_threshold = float(mar_yawn_threshold)
        self.ear_closed_threshold = (
            None if ear_closed_threshold is None else float(ear_closed_threshold)
        )
        self.pose_deviation_degrees = float(pose_deviation_degrees)
        self.yawn_hold_seconds = float(yawn_hold_seconds)
        self.eye_closed_hold_seconds = float(eye_closed_hold_seconds)
        self.pose_hold_seconds = float(pose_hold_seconds)
        self.event_window_seconds = float(event_window_seconds)
        self.warning_threshold = float(warning_threshold)
        self.high_threshold = float(high_threshold)
        self.eye_score_max = float(eye_score_max)
        self.yawn_score_max = float(yawn_score_max)
        self.pose_score_max = float(pose_score_max)
        self.yawn_started_at = None
        self.yawn_recorded = False
        self.yawn_events = deque()
        self.eye_closed_started_at = None
        self.tilt_started_at = None
        self.last_timestamp = None

    @staticmethod
    def _clamp(value, lower, upper):
        return min(max(value, lower), upper)

    def update(self, perclos, coverage, mar_value, pose_delta, timestamp, ear_value=None):
        timestamp = float(timestamp)
        if not math.isfinite(timestamp):
            raise ValueError("timestamp doit être fini")
        if self.last_timestamp is not None and timestamp <= self.last_timestamp:
            raise ValueError("timestamp doit augmenter à chaque mesure")
        self.last_timestamp = timestamp

        perclos = self._clamp(float(perclos), 0.0, 1.0)
        coverage = self._clamp(float(coverage), 0.0, 1.0)
        eye_score = 0.0
        if coverage >= 0.5:
            eye_score = self.eye_score_max * self._clamp((perclos - 0.10) / 0.30, 0.0, 1.0)

        eye_closed = (
            self.ear_closed_threshold is not None
            and ear_value is not None
            and math.isfinite(float(ear_value))
            and float(ear_value) < self.ear_closed_threshold
        )
        if eye_closed:
            if self.eye_closed_started_at is None:
                self.eye_closed_started_at = timestamp
        else:
            self.eye_closed_started_at = None
        sustained_eye_closure = (
            self.eye_closed_started_at is not None
            and timestamp - self.eye_closed_started_at >= self.eye_closed_hold_seconds
        )
        immediate_eye_score = self.high_threshold if sustained_eye_closure else 0.0

        yawning = mar_value is not None and math.isfinite(float(mar_value))
        yawning = yawning and float(mar_value) >= self.mar_yawn_threshold
        if yawning:
            if self.yawn_started_at is None:
                self.yawn_started_at = timestamp
            if not self.yawn_recorded and timestamp - self.yawn_started_at >= self.yawn_hold_seconds:
                self.yawn_events.append(timestamp)
                self.yawn_recorded = True
        else:
            self.yawn_started_at = None
            self.yawn_recorded = False

        cutoff = timestamp - self.event_window_seconds
        while self.yawn_events and self.yawn_events[0] < cutoff:
            self.yawn_events.popleft()
        yawn_score = self.yawn_score_max * min(len(self.yawn_events) / 2.0, 1.0)

        tilted = pose_delta is not None and len(pose_delta) == 3
        if tilted:
            tilted = all(math.isfinite(float(value)) for value in pose_delta)
            tilted = tilted and max(abs(float(value)) for value in pose_delta) > self.pose_deviation_degrees
        if tilted:
            if self.tilt_started_at is None:
                self.tilt_started_at = timestamp
        else:
            self.tilt_started_at = None
        tilt_score = self.pose_score_max if (
            self.tilt_started_at is not None
            and timestamp - self.tilt_started_at >= self.pose_hold_seconds
        ) else 0.0

        score = round(min(100.0, eye_score + yawn_score + tilt_score + immediate_eye_score), 1)
        if score >= self.high_threshold:
            level = "high"
        elif score >= self.warning_threshold:
            level = "warning"
        else:
            level = "normal"
        return score, level
