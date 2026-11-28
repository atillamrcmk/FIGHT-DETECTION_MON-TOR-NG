# Faz 02A özeti

Tarih: 28 Kasım 2026. Canlı algoritma, eşikler, YOLO dosyası ve mevcut Python paketleri duruyor. Yeni model eğitilmedi. Veri indirilmedi.

## Ne kuruldu

`research/experiments` deney kimliği, SHA-256, tohum, cihaz kararı, manifest kuralı ve sonuç yazımı. `research/configs/baseline_fight_cpu.json` canlı 640, 0.25, 0.45, 1280×720, 40 ve 70 değerlerini taşır. Farklı bir dosya ölçüme girmez.

`research/scripts/check_environment.py` CUDA yokken çökmez. `research/benchmarks/benchmark_pose.py` aşama sürelerini ayırır. `research/benchmarks/benchmark_pipeline.py` takip, özellik ve risk sürelerini ayırır. Arayüz süresi yoktur.

## Ölçülenler

CPU pose, 135 kare: ileri geçiş ortalama 35,637 ms, toplam yol 52,927 ms, FPS 18,894. RSS 537.411.584 bayt. Ayrıntı `BENCHMARK_PROTOCOL.md`.

CPU hat, aynı video: `PoseDetector.detect` ortalama 37,571 ms, takip 0,045 ms, özellik 2,308 ms, risk 0,023 ms, toplam 54,195 ms, FPS 18,452. Çizim yok.

CUDA isteği `NOT_RUN`. GPU sayısı uydurulmadı.

## Test

Yeni 13 test geçti. Eski 21 test geçti.

## Dosyalar

- `research/phase_02a/` içindeki sekiz rapor
- `research/experiments/`
- `research/benchmarks/benchmark_pose.py`
- `research/benchmarks/benchmark_pipeline.py`
- `research/scripts/check_environment.py`
- `research/configs/baseline_fight_cpu.json`
- `research/datasets/manifests/schema_example.json`
- `research/tests/test_infra.py`
- `.gitignore`: `.venv-research/`, `research/results/`, video uzantıları

Sonuç klasörleri `research/results/` altındadır ve git dışındadır:

- `EXP-20261128T115931Z-1fd841c7` CPU pose
- `EXP-20261128T115955Z-8c1dcc60` CPU hat
- `EXP-20261128T120017Z-9d8f3272` CUDA `NOT_RUN`

## Açık iş

`.venv-research` kurulmadı. Sürücü 497.17, `nvidia-smi` CUDA 11.5 diyor. CUDA 12 tekerlekleri bu sürücüde uygun değil. Kurulum adımları `GPU_SETUP_TR.md` içindedir ve onay beklemektedir.

Etiketli küme hâlâ yoktur. Bu faz doğruluk ölçmedi.
