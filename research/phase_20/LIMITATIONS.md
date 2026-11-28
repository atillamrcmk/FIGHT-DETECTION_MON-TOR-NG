# Sınırlar

Nihai test, kontrollü AIRTLab kliplerindeki video düzeyi sınıflandırmayı ölçer. Cezaevi koşullarında doğrulama veya üretim onayı değildir.

Aktör kimliği metadata’da yoktur. Aynı oyuncuların bölmeler arasında tekrar etmesi ölçülemedi. SHA-256 kopya bulunmadı. Bu, sahne benzerliğini elemez.

Zamansal ground truth yoktur. Olayın başlangıcı ve çok kameralı senkronizasyon bu testin konusu değildir.

Model, doğrulama balanced accuracy ile üç klasik aday arasından seçildi. Bu seçim testten önce yapıldı ve testten sonra değiştirilmedi. Doğrulama noktası, grup çapraz doğrulama ortalamasından yüksektir. Aynı modele eğitim videoları yeniden sorulduğunda bütün metrikler 1.000 çıktı. Bu, eğitim kümesinin ezberlendiğini gösterir. Test balanced accuracy 0.746, doğrulama 0.799 ve kat ortalaması 0.727 arasındadır.

`person_count_mean` ve `clustering_score_mean` permütasyon skorlarını yükseltir. Birbirleriyle ve sahne düzeniyle ilişkili olabilirler. Önem sırası nedensel bir açıklama değildir.

`fight_model_score` sabit sıfırdır. Öğrenilmiş bir ölçekleyici yoktur. Karar eşiği 0.5’tir ve testte aranmadı.

Altı modelin 0.809 tanı ortalaması seçimi değiştirmedi. Testte yalnızca baseline, dondurulmuş aday ve eğitim çoğunluğu değerlendirildi.
