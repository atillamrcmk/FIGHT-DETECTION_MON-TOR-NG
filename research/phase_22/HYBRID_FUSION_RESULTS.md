# EXP-012 — hibrit birleştirme

Poz ortağı dondurulmuş histogram gradyan artırma modelidir. Düzenlileştirilmiş model doğrulamada onu geçmediği için alınmadı. RGB ortağı, 10.000 parametrenin altındaki başlıklar içinde eğitim GroupKFold birincisi olan 8 karelik ortalama havuzdur. 7,2 milyon parametreli transformer doğrulamada 0,729167'ye düştüğü için birleştirmeye konmadı.

Skorlar eğitimde beş katlı grup dışı tahmindir. Meta model bu tahminlerle öğrenir. Doğrulama skorları, ilgili modelin eğitim kümesinin tamamında yeniden uydurulmuş halinden gelir. Test yoktur.

Eğitim OOF dengeli doğruluk:

| Yöntem | Eğitim OOF BA | Doğrulama BA |
| --- | --- | --- |
| Yalnız poz | 0,725242 | 0,798913 |
| RGB ağırlığı 0,4 | 0,813406 | 0,873188 |
| Eşit ortalama | 0,869867 | 0,905797 |
| RGB ağırlığı 0,7 | 0,883756 | 0,790761 |
| Yalnız RGB | 0,866244 | 0,832428 |
| OOF yığınlama | 0,883454 | 0,842391 |
| Kalibre eşit ortalama | 0,887379 | 0,832428 |
| Kalite eşiği, eğitim 0,25 kantili | 0,830616 | 0,894928 |

Kural, en yüksek eğitim OOF skorunu seçer. Bu, kalibre eşit ortalamadır: 0,887379. Doğrulama BA, F1, duyarlılık, özgüllük ve MCC değerleri yalnız RGB ile aynıdır: BA 0,832428, F1 0,907216, duyarlılık 0,956522, özgüllük 0,708333, MCC 0,709659. Eğitimdeki kazanç doğrulamada görünmez.

Eşit ortalamanın doğrulama BA değeri 0,905797 ve MCC değeri 0,840651'dir. Bu satır kural tarafından seçilmedi. Doğrulama tablosuna bakıp onu birincil yapmak, seçimi doğrulama kümesine taşır. RGB ağırlığı 0,7 eğitimde 0,883756 iken doğrulamada 0,790761'e düşer. Sıralama, 70 videoda kararlı değildir.

Hibrit, doğrulama dengeli doğruluğunda tek başına RGB'yi geçmediği için iyileştirme olarak benimsenmedi. Test kümesine götürülmedi.
