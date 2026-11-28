# Test raporu

Tarih: 28 Kasım 2026.

## Yeni altyapı

```text
python -m unittest discover -s research/tests -v
Ran 13 tests in 3.582s
OK
```

Kapsam: yapılandırma, canlı eşikle uyum, deney kimliği, dolu klasörün korunması, SHA-256, manifest, aynı olay grubunun train ve test'e bölünememesi, eksik video, CUDA yokken `NOT_RUN`, CPU seçeneği, JSON ve CSV yazımı.

## Mevcut uygulama

```text
python -m unittest discover -s app/incident_analysis/tests -q
Ran 21 tests in 1.615s
OK
```

OpenCV, bozuk MP4 denemesinde `moov atom not found` yazar. Test bunu bekler. Canlı FIGHT ve MONITORING test paketi yoktur. Bu faz onları eklemedi.
