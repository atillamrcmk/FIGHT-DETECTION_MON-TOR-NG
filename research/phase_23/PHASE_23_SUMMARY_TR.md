# FAZ 23 özeti

Seçim protokolü tohum 23 ile eğitim olay gruplarını ayırır: 84 seçim grubu, 168 video, 21 onay grubu, 42 video. Kesişim 0. Eski doğrulama bağımsız doğrulama sayılmaz. Kilitli test açılmadı. Dondurulmuş HGB SHA-256 `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796` olarak duruyor. Birincil metrik dengeli doğruluktur. Faz 22'deki 0,906 eşit ortalama seçim hedefi değildir.

## Tamamlanan deneyler

| Deney | Sonuç |
| --- | --- |
| EXP-013 havuz | Seçilen: EfficientNet-B0, 16 kare, mean_std. Seçim BA 0,912727. Onay BA 0,857143. F1 0,912281. MCC 0,728357. |
| EXP-013 32 kare | Seçim BA 0,912727. 16 kare ile eşit. Terfi etmedi. |
| EXP-013 ince ayar pilotu | Bir kat, bir epoch. Tutulan BA 0,500000. 407 saniye. Seçime girmedi. |
| EXP-014 omurga | MobileNetV3-Large 0,910303. ResNet18 0,906515. EfficientNet kaldı. |
| EXP-015 Farneback | Yalnız akış 0,613030. Poz artı akış 0,755909. Poz 0,764242. Alınmadı. |
| EXP-015 DIS | 168 video, 272,56 saniye. Yalnız akış 0,562273. Poz artı DIS 0,768788. RGB yığınına eklenmedi. |
| EXP-016 R3D-18 | Seçim BA 0,853333. 33.166.272 parametre. 624,74 saniye. 224 MB tepe VRAM. |
| EXP-017 yığın | Sıkı iç içe kat BA 0,933182. Onay 0,875000, RGB onayı 0,857143. Bir video farkı. Canlı motora yazılmadı. |
| EXP-018 bozulma | Temiz onay BA 0,857143. En kötü kapanma BA 0,553571. Düşüş 0,303571. 403 saniye. |
| EXP-019 kamera | CAM-01 onay BA 0,892857. CAM-02 0,821429. CAM-01 eğitimi, CAM-02 değerlendirmesi BA 0,642857. Paylaşılan grup 0. |
| EXP-020 kalibrasyon | Seçim OOF Brier 0,057068. ECE 0,049778. İnceleme oranı 0,095238. |
| EXP-021 zaman | CONFIRMED aralık 0. Zamansal skor yok. Kuyruk duruyor. |

## Adaylar

Görüntü adayı: dondurulmuş EfficientNet-B0, 16 kare, ortalama ve standart sapma, lojistik başlık. Onay BA 0,857143.

Birleştirme adayı: aynı RGB, poz lojistiği ve dondurulmuş R3D-18. Seçim kuralı bunu tekil RGB'nin üstünde buldu. Onay kazancı bir gerçek pozitiftir. Dondurulmuş HGB ve FIGHT / MONITORING uygulamaları değişmedi.

Farneback aday değildir. DIS, poza göre 0,004545 BA verir ve seçilen RGB yığınına eklenmedi. Kısmi ince ayar aday değildir. 32 kare aday değildir.

## Başarısız veya bırakılan yaklaşımlar

Kısmi ince ayar tutulan kümede BA 0,500000 verdi. Transformer'ın önceki fazdaki doğrulama düşüşü bu pilotu tek katla sınırladı. Pilot da kullanılamaz bir tutulan skor verdi.

Farneback, poza eklenince seçim BA'yı 0,764242'den 0,755909'a indirdi. DIS yalnız başına 0,562273 verdi. Poz artı DIS 0,768788'dir. Bu küçük fark RGB yığınına eklenmedi.

Eşit ortalama, ağırlıklı ortalama ve kaliteye duyarlı kural, aynı katlarda RGB'nin altında kaldı. İlk yığın dosyasındaki örnek içi meta-model benimseme sayısı değildir.

Kare atma onay BA'yı 4 karede 0,910714'e çıkardı. Bu, daha az karenin yararı olarak yazılmadı. Gürültüde 0,017857 yükseliş de bir video gürültüsüdür.

## Donanım

RTX 3060 Laptop 6 GB. Aynı anda bir GPU işi. EfficientNet-B0 5.288.548 parametre. 32 kare çıkarım 824,57 saniye, tepe VRAM 373 MB. MobileNet çıkarımı 746 saniye, tepe 139 MB. ResNet çıkarımı 619 saniye, tepe 159 MB. R3D çıkarımı 625 saniye, tepe 224 MB. Bozulma skoru 403 saniye. DIS akışı 273 saniye, yalnız CPU. İnce ayar pilotu 407 saniye, tepe 128 MB. Süreler video çözümlemesini içerir.

## Eksik kalanlar

Harici genelleme cevapsızdır. Beş kümenin erişim adımları `BLOCKERS.md` içindedir. R(2+1)D-18 ve VideoMAE çalıştırılmadı. Onay kümesinde kalibrasyon ölçülmedi. Zamansal lokalizasyon için insan aralığı yok. Kilitli test bu adaylar için açılmadı. Bozulma şiddetlerinin her biri tek düzeydir. Kaliteye duyarlı bir eğitim denenmedi.
