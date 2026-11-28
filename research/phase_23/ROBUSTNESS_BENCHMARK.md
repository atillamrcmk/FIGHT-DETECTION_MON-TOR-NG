# EXP-018 — Dayanıklılık

Protokol geliştirme verisinde önceden sabittir. Eğitim, temiz seçim gömüleriyle yapılır. Değerlendirme, aynı 21 onay grubunun 42 videosudur. Bozulma bellek içindedir. Orijinal mp4 dosyaları yazılmadı. Bölme, bozulmadan öncedir. Türetilmiş kareler yeni olay sayılmaz.

Her koşulun bir şiddeti vardır: parlaklık ×0,4, kontrast 0,6, JPEG kalite 20, Gauss bulanıklığı 11, hareket bulanıklığı 15 piksel, Gauss gürültüsü σ15 tohum 23, 320×180 çözünürlük sonra geri ölçek, merkezde yüzde 50 kapanma. 16 eşit aralıklı kare yeniden gömülür.

Temiz yeniden gömü BA 0,857143. Bu, EXP-013 onay sayısıyla aynıdır. Süre 402,99 saniye.

| Koşul | BA | F1 | MCC | Özgüllük | Mutlak düşüş | Göreli düşüş |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Temiz | 0,857143 | 0,912281 | 0,728357 | 0,785714 | 0,000000 | 0,000000 |
| Düşük parlaklık | 0,803571 | 0,900000 | 0,671984 | 0,642857 | 0,053571 | 0,062500 |
| Düşük kontrast | 0,714286 | 0,875000 | 0,577350 | 0,428571 | 0,142857 | 0,166667 |
| JPEG | 0,785714 | 0,903226 | 0,685994 | 0,571429 | 0,071429 | 0,083333 |
| Gauss bulanıklığı | 0,821429 | 0,918033 | 0,738549 | 0,642857 | 0,035714 | 0,041667 |
| Hareket bulanıklığı | 0,785714 | 0,903226 | 0,685994 | 0,571429 | 0,071429 | 0,083333 |
| Gauss gürültüsü | 0,875000 | 0,909091 | 0,737865 | 0,857143 | −0,017857 | −0,020833 |
| Çözünürlük | 0,821429 | 0,918033 | 0,738549 | 0,642857 | 0,035714 | 0,041667 |
| Kısmi kapanma | 0,553571 | 0,193548 | 0,196116 | 1,000000 | 0,303571 | 0,354167 |

En büyük mutlak düşüş kapanmadadır: 0,303571. Duyarlılık 0,107143, TP 3, FN 25. ROC-AUC 0,908163 kalır. Eşik 0,5 kararları çöker.

Gürültüde BA 0,017857 yükseldi. 42 videoda bu bir karar farkıdır. Dayanıklılık kazancı olarak yazılmadı.

## Kare atma

Eğitim özellikleri 16 kare mean_std olarak kaldı. Onay gömülerinin bir kısmı değerlendirildi. Temiz 16 BA 0,857143. 8 kare 0,875000. 4 kare 0,910714. Daha az kare yeni olay üretmez. Yükseliş, bozulmanın yararı olarak okunmaz. Model, atılan kare düzenine göre yeniden eğitilmedi.

Kaliteye duyarlı bir eğitim veya artırma denenmedi. Ölçülen şey, dondurulmuş adayın bu şiddetlere duyarlılığıdır.
