# Bilimsel katkı

Cevaplar bu fazın ölçümleridir. Eski doğrulama ve kilitli test seçim sayısı olarak kullanılmadı. Harici küme skoru yoktur.

## Görüntü tabanlı transfer öğrenme, iskelet modelinden daha başarılı mı?

Bu protokolde evet, seçim katlarında. Dondurulmuş EfficientNet-B0 16 kare mean_std GroupKFold BA 0,912727. Aynı katlarda poz lojistiği 0,764242. Onayda RGB 0,857143, poz 0,839286. Onay farkı 21 grupta küçüktür. Bu karşılaştırma dondurulmuş HGB'nin kilitli testteki 0,746377 değerinin yerine geçmez. O model başka bir bölümde ve başka özelliklerle kilitlendi.

## Optik akış bağımsız katkı sağlıyor mu?

Farneback sağlamıyor. Yalnız akış seçim BA 0,613030. Poz artı akış 0,755909. Yalnız poz 0,764242. DIS yalnız akış 0,562273. Poz artı DIS 0,768788. Fark 0,004545'tir ve RGB yığınına eklenmedi.

## Hibrit model en iyi tekil modeli geçiyor mu?

Sıkı iç içe seçimde evet. Poz, RGB ve R3D lojistik yığını kat BA 0,933182. En iyi tekil model RGB 0,912727. Onayda yığın 0,875000, RGB 0,857143. Fark bir yanlış negatifin düzelmesidir. Özgüllük 0,785714 olarak kalır. Yığın canlı motora ve dondurulmuş HGB dosyasına yazılmadı. Eşit ortalama, ağırlıklı ortalama, yalnız poz-RGB yığını ve kaliteye duyarlı kural RGB'nin altında kaldı.

## Görüntü kalitesine duyarlı yöntemler dayanıklılığı artırıyor mu?

Cevapsız. Ölçülen şey, seçilen RGB başlığının sabit bozulmalara duyarlılığıdır. En kötü koşul merkez kapanmasıdır: BA 0,857143'ten 0,553571'e düşer. Kaliteye duyarlı birleştirme temiz seçimde BA 0,853485 verdi ve RGB'nin altında kaldı. Bozulmayla eğitim yapılmadı.

## Model kamera açısındaki değişikliğe karşı daha kararlı mı?

Hayır. Seçilen RGB başlığı CAM-01'de eğitilip görülmemiş olayların CAM-02 kayıtlarında BA 0,642857 verir. Özgüllük 0,285714. Paylaşılan grup sayısı 0'dır. CAM-01 onay BA 0,892857, CAM-02 onay BA 0,821429. Yüzde 95 grup aralıkları 21 grupta 0,71–1,00 ve 0,61–1,00 kadar geniştir. Aralıkların örtüşmesi, tek bir kamera sıralamasını kesinleştirmez. Aktarım düşüşü durur.

## Belirsizlik skorları güvenilir mi?

Seçim OOF üzerinde kısmen ölçülü, onayda cevapsız. Seçilen başlığın Brier skoru 0,057068, ECE 0,049778. Orta olasılık kutularında örnek az ve gözlenen oran güvenle ayrışır. `[0,35, 0,65)` bandı 168 videonun 16'sını incelemeye bırakır. Karar verilen kümede BA 0,950392 olur. Bu yükseliş aynı OOF skorlarındadır. Skorlar olay olasılığı değildir. Çıktı insan incelemesi ister.

## Farklı veri setlerinde genelleme sağlanıyor mu?

Cevapsız. RWF-2000, RLVS, UBI-Fights, Hockey Fight ve Re-DID indirilmedi.

## Performans artışı hesaplama maliyetini haklı çıkarıyor mu?

Dondurulmuş EfficientNet başlığı, poz lojistiğine göre seçimde büyük bir BA farkı verir ve omurga eğitimsizdir. MobileNetV3-Large seçim BA 0,910303 ile 0,002424 geridedir ve tepe VRAM'i 139.402.752 bayttır. Bu fark daha ağır bir omurgayı gerektirmez. Seçim kuralı yine de en yüksek BA'yı, EfficientNet 16 kareyi, bıraktı.

R3D-18 33.166.272 parametre, 624,74 saniye çıkarım ve 224.388.096 bayt tepe VRAM ile tek başına 0,853333 BA verir. Yığına girince seçim BA 0,933182 olur, onayda kazanç bir videodur. Bu maliyet, dondurulmuş motoru değiştirmek için gerekçe yapılmadı.

Tek epoch kısmi ince ayar tutulan BA 0,500000 verdi. Ek eğitim maliyeti karşılığında aday olmadı.
