from __future__ import annotations

from pathlib import Path


def probe_sample(path: Path) -> dict:
    """Dosyayı değiştirmez. Açılamayan kaydı silmez."""
    path = Path(path)
    result = {
        "exists": path.is_file(),
        "opened": False,
        "fps": None,
        "frame_count": None,
        "width": None,
        "height": None,
        "duration_ms": None,
        "codec": None,
        "readable_frame": False,
        "validation_status": "INVALID",
        "error": "",
    }
    if not result["exists"]:
        result["error"] = "Dosya yok."
        return result
    import cv2

    capture = cv2.VideoCapture(str(path))
    if not capture.isOpened():
        capture.release()
        result["error"] = "Decoder açamadı."
        return result
    result["opened"] = True
    fps = float(capture.get(cv2.CAP_PROP_FPS) or 0.0)
    count = int(capture.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    fourcc = int(capture.get(cv2.CAP_PROP_FOURCC) or 0)
    codec = "".join(chr((fourcc >> (8 * i)) & 0xFF) for i in range(4)).strip()
    ok, frame = capture.read()
    capture.release()
    result["fps"] = fps if fps > 0 else None
    result["frame_count"] = count if count > 0 else None
    result["width"] = width if width > 0 else None
    result["height"] = height if height > 0 else None
    if result["fps"] and result["frame_count"]:
        result["duration_ms"] = int(round(result["frame_count"] * 1000.0 / result["fps"]))
    result["codec"] = codec or None
    result["readable_frame"] = bool(ok and frame is not None)
    if result["readable_frame"] and result["fps"] and result["duration_ms"] and result["width"] and result["height"]:
        result["validation_status"] = "VALID"
    else:
        result["error"] = "Süre, FPS, çözünürlük veya ilk kare geçersiz."
    return result
