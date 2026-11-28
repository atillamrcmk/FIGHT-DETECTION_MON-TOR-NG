from __future__ import annotations

import queue
import threading
import time
from pathlib import Path
from typing import Any


class PlaybackHub:
    """Video karelerini arayüz iş parçacığının dışında okur."""

    def __init__(self) -> None:
        self._commands: queue.Queue = queue.Queue()
        self.frames: queue.Queue = queue.Queue(maxsize=16)
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._loop, name="incident-playback", daemon=True)
        self._thread.start()

    def submit(self, command: dict[str, Any]) -> None:
        self._commands.put(command)

    def poll(self) -> list[dict[str, Any]]:
        items = []
        while True:
            try:
                items.append(self.frames.get_nowait())
            except queue.Empty:
                break
        return items

    def close(self) -> None:
        self._stop.set()
        self.submit({"cmd": "stop"})

    def _emit(self, message: dict[str, Any]) -> None:
        try:
            self.frames.put_nowait(message)
        except queue.Full:
            try:
                self.frames.get_nowait()
            except queue.Empty:
                pass
            try:
                self.frames.put_nowait(message)
            except queue.Full:
                pass

    def _loop(self) -> None:
        import cv2

        caps: dict[str, Any] = {}
        state: dict[str, dict[str, Any]] = {}
        while not self._stop.is_set():
            while True:
                try:
                    command = self._commands.get_nowait()
                except queue.Empty:
                    break
                if command.get("cmd") == "stop":
                    self._stop.set()
                    break
                self._handle(command, caps, state, cv2)
            now = time.perf_counter()
            moving = False
            for source_id, item in list(state.items()):
                if not item.get("playing"):
                    continue
                if now < item.get("next", 0.0):
                    continue
                frame = self._read(caps.get(source_id), item, cv2)
                if frame is None:
                    item["playing"] = False
                    self._emit({"type": "ended", "source_id": source_id})
                    continue
                self._emit_frame(source_id, item, frame)
                fps = max(1.0, float(item.get("fps") or 25.0))
                rate = max(0.25, float(item.get("rate") or 1.0))
                item["next"] = now + (1.0 / fps) / rate
                moving = True
            time.sleep(0.008 if moving else 0.03)
        for capture in caps.values():
            capture.release()

    def _handle(self, command: dict[str, Any], caps: dict, state: dict, cv2) -> None:
        cmd = command.get("cmd")
        source_id = str(command.get("source_id") or "")
        if cmd == "open":
            path = str(command["path"])
            capture = cv2.VideoCapture(path)
            if not capture.isOpened():
                capture.release()
                capture = cv2.VideoCapture(path, cv2.CAP_FFMPEG)
            if not capture.isOpened():
                capture.release()
                self._emit({"type": "error", "source_id": source_id, "message": f"Video açılamadı: {Path(path).name}"})
                return
            if source_id in caps:
                caps[source_id].release()
            caps[source_id] = capture
            state[source_id] = {
                "fps": float(command.get("fps") or 25.0),
                "frame_index": 0,
                "playing": False,
                "rate": float(command.get("rate") or 1.0),
                "loop": None,
            }
            ok, frame = capture.read()
            if ok and frame is not None:
                state[source_id]["frame_index"] = 0
                self._emit_frame(source_id, state[source_id], frame)
            return
        item = state.get(source_id)
        if item is None or source_id not in caps:
            return
        if cmd == "play":
            item["playing"] = True
            item["rate"] = float(command.get("rate") or item["rate"])
            item["next"] = 0.0
        elif cmd == "pause":
            item["playing"] = False
        elif cmd == "rate":
            item["rate"] = float(command.get("rate") or 1.0)
        elif cmd == "seek":
            frame = self._grab(caps[source_id], item, int(command["frame"]), cv2)
            if frame is None:
                self._emit({"type": "error", "source_id": source_id, "message": "Kare okunamadı."})
            else:
                self._emit_frame(source_id, item, frame)
        elif cmd == "step":
            item["playing"] = False
            target = max(0, int(item["frame_index"]) + int(command.get("delta") or 0))
            frame = self._grab(caps[source_id], item, target, cv2)
            if frame is not None:
                self._emit_frame(source_id, item, frame)
        elif cmd == "loop":
            item["loop"] = command.get("range")
        elif cmd == "close":
            caps[source_id].release()
            caps.pop(source_id, None)
            state.pop(source_id, None)

    def _grab(self, capture, item, frame_index: int, cv2):
        capture.set(cv2.CAP_PROP_POS_FRAMES, max(0, frame_index))
        ok, frame = capture.read()
        if not ok or frame is None:
            return None
        item["frame_index"] = max(0, frame_index)
        return frame

    def _read(self, capture, item, cv2):
        if capture is None:
            return None
        loop = item.get("loop")
        if loop and int(item["frame_index"]) >= int(loop[1]):
            return self._grab(capture, item, int(loop[0]), cv2)
        ok, frame = capture.read()
        if not ok or frame is None:
            return None
        item["frame_index"] = int(item["frame_index"]) + 1
        return frame

    def _emit_frame(self, source_id: str, item: dict, frame) -> None:
        if not source_id:
            return
        self._emit(
            {
                "type": "frame",
                "source_id": source_id,
                "frame_index": int(item["frame_index"]),
                "frame": frame,
            }
        )
