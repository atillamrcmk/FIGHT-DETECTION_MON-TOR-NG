# Model seçimi

Seçim metriği doğrulama balanced accuracy değeridir. Test kümesi kullanılmadı.

Canlı kural balanced accuracy 0.646. Seçilen `hist_gradient_boosting` değeri 0.799.

Birleştirme protokolü, baseline’ı aşmayan modeli ortalamaya almaz. Eşiği aşanlar: logistic_regression, random_forest, hist_gradient_boosting. Eşit ortalama kurulduysa, tekil modelden yüksek değilse seçilmez. Kayıtlı seçim `hist_gradient_boosting`.

Hist gradient boosting kat ortalaması 0.727 tek doğrulama noktasından düşüktür. Bu nedenle aday PENDING_FINAL_TEST durumundadır. Üretim modeli değildir.

Canlı risk motoru ve 40/70 eşikleri yerinde durur.
