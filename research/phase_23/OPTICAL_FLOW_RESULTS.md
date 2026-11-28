# EXP-015 — Optik akış

Özellikler sahne düzeyindedir. Kişi kimliği ve kalıcı davranış profili yoktur. 16 eşit aralıklı çift, 160×90 gri kare. Özellikler: ortalama büyüklük, ortanca büyüklük, P95 büyüklük, zamansal değişim, yön entropisi, hareket tutarlılığı, kamera hareketi göstergesi. Kamera göstergesi, akış büyüklüğünün değişim katsayısının ortalamasıdır. Düşük değer, hareketin uzamda düzgün olduğunu ve kamera hareketi olabileceğini söyler.

Sınıflandırıcı, seçim gruplarında GroupKFold ile HistGradientBoosting'dir: max_iter 80, öğrenme hızı 0,08, max_leaf_nodes 15, min_samples_leaf 20, l2 1,0, early_stopping kapalı, class_weight balanced, random_state 42. Poz karşılaştırması aynı katlarda lojistik regresyondur.

## Farneback

| Model | Seçim BA |
| --- | ---: |
| Yalnız akış | 0,613030 |
| Yalnız poz | 0,764242 |
| Poz artı akış | 0,755909 |

Poz artı akış, yalnız pozun altındadır. Hibrite alınmadı. Onay skorlanmadı. Test okunmadı.

## DIS

OpenCV `DISOpticalFlow_create(DISOPTICAL_FLOW_PRESET_FAST)`. Aynı 16 örnek, 160×90 ve aynı yedi sahne özelliği. Yalnızca 168 seçim videosu. Süre 272,56 saniye. Onay skorlanmadı.

| Model | Seçim BA |
| --- | ---: |
| Yalnız DIS | 0,562273 |
| Yalnız poz | 0,764242 |
| Poz artı DIS | 0,768788 |

Poz artı DIS, yalnız pozun 0,004545 üstündedir. Betik eşitsizliği bunu `adopted_into_hybrid: true` yazar. Yalnız DIS, Farneback'in 0,613030 değerinin altındadır. Bu fark, RGB yığını onaylandıktan sonra yeni bir birleştirme turu açmak için kullanılmadı. RGB adayı 0,912727 ile dururken 0,004545'lik poz farkı, akışı hibrite zorlamaz. Onay ve test skorlanmadı.
