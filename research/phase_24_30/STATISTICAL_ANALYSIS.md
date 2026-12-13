# İstatistik

Birim kliptir. Bağımsızlık birimi kaynak gruptur. 300 klip, 74 grup. Aynı grubun klipleri bootstrap'ta birlikte çekilir. 1000 tekrar, tohum 23. Yöntem `research/experiments/exp019_camera/run.py` içindeki grup bootstrap'ıdır. Eşleştirilmiş farklar `research/results/EXP-026-ZERO-SHOT/surveillance_fight_paired.json` dosyasındadır. Bu dosya model seçmez.

## Tek model aralıkları

Harici dengeli doğruluk için grup bootstrap:

| Model | Ortalama | Alt | Üst |
| --- | ---: | ---: | ---: |
| EfficientNet-B0 | 0,683773 | 0,637762 | 0,735197 |
| MobileNetV3-Large | 0,594580 | 0,540035 | 0,647014 |
| ResNet18 | 0,716840 | 0,667147 | 0,763905 |
| R3D-18 | 0,660754 | 0,612246 | 0,705859 |
| Dondurulmuş HGB | 0,615804 | 0,559025 | 0,679445 |
| Poz lojistiği | 0,640688 | 0,579704 | 0,692048 |
| Yığın | 0,709730 | 0,663481 | 0,759379 |

Canlı kural için tek başına aralık üretilmedi. Karar sert etikettir. Farklar eşleştirilmiş bootstrap'tadır.

## Eşleştirilmiş farklar

Hiçbir derin model, canlı kurala veya birbirine karşı sıfırı dışlayan bir dengeli doğruluk farkı vermedi. Tek sıfırı dışlayan fark, dondurulmuş HGB eksi canlı kuraldır: ortalama −0,095678, aralık −0,159231 ile −0,034621. HGB bu harici kümede canlı kuralın altındadır.

## Yapılmayanlar

Çok tohumlu yeniden eğitim yok. İç içe çapraz doğrulama bu fazda yeniden çalıştırılmadı. Öğrenme eğrisi yok. Harici kümede ablasyon, yığının üç kolunu ayrı ayrı çıkarmak dışında yeni bir deney değildir. Yığının R3D'siz harici hali ölçülmedi. Onay kümesinde kalibrasyon bu fazda da ölçülmedi. Seçim OOF kalibrasyonu FAZ 23'te kaldı: EfficientNet Brier 0,057068, ECE 0,049778. Bu değerler olasılık iddiası değildir ve harici ECE 0,210136 ile aynı şey değildir.

Klipler bağımsız gözlem gibi kullanılmadı. Aralıklar klip düzeyindeki nokta tahminin belirsizliğini grup örneklemesiyle verir. 38 grupta iki sınıf birden vardır. Grup çoğunluk oyu ayrıca hesaplanmadı. Bu, skor görüldükten sonra seçilmiş bir metrik olurdu.
