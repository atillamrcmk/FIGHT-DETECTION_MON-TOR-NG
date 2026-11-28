# Özellik katkısı

Model ve eşik değiştirilmedi. Permütasyon, balanced accuracy düşüşüdür. 30 tekrar, tohum 42. Test videosu kullanılmadı.

15 giriş vardır. Hepsi video özetidir.

| Özellik | Hesap |
| --- | --- |
| movement_score_max, movement_score_mean | Kare hareket skorunun en büyüğü ve ortalaması |
| pose_agitation_score_max, pose_agitation_score_mean | Pose hareketliliği |
| interaction_score_max, interaction_score_mean | Etkileşim skoru |
| clustering_score_max, clustering_score_mean | Kümelenme skoru |
| scene_motion_score_max, scene_motion_score_mean | Sahne hareketi |
| fight_model_score_max, fight_model_score_mean | Ağırlık dosyası olmadığı için sabit 0 |
| pose_quality_mean | Kare pose kalitesinin ortalaması |
| person_count_mean | İzlenen kişi sayısının ortalaması |
| frames | Bileşeni olan kare sayısı |

## Eğitim, permütasyon düşüşü

| Özellik | Ortalama düşüş | Standart sapma |
| --- | ---: | ---: |
| clustering_score_mean | 0.185 | 0.020 |
| person_count_mean | 0.175 | 0.022 |
| pose_agitation_score_mean | 0.035 | 0.009 |
| movement_score_max | 0.027 | 0.007 |
| movement_score_mean | 0.026 | 0.010 |
| frames | 0.017 | 0.007 |
| scene_motion_score_mean | 0.009 | 0.004 |
| pose_quality_mean | 0.008 | 0.004 |
| scene_motion_score_max | 0.002 | 0.002 |
| pose_agitation_score_max | 0.000 | 0.001 |
| interaction_score_max | 0.000 | 0.000 |
| interaction_score_mean | 0.000 | 0.000 |
| clustering_score_max | 0.000 | 0.000 |
| fight_model_score_max | 0.000 | 0.000 |
| fight_model_score_mean | 0.000 | 0.000 |

## Doğrulama, permütasyon düşüşü

| Özellik | Ortalama düşüş | Standart sapma |
| --- | ---: | ---: |
| person_count_mean | 0.093 | 0.031 |
| movement_score_mean | 0.081 | 0.031 |
| clustering_score_mean | 0.069 | 0.040 |
| pose_quality_mean | 0.031 | 0.021 |
| movement_score_max | 0.030 | 0.024 |
| scene_motion_score_mean | 0.025 | 0.026 |
| pose_agitation_score_mean | 0.018 | 0.024 |
| pose_agitation_score_max | 0.013 | 0.016 |
| interaction_score_max | 0.011 | 0.009 |
| interaction_score_mean | 0.005 | 0.011 |
| frames | 0.004 | 0.018 |
| scene_motion_score_max | -0.007 | 0.014 |
| clustering_score_max | 0.000 | 0.000 |
| fight_model_score_max | 0.000 | 0.000 |
| fight_model_score_mean | 0.000 | 0.000 |

Eğitimde `interaction_score` maksimumu ile ortalamasının Pearson korelasyonu 0.857, `scene_motion_score` çiftinin korelasyonu 0.861’dir. Korelasyonlu sütunlar permütasyon skorunu bölüşebilir. Bir sütunun sıfır görünmesi, bilginin diğer sütunda taşınmadığı anlamına gelmez.

`person_count_mean` ile `clustering_score_mean` aynı sahne düzeninden beslenebilir. Yüksek düşüş, kavga hareketinin kendisini tek başına kanıtlamaz.

Doğrulamada `scene_motion_score_max` düşüşü eksi çıkmıştır. Karıştırma, bu küçük kümede skoru iyileştirmiştir. Bu gürültüdür.
