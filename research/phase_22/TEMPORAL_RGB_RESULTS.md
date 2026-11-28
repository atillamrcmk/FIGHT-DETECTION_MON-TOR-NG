# EXP-010 — zamansal RGB başlıkları

Gömüler EXP-009 önbelleğidir. Birincil metrik eğitim GroupKFold dengeli doğruluğudur. Dizi modellerinde skor son epoch'tur. Tutulan kat üzerinde en iyi epoch seçilmedi. Öğrenme eğrileri sonuç dosyasındadır.

| Başlık | Parametre | Eğitim grup BA | Doğrulama BA |
| --- | --- | --- | --- |
| 4 kare ortalama | 1281 | 0,852404 | 0,800725 |
| 4 kare maksimum | 1281 | 0,838393 | 0,715580 |
| 8 kare ortalama | 1281 | 0,864904 | 0,832428 |
| 8 kare maksimum | 1281 | 0,851511 | 0,841486 |
| 16 kare ortalama | 1281 | 0,854808 | 0,842391 |
| 16 kare maksimum | 1281 | 0,851786 | 0,819746 |
| GRU, gizli boyut 32 | 126177 | 0,836676 | 0,759058 |
| Zamansal dikkat | 2562 | 0,829808 | 0,779891 |
| Tek katmanlı transformer | 7222017 | 0,871772 | 0,729167 |

Eğitim kuralı transformer'ı seçer. Doğrulaması 0,729167, dondurulmuş poz modelinin 0,798913 değerinin altındadır. Katları 0,857143, 0,839286, 0,892857, 0,839286 ve 0,930288'dir. Ortalama eğri ilk epoch'ta 0,500'den başlar ve ara epoch'larda 0,56 ile 0,83 arasında savrulur. 7,2 milyon parametre, 210 video için fazladır. Bu sonuç, daha önceki küçük RGB ağının başarısızlığını bütün RGB yöntemlerine yaymaz. Dondurulmuş omurga ve ortalama havuz doğrulamada 0,80 ile 0,84 arasındadır.

16 karelik ortalama, doğrulamada en yüksek havuz BA değerini verir: 0,842391, F1 0,905263, MCC 0,709299, özgüllük 0,75, duyarlılık 0,934783. Eğitim kuralı onu değil, 8 karelik ortalamayı havuzların birincisi sayar. İkisi de test edilmedi.

GRU ve dikkat, ortalama havuzun eğitim skorunun altındadır. Ek zamansal kapasite bu örneklemde doğrulamaya taşınmamıştır.

Önceki EXP-005 küçük RGB ağı bütün karelerde NON_VIOLENT tahmin etmiş ve BA 0,500 vermişti. O sonuç, burada doğrulamada 0,83 BA veren ortalama havuzu kapsamaz.
