# EXP-009 — dondurulmuş EfficientNet-B0

Omurga torchvision `EfficientNet_B0_Weights.IMAGENET1K_V1` ile yüklendi. Dosya 20,5 MB, SHA-256 `7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934`. Sınıflandırıcı katman çıkarıldı ve ağırlıklar güncellenmedi. Test videosu yazılmadı. Önbellek 210 eğitim ve 70 doğrulama videosu, toplam 280 dosyadır. Çıkarım 508 saniye sürdü.

Her videodan 16 kare, süreye eşit aralıkla, 224 piksele indirilerek alındı. Resmi ön işlem 256 piksele büyütüp 224 piksel kırpar ve ImageNet ortalama ile standart sapmasını uygular. Önbellek kaydı `efficientnet_b0_imagenet1k_v1,frames=16,resize=224,frozen,fp32` dizgesini ve video SHA-256 değerini taşır. Gömü boyutu 16×1280'dir.

4, 8 ve 16 kare, bu 16 gömüden eşit aralıkla seçildi. Zaman ortalamasının üstüne dengeli lojistik regresyon kondu. Seçim, eğitim GroupKFold dengeli doğruluğudur. Doğrulama bir kez raporlanır.

| Kare | Eğitim grup BA | Doğrulama BA | Doğrulama F1 | Doğrulama MCC |
| --- | --- | --- | --- | --- |
| 4 | 0,852404 | 0,800725 | 0,886598 | 0,641980 |
| 8 | 0,864904 | 0,832428 | 0,907216 | 0,709659 |
| 16 | 0,854808 | 0,842391 | 0,905263 | 0,709299 |

8 kare, havuz başlıkları içinde en yüksek eğitim grup skorunu verdi. 16 karenin doğrulama BA değeri 0,842391 daha yüksektir. Bu fark, doğrulama üzerinde ikinci bir seçim yapmak için kullanılmadı.

8 karenin doğrulama ayrımı: TP 44, FP 7, TN 17, FN 2. Duyarlılık 0,956522, özgüllük 0,708333, ROC-AUC 0,917572, PR-AUC 0,955015. Özgüllük, duyarlılığın gerisindedir. Kat BA değerleri 0,857143, 0,892857, 0,857143, 0,767857 ve 0,949519'dur. Dördüncü kat 0,77'ye iner.

Kısmi ince ayar yapılmadı. Aynı gömüler üzerinde 7.222.017 parametreli transformer, eğitim grup BA 0,871772 değerine karşılık doğrulamada 0,729167'ye düştü. 210 videoda omurgayı açmak bu çöküşün daha büyük halidir. Dondurulmuş omurga ve 1281 parametreli başlık, 6 GB sınırının altında kaldı. İleri geçişin tepe VRAM değeri 207.589.888 bayttır.

Bu doğrulama skorları Becerra-Suarez Table 7 ile aynı iddia değildir. Onların 0,8952 doğruluğu kendi sabit video bölümünde, 4 kare ve üç eğitim tohumu ile elde edilmiştir. Bizim 8 karelik doğrulama doğruluğu 0,871429'dur ve olay grubu korunur. Test kümesi açılmadı.
