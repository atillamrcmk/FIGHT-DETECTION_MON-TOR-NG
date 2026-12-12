"""Uzun video modülü testleri. Sentetik video kullanır, model ağırlığı ve ağ gerektirmez."""

from __future__ import annotations

import csv
import hashlib
import json
import threading
from fractions import Fraction
from pathlib import Path

import av
import numpy as np
import pytest

from research.long_video import job as job_module
from research.long_video import protocol
from research.long_video.clips import export_clip
from research.long_video.events import EventParams, clock, detect, timeline, uncovered
from research.long_video.job import JobError, analyze, extract, finalize, load_features, read_json, request_stop
from research.long_video.metrics import average_precision, evaluate, tiou, wilson
from research.long_video.review import decide, history, reviewed_events
from research.long_video.video import FrameReader, VideoError, iter_windows, motion_box, probe


CONFIG = {
    "model_id": "fake",
    "window_s": 2.0,
    "stride_s": 1.0,
    "scorer": {"type": "fake", "view": "full"},
    "events": EventParams(enter=0.5, smooth_s=1.0).to_dict(),
    "clip_margin_s": 1.0,
}


class FakeExtractor:
    """Hareket miktarını özellik olarak verir. Gerçek modelin arayüzünü taşır."""

    views = ("full",)
    window_s, stride_s, sample_fps, batch = 2.0, 1.0, 10.0, 4

    def prepare(self, window):
        frames = [frame[::4, ::4].astype(np.float32) for frame in window.frames]
        moves = [float(np.abs(b - a).mean()) for a, b in zip(frames, frames[1:])] or [0.0]
        return np.array([[np.mean(moves), window.start_s]], dtype=np.float32)

    def infer(self, batch):
        return batch


def fake_head(features):
    return np.clip(features[:, 0] / 4.0, 0.0, 1.0)


def make_video(path: Path, seconds: float = 20, fps: int = 20, busy=((8, 12),), times=None) -> Path:
    """`busy` aralığında hızla hareket eden kare bulunan sessiz kayıt üretir."""
    codec = "mpeg4" if path.suffix == ".avi" else "libx264"
    base = Fraction(1, fps)
    times = times if times is not None else [i / fps for i in range(int(seconds * fps))]
    with av.open(str(path), "w") as output:
        stream = output.add_stream(codec, rate=fps)
        stream.width, stream.height, stream.pix_fmt = 160, 120, "yuv420p"
        stream.codec_context.time_base = base
        stream.gop_size = 25
        for number, time_s in enumerate(times):
            image = np.full((120, 160, 3), 60, dtype=np.uint8)
            if any(low <= time_s < high for low, high in busy):
                left = (number * 37) % 110
                image[30:80, left : left + 50] = 240
            frame = av.VideoFrame.from_ndarray(image, format="rgb24")
            frame.pts = int(round(time_s * fps))
            frame.time_base = base
            output.mux(stream.encode(frame))
        output.mux(stream.encode(None))
    return path


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(video: Path, folder: Path, **options) -> dict:
    return analyze(video, folder, CONFIG, device="cpu", extractor=FakeExtractor(), head=fake_head, **options)


@pytest.mark.parametrize("suffix", [".mp4", ".avi", ".mkv"])
def test_end_to_end_for_each_container(tmp_path, suffix) -> None:
    video = make_video(tmp_path / f"kayit{suffix}")
    before = digest(video)
    updates = []
    summary = run(video, tmp_path / "is", progress=updates.append)
    assert summary["status"] == "COMPLETED"
    assert summary["event_count"] == 1
    result = read_json(tmp_path / "is/events.json")
    event = result["events"][0]
    assert tiou((event["start_s"], event["end_s"]), (8, 12)) > 0.5
    assert event["source_sha256"] == before == digest(video)
    assert updates[-1]["percent"] == pytest.approx(100, abs=6)
    assert "kanıtı değildir" in result["disclaimer"]
    clip = tmp_path / "is" / event["clip_file"]
    assert digest(clip) == event["clip"]["sha256"]
    sidecar = read_json(clip.with_suffix(".json"))
    assert sidecar["source_file"] == video.name and sidecar["start_s"] == event["start_s"]
    with (tmp_path / "is/events.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows[0]["event_id"] == event["event_id"] and rows[0]["review_status"] == "BEKLIYOR"


def test_paused_job_resumes_to_identical_result(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(job_module, "CHUNK_WINDOWS", 4)
    video = make_video(tmp_path / "kayit.mkv", seconds=30, busy=((5, 9), (20, 25)))
    run(video, tmp_path / "tek")
    sessions = 0
    while True:
        state = extract(video, tmp_path / "parca", CONFIG, device="cpu", extractor=FakeExtractor(), stop_after_chunks=1)
        sessions += 1
        if state["status"] == "EXTRACTED":
            break
        assert state["status"] == "PAUSED"
        with pytest.raises(JobError):
            finalize(tmp_path / "parca", CONFIG, head=fake_head)
        assert sessions < 40
    assert sessions > 2
    finalize(tmp_path / "parca", CONFIG, head=fake_head)
    whole, split = load_features(tmp_path / "tek"), load_features(tmp_path / "parca")
    for key in whole:
        np.testing.assert_array_equal(whole[key], split[key])
    left = [(e["start_s"], e["end_s"], e["score"]) for e in read_json(tmp_path / "tek/events.json")["events"]]
    right = [(e["start_s"], e["end_s"], e["score"]) for e in read_json(tmp_path / "parca/events.json")["events"]]
    assert left == right and len(left) == 2


def test_stop_request_pauses_running_job(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(job_module, "CHUNK_WINDOWS", 2)
    video = make_video(tmp_path / "kayit.mp4", seconds=30)
    folder = tmp_path / "is"

    def stop_once(_info) -> None:
        request_stop(folder)

    state = extract(video, folder, CONFIG, device="cpu", extractor=FakeExtractor(), progress=stop_once)
    assert state["status"] == "PAUSED"
    assert 0 < state["next_window"] < 28
    assert not (folder / "stop.request").exists() and not (folder / "job.lock").exists()


def test_failure_is_recorded_and_can_be_retried(tmp_path) -> None:
    video = make_video(tmp_path / "kayit.mp4")

    class Broken(FakeExtractor):
        def infer(self, batch):
            raise RuntimeError("bellek bitti")

    with pytest.raises(RuntimeError):
        extract(video, tmp_path / "is", CONFIG, device="cpu", extractor=Broken())
    assert read_json(tmp_path / "is/job.json")["status"] == "FAILED"
    assert run(video, tmp_path / "is")["status"] == "COMPLETED"


def test_job_folder_rejects_other_video_or_model(tmp_path) -> None:
    first = make_video(tmp_path / "a.mp4")
    second = make_video(tmp_path / "b.mp4", busy=((2, 5),))
    run(first, tmp_path / "is")
    with pytest.raises(JobError, match="başka bir video"):
        run(second, tmp_path / "is")
    with pytest.raises(JobError, match="model ayarıyla"):
        extract(first, tmp_path / "is", {**CONFIG, "window_s": 4.0}, device="cpu", extractor=FakeExtractor())


def test_recording_gap_keeps_original_time_and_is_reported(tmp_path) -> None:
    times = [i / 20 for i in range(200)] + [60 + i / 20 for i in range(200)]
    video = make_video(tmp_path / "bosluk.mkv", busy=((63, 67),), times=times)
    run(video, tmp_path / "is")
    result = read_json(tmp_path / "is/events.json")
    assert len(result["events"]) == 1
    event = result["events"][0]
    assert tiou((event["start_s"], event["end_s"]), (63, 67)) > 0.5
    gap = max(result["not_analyzed"], key=lambda item: item["end_s"] - item["start_s"])
    assert gap["start_s"] <= 12 and gap["end_s"] >= 58
    assert event["clip"]["source_start_s"] >= 60


def test_window_memory_is_bounded(tmp_path) -> None:
    video = make_video(tmp_path / "kayit.mp4", seconds=40)
    sizes = [len(w.frames) for w in iter_windows(FrameReader(video), window_s=2, stride_s=1, sample_fps=10)]
    assert len(sizes) == 39
    assert max(sizes) <= 20


def test_seek_start_matches_sequential_read(tmp_path) -> None:
    for suffix in (".mp4", ".avi", ".mkv"):
        video = make_video(tmp_path / f"kayit{suffix}", seconds=15)
        whole = [t for t, _f in FrameReader(video).frames() if t >= 7.3]
        jumped = [t for t, _f in FrameReader(video).frames(7.3)]
        assert jumped == whole


def test_corrupt_bytes_are_counted_not_fatal(tmp_path) -> None:
    video = make_video(tmp_path / "bozuk.avi", seconds=20)
    data = bytearray(video.read_bytes())
    middle = len(data) // 2
    data[middle : middle + 400] = b"\xff" * 400
    video.write_bytes(bytes(data))
    summary = run(video, tmp_path / "is", clips=False)
    assert summary["status"] == "COMPLETED"


def test_unreadable_and_unsupported_files(tmp_path) -> None:
    fake = tmp_path / "sahte.mp4"
    fake.write_bytes(b"video degil")
    with pytest.raises(VideoError):
        probe(fake)
    other = tmp_path / "belge.txt"
    other.write_text("x", encoding="utf-8")
    with pytest.raises(VideoError, match="Desteklenmeyen"):
        probe(other)
    with pytest.raises(VideoError, match="bulunamadı"):
        probe(tmp_path / "yok.mp4")


def test_clip_starts_at_requested_time(tmp_path) -> None:
    video = make_video(tmp_path / "kayit.mkv", seconds=20)
    info = export_clip(video, tmp_path / "klip.mp4", 7.35, 10.0)
    assert info["source_start_s"] == pytest.approx(7.35, abs=0.051)
    assert info["source_end_s"] == pytest.approx(10.0, abs=0.051)
    with av.open(str(tmp_path / "klip.mp4")) as container:
        frames = [float(f.pts * f.time_base) for f in container.decode(video=0)]
    assert len(frames) == info["frames"]
    assert frames[-1] - frames[0] == pytest.approx(2.65, abs=0.06)
    with pytest.raises(VideoError, match="kaynak video olamaz"):
        export_clip(video, video, 1, 2)


def test_motion_box_finds_small_moving_area() -> None:
    frames = []
    for number in range(8):
        image = np.full((480, 640, 3), 90, dtype=np.uint8)
        image[350:400, 500 + 8 * (number % 2) : 530 + 8 * (number % 2)] = 250
        frames.append(image)
    left, top, right, bottom = motion_box(frames)
    assert left <= 500 and right >= 538 and top <= 350 and bottom >= 400
    assert (right - left) < 320
    assert motion_box([frames[0]] * 5) == (0, 0, 640, 480)


def test_hysteresis_merge_and_minimum_duration() -> None:
    values = np.zeros(60)
    values[10:14] = 0.9
    values[14:16] = 0.45
    values[17:20] = 0.9
    values[40] = 0.9
    params = EventParams(enter=0.5, exit_ratio=0.8, smooth_s=1.0, min_duration_s=2.0, merge_gap_s=3.0)
    events = detect(values, 1.0, params)
    assert [(e["start_s"], e["end_s"]) for e in events] == [(10.0, 20.0)]


def test_missing_scores_split_events_and_are_listed() -> None:
    _times, values = timeline(np.array([0.0, 1.0, 5.0]), np.array([2.0, 3.0, 7.0]), np.array([0.9, 0.9, 0.9]), 1.0)
    assert uncovered(values, 1.0) == [{"start_s": 3.0, "end_s": 5.0}]
    events = detect(values, 1.0, EventParams(enter=0.5, smooth_s=1.0, merge_gap_s=0.0))
    assert len(events) == 2


def test_clock_format() -> None:
    assert clock(3723.4567) == "01:02:03.457"


def test_event_metrics_count_miss_false_alarm_and_unlabelled() -> None:
    video = {
        "references": [[10, 20], [50, 60]],
        "scored": [[0, 100]],
        "predictions": [
            {"start_s": 11, "end_s": 21, "score": 0.9},
            {"start_s": 70, "end_s": 75, "score": 0.8},
            {"start_s": 200, "end_s": 210, "score": 0.95},
        ],
    }
    result = evaluate([video], 0.3)
    assert (result["matched"], result["missed"], result["false_alarms"]) == (1, 1, 1)
    assert result["predictions_in_unlabelled_time"] == 1
    assert result["f1"] == pytest.approx(0.5)
    assert result["start_error_mean_abs_s"] == pytest.approx(1.0)


def test_duplicate_detection_is_false_alarm_and_giant_event_does_not_match() -> None:
    double = {"references": [[10, 20]], "scored": [[0, 100]], "predictions": [
        {"start_s": 10, "end_s": 20, "score": 0.9}, {"start_s": 10, "end_s": 19, "score": 0.8}]}
    assert evaluate([double], 0.3)["false_alarms"] == 1
    giant = {"references": [[10, 20]], "scored": [[0, 100]], "predictions": [{"start_s": 0, "end_s": 100, "score": 0.9}]}
    result = evaluate([giant], 0.3)
    assert result["recall"] == 0 and result["any_overlap_recall"] == 1


def test_average_precision_ranks_by_score() -> None:
    good = {"start_s": 10, "end_s": 20, "score": 0.9}
    bad = {"start_s": 40, "end_s": 50, "score": 0.5}
    video = {"references": [[10, 20]], "scored": [[0, 100]], "predictions": [good, bad]}
    assert average_precision([video], 0.5) == pytest.approx(1.0)
    video["predictions"] = [{**good, "score": 0.4}, bad]
    assert average_precision([video], 0.5) == pytest.approx(0.5)
    assert average_precision([{"references": [], "scored": [[0, 9]], "predictions": [bad]}], 0.5) is None


def test_no_reference_means_no_recall_claim() -> None:
    result = evaluate([{"references": [], "scored": [[0, 3600]], "predictions": []}], 0.3)
    assert result["recall"] is None and result["f1"] is None and result["precision"] is None
    assert wilson(0, 0) is None
    low, high = wilson(4, 4)
    assert low < 0.6 and high == pytest.approx(1.0)


def test_review_is_append_only_and_survives_finalize(tmp_path) -> None:
    folder = tmp_path / "is"
    run(make_video(tmp_path / "kayit.mp4"), folder)
    event = read_json(folder / "events.json")["events"][0]["event_id"]
    assert reviewed_events(folder)[0]["review_status"] == "BEKLIYOR"
    decide(folder, event, "RET", "sicil-1", "itişme yok")
    decide(folder, event, "ONAY", "sicil-2")
    finalize(folder, CONFIG, head=fake_head)
    assert reviewed_events(folder)[0]["review_status"] == "ONAY"
    assert [row["decision"] for row in history(folder)] == ["RET", "ONAY"]
    with pytest.raises(JobError):
        decide(folder, event, "ONAY", " ")
    with pytest.raises(JobError):
        decide(folder, "ARALIK-yok", "ONAY", "sicil-1")
    with pytest.raises(JobError, match="rol veya kusur"):
        decide(folder, event, "ONAY", "sicil-1", "soldaki saldırgan")
    assert len(history(folder)) == 2


def test_csv_cells_cannot_become_formulas() -> None:
    assert job_module.safe_cell("=HYPERLINK(1)") == "'=HYPERLINK(1)"
    assert job_module.safe_cell(-1.5) == -1.5


def test_sealed_external_dataset_is_refused(tmp_path) -> None:
    with pytest.raises(JobError, match="Kilitli"):
        extract(Path("research/datasets/raw/surveillance_fight/fight/x.mp4"), tmp_path / "is", CONFIG)


def test_second_process_cannot_use_same_job(tmp_path, monkeypatch) -> None:
    folder = tmp_path / "is"
    folder.mkdir()
    (folder / "job.lock").write_text("4", encoding="utf-8")
    import psutil

    monkeypatch.setattr(psutil, "pid_exists", lambda _pid: True)
    with pytest.raises(JobError, match="başka bir süreçte"):
        extract(make_video(tmp_path / "kayit.mp4"), folder, CONFIG, device="cpu", extractor=FakeExtractor())


def test_worker_thread_does_not_leak(tmp_path) -> None:
    before = threading.active_count()
    extract(make_video(tmp_path / "k.mp4", seconds=30), tmp_path / "is", CONFIG, device="cpu", extractor=FakeExtractor())
    assert threading.active_count() <= before


def test_behave_parser_merges_fights_and_keeps_unlabelled_time_out() -> None:
    text = "\n".join(
        [
            "[1] [0] ;1010 ;1060 ;Fight",
            "[1] [0] ;1060 ;1110 ;Fight",
            "[1] [0] ;1500 ;1600 ;Chase",
            "[1] [0] ;1700 ;1650 ;InGroup",
            "[1] [0] ;9000 ;9100 ;Fight",
        ]
    )
    fights, labelled, broken = protocol.parse_behave(text, 1000, 2000)
    assert fights == [[0.4, 4.44]]
    assert labelled == [[0.4, 4.44], [20.0, 24.04]]
    assert broken == 1


def test_protocol_detects_manual_edit_and_single_test_opening(tmp_path) -> None:
    videos = [{"video_id": "a", "split": "development"}]
    body = json.dumps(videos, sort_keys=True).encode()
    manifest = tmp_path / protocol.MANIFEST
    manifest.parent.mkdir(parents=True)
    manifest.write_text(json.dumps({"videos": videos, "videos_sha256": hashlib.sha256(body).hexdigest()}), encoding="utf-8")
    assert len(protocol.load(tmp_path, "development")) == 1
    videos[0]["split"] = "test"
    manifest.write_text(json.dumps({"videos": videos, "videos_sha256": hashlib.sha256(body).hexdigest()}), encoding="utf-8")
    with pytest.raises(JobError, match="elle değiştirilmiş"):
        protocol.load(tmp_path, "test")
    (tmp_path / protocol.RESULTS).mkdir(parents=True)
    (tmp_path / protocol.RESULTS / "test.json").write_text("{}", encoding="utf-8")
    (tmp_path / protocol.CONFIG).parent.mkdir(parents=True)
    (tmp_path / protocol.CONFIG).write_text("{}", encoding="utf-8")
    with pytest.raises(JobError, match="bir kez açıldı"):
        protocol.test(tmp_path, "cpu")
    with pytest.raises(JobError, match="yeniden seçim"):
        protocol.select(tmp_path, "cpu")


def test_runner_refuses_sealed_scoring() -> None:
    from research.runner.execute import TASKS, run_task

    assert "evaluate-long-video" in TASKS
    with pytest.raises(RuntimeError, match="Kilitli"):
        run_task("evaluate-long-video", {"allow_sealed_scoring": True}, Path("."))


def test_missing_backbone_weight_never_downloads(tmp_path, monkeypatch) -> None:
    import torch

    from research.long_video.models import BackboneExtractor

    def refuse(*_args, **_kwargs):
        raise AssertionError("ağ kullanıldı")

    monkeypatch.setattr(torch.hub, "get_dir", lambda: str(tmp_path))
    monkeypatch.setattr("urllib.request.urlopen", refuse)
    with pytest.raises(FileNotFoundError, match="internetten indirmez"):
        BackboneExtractor("x3d_m", torch.device("cpu"), 2.0, 1.0)


def test_live_engine_alarm_frames_become_spans() -> None:
    rows = [
        {"timestamp_ms": i * 1000, "frame_duration_ms": 1000.0, "risk_level": "ALARM" if i in (2, 3, 5, 20) else "UYARI", "risk_score": 60.0 + i}
        for i in range(30)
    ]
    spans = protocol.alarm_spans(rows)
    assert [(s["start_s"], s["end_s"]) for s in spans] == [(2.0, 6.0), (20.0, 21.0)]
    assert spans[0]["score"] == pytest.approx(0.65)


def test_motion_boxes_second_region_avoids_first():
    from research.long_video.video import motion_boxes

    frames = [np.zeros((200, 400, 3), np.uint8) for _ in range(4)]
    for index, frame in enumerate(frames):
        frame[20:60, 20 + index * 5 : 60 + index * 5] = 255
        frame[120:160, 300 + index * 3 : 340 + index * 3] = 255
    first, second = motion_boxes(frames, 2)
    assert first != second
    assert (first[0] < 200) != (second[0] < 200)


def test_combine_view_aggregation_and_camera_offset():
    from research.long_video.models import combine

    logits = np.array([[-4.0, 2.0, 0.0], [-5.0, -6.0, -4.0], [1.0, 1.0, 1.0]])
    valid = np.array([True, True, False])
    assert np.allclose(combine(logits, valid, "max", 0.0)[:2], [2.0, -4.0])
    assert np.isnan(combine(logits, valid, "max", 0.0)[2])
    shifted = combine(logits, valid, "max", 1.0)
    # Medyan -1, eşik -3: kayma 2 birimdir.
    assert np.allclose(shifted[:2], [0.0, -6.0])


def test_window_labels_ignore_boundaries_and_unlabelled_time():
    from research.long_video.train_v2 import window_labels

    data = {"start": np.array([0.0, 1.0, 2.0, 3.0, 8.0]), "end": np.array([2.0, 3.0, 4.0, 5.0, 10.0]), "valid": np.array([True] * 5)}
    video = {"references": [[2.5, 6.0]], "scored": [[0.0, 7.0]]}
    assert window_labels(data, video).tolist() == [0, -1, 1, 1, -1]


def test_subtract_removes_unsure_spans():
    from research.long_video.final_v2 import subtract

    assert subtract([0.0, 10.0], [[2.0, 3.0], [5.0, 6.0]]) == [[0.0, 2.0], [3.0, 5.0], [6.0, 10.0]]


def test_live_steps_end_with_same_interval_as_normal_analysis(tmp_path):
    from research.long_video.live_view import live_steps

    video = make_video(tmp_path / "kayit.mp4")
    run(video, tmp_path / "is")
    steps = list(live_steps(video, CONFIG, device="cpu", extractor=FakeExtractor(), head=fake_head))
    saved = read_json(tmp_path / "is/events.json")["events"]
    assert [(e["start_s"], e["end_s"]) for e in steps[-1].events] == [(e["start_s"], e["end_s"]) for e in saved]
    part = list(live_steps(video, CONFIG, start_s=6, end_s=14, device="cpu", extractor=FakeExtractor(), head=fake_head))
    assert part[0].start_s == 6 and part[-1].end_s <= 14
