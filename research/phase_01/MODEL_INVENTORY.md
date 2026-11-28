# Model envanteri

Denetim tarihi: 28 Kasım 2026. Doğruluk oranı ölçülmedi. Yayınlanmış COCO sayıları buraya yazılmadı.

## Pose modeli

| Alan | Değer | Kaynak |
|---|---|---|
| Dosya | `project/yolov8n-pose.pt` | disk, 6.832.633 bayt |
| Checkpoint `version` | 8.0.77 | `torch.load`, 28 Kasım 2026 |
| Checkpoint `date` | 2023-04-17T08:01:11 | aynı |
| `train_args.model` | `yolov8n-pose.yaml` | aynı |
| `train_args.data` | `/usr/src/app/ultralytics/datasets/coco-pose.yaml` | aynı |
| `train_args.task` | `pose` | aynı |
| `train_args.imgsz` | 640 | aynı |
| `train_args.epochs` | 1000 | aynı |
| Lisans dizgesi | `AGPL-3.0 License (https://ultralytics.com/license)` | checkpoint `license` alanı |
| Çalışma zamanı | ultralytics 8.4.220 bu dosyayı yükledi | ölçüm betiği |

Sınıf tek kişidir. Çıktı, `PoseDetector.detect` içinde:

- `xyxy`: piksel kutu
- `conf`: kutu güveni
- `keypoints_xy`: bu ölçümde şekil `(17, 2)`
- `keypoints_conf`: nokta başına güven

Kod COCO-17 indeksini kullanır. `AggressionAnalyzer` içinde 0 burun, 1–2 göz, 3–4 kulak, 5–6 omuz, 7–8 dirsek, 9–10 bilek. Kalça, diz ve ayak indeksleri 11–16 canlı ajitasyon hesabına girmez. Olay incelemesi bilek 9–10 ve ayak bileği 15–16 kullanır.

## Çıkarım ayarı

`DetectorConfig` (`config.py`): `conf=0.25`, `iou=0.45`, `imgsz=640`, `device=None`.

`PoseDetector.detect` kareyi olduğu gibi `model.predict` çağrısına verir. Ek renk uzayı veya ortalama çıkarma yoktur. Ultralytics, 640 kenarına kendi letterbox işlemini uygular. Canlı döngü bundan önce bir kez daha 1280×720 letterbox yapar (`Pipeline._resize_letterbox`, `AppConfig.resize_to`).

`device=None` ultralytics otomatik seçimidir. Bu Python kurulumu `torch 2.15.0+cpu` olduğu için CUDA kullanılamaz. Olay incelemesinde `resolve_device("cuda")` CUDA yoksa CPU’ya düşmez ve hata yükseltir.

Nokta eşiği detektörde uygulanmaz. Düşük güvenli nokta dizide kalır. `AggressionAnalyzer.compute` ve `PostureAnalyzer.compute` güveni 0,25 altındaki noktayı atlar. Hiç baş noktası yoksa `self_harm_risk_score` 0 olur. Eksik nokta için konum uydurulmaz.

`PoseDetector`, `model_name` yerel dosya değilse Ultralytics’in kendi indirme davranışına bırakır. Canlı panel `"yolov8n-pose.pt"` göreli adını geçer. Olay sağlayıcısı `YoloPoseProvider` dosya yoksa `ModelMissing` yükseltir ve indirmez.

## Klip sınıflandırıcı

`FightClipClassifier` (`models/fight_classifier.py`):

- Omurga: `mobilenet_v3_small(weights=None)`, ImageNet ağırlığı yüklenmez.
- Baş: 128 birim, ReLU, Dropout 0,2, tek logit.
- Zaman: 16 karenin özellik ortalaması.
- Giriş: 224, ImageNet ortalama ve sapma.
- Skor: `sigmoid(logit) * 100`.
- Çalışma: her 8 karede bir, tampon 16 kareyse.
- Ağırlık: `models/fight_mobilenetv3_small.pth`. Dosya yoksa `enabled=False` ve skor üretilmez.
- `torch.load` veya `load_state_dict` hata verirse istisna yutulur ve model sessizce kapanır (`_load_weights_if_present`).

Eğitim betiği `train_rwf2000.py` aynı başlığı kurar. Eğitim verisi depoda yoktur. Kayıtlı doğrulama doğruluğu yoktur. Sınıflar betikte 0 ve 1’dir. Klasör adından etiket tahmin edilir. Ayrı test bölmesi yoktur. Bölme `seed=42` sonrası `%85 / %15` karıştırmadır. Başarısız klip bir sonraki örneğe veya sıfır görüntü ve etiket 0’a düşer (`RwfDataset.__getitem__`). Bu denetimde betik çalıştırılmadı.

## Olay incelemesindeki model sınırı

`NoTemporalActionModel.predict` `None` döndürür ve etiket yazmaz. VideoMAE, SlowFast ve ST-GCN bağlı değildir. Ağırlık, sınıf listesi ve lisansları depoda yoktur.

## Bu denetimde ölçülmeyenler

COCO AP, kişi tespit precision/recall, pose OKS, klip sınıflandırıcı accuracy, F1. Checkpoint eğitim günlüğü depoda yoktur. `best_fitness` alanı okunmadı ve başarı oranı diye yorumlanmadı.
