import math
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from mobi.camera.camera_face_tracker import CameraFaceTracker, HandGesture
from mobi.config import CameraConfig
from mobi.core.rps_game import RpsChoice, RpsGame


def hand(extended):
    points = [SimpleNamespace(x=0.5, y=0.5, z=0.0) for _ in range(21)]
    for base, x in ((5, 0.45), (9, 0.48), (13, 0.51), (17, 0.54)):
        coordinates = (
            ((x, 0.45, 0), (x, 0.42, 0), (x, 0.39, 0), (x, 0.36, 0)) if base in extended
            else ((x, 0.45, 0), (x, 0.42, 0), (x, 0.43, 0.02), (x, 0.47, 0.02))
        )
        for offset, (px, py, pz) in enumerate(coordinates):
            points[base + offset] = SimpleNamespace(x=px, y=py, z=pz)
    return points


class GestureTests(unittest.TestCase):
    def setUp(self):
        self.tracker = CameraFaceTracker(CameraConfig(), mock=True)

    def test_gestures_rotated_and_mirrored(self):
        for fingers, expected in (((), HandGesture.ROCK), ((5, 9), HandGesture.SCISSORS), ((5, 9, 13, 17), HandGesture.PAPER)):
            for angle in (0, 45, 90, 180):
                for mirror in (-1, 1):
                    with self.subTest(fingers=fingers, angle=angle, mirror=mirror):
                        theta = math.radians(angle)
                        points = [SimpleNamespace(
                            x=mirror * (p.x * math.cos(theta) - p.y * math.sin(theta)),
                            y=p.x * math.sin(theta) + p.y * math.cos(theta), z=p.z,
                        ) for p in hand(fingers)]
                        self.assertEqual(self.tracker._classify_hand_rps(points), expected)

    def test_pointing_is_not_a_rock_or_scissors(self):
        self.assertEqual(self.tracker._classify_hand_rps(hand((5,))), HandGesture.UNKNOWN)

    def test_slightly_bent_scissors_are_accepted(self):
        points = hand((5, 9))
        for base in (5, 9):
            current = points[base]
            for offset, angle in enumerate((0, 35, 75), start=1):
                theta = math.radians(angle)
                current = SimpleNamespace(x=current.x + 0.03 * math.sin(theta), y=current.y - 0.03 * math.cos(theta), z=0.0)
                points[base + offset] = current
        self.assertEqual(self.tracker._classify_hand_rps(points), HandGesture.SCISSORS)

    def test_relaxation_does_not_accept_a_curled_middle_finger(self):
        points = hand((5, 9))
        base = 9
        current = points[base]
        for offset, angle in enumerate((0, 65, 130), start=1):
            theta = math.radians(angle)
            current = SimpleNamespace(x=current.x + 0.03 * math.sin(theta), y=current.y - 0.03 * math.cos(theta), z=0.0)
            points[base + offset] = current
        self.assertNotEqual(self.tracker._classify_hand_rps(points), HandGesture.SCISSORS)

    def test_invalid_landmarks_are_not_a_rock(self):
        collapsed = [SimpleNamespace(x=0.5, y=0.5, z=0.0)] * 21
        self.assertEqual(self.tracker._classify_hand_rps(collapsed), HandGesture.UNKNOWN)

    def test_small_fist_accepted_in_game_only(self):
        points = [SimpleNamespace(x=0.5 + (p.x - 0.5) * 1.5, y=0.5 + (p.y - 0.5) * 1.5, z=p.z * 1.5) for p in hand(())]
        self.tracker._hand_detector = SimpleNamespace(process=lambda frame: SimpleNamespace(
            multi_hand_landmarks=[SimpleNamespace(landmark=points)],
            multi_hand_world_landmarks=[SimpleNamespace(landmark=points)],
        ))
        self.assertEqual(self.tracker._detect_hand_gesture(None), HandGesture.UNKNOWN)
        self.assertEqual(self.tracker._detect_hand_gesture(None, rps_mode=True), HandGesture.ROCK)

    def test_game_skips_face_processing_even_when_hand_is_unknown(self):
        self.tracker.mock = False
        self.tracker._camera = SimpleNamespace(capture_array=lambda: object())
        self.tracker._face_detector = SimpleNamespace(process=lambda _: self.fail("face processing ran during RPS"))
        self.tracker.read(prioritize_hands=True)


class GameTests(unittest.TestCase):
    def test_retry_waits_for_audio_to_finish(self):
        for result in ("DRAW", "AGAIN"):
            with self.subTest(result=result):
                game = RpsGame()
                game._state = "result"
                game._state_started_at = 0.0
                game._result_text = result
                with patch("mobi.core.rps_game.time.monotonic", return_value=4.0):
                    frame = game.update(HandGesture.PAPER, audio_busy=True)
                    self.assertEqual(frame.overlay_text, result)
                    self.assertIsNone(frame.audio_cue)
                with patch("mobi.core.rps_game.time.monotonic", return_value=4.1):
                    frame = game.update(HandGesture.PAPER, audio_busy=False)
                    self.assertEqual(frame.overlay_text, "3")
                    self.assertEqual(frame.audio_cue, "countdown")
                with patch("mobi.core.rps_game.time.monotonic", return_value=5.2):
                    self.assertEqual(game.update(HandGesture.PAPER).overlay_text, "2")

    def test_win_and_lose_remain_active_during_audio(self):
        for result in ("WIN", "LOSE"):
            game = RpsGame()
            game._state = "result"
            game._result_text = result
            game._state_started_at = 0.0
            with patch("mobi.core.rps_game.time.monotonic", return_value=5.0):
                self.assertTrue(game.update(HandGesture.UNKNOWN, audio_busy=True).active)
                self.assertFalse(game.update(HandGesture.UNKNOWN, audio_busy=False).active)

    def test_result_keeps_minimum_display_time(self):
        game = RpsGame()
        game._state = "result"
        game._state_started_at = 0.0
        game._result_text = "DRAW"
        with patch("mobi.core.rps_game.time.monotonic", return_value=0.5):
            self.assertEqual(game.update(HandGesture.PAPER).overlay_text, "DRAW")

    def test_all_nine_outcomes_and_audio_cues(self):
        gestures = {RpsChoice.ROCK: HandGesture.ROCK, RpsChoice.PAPER: HandGesture.PAPER, RpsChoice.SCISSORS: HandGesture.SCISSORS}
        winning_pairs = {(RpsChoice.ROCK, RpsChoice.SCISSORS), (RpsChoice.PAPER, RpsChoice.ROCK), (RpsChoice.SCISSORS, RpsChoice.PAPER)}
        for mobi in RpsChoice:
            for user in RpsChoice:
                with self.subTest(mobi=mobi, user=user):
                    game = RpsGame()
                    game._samples = [(2.6 + i * 0.1, gestures[user]) for i in range(5)]
                    expected = "draw" if mobi == user else ("win" if (mobi, user) in winning_pairs else "lose")
                    with patch("mobi.core.rps_game.random.choice", return_value=mobi):
                        game._finish_round(3.0)
                    frame = game._result_frame()
                    self.assertEqual(frame.audio_cue, expected)
                    self.assertIn(expected.upper(), frame.overlay_text)
                    self.assertNotIn("AGAIN", frame.overlay_text)

    def test_final_gesture_wins_over_early_preparation(self):
        game = RpsGame()
        game._samples = [(i * 0.1, HandGesture.PAPER) for i in range(15)]
        game._samples += [(2.0 + i * 0.1, HandGesture.SCISSORS) for i in range(11)]
        self.assertEqual(game._stable_user_choice(3.0), RpsChoice.SCISSORS)

    def test_four_recent_consistent_frames_are_enough(self):
        game = RpsGame()
        game._samples = [(2.25 + i * 0.25, HandGesture.ROCK) for i in range(4)]
        self.assertEqual(game._stable_user_choice(3.0), RpsChoice.ROCK)

    def test_stale_or_unstable_or_lost_hand_retries(self):
        scenarios = (
            [(i * 0.1, HandGesture.ROCK) for i in range(10)],
            [(2.2 + i * 0.1, (HandGesture.ROCK, HandGesture.SCISSORS)[i % 2]) for i in range(9)],
            [(2.0 + i * 0.1, HandGesture.ROCK) for i in range(4)] + [(2.4 + i * 0.1, HandGesture.UNKNOWN) for i in range(7)],
        )
        for samples in scenarios:
            with self.subTest(samples=samples):
                game = RpsGame()
                game._samples = samples
                game._finish_round(3.0)
                frame = game._result_frame()
                self.assertEqual(frame.overlay_text, "AGAIN")
                self.assertEqual(frame.audio_cue, "again")


if __name__ == "__main__":
    unittest.main()
