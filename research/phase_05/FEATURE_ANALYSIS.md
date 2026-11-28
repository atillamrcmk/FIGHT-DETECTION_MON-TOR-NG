# Özellik ayrışması

Skorlar EXP-001 kare kayıtlarından video düzeyinde yeniden hesaplandı. Pose yeniden çalıştırılmadı. Test kümesi okunmadı.

| Özellik | Eğitim ROC-AUC | Doğrulama ROC-AUC | Gürültü sonrası doğrulama ROC-AUC |
| --- | ---: | ---: | ---: |
| movement_score_max | 0.744 | 0.765 | 0.760 |
| movement_score_mean | 0.754 | 0.755 | 0.749 |
| person_count_mean | 0.731 | 0.678 | 0.689 |
| scene_motion_score_max | 0.680 | 0.666 | 0.659 |
| pose_agitation_score_mean | 0.711 | 0.650 | 0.636 |
| pose_agitation_score_max | 0.647 | 0.616 | 0.638 |
| interaction_score_max | 0.605 | 0.611 | 0.620 |
| scene_motion_score_mean | 0.662 | 0.610 | 0.611 |
| clustering_score_mean | 0.465 | 0.594 | 0.604 |
| clustering_score_max | 0.566 | 0.591 | 0.578 |
| interaction_score_mean | 0.594 | 0.576 | 0.606 |
| fight_model_score_max | 0.500 | 0.500 | 0.500 |
| fight_model_score_mean | 0.500 | 0.500 | 0.500 |
| frames | 0.582 | 0.495 | 0.488 |
| pose_quality_mean | 0.417 | 0.331 | 0.344 |

## Yüksek korelasyon (eğitim, |r| >= 0.85)

- interaction_score_max ve interaction_score_mean: 0.857
- scene_motion_score_max ve scene_motion_score_mean: 0.861

`fight_model_score` bütün videolarda sıfırdır; ayrım gücü 0.50 beklenen şans düzeyidir. Ağırlık dosyası yoktur. Sabit sütun korelasyonu tanımsızdır ve yüksek korelasyon listesine alınmamıştır.

Eksik değer oranı, bileşen sözlüğü olan karelerde sıfırdır; sözlük yoksa video özelliği 0 yazılır ve bu 0 eksik değer sayılmaz.
Kamera ortalamaları `feature_report.json` içindedir. Kişi kimliği eşleştirilmedi.
