# EXP-001 sonuçları

Pozitif sınıf VIOLENT. Tahmin, en az bir alarm tetiğidir. ROC-AUC ve PR-AUC maksimum risk skorunu kullanır. Test kümesi çalıştırılmadı.

Eğitimde değerlendirilen video 210. Dışarıda bırakılan başarısız 0. Gözlem yetersiz 0.

Doğrulamada değerlendirilen video 70. Dışarıda bırakılan başarısız 0. Gözlem yetersiz 0.

## Eğitim

| Metrik | Değer |
| --- | ---: |
| tp | 87 |
| fp | 24 |
| tn | 48 |
| fn | 51 |
| accuracy | 0.643 |
| balanced_accuracy | 0.649 |
| precision | 0.784 |
| recall | 0.630 |
| specificity | 0.667 |
| f1 | 0.699 |
| macro_f1 | 0.630 |
| mcc | 0.283 |
| false_positive_rate | 0.333 |
| false_negative_rate | 0.370 |
| roc_auc | 0.671 |
| pr_auc | 0.923 |

## Doğrulama

| Metrik | Değer |
| --- | ---: |
| tp | 23 |
| fp | 5 |
| tn | 19 |
| fn | 23 |
| accuracy | 0.600 |
| balanced_accuracy | 0.646 |
| precision | 0.821 |
| recall | 0.500 |
| specificity | 0.792 |
| f1 | 0.622 |
| macro_f1 | 0.599 |
| mcc | 0.283 |
| false_positive_rate | 0.208 |
| false_negative_rate | 0.500 |
| roc_auc | 0.667 |
| pr_auc | 0.902 |

## Çoğunluk sınıfı

Eğitim etiketlerinden çoğunluk sınıfı `VIOLENT`. Bu bir model değildir. Her videoya bu etiket verilir.

| Küme | Accuracy | Balanced accuracy | F1 | MCC |
| --- | ---: | ---: | ---: | ---: |
| Eğitim, sistem | 0.643 | 0.649 | 0.699 | 0.283 |
| Eğitim, çoğunluk | 0.657 | 0.500 | 0.793 | tanımsız |
| Doğrulama, sistem | 0.600 | 0.646 | 0.622 | 0.283 |
| Doğrulama, çoğunluk | 0.657 | 0.500 | 0.793 | tanımsız |

Maksimum risk medyanı, eğitim VIOLENT 70.000, eğitim NON_VIOLENT 40.000. Doğrulama VIOLENT 55.000, doğrulama NON_VIOLENT 40.000.

İkincil UYARI işareti birincil F1 hesabına girmez. Eğitimde en az bir UYARI veya ALARM olan video sayısı 188. Doğrulamada 55.
