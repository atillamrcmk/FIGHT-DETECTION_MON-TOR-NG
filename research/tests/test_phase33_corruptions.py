from __future__ import annotations

import numpy as np

from research.experiments.phase33.corruptions import apply_clip, eligible, frame_drop, random_erasing


def test_frame_drop_does_not_invent_frames():
    frames = [np.full((8, 8, 3), value, dtype=np.uint8) for value in range(16)]
    dropped = frame_drop(frames)
    assert len(dropped) == 16
    assert set(int(frame[0, 0, 0]) for frame in dropped) <= set(range(0, 16, 2))


def test_random_erasing_is_not_a_fixed_center_box():
    frame = np.ones((40, 40, 3), dtype=np.uint8) * 255
    first = random_erasing(frame, np.random.default_rng(1))
    second = random_erasing(frame, np.random.default_rng(2))
    assert not np.array_equal(first, second)
    assert int((first == 0).sum()) > 0


def test_clip_policy_is_reproducible():
    frames = [np.full((12, 16, 3), 80, dtype=np.uint8)]
    left = apply_clip(frames, "low_light", seed=4)
    right = apply_clip(frames, "low_light", seed=4)
    assert np.array_equal(left[0], right[0])
    assert int(left[0].mean()) < 80


def test_adoption_requires_clean_stability_and_a_real_gain():
    assert eligible(0.90, 0.90, 0.03)
    assert not eligible(0.88, 0.90, 0.05)
    assert not eligible(0.90, 0.90, 0.01)
