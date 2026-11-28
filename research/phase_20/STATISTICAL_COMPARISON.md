# İstatistik

Birim olay grubudur. 1000 tekrar, tohum 42, yüzdelik aralık. Aynı çekiliş baseline ve aday için ortaktır.

| Metrik | Fark | Alt | Üst |
| --- | ---: | ---: | ---: |
| accuracy | 0.185714 | 0.042857 | 0.328571 |
| balanced_accuracy | 0.151268 | 0.017315 | 0.303586 |
| precision | 0.083230 | -0.028795 | 0.216643 |
| recall | 0.260870 | 0.095201 | 0.441176 |
| specificity | 0.041667 | -0.166667 | 0.300000 |
| f1 | 0.184112 | 0.062371 | 0.328233 |
| macro_f1 | 0.171152 | 0.038381 | 0.320308 |
| mcc | 0.312175 | 0.048172 | 0.604188 |
| roc_auc | 0.170743 | 0.021983 | 0.326519 |
| pr_auc | -0.007514 | -0.086557 | 0.068070 |
| false_positive_rate | -0.041667 | -0.300000 | 0.166667 |
| false_negative_rate | -0.260870 | -0.441176 | -0.095201 |

Aralık sıfırı içeriyorsa bu test kümesinde farkın yönü gürültüden ayrılamaz.
Çoğunluk sınıfının ROC-AUC ve PR-AUC değerleri yoktur. Sabit skor sıralama yapmaz.
Bu aralıklar cezaevi kamerasına genellenmez.
