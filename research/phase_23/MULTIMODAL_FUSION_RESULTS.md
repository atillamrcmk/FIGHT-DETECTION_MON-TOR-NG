# EXP-017 — Çoklu dal birleştirme

Karşılaştırma aynı 84 seçim grubu ve aynı GroupKFold katlarındadır. Akış eklenmedi: poz artı Farneback seçim BA değeri, yalnız pozun altındadır. Eski doğrulamadaki 0,906 eşit ortalama sonucu seçim hedefi değildir.

İlk `fusion_results.json` yığını, bütün seçim OOF satırlarına uydurulup aynı satırlarda skorlandı. `fusion_nested.json` ise taban OOF skorlarını, tutulan grubu görmüş modellere ait eğitim katlarıyla kullandı. İkisi de benimseme sayısı değildir.

Benimseme sayısı `fusion_nested_strict.json` dosyasındadır. Dış katın meta-modeli yalnızca dış eğitim gruplarının iç OOF skorlarını görür. Tutulan gruplar, dış eğitim gruplarına uyan taban modellerle skorlanır.

## Tekil modeller

| Dal | Seçim kat ortalaması BA | Havuz BA | F1 | MCC | Brier |
| --- | ---: | ---: | ---: | ---: | ---: |
| Poz lojistiği | 0,764242 | 0,761599 | 0,815166 | 0,508017 | 0,176348 |
| RGB 16 mean_std | 0,912727 | 0,912382 | 0,941176 | 0,828212 | 0,057068 |
| R3D-18 | 0,853333 | 0,855172 | 0,900000 | 0,710345 | 0,085566 |

## Birleştirme, sıkı iç içe protokol

| Yöntem | Kat ortalaması BA | Havuz BA | F1 | MCC | Brier |
| --- | ---: | ---: | ---: | ---: | ---: |
| Eşit ortalama, poz ve RGB | 0,867879 | 0,868339 | 0,909091 | 0,736677 | 0,085447 |
| İç katta seçilen ağırlıklı ortalama | 0,889848 | 0,890596 | 0,927928 | 0,787888 | 0,066079 |
| Lojistik yığın, poz ve RGB | 0,903636 | 0,903292 | 0,931507 | 0,803378 | 0,065913 |
| Lojistik yığın, poz, RGB ve R3D | 0,933182 | 0,933699 | 0,949309 | 0,857575 | 0,057439 |
| Kalibre eşit ortalama | 0,868636 | 0,868809 | 0,914798 | 0,747345 | 0,086108 |
| Kaliteye duyarlı, q25 | 0,853485 | 0,854232 | 0,887850 | 0,693620 | 0,106307 |

İç kat RGB ağırlıkları 0,7, 0,7, 1,0, 0,6 ve 0,6 oldu. Ağırlıklı ortalama RGB'nin altında kaldı.

Seçim kuralı, kat ortalaması 0,933182 olan üçlü lojistik yığını RGB'nin 0,912727 değerinin üstünde buldu. Bu, dondurulmuş HGB dosyasının yerine geçmez. Canlı uygulamaya kopyalanmadı.

## Onay, bir kez

Onay sıralamayı değiştirmedi. 21 grup, 42 video.

| Model | BA | F1 | MCC | Kesinlik | Duyarlılık | Özgüllük | Brier |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| RGB 16 mean_std | 0,857143 | 0,912281 | 0,728357 | 0,896552 | 0,928571 | 0,785714 | 0,078364 |
| Üçlü yığın | 0,875000 | 0,931034 | 0,782624 | 0,900000 | 0,964286 | 0,785714 | 0,059803 |

Fark bir videodur: RGB FN 2, yığın FN 1. Özgüllük aynıdır, 0,785714. ROC-AUC ikisinde de 0,974490. Bu onay farkı, 33.166.272 parametrelik ek bir video modeli ve 624,74 saniyelik çıkarım karşılığında küçüktür. Kilitli test açılmadı.
