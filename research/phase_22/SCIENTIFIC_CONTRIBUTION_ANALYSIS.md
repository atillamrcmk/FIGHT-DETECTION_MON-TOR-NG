# Doğrulanmış katkı

Bu oturum bir öncelik iddiası kurmaz. Aşağıdaki cümleler ölçülen işlemin kendisidir.

Olay grubunu bir arada tutan bölüm ile videoyu karıştıran bölüm, dondurulmuş hiperparametrelerle ve yalnız 210 eğitim videosunda karşılaştırıldı. Grup ortalaması 0,726580, video kat ortalaması 0,733757 oldu. Fark 0,007177'dir. Video katları grup bütünlüğünü bozar. Bu özellik kümesinde skor şişmesi küçük kalmıştır. Sernani parça protokolüne bu fark taşınamaz.

Sernani Table 11, 16 karelik parça üzerinde 0,9610 ile 0,9715 doğruluk verir. Becerra-Suarez Table 7, video üzerinde 0,8762 ile 0,8952 doğruluk verir ve değişkenliği üç tohumdan gelir. Bizim kilitli test doğruluğumuz 0,771429'dur. Birimler ve bölümler farklı olduğu için sıralama yapılmadı.

Düşük boyutlu iskelet modeli duruyor. Dosya 179568 bayt, tahmin 70 video için 1,65 milisaniyedir. Kilitli test dengeli doğruluğu 0,746377'dir. Üstek ve diğerleri de poz kullanır. Yöntem bu nedenle yeni bir sınıf değildir. Maliyet ölçümü bu makineye aittir.

Dondurulmuş EfficientNet-B0 ve 8 karelik ortalama, aynı doğrulama videolarında BA 0,832428 verir. Dondurulmuş poz modeli 0,798913'tür. Bu, geliştirme kümesinde bir farktır. Test edilmedi. 7,2 milyon parametreli transformer eğitimde 0,871772, doğrulamada 0,729167 verdi. Büyük başlık küçük kümede tutulmadı.

Kalibre eşit ortalama eğitimde seçildi ve doğrulamada yalnız RGB ile aynı BA değerini, 0,832428, verdi. Hibrit iyileştirme olarak benimsenmedi.

Görüntü bozulması 8 önceden seçilmiş videoda yeniden çıkarıldı. Düşük parlaklık, JPEG ve kare atma bu küçük kümede MCC değerini sıfırladı. Sonuç, tam test kümesinin dayanıklılığı değildir.

Harici kümede eğitim veya aktarım yapılmadı. Beş küme de indirme koşulu nedeniyle kapalıdır. Becerra-Suarez'in RLVS'ten AIRTLab'e uyarlamasız MCC değeri 0,0505 ± 0,0396 onların ölçümüdür ve alan kaymasını gösterir.

Doğruluk ile maliyet yan yanadır. Poz hattı kilitli testte 28,75 FPS işler ve kararı 180 KB'lık bir model verir. RGB gömüsü video başına 1,81 saniye çıkarım ister ve doğrulama BA değeri daha yüksektir, fakat bu hız uçtan uca bir izleme hızı değildir ve test doğrulaması yoktur.
