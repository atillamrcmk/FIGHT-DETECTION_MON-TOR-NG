# Araştırma raporu

Zaman 2026-11-28T19:17:37Z. Git `15255f487f993d5512e280aec0fef8355caa29f6`.

Canlı sistem ölçülmeden model karşılaştırmasına geçilmedi. EXP-001 doğrulama F1 0.622, balanced accuracy 0.646.

Eşik araması canlı kuralın yerine geçmedi. Ham skor 70’e ulaşmıyor.

Özellik ayrışmasında en yüksek doğrulama ROC-AUC hareket skorlarındadır. Ayrıntı `research/phase_05/FEATURE_ANALYSIS.md`.

Klasik modeller aynı ayrımı kullanır. Seçilen `hist_gradient_boosting` balanced accuracy 0.799. Fark +0.153. Bu, test başarısı değildir.

GRU ve TCN baseline balanced accuracy değerinin altında kaldı. RGB model pozitif tahmin üretmedi. Birleştirme seçimi `hist_gradient_boosting`. Eşiği aşan üyeler: logistic_regression, random_forest, hist_gradient_boosting.

Pose önbelleği 280 dosyadır ve Git dışındadır.

Çok kamera raporu tahmin uyumunu ölçer, zaman hizalaması yapmaz. Etiket kuyruğu insan işidir. Harici veri indirilmedi.

Model kaydı `research/models/registry.json`. Durum PENDING_FINAL_TEST üretim onayı değildir.

Karşılaştırma tablosu `ALL_EXPERIMENTS_COMPARISON.csv`.
