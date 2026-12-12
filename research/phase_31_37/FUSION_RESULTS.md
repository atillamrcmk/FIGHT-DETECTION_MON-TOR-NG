# Kural ve model birleştirme

Kaynak: `research/results/EXP-034-FUSION/rule_fusion.json` ve `rule_gain_paired.json`. Dış kat GroupKFold, AIRTLab seçim grupları, 168 video, 84 grup. Üst modeller yalnız iç katların kat dışı skorlarını görür. Eşik 0,5. Canlı 40 ve 70 değiştirilmedi. `rule_alarm` sert alarmdır. `rule_risk` maksimum riskin 100'e bölümüdür ve olasılık değildir. Gözlem kapısı, `valid_observation_ratio` 0,5'in altındaysa alarm kuralını, değilse EfficientNet skorunu kullanır. Bu kesim aranmadı. Seçici doğruluk, skor 0,35 ile 0,65 arasındayken raporlanır ve model seçmez.

Surveillance Fight ve kilitli test okunmadı. Harici skorlardan ağırlık veya eşik üretilmedi. Süre 16,93 saniye. Lojistik oturtmadır. Ayrı bir çıkarım gecikmesi ölçülmedi.

## Seçim kat ortalaması

| Yöntem | Kat BA | Havuz BA | F1 | MCC | Brier | ECE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Alarm kuralı | 0,620000 | 0,618966 | 0,670051 | 0,226391 | 0,386905 | 0,386905 |
| Risk skoru | 0,620000 | 0,618966 | 0,670051 | 0,226391 | 0,228405 | 0,124069 |
| Poz | 0,764242 | 0,761599 | 0,815166 | 0,508017 | 0,176348 | 0,103370 |
| EfficientNet-B0 | 0,912727 | 0,912382 | 0,941176 | 0,828212 | 0,057068 | 0,049778 |
| ResNet18 | 0,906515 | 0,907837 | 0,936364 | 0,815674 | 0,065049 | 0,059474 |
| R3D-18 | 0,853333 | 0,855172 | 0,900000 | 0,710345 | 0,085566 | 0,078845 |
| Eşit ortalama, kural + poz + RGB + R3D | 0,911970 | 0,911912 | 0,935780 | 0,817443 | 0,092225 | 0,162907 |
| Kural + EfficientNet yığını | 0,921061 | 0,921003 | 0,945455 | 0,842006 | 0,066427 | 0,130457 |
| Poz + EfficientNet + R3D | 0,933182 | 0,933699 | 0,949309 | 0,857575 | 0,057439 | 0,088114 |
| Kural + poz + EfficientNet + R3D | 0,938636 | 0,937774 | 0,948837 | 0,859856 | 0,057073 | 0,076599 |
| Gözlem kapısı veya EfficientNet | 0,912727 | 0,912382 | 0,941176 | 0,828212 | 0,057068 | 0,049778 |

Üç kollu yığının kat BA değeri 0,933182, FAZ 23 sıkı protokolünü yeniden üretir. Havuz BA, kat ortalamasından ayrıdır ve CSV'de `balanced_accuracy` sütunundadır.

Dört kollu yığın havuzu: kesinlik 0,971429, duyarlılık 0,927273, özgüllük 0,948276, ROC-AUC 0,979467, PR-AUC 0,990195. İnceleme kapsamı 0,071429. Karar verilen alt kümenin BA değeri 0,961538, aynı kat dışı skorlardandır ve bağımsız test değildir.

Gözlem kapısı, EfficientNet ile aynı kat BA'yı verdi. Bu kesimde karar değişmedi.

## Eşleştirilmiş farklar

Tohum 23, 1000 tekrar, 84 grup.

- Dört kollu yığın eksi EfficientNet: ortalama 0,027819, aralık −0,014583 ile 0,079167, sıfırı içerir.
- Dört kollu yığın eksi üç kollu yığın: ortalama 0,004369, aralık −0,012671 ile 0,025862, sıfırı içerir.

`rule_fusion.json` içindeki `adopted: true`, nokta tahmininin en iyi tekil modeli geçmesinden gelir. Eşleştirilmiş aralık sıfırı içerdiği için kayıt defteri bu yığını benimsemez. Kural skoru, mevcut yığının üstüne güvenilir bir kazanç eklemedi. Canlı uygulamaya kopyalanmadı.

## Harici küme ile ilişki

Surveillance Fight sıfır-atışında canlı kural BA 0,710000 ile derin modellere yakındı ve dondurulmuş HGB'nin üstündeydi. HGB eksi kural aralığı sıfırı dışlıyordu. AIRTLab seçiminde aynı kuralın kat BA değeri 0,620000'dir. Kuralın harici rekabeti, geliştirme kümesinde tamamlayıcılık kanıtı değildir ve ağırlık öğrenmede kullanılmadı.
