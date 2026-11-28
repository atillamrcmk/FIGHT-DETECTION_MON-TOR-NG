# Teknik borç ve boşluklar

Denetim tarihi: 28 Kasım 2026. Her madde kaynak konumuna bağlıdır.

## Hatalar ve sessiz davranışlar

- `CentroidTracker.update` `min_hits` kullanmaz. `TrackingConfig.min_hits=2` canlı sonuçta etkisizdir. `tracker.py`.
- Kayıp iz 30 kare son kutuyla döner ve `Pipeline.run` özellikleri bu kutuya hesaplar. Olay adaptörü bunları atar. İki hat aynı izleyiciyi farklı yorumlar.
- `FightClipClassifier._load_weights_if_present` yükleme hatasını yutar. Model kapalı kalır, operatör nedeni görmez.
- `MonitoringRiskEngine` ağırlık toplamı 6,5 iken skoru 5’e böler. Üst skorlar 100’e yapışır.
- `FightRiskEngine` bonusunu 6,2’ye böler. Arayüzdeki 12 puan skora yaklaşık 1,94 olarak girer. Asıl seviye değişimi sonraki doğrudan kurallardadır.
- `PostureAnalyzer` `collapse_aspect_thr` saklar, `compute` okumaz.
- `FeatureConfig.history_size=50` hiçbir analizörde okunmaz. İz geçmişi 200 ile kesilir (`CentroidTracker`).
- `PoseDetector` göreli model adında Ultralytics indirmesine açıktır. Olay sağlayıcısı kapalıdır. Aynı model iki politika.
- `RwfDataset.__getitem__` başarısız klipte etiket kaydırır veya sıfır görüntüye 0 yazar.

## Tekrar

- `InteractionAnalyzer.compute` ve `compute_tracked` küme döngüsünü kopyalar. Canlı hat yalnızca `compute_tracked` kullanır.
- `FightClipClassifier._build_model` ile `train_rwf2000.ClipModel` aynı başlığı ayrı yazar.
- `Pipeline._scene_motion_score` ile `debug_video_report._scene_motion_score` aynı formüldür.
- Risk eşiği hem motorlarda hem doğrudan kurallarda hem alev eşiğinde 40 ve 70 olarak tekrar eder. Tek deney kaydı yoktur.

## Performans

- Her karede tam pose, 1280×720 sonrası bir de 640 letterbox. Ölçülen CPU çıkarımı ortalama 33,77 ms. Çizim ve GUI eklenmedi.
- `ClipRecorder.push_frame` her karede `copy` alır. 1280×720 BGR tamponu 3 sn × FPS kadar bellekte durur.
- Sahne hareketi tam gri kare farkıdır. Alt örnekleme yoktur. Alev analizinde 320 px alt örnekleme vardır, pose’ta yoktur.
- Olay işi kareleri belleğe yığmaz. Canlı tampon yığar.
- GPU bu ortamda kullanılamaz. Darboğaz pose çıkarımıdır. Takip O(iz × tespit) ve kişi sayısı küçükken pose’un yanında küçüktür. Bu son cümle karmaşıklıktır, ayrı süre ölçümü değildir.

## Test

- Canlı `Pipeline`, risk motorları ve takip için otomatik test yoktur.
- Olay paketi 21 birim testtir. Gerçek video doğruluğu kapsamaz.
- `debug_video_report.py` test değildir. Bu denetimde çalıştırılmadı.

## Belge ile kod

- Kök README, saha alarm eşiklerinin paylaşılmadığını yazar. `AppConfig` 40 ve 70’i ve bir dizi doğrudan eşiği içerir. Bunlar demo varsayılanıdır. README bunu “yayımlanmış operasyon eşiği değil” diye ayırmaz.
- `project/README.md` ByteTrack veya DeepSORT’u ileri iş olarak anar. Kod `TrackerUnavailable` yükseltir.
- Kök README portföy ve kurum bağımsızlığı uyarısı taşır. `project/README.md` hâlâ “Prison Video Analytics MVP” başlığını kullanır.
- Varsayılan video yolu diskte yoktur.

## Araştırma

- Veri kümesi, kilit dosyası, çıkarım tohumu, deney günlüğü ve negatif test protokolü yok.
- Yanlış pozitif ve yanlış negatif sayılamaz.
- Olay raporu otomatik gözlemi doğrulanmış bulgu diye yazmaz. Bu boşluk değil, doğru sınırdır. Eksik olan, bu gözlemlerin etiketle karşılaştırılmasıdır.
