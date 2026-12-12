"""CHAD arşivinden (Apache-2.0, 82 GB) yalnızca seçilen dosyaları HTTP aralık isteğiyle alır."""

from __future__ import annotations

import io
import sys
import urllib.request
import zipfile
from pathlib import Path

IDS = {"videos": "13am4hfhicErcozAYgkmQm02_K-cCmtkQ", "meta": "1g01Ay86cuPmKGsrfxddxwA1uG_7bFFmu"}


class Remote(io.RawIOBase):
    def __init__(self, file_id: str) -> None:
        self.url = f"https://drive.usercontent.google.com/download?id={file_id}&export=download&confirm=t"
        self.position = 0
        with urllib.request.urlopen(urllib.request.Request(self.url, headers={"Range": "bytes=0-0"}), timeout=60) as reply:
            if reply.status != 206:
                raise RuntimeError("Sunucu aralık isteğini desteklemiyor veya indirme kotası dolu.")
            self.size = int(reply.headers["Content-Range"].split("/")[1])

    def seekable(self) -> bool:
        return True

    def readable(self) -> bool:
        return True

    def tell(self) -> int:
        return self.position

    def seek(self, offset: int, whence: int = 0) -> int:
        self.position = offset + (0, self.position, self.size)[whence]
        return self.position

    def readinto(self, buffer) -> int:
        count = min(len(buffer), self.size - self.position)
        if count <= 0:
            return 0
        header = {"Range": f"bytes={self.position}-{self.position + count - 1}"}
        with urllib.request.urlopen(urllib.request.Request(self.url, headers=header), timeout=120) as reply:
            if reply.status != 206:
                raise RuntimeError("Aralık isteği reddedildi.")
            data = reply.read()
        buffer[: len(data)] = data
        self.position += len(data)
        return len(data)


def archive(name: str) -> zipfile.ZipFile:
    return zipfile.ZipFile(io.BufferedReader(Remote(IDS[name]), buffer_size=16 << 20))


def save(source: zipfile.ZipFile, member: str, folder: Path) -> Path:
    """Arşivdeki yolu kullanmaz, yalnızca dosya adını alır. Dışarı yazma olmaz."""
    target = folder / Path(member).name
    if not target.is_file():
        folder.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".part")
        with source.open(member) as reader, partial.open("wb") as handle:
            while block := reader.read(4 << 20):
                handle.write(block)
        partial.replace(target)
        print(target.name, target.stat().st_size, flush=True)
    return target


if __name__ == "__main__":
    with archive(sys.argv[1]) as source:
        for item in source.infolist():
            print(item.file_size, item.filename)
