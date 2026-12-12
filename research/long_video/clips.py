"""İnceleme klibi yazar. Kaynak dosya yalnızca okunur."""

from __future__ import annotations

import os
from fractions import Fraction
from pathlib import Path

import av

from research.evaluation.locks import sha256_bytes
from research.long_video.video import FrameReader, VideoError


def _encoder() -> tuple[str, dict]:
    if "libx264" in av.codecs_available:
        return "libx264", {"crf": "20", "preset": "veryfast"}
    return "mpeg4", {"qscale": "3"}


def export_clip(source: Path, target: Path, start_s: float, end_s: float, *, allow_seek: bool = True) -> dict:
    """[start_s, end_s] aralığını yeniden kodlar ve kare zamanlarını korur.

    Akış kopyalama anahtar kareye yuvarlandığı için kullanılmaz: klip, bildirilen
    zamanda başlamalıdır. Yeniden kodlanan klip inceleme kopyasıdır, asıl kayıt değildir.
    """
    source, target = Path(source), Path(target)
    if source.resolve() == target.resolve():
        raise VideoError("Klip hedefi kaynak video olamaz.")
    if end_s <= start_s:
        raise VideoError("Klip aralığı geçersiz.")
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.stem + ".part" + target.suffix)
    codec, options = _encoder()
    base = Fraction(1, 90000)
    first = last = None
    count = 0
    try:
        with av.open(str(partial), "w") as output:
            stream = None
            for time_s, frame in FrameReader(source).frames(start_s, allow_seek=allow_seek):
                if time_s > end_s:
                    break
                width, height = frame.width // 2 * 2, frame.height // 2 * 2
                if stream is None:
                    stream = output.add_stream(codec, rate=30, options=options)
                    stream.width, stream.height, stream.pix_fmt = width, height, "yuv420p"
                    stream.time_base = base
                    stream.codec_context.time_base = base
                    first = time_s
                image = frame.reformat(width=stream.width, height=stream.height, format="yuv420p")
                image.pts = int(round((time_s - first) / base))
                image.time_base = base
                image.pict_type = av.video.frame.PictureType.NONE
                output.mux(stream.encode(image))
                last = time_s
                count += 1
            if stream is not None:
                output.mux(stream.encode(None))
        if count == 0:
            raise VideoError("Seçilen aralıktan kare okunamadı.")
        os.replace(partial, target)
    finally:
        partial.unlink(missing_ok=True)
    return {
        "file": target.name,
        "sha256": sha256_bytes(target),
        "source_start_s": round(float(first), 3),
        "source_end_s": round(float(last), 3),
        "frames": count,
        "codec": codec,
        "audio": False,
        "note": "Yeniden kodlanmış inceleme kopyasıdır. Asıl kayıt kaynak videodur.",
    }
