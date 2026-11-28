# Eşik araması

Canlı eşikler değiştirilmedi. Seçim eğitim kümesindedir.

| Aday | Eşik | Doğrulama F1 | Precision | Recall | Balanced accuracy | MCC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| current_engine_threshold_70 | 70.0 | tanımsız | tanımsız | 0.000 | 0.500 | tanımsız |
| f1_threshold | 20.0 | 0.792 | 0.727 | 0.870 | 0.622 | 0.283 |
| balanced_accuracy_threshold | 25.0 | 0.719 | 0.744 | 0.696 | 0.619 | 0.231 |
| precision_threshold | 30.0 | 0.514 | 0.750 | 0.391 | 0.571 | 0.141 |
| recall_threshold | 20.0 | 0.792 | 0.727 | 0.870 | 0.622 | 0.283 |
| duration_at_70 | 70.0 | tanımsız | tanımsız | 0.000 | 0.500 | tanımsız |
| ema_0.5 | 20.0 | 0.697 | 0.721 | 0.674 | 0.587 | 0.170 |
| exp001_live_alarm_rule | canlı kural | 0.622 | 0.821 | 0.500 | 0.646 | 0.283 |

Eğitim balanced accuracy kuralıyla aday: `balanced_accuracy_threshold` (eşik 25).
Bu aday canlı uygulamaya yazılmadı.

Ham motor skoru 70'e ulaşmadığı için eşik 70 bütün videoları NON_VIOLENT sayar. Canlı alarmlar, skor 70'i geçtiği için değil, doğrudan sinyal kuralı skoru 70'e yükselttiği için oluşur. Eşik 20 ve 25, F1 değerini yükseltir çünkü daha çok videoyu VIOLENT sayar. Doğrulama balanced accuracy değerleri (0.622 ve 0.619) canlı kuralın 0.646 değerinin altındadır. Bu nedenle eşik araması canlı kuralın yerine geçirilmedi.