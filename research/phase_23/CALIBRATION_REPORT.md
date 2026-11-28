# EXP-020 — Belirsizlik ve kalibrasyon

Skorlar lojistik `predict_proba` çıktısıdır. Olay olasılığı olarak sunulmaz. Önceden sabit kural: skor `[0,35, 0,65)` aralığındaysa `REVIEW_REQUIRED`, aksi halde eşik 0,5. Bu durum insan incelemesi ister. `UNKNOWN` için ayrı bir sensör eşiği tanımlanmadı. Zayıf gözlem bu bantla incelemeye bırakılır.

Sayılar 168 seçim videosunun OOF skorlarıdır. Onay kümesinde kalibrasyon ölçülmedi.

## Seçilen RGB başlığı, 16 kare mean_std

Seçim kat BA 0,912727. Havuz BA 0,912382. F1 0,941176. MCC 0,828212. Brier 0,057068. ECE 0,049778. 10 eşit kutu.

Güvenilirlik kutularında orta bantlar seyrektir. 0,30–0,40 kutusunda 4 örnek, ortalama güven 0,341, gözlenen oran 0,500. 0,60–0,70 kutusunda 6 örnek, ortalama güven 0,634, gözlenen oran 0,333. 0,90–1,00 kutusunda 85 örnek, ortalama güven 0,978, gözlenen oran 1,000.

Seçici sınıflandırma kapsamı 0,904762. 16 video incelemede. Karar verilen 152 videoda BA 0,950392, Brier 0,035904. Bu yükseliş aynı OOF skorlarındadır. Bağımsız bir kalibrasyon doğrulaması değildir.

## Karşılaştırma, seçim OOF

| Model | Seçim BA | Brier | ECE | Kapsam |
| --- | ---: | ---: | ---: | ---: |
| Poz lojistiği | 0,764242 | 0,176348 | 0,103370 | 0,761905 |
| 8 kare ortalama RGB | 0,885303 | 0,077194 | 0,042881 | 0,940476 |
| 16 kare mean_std | 0,912727 | 0,057068 | 0,049778 | 0,904762 |

Poz kararlarının yüzde 23,8'i inceleme bandına düşer. RGB başlığında bu oran yüzde 9,5'tir. Bant, belirsiz örnekte kesin etiket üretmemek için durur. Canlı eşikler 40 ve 70 değiştirilmedi.
