# Nihai test

Tek geçiş. Model ve eşik testten sonra değiştirilmedi. Başka aday skorlanmadı.

Video 70, olay grubu 35, başarısız 0, başarısız oran 0.000.
Boru hattı ortalama FPS 28.746813988007464. Hist gradient boosting özellik ve tahmin süresi 0.147 saniye.
Çoğunluk sınıfı eğitim etiketlerinden geldi: VIOLENT.

| Yöntem | F1 | Precision | Recall | Balanced accuracy | MCC | ROC-AUC | PR-AUC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 0.641975 | 0.742857 | 0.565217 | 0.595109 | 0.180579 | 0.627264 | 0.899001 |
| Hist gradient boosting | 0.826087 | 0.826087 | 0.826087 | 0.746377 | 0.492754 | 0.798007 | 0.891486 |
| Çoğunluk | 0.793103 | 0.657143 | 1.000000 | 0.500000 |  |  |  |

## Karmaşıklık matrisleri

- Baseline: TP 26, FP 9, TN 15, FN 20, accuracy 0.585714, specificity 0.625000, FPR 0.375000, FNR 0.434783, macro F1 0.575225.
- Hist gradient boosting: TP 38, FP 8, TN 16, FN 8, accuracy 0.771429, specificity 0.666667, FPR 0.333333, FNR 0.173913, macro F1 0.746377.
- Çoğunluk: TP 46, FP 24, TN 0, FN 0, accuracy 0.657143, specificity 0.000000, FPR 1.000000, FNR 0.000000, macro F1 .

## Grup bootstrap %95

- baseline balanced accuracy: 0.469380 – 0.723259
- hist_gradient_boosting balanced accuracy: 0.636494 – 0.850013
- majority_from_train balanced accuracy: 0.500000 – 0.500000

## Eğitim, çapraz doğrulama ve doğrulama

Eğitim satırı, tüm eğitim verisine sığmış modelin aynı verilere tekrar bakmasıdır. İyimserdir.

GroupKFold balanced accuracy: 0.767857, 0.714286, 0.785714, 0.660714, 0.704327. Ortalama 0.726580.

| Katman | F1 | Balanced accuracy | Precision | Recall | MCC | ROC-AUC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Eğitim, örnek içi | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 | 1.000000 |
| Doğrulama | 0.857143 | 0.798913 | 0.866667 | 0.847826 | 0.592220 | 0.865036 |
