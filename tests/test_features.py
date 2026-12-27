import sys
from pathlib import Path
import tempfile
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import src.calibration as calibration_module
from src.features_mediapipe import MPExtractor, ear, mar, R_EYE, head_pose_from_matrix, _wrap
from src.calibration import calibrate_driver
from src.fatigue import FatigueScorer
from src.evaluation import match_alerts
from src.models import MediaPipeRules
from src.performance import FPSMeter
from src.temporal import PerclosTracker
from scripts.evaluate_annotated_videos import _read_annotations
import scripts.run_webcam as run_webcam_module
from scripts.run_webcam import (
    _classify_calibration_measurement,
    _format_calibration_values,
    _prepare_frame,
    _collect_calibration,
)


def test_extract_with_landmarks_returns_pixels_and_indicators():
    class FakeImage:
        def __init__(self, image_format, data):
            self.image_format = image_format
            self.data = data

    class FakeLandmarker:
        def detect(self, image):
            assert image.image_format == "srgb"
            return SimpleNamespace(
                face_landmarks=[[
                    SimpleNamespace(x=(i % 20) / 20, y=(i // 20) / 24)
                    for i in range(478)
                ]],
                facial_transformation_matrixes=[np.eye(4)],
            )

        def close(self):
            pass

    extractor = MPExtractor.__new__(MPExtractor)
    extractor.mp = SimpleNamespace(Image=FakeImage, ImageFormat=SimpleNamespace(SRGB="srgb"))
    extractor.lm = FakeLandmarker()

    points, indicators = extractor.extract_with_landmarks(np.zeros((100, 200, 3), dtype=np.uint8))

    assert points.shape == (478, 2)
    np.testing.assert_array_equal(points[0], [0, 0])
    assert indicators.shape == (5,)
    assert np.isfinite(indicators).all()


def test_ear_open_vs_closed():
    pts = np.zeros((478, 2))
    def eye(opening):
        pts[R_EYE[0]] = (0, 0); pts[R_EYE[3]] = (10, 0)
        pts[R_EYE[1]] = (3, -opening / 2); pts[R_EYE[5]] = (3, opening / 2)
        pts[R_EYE[2]] = (7, -opening / 2); pts[R_EYE[4]] = (7, opening / 2)
        return ear(pts, R_EYE)
    assert eye(3.0) > 0.25 > eye(0.3)


def test_head_pose_identity():
    p, y, r = head_pose_from_matrix(np.eye(4))
    assert abs(p) < 1e-6 and abs(y) < 1e-6 and abs(r) < 1e-6


def test_wrap():
    assert abs(_wrap(175) - (-5)) < 1e-9


def test_rules_learn_threshold():
    rng = np.random.default_rng(0)
    n = 400
    ear_ = np.r_[rng.normal(.30, .03, n), rng.normal(.15, .03, n)]
    X = np.c_[ear_, rng.normal(.3, .05, 2 * n), rng.normal(0, 5, 2 * n), np.zeros((2 * n, 2))]
    y = np.r_[np.zeros(n), np.ones(n)].astype(int)
    m = MediaPipeRules().fit(X, y)
    assert (m.predict(X) == y).mean() > 0.9
    X[0, 0] = np.nan
    assert m.predict(X)[0] == 0   # sans visage -> vigilant


def test_perclos_uses_time_window_and_ignores_missing_face():
    tracker = PerclosTracker(window_seconds=10, ear_closed_threshold=0.2)

    assert tracker.update(0.3, 0) == (0.0, 0.0)
    perclos, coverage = tracker.update(0.1, 2)
    assert abs(perclos - 0.0) < 1e-9
    assert abs(coverage - 0.2) < 1e-9
    perclos, coverage = tracker.update(0.1, 6)
    assert abs(perclos - 2 / 3) < 1e-9
    assert abs(coverage - 0.6) < 1e-9
    perclos, coverage = tracker.update(None, 8)
    assert abs(perclos - 0.75) < 1e-9
    assert abs(coverage - 0.8) < 1e-9
    perclos, coverage = tracker.update(0.3, 10)
    assert abs(perclos - 0.75) < 1e-9
    assert abs(coverage - 0.8) < 1e-9
    perclos, coverage = tracker.update(0.3, 14)
    assert abs(perclos - 0.5) < 1e-9
    assert abs(coverage - 0.8) < 1e-9


def test_driver_calibration_adapts_thresholds_to_baseline():
    samples = np.tile([0.3, 0.05, 2.0, -3.0, 1.0], (31, 1))
    samples[0, 0] = np.nan

    calibration = calibrate_driver(samples)

    assert abs(calibration.baseline_ear - 0.3) < 1e-9
    assert abs(calibration.ear_closed_threshold - 0.21) < 1e-9
    assert abs(calibration.baseline_mar - 0.05) < 1e-9
    assert abs(calibration.mar_yawn_threshold - 0.2) < 1e-9
    assert calibration.neutral_pitch == 2.0
    assert calibration.neutral_yaw == -3.0
    assert calibration.neutral_roll == 1.0


def test_driver_calibration_requires_enough_valid_samples():
    samples = np.tile([0.3, 0.05, 2.0, -3.0, 1.0], (29, 1))

    try:
        calibrate_driver(samples)
    except ValueError as exc:
        assert "Calibration insuffisante" in str(exc)
    else:
        raise AssertionError("Une calibration trop courte doit être refusée.")


def test_driver_calibration_reports_empty_samples_as_zero_valid():
    try:
        calibrate_driver([])
    except ValueError as exc:
        assert "0 mesure valide sur 30" in str(exc)
    else:
        raise AssertionError("Une calibration sans mesures doit être refusée.")


def test_calibration_diagnostics_distinguish_face_and_measurement_states():
    values, status, is_valid = _classify_calibration_measurement(None, None)
    assert values is None
    assert status == "Visage absent"
    assert not is_valid

    values, status, is_valid = _classify_calibration_measurement(
        np.zeros((478, 2)), None
    )
    assert values is None
    assert status == "Landmarks presents, mesures absentes"
    assert not is_valid

    values, status, is_valid = _classify_calibration_measurement(
        np.zeros((478, 2)), [0.3, 0.05, np.nan, np.nan, np.nan]
    )
    assert values[0:2] == (0.3, 0.05)
    assert "pitch, yaw, roll" in status
    assert not is_valid
    assert _format_calibration_values(values) == (
        "EAR: 0.300 | MAR: 0.050 | pitch: n/a | yaw: n/a | roll: n/a"
    )

    values, status, is_valid = _classify_calibration_measurement(
        np.zeros((478, 2)), [0.3, 0.05, 2.0, -3.0, 1.0]
    )
    assert values == (0.3, 0.05, 2.0, -3.0, 1.0)
    assert status == "Mesure valide"
    assert is_valid


def test_collect_calibration_reports_valid_and_rejected_counts(capsys):
    class FakeCapture:
        def __init__(self):
            self.frames = [np.zeros((2, 2, 3)), np.zeros((2, 2, 3))]

        def read(self):
            return True, self.frames.pop(0)

    class FakeExtractor:
        def __init__(self):
            self.results = [
                (np.zeros((478, 2)), [0.3, 0.05, 2.0, -3.0, 1.0]),
                (None, None),
            ]

        def extract_with_landmarks(self, frame):
            return self.results.pop(0)

    overlay_text = []
    expected_calibration = object()
    clock_values = [0.0, 0.1, 0.2, 0.3, 0.4, 3.1]
    with (
        patch.object(run_webcam_module, "_prepare_frame", side_effect=lambda frame, night_mode: frame),
        patch.object(run_webcam_module, "_draw_keypoints"),
        patch.object(run_webcam_module.cv2, "putText", side_effect=lambda frame, text, *args: overlay_text.append(text)),
        patch.object(run_webcam_module.cv2, "imshow"),
        patch.object(run_webcam_module.cv2, "waitKey", return_value=-1),
        patch.object(run_webcam_module.time, "perf_counter", side_effect=clock_values),
        patch.object(run_webcam_module, "calibrate_driver", return_value=expected_calibration) as calibrate,
    ):
        result = _collect_calibration(FakeCapture(), FakeExtractor())

    assert result is expected_calibration
    assert calibrate.call_args.args[0] == [(0.3, 0.05, 2.0, -3.0, 1.0)]
    assert "Valides : 1/30 | Rejetees : 1" in overlay_text
    assert "EAR: 0.300 | MAR: 0.050 | pitch: 2.000 | yaw: -3.000 | roll: 1.000" in overlay_text
    assert capsys.readouterr().out == "Calibration : 1 mesure valide, 1 mesure rejetee.\n"


def test_fatigue_score_combines_perclos_yawning_and_head_tilt():
    scorer = FatigueScorer(mar_yawn_threshold=0.2, ear_closed_threshold=0.15)

    score, level = scorer.update(0.3, 1.0, 0.1, (0.0, 0.0, 0.0), 0.0)
    assert score == 40.0
    assert level == "warning"

    scorer.update(0.4, 1.0, 0.3, (25.0, 0.0, 0.0), 1.0)
    score, level = scorer.update(0.4, 1.0, 0.3, (25.0, 0.0, 0.0), 2.6)
    assert score == 72.5
    assert level == "high"
    scorer.update(0.4, 1.0, 0.1, (25.0, 0.0, 0.0), 2.7)
    scorer.update(0.4, 1.0, 0.3, (25.0, 0.0, 0.0), 2.8)
    score, level = scorer.update(0.4, 1.0, 0.3, (25.0, 0.0, 0.0), 4.4)
    assert score == 100.0
    assert level == "high"


def test_sustained_eye_closure_triggers_high_alert_in_one_second():
    scorer = FatigueScorer(mar_yawn_threshold=0.2, ear_closed_threshold=0.2)

    score, level = scorer.update(0.0, 0.0, None, None, 0.0, ear_value=0.1)
    assert score == 0.0
    assert level == "normal"
    score, level = scorer.update(0.0, 0.0, None, None, 0.99, ear_value=0.1)
    assert score == 0.0
    assert level == "normal"
    score, level = scorer.update(0.0, 0.0, None, None, 1.0, ear_value=0.1)
    assert score == 65.0
    assert level == "high"


def test_fps_meter_measures_rolling_frame_rate():
    meter = FPSMeter()
    for frame in range(31):
        fps = meter.update(frame / 15.0)
    assert abs(fps - 15.0) < 1e-9


def test_match_alerts_counts_false_alerts_and_missed_episodes():
    delays, false_alerts, missed = match_alerts(
        alert_times=[12.0, 20.0, 31.0],
        episodes=[(10.0, 16.0), (30.0, 35.0)],
        max_delay_seconds=5.0,
    )

    assert delays == [2.0, 1.0]
    assert false_alerts == 1
    assert missed == 0


def test_early_episode_requires_separate_calibration():
    with tempfile.TemporaryDirectory() as directory:
        annotations = Path(directory) / "annotations.csv"
        annotations.write_text(
            "video,episode_start_s,episode_end_s\nclip.mp4,2,4\n",
            encoding="utf-8",
        )

        try:
            _read_annotations(annotations)
        except ValueError as exc:
            assert "calibration" in str(exc).lower()
        else:
            raise AssertionError("Un épisode pendant la calibration doit demander une calibration séparée.")

        grouped = _read_annotations(annotations, allow_early_episodes=True)
        assert list(grouped.values()) == [[(2.0, 4.0)]]


def test_video_calibration_uses_requested_start_offset():
    class FakeCapture:
        def __init__(self):
            self.index = 0

        def isOpened(self):
            return True

        def get(self, _property):
            return 2.0

        def read(self):
            if self.index >= 10:
                return False, None
            frame = np.array([[[self.index]]], dtype=np.uint8)
            self.index += 1
            return True, frame

        def release(self):
            pass

    class FakeExtractor:
        def __init__(self):
            self.frame_indices = []

        def extract_with_landmarks(self, frame):
            self.frame_indices.append(int(frame[0, 0, 0]))
            return None, np.array([0.3, 0.05, 2.0, -3.0, 1.0])

    capture = FakeCapture()
    extractor = FakeExtractor()
    with patch.object(calibration_module.cv2, "VideoCapture", return_value=capture):
        calibration_module.calibrate_from_video(
            "neutral.mp4", extractor, duration_seconds=2, min_samples=4, start_seconds=1
        )

    assert extractor.frame_indices == [2, 3, 4, 5]


def test_night_mode_preserves_frame_shape_and_type():
    frame = np.full((32, 48, 3), 15, dtype=np.uint8)

    enhanced = _prepare_frame(frame, night_mode=True)

    assert enhanced.shape == frame.shape
    assert enhanced.dtype == np.uint8


def test_central_dms_config_is_complete_and_experimental_values_are_loaded():
    from src.config import DMS_CONFIG

    assert DMS_CONFIG["warning_threshold"] == 25.0
    assert DMS_CONFIG["high_threshold"] == 55.0
    assert DMS_CONFIG["eye_closed_hold_seconds"] == 0.7
    assert DMS_CONFIG["perclos_window_seconds"] == 20.0
