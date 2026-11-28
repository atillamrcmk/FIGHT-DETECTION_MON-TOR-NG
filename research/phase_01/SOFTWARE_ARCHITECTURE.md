# Yazılım mimarisi

Denetim tarihi: 28 Kasım 2026. Bu belge mevcut ağacı tarif eder. Kaynak değiştirilmedi.

## Klasör yapısı

```text
kavga_analiz/
  README.md                          kök portföy belgesi
  project/
    README.md                        MVP notu
    requirements.txt                 sürüm alt sınırları, kilit dosyası yok
    yolov8n-pose.pt                  pose ağırlığı, 6.832.633 bayt
    app/
      main.py                        canlı panel girişi
      config.py                      AppConfig ve eşikler
      pipeline.py                    canlı kare döngüsü
      detection/pose_detector.py
      tracking/tracker.py
      analytics/                     hareket, etkileşim, duruş, ajitasyon, hareketsizlik, alev
      risk/                          FIGHT ve MONITORING skorları
      models/fight_classifier.py
      alerts/                        klip ve anlık görüntü
      ui/dashboard.py                Tkinter
      utils/                         matematik, video, çizim, log
      incident_analysis/             kayıtlı video incelemesi
    train_rwf2000.py                 isteğe bağlı eğitim betiği
    debug_video_report.py            pipeline ile benzer ikinci skor döngüsü
    find_dataset_root.py             klasör tarama yardımcısı
  research/phase_01/                 bu denetim
```

`project/data/input` bu ortamda yok. `project/models/fight_mobilenetv3_small.pth` yok.

## Giriş noktaları

| Komut | İşlev | Dosya |
|---|---|---|
| `python -m app.main` | Tkinter paneli, ardından `Pipeline.run` | `app/main.py` → `launch_dashboard` |
| `python -m app.incident_analysis` | Olay inceleme penceresi | `app/incident_analysis/__main__.py` |
| `python train_rwf2000.py` | RWF-2000 benzeri klasörden klip sınıflandırıcı eğitimi | `project/train_rwf2000.py` |
| `python -m unittest discover -s app/incident_analysis/tests` | Tek otomatik test paketi | `app/incident_analysis/tests/test_core.py` |

Canlı analiz `Dashboard._start` içinde ayrı iş parçacığında `Pipeline(cfg).run()` çağırır. Olay incelemesi aynı süreçte açılabilir; pose işi `AnalysisJobService` iş parçacığındadır.

## Modül görevleri

- `AppConfig` (`config.py`): mod, kaynak, eşik, ağırlık, çözünürlük. `validate` yalnızca `FIGHT` ve `MONITORING` kabul eder.
- `PoseDetector.detect`: Ultralytics tahminini piksel kutu ve 17 nokta olarak döndürür.
- `CentroidTracker.update`: açgözlü merkez eşlemesi.
- `MovementAnalyzer`, `InteractionAnalyzer`, `PostureAnalyzer`, `AggressionAnalyzer`, `InactivityAnalyzer`, `FireAnalyzer`: kare özellikler.
- `FightRiskEngine.compute` ve `MonitoringRiskEngine.compute`: 0–100 skor ve seviye.
- `FightClipClassifier`: ağırlık dosyası varsa 16 karelik MobileNetV3-Small skoru.
- `ClipRecorder` ve `SnapshotSaver`: alarm klibi ve JPEG.
- `IncidentWorkspace`: olay, oynatma, senkron onayı, doğrulama, rapor.

## Bağımlılıklar

`requirements.txt` alt sınır verir, kilit üretmez. Bu ortamda içe aktarılan sürümler:

| Paket | Bildirilen | Kurulu |
|---|---|---|
| opencv-python | >=4.8 | 5.1.0 (`opencv-python-headless` olarak) |
| numpy | >=1.24 | 2.5.5 |
| ultralytics | >=8.2 | 8.4.220 |
| scipy | >=1.10 | 1.18.1 |
| torch | sürüm yok | 2.15.0+cpu |
| torchvision | sürüm yok | 0.29.2+cpu |
| fpdf2 | sürüm yok | rapor PDF’i için kurulu |

Ultralytics 8.4.220, `nvidia-ml-py`, `opencv-python` ve `ultralytics-platform` paketlerini de ister. Bu üçü kurulu değildir. `from ultralytics import YOLO` yine de çalıştı. CUDA tekerleği kurulu değildir.

## Tasarım

Canlı hat tek sınıfta toplanmıştır: `Pipeline`. Mod seçimi `if self.mode == "FIGHT"` dalıdır. Ayrı strateji nesnesi yoktur.

Olay incelemesi servis ve depo katmanına ayrılır. `PoseProvider` ve `create_tracker` değiştirilebilir kenarlardır. `TemporalActionModel` boş uygulamayla durur. SQLite erişimi `IncidentRepository` üzerinden gider.

Ortak matematik `app/utils/math_utils.py` içindedir: `clamp`, `l2`, `normalize_0_100`, `pairwise_dist`.

## Veri akışı

```mermaid
flowchart TD
  kaynak[Dosya RTSP veya web kamerası]
  panel[Dashboard._start]
  dongu[Pipeline.run]
  boyut[1280x720 letterbox]
  pose[PoseDetector.detect]
  takip[CentroidTracker.update]
  ozellik[Analizörler]
  skor[FightRiskEngine veya MonitoringRiskEngine]
  kayit[JSON log klip JPEG]
  olay[IncidentWorkspace]
  is[AnalysisJobService]
  gozlem[analyze_tracks]
  db[(incidents.sqlite)]

  kaynak --> panel --> dongu --> boyut --> pose --> takip --> ozellik --> skor --> kayit
  panel --> olay --> is
  is --> pose
  is --> takip
  is --> gozlem --> db
```

Canlı skor olay incelemesine aktarılmaz. Aktarılan şey alarm klibinin dosya yoludur (`bridge.import_alert_clip` ve paneldeki **Klibi İncelemeye Aktar**).
