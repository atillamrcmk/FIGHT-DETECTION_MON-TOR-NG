# Veri envanteri

Denetim tarihi: 28 Kasım 2026.

## Depoda bulunanlar

| Öğe | Durum |
|---|---|
| Eğitim videosu | yok |
| Doğrulama bölmesi | yok |
| Test bölmesi | yok |
| Takip etiketi, MOT veya COCO pose etiketi | yok |
| `project/data/input` | dizin yok |
| Varsayılan kaynak `data/input/0_DzLlklZa0_6.avi` | `AppConfig.VIDEO_SOURCE`, dosya yok |
| RWF-2000 | betik var, veri yok |
| `fight_mobilenetv3_small.pth` | yok |
| Pose ağırlığı | `yolov8n-pose.pt` var. Eğitim kümesi checkpoint içinde `coco-pose.yaml` yolu olarak yazılı. Görüntüler depoda değil |

`train_rwf2000.py` etiketleri klasör veya dosya adından çıkarır. `fight` ve `non`/`no` birlikte geçmezse 1, `nonfight`, `nofight`, `normal` geçince 0. Ayrı bir manifest yoktur. `%85` eğitim, kalan doğrulama. Test ayrımı yoktur. Karıştırma `set_seed` sonrası `random.shuffle` iledir. Tohum varsayılanı 42’dir. Canlı çıkarım tohum kullanmaz.

`RwfDataset.__getitem__` bozuk klipte bir sonraki örneği veya sıfır tensör ve etiket 0 verir. Bu, etiket gürültüsü ve eğitim-doğrulama sızıntısı riskidir. Veri olmadığı için bu davranış çalıştırılarak sayılmadı.

## Depo dışındaki videolar

28 Kasım 2026’da kullanıcının `Downloads` klasöründeki `1.mp4` ve `1 (1).mp4` olay `INC-002` için işlendi. İkisi de 1920×1080, 30 FPS, 145 kare, H.264. SHA-256 değerleri `project/data/incidents/INC-002/rapor.json` içindedir. Bu dosyalar bir araştırma veri kümesi değildir. Lisans, çekim izni ve etiket bu denetimde yoktur. Performans ölçümü yalnızca `1.mp4` üzerinde süre için tekrarlandı.

Birim testler sentetik dizi ve bozuk bir MP4 baytı kullanır. Gerçek kamera görüntüsü test verisi değildir.

## Sızıntı

Pose modeli COCO-Pose üzerinde eğitilmiş bir Ultralytics checkpoint’idir. Bu depoda COCO ile çakışan bir test listesi yoktur. Çakışma denetlenemedi.

Klip modeli hiç eğitilmediği için sızıntı ölçülemez. Betik, doğrulama doğruluğunu kaydetmeden süreç belleğinde tutar. En iyi ağırlık, doğrulama kümesine bakılarak seçilir. Test kümesi olmadığı için seçim yanlılığı ileride oluşur.

Olay `INC-002` gözlemleri etiketli doğruluk diye kullanılamaz. Operatör doğrulaması yoktur.
