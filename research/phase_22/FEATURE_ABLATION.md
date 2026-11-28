# EXP-008 — özellik katkısı

Özellik seçimi ve duyarlılık test kümesini görmedi. Dondurulmuş modelin hiperparametreleri ablasyon sırasında sabit tutuldu. Permütasyon önemleri FAZ 20 denetiminden, 30 tekrar ve tohum 42 ile, değiştirilmeden aktarıldı.

## Permütasyon, dengeli doğruluk düşüşü

Eğitimde en büyük düşüşler: `clustering_score_mean` 0,184813, `person_count_mean` 0,175312, `pose_agitation_score_mean` 0,034662, `movement_score_max` 0,027033, `movement_score_mean` 0,025906.

Doğrulamada en büyük düşüşler: `person_count_mean` 0,092814, `movement_score_mean` 0,081220, `clustering_score_mean` 0,069263. `scene_motion_score_max` doğrulamada -0,006643 düşüş verir. Bu, karıştırmanın skoru yükseltebildiği bir gürültü işaretidir.

`fight_model_score_max` ve `fight_model_score_mean` her iki kümede de 0 düşüş verir. Bu iki sütun sabittir.

## Korelasyon

Eğitimde |r| en az 0,85 olan çiftler: `interaction_score_max` ile `interaction_score_mean` 0,857190, `scene_motion_score_max` ile `scene_motion_score_mean` 0,860520. Sabit kavga skoru korelasyonu tanımsızdır. Yüksek korelasyon, permütasyon paylarının birbirinin yerine geçebileceği anlamına gelir. Kişi sayısı ve kümelenme sahne düzenini de taşıyabilir. Nedensel bir kavga özelliği olarak okunmadı.

## Grup çapraz doğrulaması içinde küme çıkarma

Dondurulmuş hiperparametre, eğitim GroupKFold:

| Küme | Eğitim grup BA | Doğrulama BA |
| --- | --- | --- |
| Tümü | 0,726580 | 0,798913 |
| Sabit kavga skoru çıkarılınca | 0,726580 | 0,798913 |
| Kişi sayısı çıkarılınca | 0,688187 | 0,703804 |
| Kare sayısı çıkarılınca | 0,767033 | 0,766304 |
| Yalnız ortalamalar | 0,751305 | 0,745471 |
| Yalnız maksimumlar | 0,645742 | 0,607790 |
| Yalnız hareket | 0,676374 | 0,628623 |

Sabit kavga skoru hiçbir şeyi değiştirmez. Kişi sayısını çıkarmak hem kat ortalamasını hem doğrulamayı düşürür. Kare sayısını çıkarmak eğitim kat ortalamasını 0,767033'e yükseltir, doğrulamayı 0,766304'e indirir. Doğrulama, dondurulmuş modelin 0,798913 değerinin altındadır. Bu küme dondurulmuş modelin yerine konmadı. Maksimumlar ve yalnız hareket, ortalama özelliklerin gerisindedir. Zamansal katkı bu tabloda maksimuma karşı ortalama olarak görünür. Ortalama daha yüksektir.

## Kamera

Dondurulmuş model, doğrulama videolarında:

- CAM-01: dengeli doğruluk 0,726449, özgüllük 0,583333, 35 video.
- CAM-02: dengeli doğruluk 0,871377, özgüllük 0,916667, 35 video.

Aynı olayların iki açısı aynı skoru vermez. CAM-01 daha fazla yanlış pozitif üretir. Bu, açı duyarlılığıdır. Kişi kimliği veya kalıcı davranış profili üretilmedi.

## Eksik gözlem ve poz güveni

Doğrulama karelerinden, model yeniden eğitilmeden:

- Temiz: BA 0,798913.
- Her ikinci kare: BA 0,765399.
- Her üçüncü kare: BA 0,786232.
- Tohum 42 ile rastgele yarım kare: BA 0,754529.
- Poz kalitesi en az 0,5: BA 0,798913. 10842 doğrulama karesinin 203'ü bu eşiğin altındadır.
- Poz kalitesi en az 0,7: BA 0,754529. Eşiğin altında 1568 kare vardır.
- Poz kalitesi en az 0,85: BA 0,484601. Eşiğin altında 8683 kare vardır. Medyan poz kalitesi 0,800430 olduğu için bu eşik gözlemlerin çoğunu siler ve skor çöker.

Görüntü bozulmasının yeniden çıkarım sonuçları `ROBUSTNESS_REPORT.md` içindedir. Orijinal videolar değiştirilmedi.
