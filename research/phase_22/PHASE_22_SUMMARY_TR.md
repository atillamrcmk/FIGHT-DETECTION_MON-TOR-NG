# FAZ 22 özeti

Dondurulmuş modelin SHA-256 değeri değişmedi: `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796`. Kilitli test yinelenmedi. Yeni modeller test videolarını görmedi. Araştırma testleri 33 geçti, 1 atlandı.

## Ne kadar iyileştirdik?

Kilitli test duruyor. Dengeli doğruluk 0,746377, F1 0,826087, MCC 0,492754. Düzenlileştirilmiş model doğrulamada 0,786232 verdi. Dondurulmuş model 0,798913'tür. Eşli grup bootstrap farkının yüzde 95 aralığı -0,079 ile 0,063 arasındadır ve sıfırı içerir. Bu model benimsenmedi.

8 karelik dondurulmuş EfficientNet ortalaması, aynı doğrulama videolarında dengeli doğruluk 0,832428 verdi. Bu, kilitli testin yeni bir sonucu değildir.

## Literatürle eşdeğer koşullarda neredeyiz?

Eşdeğer koşul kurulamadı. Sernani ve diğerleri 16 karelik parçada, grup anahtarı olmadan, ConvLSTM için doğruluk 0,9715 ve F1 0,9789 yazar. Becerra-Suarez ve diğerleri video düzeyinde, üç tohum ve sabit bölümle, mean pooling için doğruluk 0,8952 ± 0,0082 yazar. Kamera grubu tarif edilmez. Üstek ve diğerleri üç sınıflı dizi doğruluğu 0,798 yazar. CAMIL için anılan yüzde 84, açılan DOI sayfasında yoktu ve yazılmadı. Bizim 0,771429 test doğruluğumuz bu sayıların altında ya da üstünde bir sıra değildir.

## Grup bölümü ne yapıyor?

210 eğitim videosunda, aynı hiperparametreyle grup kat ortalaması 0,726580, video kat ortalaması 0,733757 oldu. Video katları aynı olayın iki yanına düşmesine izin verir. Skor farkı 0,007177'dir. Bütünlük bozulur, bu özelliklerde büyük bir şişme görünmez.

## RGB, poz modelinden başarılı mı?

Eğitim kuralının seçtiği transformer doğrulamada 0,729167 verir ve poz modelinin 0,798913 değerinin altındadır. 7.222.017 parametre 210 video için fazladır. Dondurulmuş omurga ve ortalama havuz doğrulamada daha yüksektir: 8 kare 0,832428, 16 kare 0,842391. 16 kare eğitim kuralının birincisi değildir. İkisi de test edilmedi. Eski küçük ağın bütün RGB yöntemlerini başarısız saymak bu sonuçla çelişir.

## Hibrit daha başarılı mı?

Kalibre eşit ortalama eğitimde seçildi. Doğrulama dengeli doğruluğu yalnız RGB ile aynıdır: 0,832428. İyileştirme olarak benimsenmedi. Eşit ortalamanın doğrulama değeri 0,905797'dir ve seçim kuralının dışındadır. O sayıya bakıp kazanan değiştirilmedi.

## Görüntü kalitesi ne yapıyor?

70 doğrulama videosunda her ikinci kare BA değerini 0,798913'ten 0,765399'a indirir. Poz kalitesi eşiği 0,85, medyan 0,800 olduğu için BA değerini 0,484601'e düşürür. CAM-01 0,726449, CAM-02 0,871377'dir. Önceden seçilmiş 8 videoda temiz BA 0,625'tir. Düşük parlaklık, JPEG kalite 20 ve kare atma bu sekizde BA 0,500 ve MCC 0 verir. Sekiz video bir güven aralığı değildir.

## Harici kümede genelleme var mı?

Yok. RWF-2000, RLVS, UBI-Fights, Hockey Fight ve Re-DID indirilmedi. Skor uydurulmadı. Becerra-Suarez'in RLVS'ten AIRTLab'e uyarlamasız MCC değeri 0,0505 ± 0,0396 onların alan kayması ölçümüdür.

## Maliyet ne düzeyde?

Poz kararı 179568 baytlık dosyadan, 70 video için 1,65 milisaniyede çıkar. Özellikleri üreten hat kilitli testte 28,75 FPS'tir. EfficientNet-B0 5.288.548 parametredir. GPU'da hazır 16 karenin ileri geçişi 14,0 milisaniye ve 208 MB tepe VRAM tutar. Çözümlemeli gömü çıkarımı video başına 1,81 saniyedir. Başka makinedeki 9 milisaniye ile sıralanmaz.

## Doğrulanmış katkı nedir?

Grup bütünlüğü ile video karıştırmasının bu 15 özellikte 0,007 puanlık bir BA farkı ürettiğinin ölçümü. Parça, video ve kişi dizisi skorlarının aynı iddia olmadığının kaynak metinle ayrılması. Dondurulmuş görüntü omurgasının, sıfırdan eğitilen küçük RGB ağının aksine, geliştirme doğrulamasında poz modelinin üstüne çıktığının ve büyük zamansal başlık ile hibrit kuralın bunu doğrulamada büyütmediğinin kaydı. Test edilmemiş bir üstünlük ve literatürde ilk olma iddiası yoktur.

C3D, ConvLSTM ve kısmi ince ayar çalıştırılmadı. Gerekçe `BLOCKERS.md` içindedir.
