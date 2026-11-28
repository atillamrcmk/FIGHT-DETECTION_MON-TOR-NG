# EXP-004

GRU doğrulama balanced accuracy 0.599, F1 0.731, ROC-AUC 0.585. Canlı kuralın balanced accuracy değeri 0.646. GRU bu metriği geçmediği için aday değildir.

Zamansal CNN doğrulama balanced accuracy 0.613, F1 0.563, ROC-AUC 0.716. Balanced accuracy ve F1 canlı kuralın altındadır. ROC-AUC canlı kuralın 0.667 değerinin üstündedir. Sabit 0.5 eşiği ve eğitim kümesinde seçilen eşik aynı doğrulama balanced accuracy değerini verdi.

ST-GCN ve PoseConv3D eğitilmedi. 210 eğitim videosu video düzeyinde etiket taşır. 6 GB bütçe bu modellere ayrılmadı.

Zamansal lokalizasyon doğruluğu ölçülmedi.
