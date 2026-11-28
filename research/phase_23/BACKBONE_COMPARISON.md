# EXP-014 — Hafif görüntü omurgaları

Üç omurga da resmi torchvision ImageNet-1K V1 ağırlığıyla donduruldu. Aynı 16 kare ve mean_std lojistik protokolü kullanıldı. Seçim, 84 grupluk GroupKFold BA ortalamasıdır. Onay, EXP-013'te açıldığı için ikinci bakıştır.

| Omurga | Parametre | Özellik | Seçim BA | Tepe VRAM | Çıkarım süresi |
| --- | ---: | ---: | ---: | ---: | ---: |
| EfficientNet-B0, 16 kare | 5.288.548 | 2560 | 0,912727 | önceki fazda 207.589.888 bayt, 16 yerleşik kare ileri geçiş | önceki faz, 280 video, 508 saniye |
| MobileNetV3-Large, 16 kare | 5.483.032 | 1920 | 0,910303 | 139.402.752 | 746,42 saniye, 280 video |
| ResNet18, 16 kare | 11.689.512 | 1024 | 0,906515 | 159.251.456 | 619,34 saniye, 280 video |
| EfficientNet-B0, 32 kare | 5.288.548 | 2560 | 0,912727 | 372.662.784 | 824,57 saniye, 280 video |

Süreler video çözümlemesini içerir. MobileNet ve ResNet süreleri, ardışık çıkarım sürecindeki artıştır. Saf GPU gecikmesi değildir.

Ağırlık SHA-256:

- MobileNetV3-Large: `8738ca797c879b547d18bbd15da5736ff2557b2036a9af72225393ca61759a04`
- ResNet18: `f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec`
- EfficientNet-B0: `7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934`

Seçim kuralı EfficientNet-B0 16 kare mean_std değerini bıraktı. MobileNet farkı 0,002424'tür. Bu, 168 videoluk kümede küçük bir farktır. MobileNet tepe belleği daha düşüktür. Maliyet kısıtı seçim kuralına önceden konmadığı için sıralama değiştirilmedi. Daha büyük bir omurga indirilmedi.

Seçilen EfficientNet başlığının ikinci onay bakışı EXP-013 ile aynıdır: BA 0,857143, F1 0,912281, MCC 0,728357.
