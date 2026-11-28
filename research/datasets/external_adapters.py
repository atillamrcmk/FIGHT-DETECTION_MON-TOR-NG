"""Harici küme bağdaştırıcısı. Dosya yoksa etiket uydurmaz."""

from __future__ import annotations

from pathlib import Path


DATASETS = {
    "rwf2000": {
        "status": "blocked",
        "reason": "Depo videoyu barındırmadığını söyler. Zenodo CC BY kaydı ile SMIIP yeniden dağıtım yasağı çelişir. Bu oturumda indirilmedi.",
    },
    "rlvs": {
        "status": "blocked",
        "reason": "Kaggle kaydı lisansı 'Data files © Original Authors' olarak gösterir. Açık bir yeniden kullanım lisansı doğrulanmadı. İndirilmedi.",
    },
    "ubi_fights": {
        "status": "blocked",
        "reason": "Laboratuvar sayfası araştırma topluluğunun özgürce kullanabileceğini yazar ve indirme bağlantısı vardır. Videolar YouTube ve LiveLeak kaynaklıdır. Standart bir lisans adı ve üçüncü taraf klip izni bu oturumda doğrulanmadı. 80 saatlik kopya indirilmedi.",
    },
    "hockey_fight": {
        "status": "blocked",
        "reason": "Nievas ve diğerleri klibin yazarlardan istenerek paylaşıldığını yazar. Bu oturumda kopya alınmadı.",
    },
    "re_did": {
        "status": "blocked",
        "reason": "Proje sayfasında indirme koşulu netleşmedi. İndirilmedi.",
    },
}


def manifest_path(root: Path, key: str) -> Path | None:
    record = DATASETS[key]
    if record["status"] != "available":
        return None
    return root / "research" / "datasets" / "manifests" / f"{key}.jsonl"
