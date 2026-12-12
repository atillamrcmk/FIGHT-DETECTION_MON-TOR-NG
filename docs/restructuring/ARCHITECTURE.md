# Mimari

Canlı paket `project/app` olarak kaldı. Testler, panel ve olay inceleme `app` adına bağlıdır. Klasörü `project/src` yapmak içe aktarma yollarını ve çalışan girişi bozardı. Hedef adlar aşağıdaki eşlemeyle kullanılır. Yeni bir çerçeve yazılmadı.

| Hedef ad | Gerçek yer |
| --- | --- |
| `src/core` | `project/app/incident_analysis/domain`, `project/app/analytics` |
| `src/video` | `project/app/utils/video_io.py`, `project/app/incident_analysis/infrastructure/video` |
| `src/detection` | `project/app/detection/pose_detector.py` |
| `src/inference` | `project/app/pipeline.py`, `project/app/models` |
| `src/monitoring` | `project/app/risk/monitoring_risk_engine.py` |
| `src/ui` | `project/app/ui`, `project/app/incident_analysis/presentation` |
| `src/configuration` | `project/app/config.py` |
| `research/datasets` | `research/datasets` |
| `research/models/registry` | `research/models/registry` |
| `research/benchmarks` | `research/benchmarks` ve `research/configs/cctv_benchmark.json` |
| `research/training` | `python -m research.runner train`. Tarihsel eğiticiler yerinde |
| `research/evaluation` | `research/evaluation` |
| `research/configs` | `research/configs` |
| `research/results` | `research/results` |
| `research/literature` | `research/phase_16/LITERATURE.md`, `research/phase_22/LITERATURE_REVIEW.md` ve bu klasördeki kısa liste |
| `research/tests` | `research/tests` |
| `archive/legacy_experiments` | `archive/legacy_experiments` |
| `docs` | `docs/restructuring` ve kökteki mevcut rehberler |

## Araştırma arayüzü

Tek giriş `python -m research.runner`. Görevler: `validate-dataset`, `train`, `evaluate`, `cache-features`, `benchmark`, `metrics`, `report`.

Konfigürasyon `research/configs/vid_development_v2.json` içindedir. Metrikler `research/evaluation/cctv_metrics.py` içindedir ve EXP-001 ölçüm fonksiyonlarını kullanır. Her yeni model için ayrı değerlendirme betiği yazılmaz. Kilit, karantina ve harici küme kontrolü `research/evaluation/locks.py` içindedir.

`train` görevi kilitleri uygular ve bu aşamada optimize ediciyi başlatmaz. `allow_training` true olsa bile çalışma `RuntimeError` verir. `cache-features` tarif döndürür, önbelleği yeniden yazmaz. `evaluate`, kilitli AIRTLab, kilitli VID ve Surveillance Fight için skor üretmeyi reddeder.

## Kapsam sınırı

Araştırma çıktısı sahne düzeyi şiddet sınıflandırması ve insan incelemesine yardımcı gözlemdir. Kimlik, suçluluk, niyet ve disiplin sorumluluğu üretilmez.

Canlı FIGHT ve MONITORING modları ile olay inceleme çalışma alanı silinmedi. Çok kameralı yeniden kurma, yeni izleme araştırması ve yeni arayüz bu fazın araştırma hedefi değildir. Mevcut kodları duruyor.

## Model kaydı

Kaynak `research/models/registry/registry.json`. Teslim kopyası `docs/restructuring/ACTIVE_MODEL_REGISTRY.json`. Altı aktif aday ve bir dondurulmuş HGB referansı vardır. Emekli adaylar aynı dosyada `retired` altındadır.
