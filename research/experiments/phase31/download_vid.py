"""VID bulanık RGB arşivleri. Maskeli türevler indirilmez. Kısıtlı dosya varsa durur."""

from __future__ import annotations

import json
from pathlib import Path
from urllib.request import Request, urlopen

from research.experiments.phase23.protocol import repo_root

FILES = (
    (10123371, 713547207, "nv_b_01.rar"),
    (10123372, 618719884, "nv_b_02.rar"),
    (10123400, 771826413, "nv_b_03.rar"),
    (10123399, 699320769, "nv_b_04.rar"),
    (10123403, 707663172, "nv_b_05.rar"),
    (10123402, 474233176, "nv_b_06.rar"),
    (10384240, 540773067, "nv_b_07.rar"),
    (10123417, 594209838, "v_c_b_01.rar"),
    (10123423, 663506245, "v_c_b_02.rar"),
    (10123429, 633255474, "v_c_b_03.rar"),
    (10123419, 836969248, "v_d_b_01.rar"),
    (10384242, 194766468, "v_o_b_01.rar"),
    (10123421, 780351471, "v_s_b_01.rar"),
    (10123427, 778282988, "v_s_b_02.rar"),
    (10123430, 749062933, "v_s_b_03.rar"),
    (10123422, 212804984, "v_s_b_04.rar"),
)


def download(file_id: int, expected: int, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    existing = target.stat().st_size if target.exists() else 0
    if existing == expected:
        print("have", target.name, flush=True)
        return
    if existing > expected:
        raise RuntimeError(f"Beklenenden büyük dosya: {target}")
    request = Request(
        f"https://dataverse.harvard.edu/api/access/datafile/{file_id}",
        headers={"User-Agent": "kavga-analiz-research"},
    )
    if existing:
        request.add_header("Range", f"bytes={existing}-")
    with urlopen(request, timeout=120) as response:
        status = getattr(response, "status", 200)
        if status in {401, 403}:
            raise RuntimeError(f"Erişim yok: {file_id} {status}")
        mode = "ab" if existing and status == 206 else "wb"
        if mode == "wb":
            existing = 0
        with target.open(mode) as handle:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                handle.write(chunk)
                existing += len(chunk)
                if existing % (64 * 1024 * 1024) < 1024 * 1024:
                    print(target.name, existing, flush=True)
    if target.stat().st_size != expected:
        raise RuntimeError(f"Boyut uyuşmadı: {target.name} {target.stat().st_size} != {expected}")
    print("done", target.name, flush=True)


def main() -> None:
    root = repo_root()
    folder = root / "research" / "datasets" / "raw" / "vid" / "archives"
    status = root / "research" / "results" / "EXP-031-VID" / "download.json"
    if status.exists() and json.loads(status.read_text(encoding="utf-8")).get("complete"):
        raise SystemExit(f"İndirme korunuyor: {status}")
    failures = []
    for file_id, expected, name in FILES:
        try:
            download(file_id, expected, folder / name)
        except Exception as exc:
            failures.append({"file": name, "error": str(exc)})
            print("fail", name, exc, flush=True)
            break
    payload = {
        "dataset": "VID blurred RGB",
        "doi": "10.7910/DVN/N4LNZD",
        "repository_license": "CC0-1.0",
        "article_license": "CC BY-NC 4.0",
        "use": "local non-commercial research, no redistribution",
        "masked_pose_archives_downloaded": False,
        "complete": not failures and all((folder / name).exists() and (folder / name).stat().st_size == expected for _i, expected, name in FILES),
        "failures": failures,
    }
    status.parent.mkdir(parents=True, exist_ok=True)
    status.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("wrote", status, payload["complete"])


if __name__ == "__main__":
    main()
