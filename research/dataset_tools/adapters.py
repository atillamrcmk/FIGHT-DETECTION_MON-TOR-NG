from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path


class DatasetStructureError(RuntimeError):
    pass


class BaseDatasetAdapter(ABC):
    name: str

    @abstractmethod
    def discover(self, root: Path) -> list[dict]:
        """Gerçek dosyalardan örnek kayıtları üretir. Olmayan yolu doldurmaz."""


class AIRTLabDatasetAdapter(BaseDatasetAdapter):
    """Resmi README: aynı etiket ve aynı dosya adı iki kamerada aynı eylemdir."""

    name = "airtlab"

    def discover(self, root: Path) -> list[dict]:
        root = Path(root)
        base = _find_split_root(root)
        rows: list[dict] = []
        for label_dir, common in (("violent", "VIOLENT"), ("non-violent", "NON_VIOLENT")):
            parent = base / label_dir
            if not parent.is_dir():
                raise DatasetStructureError(f"Beklenen klasör yok: {parent}")
            for camera in ("cam1", "cam2"):
                folder = parent / camera
                if not folder.is_dir():
                    raise DatasetStructureError(f"Beklenen kamera klasörü yok: {folder}")
                for path in sorted(folder.glob("*.mp4")):
                    rows.append(
                        {
                            "dataset_name": "airtlab",
                            "dataset_version": "dib-2020-106587",
                            "path": path,
                            "relative_path": str(path.relative_to(root)),
                            "source_label": label_dir,
                            "label": common,
                            "incident_group_id": f"airtlab:{label_dir}:{path.stem}",
                            "scene_id": "single-room",
                            "camera_id": "CAM-01" if camera == "cam1" else "CAM-02",
                            "camera_note": "cam1 Asus Zenfone, cam2 TOPOP. Eşleşme resmi README kuralı: aynı etiket ve aynı dosya adı.",
                            "pairing_rule": "same_label_and_filename",
                        }
                    )
        if not rows:
            raise DatasetStructureError(f"Video bulunamadı: {base}")
        return rows


class RWF2000DatasetAdapter(BaseDatasetAdapter):
    """RWF-2000 bu aşamada indirilmez. Yapı görülmeden yol üretilmez."""

    name = "rwf2000"

    def discover(self, root: Path) -> list[dict]:
        root = Path(root)
        if not root.exists():
            raise DatasetStructureError("RWF-2000 dizini yok. Otomatik indirme kapalı.")
        videos = list(root.rglob("*.avi")) + list(root.rglob("*.mp4"))
        if not videos:
            raise DatasetStructureError(
                "RWF-2000 klasöründe video yok. Resmi depo videoları yayımlamıyor. Yol uydurulmadı."
            )
        raise DatasetStructureError("RWF-2000 dosyaları görüldü fakat bu fazda işlenmeyecek.")


def _find_split_root(root: Path) -> Path:
    if (root / "violent").is_dir() and (root / "non-violent").is_dir():
        return root
    nested = root / "violence-detection-dataset"
    if nested.is_dir():
        return nested
    found = []
    if root.exists():
        found = [item.name for item in root.iterdir()]
    raise DatasetStructureError(f"AIRTLab klasör düzeni tanınmadı. Üst dizin: {found}")
