"""Açık veriyi indirir: MEVA (CC BY 4.0) ve UT-Interaction. Yalnızca araştırma için, modül bunu çağırmaz.

Kamera ayrımı model çalıştırılmadan yazıldı. Eğitim ve test kameraları kesişmez.
"""

from __future__ import annotations

import re
import sys
import urllib.request
from pathlib import Path

BUCKET = "https://mevadata-public-01.s3.amazonaws.com/"
# Kızılötesi kameralar (G474, G475, G476, G479) ve önceki testin kameraları alınmadı.
TRAIN = ("admin.G326", "bus.G340", "bus.G506", "bus.G509", "hospital.G301", "hospital.G341",
         "school.G299", "school.G328", "school.G330", "school.G339", "school.G424", "school.G639")
TEST = ("admin.G329", "bus.G331", "bus.G505", "hospital.G436", "school.G300", "school.G336", "school.G420", "school.G638")
FOLDERS = {"train": ("2018-03-07/11", "2018-03-12/10"), "test": ("2018-03-09/10",)}
PER_FOLDER = {"train": 1, "test": 2}
UT = "https://cvrc.ece.utexas.edu/SDHA2010/videos/competition_1/"
UT_FILES = ("ut-interaction_set1.zip", "ut-interaction_set2.zip", "ut-interaction_labels_110912.xls")


def save(url: str, target: Path) -> None:
    if target.is_file():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(target.name + ".part")
    with urllib.request.urlopen(url, timeout=120) as response, partial.open("wb") as handle:
        while block := response.read(1 << 20):
            handle.write(block)
    partial.replace(target)
    print(target.name, target.stat().st_size, flush=True)


def keys(folder: str) -> list[str]:
    found, token = [], ""
    while True:
        url = f"{BUCKET}?list-type=2&prefix=drops-123-r13/{folder}/&max-keys=1000{token}"
        text = urllib.request.urlopen(url, timeout=60).read().decode()
        found += re.findall(r"<Key>([^<]+\.avi)</Key>", text)
        more = re.search(r"<NextContinuationToken>([^<]+)<", text)
        if not more:
            return sorted(found)
        token = "&continuation-token=" + urllib.request.quote(more[1], safe="")


def main(raw: Path) -> None:
    for name in UT_FILES:
        save(UT + name, raw / "ut_interaction" / name)
    for split, cameras in (("train", TRAIN), ("test", TEST)):
        for folder in FOLDERS[split]:
            available = keys(folder)
            for camera in cameras:
                # Klasörün ortasından alınır. İlk dosyalar kısa olabilir.
                rows = [key for key in available if f".{camera}." in key]
                middle = max(0, len(rows) // 2 - PER_FOLDER[split] // 2)
                for key in rows[middle : middle + PER_FOLDER[split]]:
                    save(BUCKET + key, raw / "meva_v2" / split / Path(key).name)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
