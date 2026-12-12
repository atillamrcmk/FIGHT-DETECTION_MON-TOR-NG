# Uzun CCTV taraması: sonuç raporu

Tarih: 11 Aralık 2026. Protokol: `long_video_benchmark_v1`.

## Sonuç

Modül çalışıyor: uzun kaydı tarıyor, aralık öneriyor, klip üretiyor ve insan kararını kaydediyor. **Modellerin hiçbiri kurum kullanımına hazır değil.** Test 4 canlandırma kavgası içerir. Bu sayı başarı oranı bildirmeye yetmez.

| Yöntem (`dengeli` profil) | Bulunan olay (4) | Uzun normal kayıtta yanlış alarm (1,83 saat) | Saat başına | Temporal mAP |
| --- | --- | --- | --- | --- |
| SlowFast R50 | 4 | 36 | 19,6 | 0,318 |
| X3D-M | 4 | 19 | 10,4 | 0,236 |
| VadCLIP | 2 | 0 | 0 | 0,690 |

4'te 4 yakalama için yüzde 95 güven aralığı 0,51 ile 1,00 arasıdır. 4'te 2 için 0,15 ile 0,85 arasıdır.

Varsayılan profil `slowfast_r50_dengeli` olarak kaldı, çünkü kural gereği seçim geliştirme verisinde yapıldı. Test sonucu bu seçimi desteklemiyor: VadCLIP'in mAP değeri testte daha yüksek çıktı. Seçimi teste bakarak değiştirmek testi geçersiz kılacağı için değiştirilmedi.

### VadCLIP'in sıfır yanlış alarmı neden yanıltıcı olabilir

VadCLIP skoru kameraya çok bağlıdır. Üç MEVA kamerasında görülen en yüksek skor 0,03'tür. BEHAVE kamerasında ise olaysız anlarda bile ortanca skor 0,27 ile 0,39 arasındadır. Eşik 0,62'dir. MEVA benzeri bir kamerada gerçek kavganın da eşiğin altında kalması mümkündür. MEVA'da kavga olmadığı için bu ölçülemedi.

## Yöntem

Seçim kuralı skorlardan önce yazıldı. 96 ayar 19 geliştirme videosunda denendi, yapılandırma donduruldu, test bir kez açıldı.

| Bölüm | Video | Referans olay | Puanlanan süre | İçerik |
| --- | --- | --- | --- | --- |
| Geliştirme | 19 | 7 | 0,78 saat | CAVIAR, BEHAVE (2 bölüm), MEVA 1 kamera |
| Test | 7 | 4 | 1,95 saat | BEHAVE (4 bölüm), MEVA 3 kamera |

Başlıklar yalnızca CCTV-01 geliştirme kliplerinde eğitildi. VadCLIP eğitilmedi. AIRTLab, Surveillance Fight, VID ve Bus Violence kilitli testleri açılmadı.

## Ayrıntılı test sonuçları

Eşleşme ölçütü tIoU 0,3. Hata süreleri yalnızca eşleşen olaylardandır.

| Profil | Precision | Recall | F1 | Kaçırılan | Ort. tIoU | Başlangıç hatası | Bitiş hatası | Önerilen süre |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| SlowFast dengeli | 0,10 | 1,00 | 0,18 | 0 | 0,66 | 2,0 sn | 2,6 sn | 356 sn |
| SlowFast tarama | 0,05 | 1,00 | 0,09 | 0 | 0,73 | 0,3 sn | 4,3 sn | 710 sn |
| X3D-M dengeli | 0,16 | 1,00 | 0,28 | 0 | 0,53 | 3,5 sn | 6,6 sn | 439 sn |
| X3D-M tarama | dengeli ile aynı eşik seçildi | | | | | | | |
| VadCLIP dengeli | 1,00 | 0,50 | 0,67 | 2 | 0,48 | 6,9 sn | 6,6 sn | 51 sn |
| VadCLIP tarama | 0,09 | 0,25 | 0,13 | 3 | 0,50 | 4,3 sn | 7,5 sn | 950 sn |

Önerilen sürenin kaydın tamamına oranı uzun normal kayıtta SlowFast dengeli için yüzde 4,8'dir. Bir saatlik kayıt için yaklaşık 3 dakika izleme önerir. Kliplerin başına ve sonuna eklenen 3'er saniye bu süreye dahil değildir.

| Temporal AP | 0,1 | 0,2 | 0,3 | 0,4 | 0,5 | Ortalama |
| --- | --- | --- | --- | --- | --- | --- |
| SlowFast | 0,35 | 0,35 | 0,30 | 0,30 | 0,30 | 0,318 |
| X3D-M | 0,24 | 0,24 | 0,24 | 0,24 | 0,22 | 0,236 |
| VadCLIP | 0,89 | 0,89 | 0,89 | 0,44 | 0,33 | 0,690 |

### Geliştirmeden teste düşüş

SlowFast geliştirmede mAP 0,899 ve 0 yanlış alarm verdi, testte 0,318 ve 36 yanlış alarm. X3D-M 0,575'ten 0,236'ya indi. VadCLIP 0,330'dan 0,690'a çıktı. Yedi olayda 96 ayar denemek iyimser seçim doğurur. Geliştirmede tek uzun normal kamera vardı ve bu, yeni kameraları temsil etmedi.

### Yanlış alarmlar

En yüksek skorlu 18 öneriye bakıldı (SlowFast 14, X3D-M 4). Hiçbirinde kavga görülmedi. SlowFast merdivende yürüyenlerde, kapıdan geçen gruplarda ve yer süpüren kişide yüksek skor verdi. X3D-M'nin 19 yanlış alarmının tamamı tek bir kalabalık salon kamerasındadır. Olası neden, eğitim kliplerinde bu tür sıradan güvenlik kamerası sahnelerinin bulunmamasıdır.

## Canlı FIGHT motoru ile karşılaştırma

Motor değiştirilmeden, 40/70 eşikleriyle aynı videolarda çalıştırıldı. ALARM kareleri 3 saniyeye kadar boşlukla birleştirildi.

| | Bulunan olay (tIoU 0,3) | Olaya herhangi bir değme | BEHAVE yanlış alarm | MEVA school.G421 (30 dk) alarm |
| --- | --- | --- | --- | --- |
| FIGHT motoru | 0 / 4 | 3 / 4 | 14 | 78 |
| SlowFast dengeli | 4 / 4 | 4 / 4 | 0 | 5 |
| X3D-M dengeli | 4 / 4 | 4 / 4 | 2 | 19 |
| VadCLIP dengeli | 2 / 4 | 2 / 4 | 0 | 0 |

Motor anlık uyarı için tasarlandı, aralık sınırı üretmez. tIoU ölçütü onun aleyhinedir. Yine de bu hâliyle uzun kayıt taramasına uygun görünmüyor.

## Süre ve bellek

| Yöntem | Hız (RTX 3060 Laptop, çözme dahil) | 1 saatlik kayıt | En yüksek RAM | En yüksek VRAM |
| --- | --- | --- | --- | --- |
| SlowFast, 2 sn pencere | 8,1 kat | 7,4 dk | 1,51 GB | 1,15 GB |
| X3D-M, 4 sn pencere | 11,8 kat | 5,1 dk | 1,48 GB | 1,05 GB |
| VadCLIP | 20,3 kat | 3,0 dk | 1,66 GB | 0,94 GB |

Klip üretimi ayrıca eklenir: 30 dakikalık kayıtta 10 klip 27 saniye sürdü. GPU'suz hız yalnızca kısa bir CAVIAR videosunda (384x288) ölçüldü: X3D-M 3,6 kat, SlowFast 1,2 kat. Büyük görüntüde daha yavaş olması beklenir.

## Doğrulanan davranışlar

- 30 dakikalık MEVA kaydı ağ çağrıları engelliyken tarandı, başka bir süreçten durduruldu ve sürdürüldü. Aralıklar kesintisiz koşuyla aynı çıktı.
- 1.800 saniyelik ve 3.000 saniyelik kayıtlarda RAM 1,7 GB altında kaldı.
- Üretilen BEHAVE klipleri gözle denetlendi, üçü de kavga anını içeriyor.
- İnceleme penceresi klibi oynattı ve kararı kaydetti.
- MP4, AVI, MKV, kayıt boşluğu, bozuk veri, yanlış video, durdurma ve sürdürme otomatik testlerle denetlendi. Tüm proje testleri: 106 geçti, 1 atlandı.
- Canlı uygulama dosyaları, 40/70 eşikleri ve dondurulmuş HGB modeli değişmedi.

## Bilinen sınırlamalar

1. Testte 4 olay vardır. Hiçbir oran genellenemez.
2. Bütün kavgalar canlandırmadır. Gerçek olay ve kurum görüntüsü yoktur.
3. BEHAVE geliştirme ve test bölümleri aynı kamera ve oyuncularla çekildi. Olay yakalama sonucu yeni bir kamerayı temsil etmez.
4. Kavga ve uzun normal kayıtlar farklı kümelerden gelir. Model aynı kamerada ikisini ayırmayı göstermedi. mAP, kümeler arası skor farkından etkilenir.
5. MEVA'nın normal sayılması varsayımdır. Şemada kavga sınıfı yoktur, kayıtların tamamı gözle denetlenmedi.
6. BEHAVE etiketi bazı kavgaları erken bitirir. Etiketsiz süre puanlanmadı, bitiş hatası bundan etkilenir.
7. Gece, kızılötesi, yoğun kalabalık, örtüşme ve balıkgözü kamera ölçülmedi. Yerdeki kişi, bıçak veya iki kişilik kısa darbe ayrı sınanmadı.
8. Olasılık skorları kameralar arasında kalibre değildir. 0,9 skoru yüzde 90 ihtimal demek değildir.
9. Klipler sessizdir ve yeniden kodlanır. Kanıt için klip değil kaynak kayıt esas alınmalıdır.
10. Klip üretimi x264 kullanır (GPL). VadCLIP ağırlıkları, kullanım koşulları ayrı olan XD-Violence ve UCF-Crime verileriyle eğitildi. Bus Violence ve VID başlıkları araştırma kullanımıyla sınırlıdır. Kurum veya ticari dağıtım öncesinde hukuki inceleme gerekir.

## Kullanım koşulları

Çıktı yalnızca yetkili personelin inceleyeceği sahne düzeyinde öneridir. Öneri bulunmaması, olay yaşanmadığının kanıtı değildir. Modül kimlik tespiti, biyometrik eşleştirme, davranış profili, suçluluk, ihmal veya disiplin kararı üretmez. Gerçek kurum kullanımı için kurumsal izin, hukuki değerlendirme ve saha doğrulaması gerekir.

## Önerilen sonraki adımlar

1. Başlıkları uzun normal CCTV kayıtlarından alınan zor örneklerle yeniden eğitmek. Yanlış alarmın olası nedenini doğrudan hedefler. Yeni ve açılmamış bir test ayrımı gerektirir.
2. [CCTV-Fights](https://rose1.ntu.edu.sg/dataset/cctvFights/) için imzalı sözleşmeyle erişim istemek. Gerçek güvenlik kamerası kavgaları ve zaman etiketi içerir. Başvuruyu proje sahibi yapmalıdır.
