# Algoritma analizi

Denetim tarihi: 28 Kasım 2026. Formüller `project/app` kaynağındandır. Hiçbiri bu depoda bir veri kümesine fit edilmemiştir. Eşikler `AppConfig` içinde yazılıdır. Kök README, saha kalibrasyonunun paylaşılmadığını söyler. Kaynak ise demo varsayılanlarını içerir. İkisi birlikte okunmalıdır: 40 ve 70 bir deney sonucu değildir.

Ortak ölçek `normalize_0_100(x, m) = clamp(100 * x / m, 0, 100)`.

## FIGHT özellikleri

`Pipeline.run` iz bazında hesaplar, kareye `max` ile indirir.

Hareket, `MovementAnalyzer.compute`, pencere 15 merkez:

- `disp = ||c_ilk - c_son||`
- `movement_score = normalize(disp, 220)`
- `velocity = normalize(ortalama adım, 35)` piksel/kare

Etkileşim, `InteractionAnalyzer.compute_tracked`:

- Küme: şu anki merkezler arasında mesafe `< 110` px olan çift sayısı. `clustering_score = normalize(çift * 30, 120)`.
- Etkileşim: her iki karede de bulunan kimlikler. Mesafe şu an `≤ 120` px ve düşüş `> 45` px ise çift sayılır. Ham değer düşüşlerin toplamıdır. `interaction_score = normalize(ham, 120)`.

Ajitasyon, `AggressionAnalyzer.compute`: omuz, dirsek ve bilek. Güven `< 0.25` olan uç atlanır. Ortalama piksel yer değiştirme `normalize(ham, 85)`.

Sahne hareketi, `Pipeline._scene_motion_score`: gri farkın ortalaması. `min(100, (ortalama / 15) * 100)`.

Klip modeli skoru, ağırlık yoksa 0’da kalır. Varsa son başarılı `sigmoid * 100` değeri 8 kare tutulur. Ayrı bir yumuşatma filtresi yoktur.

Bonus, `Pipeline.run` içinde, ölçülmemiş kural:

`bonus = (interaction > 35 ve agitation > 55) veya (movement > 70 ve agitation > 55)`.

## FIGHT skoru

`FightRiskEngine.compute`. Ağırlıklar `FightWeights`:

`w = (hareket 1, ajitasyon 1.2, etkileşim 1, küme 0.8, sahne 0.6, model 1.6)`

`denom = 6.2`

`b = 12` bonus bayrağı varsa, değilse `0`.

```text
skor = clamp( (w · s + b) / 6.2 , 0, 100 )
```

Bonus paydaya girmez. 12 puan, bölmeden sonra yaklaşık `12 / 6.2 = 1.94` puandır.

Seviye: `skor ≥ 70` ise `ALARM`, `skor ≥ 40` ise `UYARI`, aksi `NORMAL`.

Ardından, iz sayısı `≥ 2` ise doğrudan kurallar seviyeyi değiştirebilir (`Pipeline.run`):

- Model açık ve skor `≥ 75` ise seviye `ALARM`. Risk skoru en az 70’e çekilir.
- Değilse sinyal sayılır: model `≥ 55`, etkileşim `≥ 12`, ajitasyon `≥ 35`, hareket `≥ 55`, küme `≥ 25`. Üç veya daha fazla sinyal ve seviye henüz alarm değilse `ALARM`. Seviye normal ve en az iki sinyal varsa `UYARI`. Risk, uyarı eşiğine çekilir.

Bu eşikler `AppConfig` alanlarıdır. Deney kaydı yoktur.

## MONITORING

Özellikler yine kare içi `max`.

Duruş, `PostureAnalyzer.compute`. En-boy `w/h`: `> 1.25` yatar, `< 0.75` ayakta, arada oturur. Puanlar sabittir: 80, 10, 30. Çökme:

```text
ar_score = normalize(max(0, w/h - 1), 1.2)
spread_score = normalize(max(0, 250 - dikey yayılım), 250)
collapse = clamp(0.7 * ar_score + 0.3 * spread_score, 0, 100)
```

`FeatureConfig.collapse_angle_threshold = 0.55` kurucuya geçer ve `collapse_aspect_thr` olarak saklanır. `compute` bu alanı okumaz. Eşik ölüdür.

Hareketsizlik, `InactivityAnalyzer.compute`: geriye doğru adım `≤ 2.5` px ise sayılır. `still_seconds = kare / fps`. `inactivity_score = normalize(süre, 15)`.

Kendine zarar heuristiği: bilek, güveni yeterli baş noktalarına `60` px’ten yakınsa `(60 - d)` toplanır. `normalize(ham, 90)`.

`MonitoringRiskEngine.compute`. Ağırlıklar `1.2, 0.8, 1.0, 1.5, 2.0`. Toplam `6.5`. Bölüm sabit `5`’tir:

```text
skor = clamp( (w · s) / 5 , 0, 100 )
```

Tüm bileşenler 100 ise ağırlıklı toplam 650, bölüm 130, kıskaç 100 olur. Üst bant sıkışır. Doğrudan alarm: `collapse ≥ 75` veya `self_harm ≥ 75`. Bu iki sayı `MonitoringRiskEngine.__init__` içindedir, `AppConfig` dışındadır. Seviye yine 70 ve 40. Skor normal kalsa bile `still_seconds_max ≥ 60` ise seviye `UYARI` ve gerekçe `long_inactivity` olur. 60 saniye de sabittir. 15 saniye yalnızca puan ölçeğidir.

## Alarm, sıfırlama, yumuşatma

Seviye her kare yeniden hesaplanır. Histerezis veya üstel ortalama yoktur.

`ClipRecorder` yalnızca `ALARM` ve `can_trigger` ise başlar. Kayıt `post_seconds=5` duvar saati sürer. Yeni tetik `cooldown_seconds=10` dolmadan ve kayıt bitmeden olmaz. Seviye normale düşünce skor sıfırlanmaz. Yalnızca yeni klip gecikir. Ön tampon `pre_seconds=3` kare kopyasıdır.

`SnapshotSaver` `UYARI` ve `ALARM` için ayrı bir 3 saniye bekleme kullanır. JPEG, resize öncesi ham kare olarak tasarlanmıştır (`SnapshotConfig` yorumu).

Alev, `FireConfig.enabled=False`. Açıksa HSV `H≤45`, `S≥120`, `V≥160`, alan ve titreşim. `direct_alarm=True` ise skor `≥ 70` seviyeyi `ALARM` yapar. Bu bir alev modeli değildir.

## Olay incelemesi gözlemleri

`analyze_tracks` canlı skoru kullanmaz. Aralık, medyan kare aralığının 2,5 katı ve en az 400 ms boşlukla bölünür. Sınıflar `AnalysisParams` içindeki gövde boyu eşikleridir: durma 0,25 gövde/s, koşu benzeri 1,6, yön 70 derece, uzuv 3,0 gövde/s, temas için mesafe 0,70 gövde ve IoU 0,05 ve uzuv hızı birlikte. Yakınlık tek başına temas üretmez. Bu eşikler de sezgiseldir. Kalibrasyon dosyası yoktur.

## Derin öğrenme, kural ve istatistik

| Bileşen | Tür |
|---|---|
| YOLO pose | derin öğrenme çıkarımı |
| MobileNetV3 klip başı | derin öğrenme, ağırlık yoksa kapalı |
| Eğitim betiğindeki BCE ve AdamW | derin öğrenme eğitimi, çalıştırılmadı |
| Merkez takip, mesafeler, en-boy, HSV alev | matematiksel kural |
| 40/70 seviye, bonus, doğrudan sinyal sayımı | kural |
| `max` ile kareye indirme, çift sayımı | basit istatistik |
| Ayrı bir istatistiksel test, ROC veya kalibrasyon eğrisi | yok |

Makine öğrenmesi olarak eğitilmiş ve depoda duran ikinci bir model yoktur.
