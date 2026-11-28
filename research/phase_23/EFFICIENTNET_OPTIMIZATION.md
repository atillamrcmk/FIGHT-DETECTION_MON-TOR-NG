# EXP-013 — EfficientNet-B0

Seçim kuralı eğitim olay gruplarının tohum 23 bölümündedir. 84 seçim grubu, 168 video. 21 onay grubu, 42 video. İki küme kesişmez. Eski doğrulama ve kilitli test seçime girmedi. Birincil metrik, beş katlı GroupKFold dengeli doğruluğunun ortalamasıdır. Onay metrikleri sıralamadan sonra bir kez yazıldı.

## Ağırlık ve önişleme

Önbellek `research/datasets/embedding_cache/efficientnet_b0_16`. torchvision `EfficientNet_B0_Weights.IMAGENET1K_V1`. Dosya `efficientnet_b0_rwightman-7f5810bc.pth`. SHA-256 `7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934`. 280 eğitim ve doğrulama videosu, 0 test videosu. Yapılandırma `efficientnet_b0_imagenet1k_v1,frames=16,resize=224,frozen,fp32`.

Kareler video süresine eşit aralıkla alınır, 224 piksele küçültülür, sonra resmi torchvision dönüşümü uygulanır: 256 yeniden boyut, 224 merkez kırpma, ImageNet ortalama ve standart sapma. Omurga dondurulmuştur. Sınıflandırıcı kimlik katmanıdır. Özellik boyutu kare başına 1280.

32 karelik önbellek aynı ağırlığı kullanır. SHA-256 aynıdır. Çıkarım 280 video için 824,57 saniye sürdü. Tepe VRAM 372.662.784 bayt.

4 ve 8 kare, 16 karelik önbelleğin eşit aralıklı alt örnekleridir. Ham videodan ikinci bir segment çekimi yapılmadı. `mean_delta`, ortalama ile ardışık kare farkının ortalamasını birleştirir. Bu, hafif zamansal havuzlamadır.

## Seçim

| Kare | Havuz | Seçim BA | Onay BA | Özellik |
| --- | --- | ---: | ---: | ---: |
| 4 | mean | 0,886212 | 0,875000 | 1280 |
| 4 | max | 0,859091 | 0,821429 | 1280 |
| 4 | mean_std | 0,880303 | 0,839286 | 2560 |
| 4 | mean_delta | 0,876515 | 0,839286 | 2560 |
| 8 | mean | 0,885303 | 0,785714 | 1280 |
| 8 | max | 0,862879 | 0,803571 | 1280 |
| 8 | mean_std | 0,891515 | 0,839286 | 2560 |
| 8 | mean_delta | 0,895303 | 0,839286 | 2560 |
| 16 | mean | 0,893636 | 0,785714 | 1280 |
| 16 | max | 0,890758 | 0,803571 | 1280 |
| 16 | mean_std | 0,912727 | 0,857143 | 2560 |
| 16 | mean_delta | 0,908182 | 0,857143 | 2560 |
| 32 | mean_std | 0,912727 | skorlanmadı | 2560 |

Seçilen aday 16 kare, ortalama artı standart sapmadır. 32 kare aynı seçim değerini verdi. Eşitlikte listedeki 16 kare kaldı. 4 kare ortalamanın onay BA değeri 0,875000, seçilenden yüksektir. Onay, sıralamayı değiştirmedi.

Seçilen başlığın onay kümesi: doğruluk 0,880952, BA 0,857143, kesinlik 0,896552, duyarlılık 0,928571, özgüllük 0,785714, F1 0,912281, MCC 0,728357, ROC-AUC 0,974490, PR-AUC 0,987776, Brier 0,078364. 42 video, TP 26, FP 3, TN 11, FN 2.

Aynı onay kümesinde, yalnız seçim gruplarına uyan poz lojistiği BA 0,839286, F1 0,915254, MCC 0,727548.

## Kısmi ince ayar pilotu

Son Evrişim bloğu ve sınıflandırıcı açıldı. Bir GroupKFold katı, bir epoch, 8 kare, öğrenme hızı 0,0001. 34 tutulan video. Tutulan BA 0,500000. Brier 0,237941. Süre 407,23 saniye. Tepe VRAM 127.841.792 bayt. Bu pilot seçime girmedi. Dondurulmuş 16 kare mean_std adayı duruyor. Tam ince ayar açılmadı.
