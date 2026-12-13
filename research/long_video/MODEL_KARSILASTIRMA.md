# Model karşılaştırması

Bu tablodaki başarı sayıları yazarların kendi verisinde bildirdiği sayılardır. Bu projede yeniden üretilmemiştir.

**Sayılar yan yana sıralanamaz.** Kare AUC veya AP, skorun kareleri ne kadar iyi sıraladığını ölçer. F1 ve accuracy tek bir eşikteki karardır. Temporal mAP ise aralığın başlangıç ve bitişini ölçer. Yüksek AUC iyi aralık anlamına gelmez: [frozen-videomae-weakly-supervised](https://github.com/Chava-Sai/frozen-videomae-weakly-supervised) çalışması UCF-Crime şiddet alt kümesinde AUC 0,922 bildirirken aynı modelin temporal mAP@0,5 değeri 0,012'dir.

Yerel ölçümler [RAPOR_TR.md](RAPOR_TR.md) dosyasındadır.

## Ölçülen üç yöntem

| Yöntem | Gerçek CCTV uygunluğu | Bildirilen başarı | Zamansal yerelleştirme | Açık ağırlık ve lisans | Uzun video | RTX 3060 6 GB | İnternetsiz |
| --- | --- | --- | --- | --- | --- | --- | --- |
| SlowFast R50 + lojistik başlık | Başlık, otobüs kamerası ve gönüllü sahnelerinde öğrenildi | Yerel CCTV-01 kısa klip: BA 0,902 | Kendi çıktısı yok. Kayan pencere ile bu projede eklendi | Var, Apache-2.0 | Kayan pencere | Uygun | Evet |
| X3D-M + lojistik başlık | Aynı | Yerel CCTV-01 kısa klip: BA 0,889 | Aynı | Var, Apache-2.0 | Kayan pencere | Uygun | Evet |
| [VadCLIP](https://github.com/nwpu-zxr/VadCLIP) ([makale](https://arxiv.org/abs/2308.11681)) | Kısmen. UCF-Crime ağırlığı güvenlik kamerası, XD-Violence ağırlığı çoğunlukla film ve internet videosu görmüştür | UCF-Crime kare AUC 88,02, XD-Violence kare AP 84,51 | Kare düzeyinde skor verir. Zayıf denetimlidir, sınır etiketi görmemiştir | Var, kod Apache-2.0 | 256 adımlık parça (yaklaşık 137 sn) | Uygun | Evet |

Üçüncü CCTV-01 omurgası R(2+1)D-18, aynı verilerde iki omurganın da gerisinde kaldığı (BA 0,870) için alınmadı.

## İncelenen, ölçülmeyen yöntemler

| Aday | Gerçek CCTV uygunluğu | Bildirilen başarı | Ağırlık ve lisans | Alınmama nedeni |
| --- | --- | --- | --- | --- |
| [violence-movies](https://github.com/sydney-machine-learning/violence-movies) | Yok, film ve dizi sahneleri | README yok | Lisans yok | Alan yanlış, kullanım izni belirsiz |
| [Spatial-Temporal-Violence-Detection-](https://github.com/AbdelrahmanAbdelfatah-1/Spatial-Temporal-Violence-Detection-) | Belirsiz | Bağımsız doğrulama yok | Ağırlık var, lisans yok | Lisans yok. Kayan pencere fikri bu modülde de var |
| [Voilence-Detection-and-Highlight-Generation-using-BiLSTM](https://github.com/neverthesameagain/Voilence-Detection-and-Highlight-Generation-using-BiLSTM) | Yok, film sahneleri | Film sahnelerinde accuracy %93,5 | README "MIT" der, LICENSE dosyası yok | Alan yanlış. Accuracy film sahnelerine aittir |
| [DSANet](https://arxiv.org/abs/2511.10334) (AAAI 2026) | UCF-Crime ve XD-Violence | Kare AUC ve AP | Var, MIT | VadCLIP ile aynı aile. Üç yöntem sınırı. Sonraki aday |
| PEL4VAD | UCF-Crime ve XD-Violence | Kare AUC ve AP | Var, MIT | Ayrı I3D özellik zinciri ister, VadCLIP ile aynı görev |
| RTFM | UCF-Crime ve XD-Violence | Kare AUC ve AP | Ağırlık var, lisans bilgisi bulunamadı | Lisans belirsiz, daha eski |
| HolmesVAU | Karışık | Açıklama üretir | Var, MIT | 2 milyar parametreli görüntü dili modeli. 6 GB sınırında ve uzun kayıtta yavaş |
| [RefineVAD](https://arxiv.org/abs/2511.13204) | UCF-Crime ve XD-Violence | UCF AUC 88,92, XD AP 88,66 | Kod bağlantısı bulunamadı | Çalıştırılamaz |
| [LEC-VAD](https://arxiv.org/abs/2506.13095) | UCF-Crime ve XD-Violence | Kare AUC ve AP | Ağırlık bulunamadı | Çalıştırılamaz |
| frozen-videomae-weakly-supervised | UCF-Crime | AUC 0,922, mAP@0,3 0,034. ShanghaiTech'e aktarımda AUC 0,371 | Lisans ve ağırlık bulunamadı | 16 GB GPU önerir. Alan değişince çöktüğünü kendisi bildirir |

## Veri kümeleri

| Küme | Alan | Zamansal etiket | Erişim | Karar |
| --- | --- | --- | --- | --- |
| [BEHAVE](https://homepages.inf.ed.ac.uk/rbf/BEHAVEDATA/INTERACTIONS/) | Sabit dış mekân kamerası, canlandırma | Başlangıç ve bitiş karesi | Açık, araştırma kullanımı serbest | Kullanıldı |
| [CAVIAR](https://homepages.inf.ed.ac.uk/rbf/CAVIARDATA1/) | Sabit iç mekân kamerası, canlandırma | Kare düzeyi | Açık, kaynak gösterilir | Geliştirmede kullanıldı |
| [MEVA](https://mevadata.org) | Sabit güvenlik kameraları | Kavga sınıfı yok | Açık, CC BY 4.0 | Uzun normal kayıt olarak kullanıldı |
| [CCTV-Fights](https://rose1.ntu.edu.sg/dataset/cctvFights/) | 1000 video, 280'i güvenlik kamerası | Başlangıç ve bitiş | Kayıt ve imzalı sözleşme ister | Alınmadı. **En değerli sonraki adım** |
| UBI-Fights | 1000 video, 80 saat | Kare düzeyi | Sunucuya bağlanılamadı, lisans bulunamadı | Alınmadı |
| [XD-Violence](https://roc-ng.github.io/XD-Violence/) | Çoğunlukla film ve internet videosu | Test bölümünde var | Açık, lisans metni bulunamadı | Alınmadı, alan uygun değil |
| [DVD](https://arxiv.org/abs/2506.05372) | 500 video | Kare düzeyi | Yayımlandığı bulunamadı | Alınamadı |
