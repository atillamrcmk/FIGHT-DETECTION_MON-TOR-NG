# Incident Analysis — Teknik Geliştirme Planı

Bu belge kod yazılmadan önceki kaynak incelemesine dayanır. Amaç, mevcut erken uyarı uygulamasını bozmadan kayıtlı video incelemesi eklemektir. Uygulama durumu `IMPLEMENTATION_STATUS.md` dosyasında tutulur.

## 1. Mevcut durum

Giriş noktası doğrulandı: `project/app/main.py` yalnızca `launch_dashboard()` çağırır. Canlı analiz `project/app/ui/dashboard.py` içindeki Tkinter panelinden `Pipeline.run()` ile başlar. İş parçacığı UI dışında çalışır.

Depoda otomatik test yoktur. `unittest` veya `pytest` çağrısı yapılacak bir dosya bulunmadı.

### Klasör mimarisi

```text
project/
  app/
    main.py                 # canlı panel girişi
    config.py               # FIGHT / MONITORING ayarları
    pipeline.py             # kare döngüsü, risk, klip, log
    detection/pose_detector.py
    tracking/tracker.py     # CentroidTracker
    analytics/              # hareket, etkileşim, duruş, hareketsizlik
    risk/                   # fight_risk_engine, monitoring_risk_engine
    alerts/                 # clip_recorder, snapshot_saver
    models/fight_classifier.py
    ui/dashboard.py         # Tkinter + ttk
    utils/                  # video_io, math_utils, drawing, logger
  yolov8n-pose.pt
  requirements.txt          # opencv, numpy, ultralytics, scipy, torch
```

Canlı akış: video → YOLO Pose → centroid takip → kare bazlı özellikler → risk skoru → NORMAL / UYARI / ALARM → JSON log, JPEG, kısa klip.

### UI teknolojisi

Tkinter ve ttk. Ayrı bir web arayüzü yok. OpenCV penceresi canlı önizleme içindir. Incident Analysis aynı Tkinter sürecinde kalır. Yeni bir GUI çerçevesi eklemek mevcut uygulamayı ikiye böler ve bu iş için gerekli değildir.

### Tekrar kullanılacak parçalar

- `PoseDetector`: mutlak model yolu verilerek, dosya yoksa indirme yapılmadan.
- `CentroidTracker`: kamera başına ayrı örnek. Adaptörün dışında ByteTrack veya BoT-SORT bu sürümde çalışır kabul edilmez.
- `math_utils`: mesafe, kutu merkezi, en-boy oranı.
- Alarm kliplerinin yazıldığı `data/clips` klasörü, içe aktarma kaynağı olarak.

### Bilinçli olarak yeniden kullanılmayan parçalar

`FightRiskEngine` ve `MonitoringRiskEngine` erken uyarı skoru üretir. Bu skorlar kalibre edilmiş doğruluk değildir. Olay incelemesi bu skorları bulgu gibi göstermez. Kendi zamansal gözlem kayıtlarını üretir.

Canlı `Pipeline` döngüsü değiştirilmez.

### Bağımlılıklar ve model

- Pose modeli: depodaki `project/yolov8n-pose.pt` (YOLO pose, COCO 17 eklem). Sürüm dosya adı ve SHA-256 ile kayda geçer.
- İsteğe bağlı dövüş sınıflandırıcısı (`models/fight_mobilenetv3_small.pth`) olay incelemesine bağlanmaz.
- VideoMAE, SlowFast ve ST-GCN bu planda arayüz olarak bırakılır. Ağırlık, etiket veya lisans dosyası yoktur. Yumruk, tekme veya itme üretecekleri varsayılmaz.
- Yeni zorunlu çalışma zamanı bağımlılığı: PDF için `fpdf2`. Türkçe karakterler Windows Arial veya Segoe UI ile gömülür. Torch ve ultralytics zaten canlı modun bağımlılığıdır; olay modülü bunları yalnızca analiz işi başlarken yükler.

### Bilinen takip sınırı

`CentroidTracker` en yakın merkeze açgözlü eşler. Örtüşmede kimlik kayması olabilir. Olay modülü bunu gizlemez. Yüksek kutu örtüşmesinde kimlik belirsizliği yazılır. İzler otomatik birleştirilmez.

## 2. Mimari karar

Yeni paket: `project/app/incident_analysis/`.

Katmanlar:

- `domain`: varlıklar, enumlar, protokoller. Tkinter, OpenCV ve Ultralytics import etmez.
- `application`: kullanım senaryoları ve servisler.
- `infrastructure`: SQLite, video çözümleme, senkron hesabı, takip adaptörü, rapor dosyası.
- `analysis`: zamansal gözlem. Model kütüphanesine bağlı değildir; iz örnekleri alır.
- `presentation`: Tkinter çalışma alanı.

Veri: `project/data/incidents/incidents.sqlite`. Videolar BLOB olarak yazılmaz. Orijinal dosyaya yalnızca okuma amaçlı erişilir. Türetilmiş kare, kesit ve önbellek olay klasöründedir.

Canlı mod ile tek bağlantı: `import_alert_clip()`. Paneldeki düğme bu fonksiyonu çağırır. `pipeline.py` değişmez.

## 3. Davranış kuralları

- Gözlem, zaman aralığıdır. Tek kareden hareket sınıfı üretilmez.
- Takip boşluğunda konum üretilmez. Aralık `MISSING_OBSERVATION` olur.
- Yakınlık veya kutu çakışması tek başına `POSSIBLE_CONTACT` değildir. Aynı pencerede hızlı kol veya bacak hareketi de gerekir. Metin temasın kesin olmadığını söyler.
- Yumruk, tekme ve itme yalnızca operatör doğruladıktan sonra serbest açıklama olarak rapora girer.
- Saldırgan, mağdur, suçlu veya başlatan kişi etiketi üretilmez.
- Senkron ofseti `CONFIRMED` değilse ortak saat kullanılmaz.
- Kalite etiketleri Düşük / Orta / Yüksek bandıdır. Yüzde doğruluk yazılmaz.
- Sonuç zorunlu değildir. Görüntü yetersizse sınıf üretilmez.
- Analiz ve video okuma, Tkinter iş parçacığında çalışmaz.

## 4. Fazlar

### FAZ 1 — Altyapı

Olay kaydı, SQLite migration, video inceleme (codec, FPS, süre, SHA-256), bütünlük uyarısı, temel oynatıcı, canlı panelden ayrı açılış, klip aktarma.

### FAZ 2 — Tek kamera

Pose sağlayıcı, centroid adaptör, kişi etiketi (olay içi P-001), kalite bayrakları, zamansal hareket ve etkileşim gözlemleri, arka plan işi, iptal, ara kayıt.

### FAZ 3 — Çok kamera

Kaynak yönetimi, milisaniye ofset, metadata ve işaret noktasından öneri, zayıf görüntü korelasyonunda yetersiz sonuç, operatör onayı, onaylanmamış kaynakları ortak oynatmama, PTS ile kare numarasını ayrı tutma, iz birleştirme ve geri alma.

### FAZ 4 — İnceleme

Kronoloji, çelişen kameraları birlikte saklama, kanıt referansı, doğrula ve reddet, denetim kaydı.

### FAZ 5 — Arayüz

Çok kanallı zaman çizelgesi, filtre, hız, kare adımı, yakınlaştırma, düzen, aralık tekrarı, ekran görüntüsü ve kesit.

### FAZ 6 — Rapor ve test

JSON, CSV, PDF, saklama listesi, türetilmiş dosyayı silme, birim testleri, dokümantasyon. Etiketli yarış verisi olmadığı için IDF1, HOTA veya F1 ölçülmüş gibi yazılmaz.

## 5. Entegrasyon noktaları

| Nokta | Karar |
|---|---|
| Canlı giriş | `main.py` aynı kalır |
| İkinci çalışma alanı | Panodaki "Olay İnceleme" ve `python -m app.incident_analysis` |
| Alarm klibi | `import_alert_clip()` |
| Pose | `PoseProvider` → mevcut `PoseDetector` |
| Takip | `create_tracker("centroid")` |
| Risk motorları | Çağrılmaz |

## 6. Riskler

- OpenCV, MKV veya bazı MOV kodeklerini açamayabilir. Dosya bozuk veya desteklenmiyor olarak kaydedilir.
- `CAP_PROP_POS_MSEC` her dosyada monoton değildir. Değilse nominal FPS kullanılır ve kayıtta belirtilir.
- Centroid takip yoğun sahnede kimlik karıştırır. Belirsizlik işaretlenir, otomatik tamir edilmez.
- Ses dalgası bu sürümde okunmaz. Sesle senkron önerisi yoktur.
- GPU yolu mevcut pose sarmalayıcısına `device="cuda"` verir. CUDA yoksa sessizce CPU'ya düşülmez.
