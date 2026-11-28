# Mevcut sistem denetimi

Denetim tarihi: 28 Kasım 2026. Kaynak değiştirilmedi. Yeni paket kurulmadı. Yeni ağırlık indirilmedi. Sayılar ya dosyadan ya da bu belgedeki ölçümden gelir.

Ayrıntı dosyaları: `SOFTWARE_ARCHITECTURE.md`, `ALGORITHM_ANALYSIS.md`, `MODEL_INVENTORY.md`, `TRACKING_ANALYSIS.md`, `PERFORMANCE_BASELINE.md`, `DATASET_INVENTORY.md`, `RESEARCH_READINESS.md`, `TECHNICAL_GAPS.md`, `AUDIT_SUMMARY_TR.md`.

## 1. Kaynak

İki çalışma alanı vardır.

Canlı erken uyarı `project/app/pipeline.py` içindeki `Pipeline.run` döngüsüdür. Giriş `app/main.py`. Panel `app/ui/dashboard.py`, `Dashboard._start`. Mod `FIGHT` veya `MONITORING`.

Olay incelemesi `project/app/incident_analysis` paketidir. Giriş `python -m app.incident_analysis`. Canlı skor burada yeniden hesaplanmaz.

Teknolojiler: Python, Tkinter, OpenCV, NumPy, Ultralytics YOLO pose, isteğe bağlı PyTorch MobileNetV3-Small, SQLite, fpdf2. SciPy gereksinim dosyasındadır. Canlı risk formülleri SciPy çağırmaz.

Bağımlılık sürümleri ve klasör ağacı `SOFTWARE_ARCHITECTURE.md` içindedir. `requirements.txt` kilit dosyası değildir.

Tasarım: canlı hatta prosedürel döngü ve dataclass yapılandırma. Olay hattında servis, depo ve adaptör. Strateji deseni adı yoktur. Mod, `if` dalıdır.

Tekrar, borç ve hatalar `TECHNICAL_GAPS.md` içindedir. En etkili üçü: `min_hits` canlıda etkisiz, kayıp izin son kutusu skora girer, monitoring bölümü ağırlık toplamından farklıdır.

## 2. Görü altyapısı

Model dosyası YOLOv8n-pose checkpoint’idir. Ultralytics sürüm alanı 8.0.77, eğitim kaydı `yolov8n-pose.yaml`, veri yolu `coco-pose.yaml`, `imgsz` 640, görev `pose`. Ayrıntı `MODEL_INVENTORY.md`.

`PoseDetector.detect` kutu, kutu güveni ve 17 nokta döndürür. Bu ölçümde her dolu tespitte nokta sayısı 17 idi. Güven eşiği kutu için 0,25, NMS IoU 0,45. Nokta eşiği detektörde yoktur. Analizörler 0,25 altını yok sayar.

Kare yolu: kaynak karesi, sonra `resize_to=(1280, 720)` letterbox, sonra modelin kendi 640 letterbox’ı. FPS, `CAP_PROP_FPS` değeridir. Bozuksa 25. Canlı hat PTS saklamaz. Olay hattı PTS monoton ise onu kullanır.

CPU bu kurulumda çalışır. GPU kartı makinededir. PyTorch CPU tekerleği CUDA görmez. Ayrıntı `PERFORMANCE_BASELINE.md`.

## 3. Takip

Algoritma açgözlü merkez eşlemesidir. Ayrıntı `TRACKING_ANALYSIS.md`.

Güven kaybı, kodun yapısından: 80 px içinde çaprazlama, örtüşmede yeni numara, piksel eşiğinin çözünürlüğe bağlı olması, görünüm özelliğinin olmaması. Canlı döngü kayıp izi 30 kare daha özelliklere sokar. Olay adaptörü sokmaz. Gerçek kimlik önerilmez. `P-00N` olay içi geçici etikettir.

## 4. Risk

Formüller `ALGORITHM_ANALYSIS.md` içindedir.

FIGHT skoru ağırlıklı toplamın 6,2’ye bölümüdür. Bonus yaklaşık 1,94 puana iner. Seviye 70 ve 40, ardından iki veya daha fazla iz varsa doğrudan kurallar seviyeyi değiştirir. Yumuşatma yoktur. Alarm klibi 10 saniye bekleme ve 5 saniye kayıt kullanır. Seviye düşünce skor sıfırlanmaz.

MONITORING skoru ağırlıklı toplamın 5’e bölümüdür. Ağırlık toplamı 6,5’tir. Çökme veya kendine zarar heuristiği 75 ise seviye doğrudan `ALARM` olur. 60 saniye hareketsizlik, skor normal olsa bile `UYARI` yapar.

Bu sayıların tamamı geliştirici sabitidir. Depoda bunları üreten bir ROC, F1 veya saha kalibrasyonu yoktur.

Alev heuristiği varsayılan kapalıdır.

## 5. Yapay zekâ ayrımı

Derin öğrenme: YOLO pose çıkarımı. MobileNetV3 klip başı yalnızca `.pth` varsa. Dosya yoktur, bu ortamda kapalıdır.

Eğitim: `train_rwf2000.py` BCE ve AdamW. Veri yok. Doğruluk bilinmiyor.

Kural: eşikler, bonus, doğrudan sinyal sayımı, duruş tablosu, HSV alev, olay gözlem sınıfları.

İstatistik: pencere içi ortalama, çift sayımı, `max` indirgeme. Hipotez testi yoktur.

## 6. Test

Otomatik paket: `app/incident_analysis/tests/test_core.py`.

28 Kasım 2026, `python -m unittest discover -s app/incident_analysis/tests -q`:

```text
Ran 21 tests in 1.521s
OK
```

Bozuk MP4 denemesinde OpenCV `moov atom not found` yazar. Test bunu bekler.

Canlı pipeline, risk motoru ve takip için test yoktur. `debug_video_report.py` çalıştırılmadı. Veri kümesi yoktur. Ayrıntı `DATASET_INVENTORY.md`.

Ölçülmemiş doğruluk yazılmadı.

## 7. Olay modülü

| Yetenek | Durum | Dayanak |
|---|---|---|
| Video yükleme | Çalışıyor | `1.mp4` ve `1 (1).mp4` sağlık `OK`, INC-002 |
| Çoklu video | Çalışıyor | Aynı olayda CAM-01 ve CAM-02 |
| Olay dosyası | Çalışıyor | SQLite, birim testler, INC-002 kaydı |
| Zamansal hareket | Çalışıyor, doğruluğu ölçülmedi | Sentetik testler ve INC-002’de 25 bekleyen gözlem |
| Kronoloji | Çalışıyor | `TimelineService` ve rapor listesi |
| Senkron | Kısmen çalışıyor | Öneri ve onay kodu test edildi. Ses yok. INC-002’de ofset onaylanmadı |
| Görüntü referansı | Kısmen çalışıyor | Ekran görüntüsü ve kesit kodu var. Analiz kendiliğinden `evidence_refs` doldurmaz. INC-002 listesi boş |
| Operatör doğrulama | Çalışıyor, bu olayda kullanılmadı | `EventReviewService.decide` test edildi. INC-002 doğrulanan sayı 0 |
| Rapor | Çalışıyor | INC-002 altında JSON, CSV ve PDF yazıldı |

Arayüzdeki çok kameralı oynatma, sentetik tek kare ve pencere kuruluşu dışında bu denetimde baştan sona izlenmedi. Bu parça “test edilmesi gerekiyor” durumundadır. Düğmeler servis çağırır. Boş bırakılmış gösterim düğmesi olarak tasarlanmamıştır. ByteTrack, BoT-SORT ve ses senkronu geliştirilmemiştir. Bağlantı bilinçli olarak hata verir veya metinle yoktur.

## 8. Donanım ölçümü

`PERFORMANCE_BASELINE.md`. Kısa özet: CPU pose, 144 kare, ortalama çıkarım 33,77 ms, işlem FPS 25,892, döngü sonu RSS 380,0 MB. GPU çıkarımı yok.

## 9. Araştırma

Sistem ancak dondurulmuş heuristik baseline adayıdır. Ölçülmüş başarı çizgisi değildir. Gerekli altyapı `RESEARCH_READINESS.md` içindedir. Bu aşamada ikinci model eğitilmedi.
