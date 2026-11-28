# Deney mimarisi

Canlı `project/app` kodu bu fazda değiştirilmedi. Araştırma kodu `research/` altındadır.

```mermaid
flowchart TD
  cfg[configs/baseline_fight_cpu.json]
  pose[benchmark_pose.py]
  hat[benchmark_pipeline.py]
  guard[guard.require_live_defaults]
  app[AppConfig ve mevcut sınıflar]
  store[results/EXP-...]
  cfg --> pose
  cfg --> hat
  pose --> guard
  hat --> guard
  guard --> app
  pose --> store
  hat --> store
```

`guard.py` deney dosyasındaki çözünürlük, güven, IoU, 1280×720 ve 40/70 eşiklerini `AppConfig()` ile karşılaştırır. Fark varsa ölçüm `REJECTED_CONFIG` olur. Eşikler yazılmaz.

Pose ölçümü Ultralytics `preprocess`, `inference` ve `postprocess` sürelerini ayırır. Letterbox, `Pipeline._resize_letterbox` ile yapılır. CUDA varsa ileri geçiş `torch.cuda.Event` ile ölçülür ve `synchronize` çağrılır.

Hat ölçümü `PoseDetector`, `CentroidTracker`, mevcut analizörler ve `FightRiskEngine.compute` çağırır. `PoseDetector.detect` kendi içinde ön işlem ve NMS taşır. Bu süre, pose ölçümündeki tek başına inference değildir. OpenCV penceresi, Tkinter ve JSON olay dosyası yazılmaz.

Her koşu `research/results/EXP-...` klasörü açar. Klasör varsa `ResultExistsError` yükselir. İçerik: `config.json`, `environment.json`, `metrics.json`, `frame_metrics.csv`, `runtime.log`, `summary.md`.

Cihaz `cuda` ve `torch.cuda.is_available()` false ise durum `NOT_RUN`. Gecikme alanları yazılmaz. CPU'ya sessiz geçiş yoktur.
