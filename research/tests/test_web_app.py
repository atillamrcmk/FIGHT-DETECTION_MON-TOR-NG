"""Arayüz sunucusu: güvenlik sınırı, analiz, karar ve canlı izleme."""

from __future__ import annotations

import http.client
import json
import threading
import time
from urllib.parse import quote

import cv2
import numpy as np
import pytest

from research.long_video.job import JobError, read_json, write_json
from research.long_video.web_app import AppServer, Engine
from research.tests.test_long_video import CONFIG, FakeExtractor, fake_head, make_video


class ImageExtractor(FakeExtractor):
    """Canlı ekranda gösterilecek "modelin gördüğü" kareleri de verir."""

    def prepare(self, window):
        return np.stack([cv2.resize(frame, (64, 48)) for frame in window.frames])[None]

    def infer(self, batch):
        moves = np.abs(np.diff(batch.astype(np.float32), axis=2)).mean(axis=(2, 3, 4, 5))
        return moves[:, :, None]


class Client:
    def __init__(self, server) -> None:
        self.server, self.cookie = server, None

    def call(self, method, path, body=None, **headers):
        link = http.client.HTTPConnection("127.0.0.1", self.server.server_port, timeout=20)
        if self.cookie:
            headers.setdefault("Cookie", self.cookie)
        if method == "POST":
            headers.setdefault("Content-Type", "application/json")
        link.request(method, path, json.dumps(body or {}) if method == "POST" else None, headers)
        answer = link.getresponse()
        data = answer.read()
        link.close()
        if "json" in (answer.getheader("Content-Type") or ""):
            data = json.loads(data)
        return answer.status, data, answer

    def login(self):
        _s, _d, answer = self.call("GET", self.server.entry.split(str(self.server.server_port), 1)[1])
        self.cookie = answer.getheader("Set-Cookie").split(";")[0]
        return self


@pytest.fixture()
def app(tmp_path):
    write_json(tmp_path / "config.json", {"profiles": {"slowfast_r50_dengeli": CONFIG, "slowfast_r50_tarama": CONFIG}})
    engine = Engine([tmp_path / "isler"], tmp_path / "config.json", "cpu", extractor=FakeExtractor(), head=fake_head)
    server = AppServer(engine)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield Client(server).login()
    engine.stop_live()
    server.shutdown()


def wait(app):
    for _ in range(400):
        data = app.call("GET", "/api/overview")[1]
        if data["running"] is None:
            return data
        time.sleep(0.05)
    raise AssertionError("analiz bitmedi")


def analyzed(app, video):
    status, data, _ = app.call("POST", "/api/analyze", {"path": str(video), "profile": "dengeli"})
    assert status == 200, data
    overview = wait(app)
    assert overview["failed"] is None
    return quote(data["id"])


def test_only_the_app_window_is_served(app):
    stranger = Client(app.server)
    assert stranger.call("GET", "/api/overview")[0] == 403
    assert stranger.call("GET", "/giris?anahtar=yanlis")[0] == 403
    assert app.call("GET", "/api/overview", Host="saldirgan.example")[0] == 403
    assert app.call("POST", "/api/stop", Origin="http://saldirgan.example")[0] == 403
    assert app.call("POST", "/api/stop", **{"Content-Type": "text/plain"})[0] == 400
    assert app.call("GET", "/api/overview")[0] == 200


def test_analyze_review_and_clip(app, tmp_path):
    video = make_video(tmp_path / "çekim 1.mp4")
    name = analyzed(app, video)
    status, detail, _ = app.call("GET", f"/api/jobs/{name}")
    assert status == 200 and detail["status"] == "COMPLETED" and len(detail["events"]) == 1 and detail["curve"]
    event = detail["events"][0]
    clip = f"/media/{name}/{event['event_id']}"
    status, part, answer = app.call("GET", clip + ".mp4", Range="bytes=0-99")
    assert status == 206 and len(part) == 100 and answer.getheader("Content-Range").startswith("bytes 0-99/")
    assert app.call("GET", clip + ".jpg")[1][:2] == b"\xff\xd8"
    choice = {"event_id": event["event_id"], "decision": "ONAY", "reviewer": "Deneme"}
    assert app.call("POST", f"/api/jobs/{name}/review", choice)[1]["events"][0]["review_status"] == "ONAY"
    assert app.call("POST", f"/api/jobs/{name}/review", {**choice, "reviewer": " "})[0] == 409
    assert app.call("GET", "/api/overview")[1]["jobs"][0]["reviewed_count"] == 1
    # Aynı video yeniden taranmaz.
    assert quote(app.call("POST", "/api/analyze", {"path": str(video), "profile": "dengeli"})[1]["id"]) == name
    assert app.call("GET", "/api/overview")[1]["running"] is None


def test_paths_outside_results_are_refused(app, tmp_path):
    name = analyzed(app, make_video(tmp_path / "a.mp4", seconds=12))
    for path in ("/api/jobs/..%2F..", f"/media/{name}/..%2F..%2Fjob.mp4", "/assets/..%2F..%2Fpackage.json", "/job.json"):
        assert app.call("GET", path)[0] == 404
    assert app.call("POST", "/api/analyze", {"path": str(tmp_path / "config.json"), "profile": "dengeli"})[0] == 409


def test_stop_then_resume(app, tmp_path):
    engine = app.server.engine
    video = make_video(tmp_path / "uzun.mp4", seconds=40)
    slow = engine._extractor.infer
    engine._extractor.infer = lambda batch: (time.sleep(0.15), slow(batch))[1]
    name = app.call("POST", "/api/analyze", {"path": str(video), "profile": "dengeli"})[1]["id"]
    while not (engine.running["watch"] and engine.running["watch"].points):
        time.sleep(0.02)
    with pytest.raises(JobError):
        engine.start(video, "dengeli")
    app.call("POST", "/api/stop")
    assert wait(app)["jobs"][0]["status"] == "PAUSED"
    half = read_json(engine.folder(name) / "job.json")["next_window"]
    assert 0 < half < 38
    app.call("POST", f"/api/jobs/{quote(name)}/resume")
    assert wait(app)["jobs"][0]["status"] == "COMPLETED"


def test_live_steps_stream(app, tmp_path):
    name = analyzed(app, make_video(tmp_path / "a.mp4"))
    app.server.engine._extractor = ImageExtractor()
    live = app.call("POST", f"/api/jobs/{name}/live", {"start_s": 6, "end_s": 14})[1]
    steps = []
    while True:
        step = app.call("GET", f"/api/live/{live['session']}")[1]
        if step["kind"] == "end":
            break
        assert step["kind"] in {"step", "wait"}
        steps += [step] if step["kind"] == "step" else []
    assert steps[0]["start_s"] == 6 and steps[-1]["end_s"] <= 14 and steps[-1]["events"]
    times = [frame["t"] for step in steps for frame in step["frames"]]
    assert times == sorted(set(times))
