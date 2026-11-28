# Ablasyon

Yalnızca çalıştırılmış bileşenler vardır. Geliştirilmemiş model için satır üretilmedi.

| Deney | Model | F1 | Balanced accuracy | Precision | Recall | MCC |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| EXP-001 | live_alarm_rule | 0.622 | 0.646 | 0.821 | 0.500 | 0.283 |
| EXP-002 | current_engine_threshold_70 | yok | 0.500 | yok | 0.000 | yok |
| EXP-002 | f1_threshold | 0.792 | 0.622 | 0.727 | 0.870 | 0.283 |
| EXP-002 | balanced_accuracy_threshold | 0.719 | 0.619 | 0.744 | 0.696 | 0.231 |
| EXP-002 | precision_threshold | 0.514 | 0.571 | 0.750 | 0.391 | 0.141 |
| EXP-002 | recall_threshold | 0.792 | 0.622 | 0.727 | 0.870 | 0.283 |
| EXP-002 | duration_at_70 | yok | 0.500 | yok | 0.000 | yok |
| EXP-002 | ema_0.5 | 0.697 | 0.587 | 0.721 | 0.674 | 0.170 |
| EXP-002 | exp001_live_alarm_rule | 0.622 | 0.646 | 0.821 | 0.500 | 0.283 |
| EXP-003 | logistic_regression | 0.691 | 0.659 | 0.800 | 0.609 | 0.301 |
| EXP-003 | random_forest | 0.863 | 0.779 | 0.837 | 0.891 | 0.578 |
| EXP-003 | hist_gradient_boosting | 0.857 | 0.799 | 0.867 | 0.848 | 0.592 |
| EXP-004 | gru | 0.731 | 0.599 | 0.723 | 0.739 | 0.200 |
| EXP-004 | tcn | 0.563 | 0.613 | 0.800 | 0.435 | 0.224 |
| EXP-005 | rgb_small | yok | 0.500 | yok | 0.000 | yok |
| OPERATING-POINT | gru | 0.731 | 0.599 | 0.723 | 0.739 | 0.200 |
| OPERATING-POINT | tcn | 0.563 | 0.613 | 0.800 | 0.435 | 0.224 |
| OPERATING-POINT | rgb_small | 0.793 | 0.500 | 0.657 | 1.000 | yok |
| EXP-006 | all_member_average | 0.854 | 0.809 | 0.884 | 0.826 | 0.602 |
| EXP-006 | eligible_equal_weight | 0.828 | 0.787 | 0.878 | 0.783 | 0.553 |
| EXP-006 | learned_fusion_diagnostic | 0.857 | 0.799 | 0.867 | 0.848 | 0.592 |

Canlı kural referansı balanced accuracy 0.646.
Ham motor eşiği 70, bütün doğrulama videolarını NON_VIOLENT sayar. Canlı alarm, doğrudan sinyal kuralının skoru yükseltmesinden gelir.
EMA adayı canlı kuralın balanced accuracy değerinin altındadır.
Kalite elemesi ayrı bir model olarak çalıştırılmadı. EXP-001 doğrulamasında yetersiz gözlem sayısı 0’dır. Bu eleme sonucu değiştirecek bir küme bırakmamıştır.
Bütün üyelerin eşit ortalaması seçim değildir. Balanced accuracy 0.809.
Zamansal bileşen GRU ve TCN satırlarıdır. İkisi de canlı kuralın balanced accuracy değerini geçmedi.
RGB satırı görüntü kolunun bu çözünürlükte ayrıştırmadığını gösterir.
