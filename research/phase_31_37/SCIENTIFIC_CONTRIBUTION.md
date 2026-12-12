# Bilimsel katkı

Altı soru, bu fazın ölçümlerine göre cevaplanır. Literatürün en iyi modeli iddiası yoktur. Kurum kamerasında doğrulama iddiası yoktur. Üretim onayı yoktur.

## Çok veri setli eğitim genellemeyi artırdı mı?

Hayır, AIRTLab seçiminde artırmadı. Yalnız AIRTLab kat BA 0,912727. VID geliştirme eklenince 0,849545. Eşleştirilmiş farkın aralığı −0,116071 ile −0,002373 arasındadır ve sıfırın altındadır. Veri seti ağırlığı daha düşüktür. VID'den AIRTLab seçimine aktarım 0,688401, ters yön 0,632134'tür.

VID içi kat BA 0,962705 aynı canlandırma kümesinin içidir. Katılımcı kimliği ve 25 tam kopya çifti bu sayıyı gözetim genellemesi yapmaz.

## Matematiksel kural ve derin model birbirini tamamlıyor mu?

Geliştirme verisinde güvenilir bir tamamlayıcılık görülmedi. Dört kollu yığın eksi EfficientNet aralığı −0,014583 ile 0,079167, sıfırı içerir. Dört kollu yığın eksi üç kollu yığın aralığı −0,012671 ile 0,025862, sıfırı içerir. Eşit ortalama ve gözlem kapısı EfficientNet kat BA'sını geçmedi. Canlı kuralın seçim kat BA'sı 0,620000'dir.

Surveillance Fight'ta kuralın BA değeri 0,710000 idi ve derin modellerden eşleştirilmiş olarak ayrılmıyordu. HGB o kümede kuralın altındaydı. Bu harici gözlem, geliştirme ağırlığına çevrilmedi. İki bulgu birlikte, kuralın her alanda derin modeli tamamladığını göstermez.

## Model görüntü bozulmasına dayanıklı mı?

Dayanıklı olduğu gösterilmedi. JPEG, bulanıklık ve düşük çözünürlük temiz BA'yı düşürdü. EfficientNet kontrastı nokta kuralını geçti. Temiz ve bozuk videolardaki eşleştirilmiş aralıklar sıfırı içerir. ResNet18'de uygun politika yoktur. FAZ 23 merkez kapanması BA 0,553571 durur.

## Hibrit model ek maliyeti haklı çıkarıyor mu?

Bu fazın ölçümü haklı çıkarmıyor. Kural kolunu eklemenin kat BA farkı 0,004369'dur ve aralık sıfırı içerir. Gözlem kapısı karar değiştirmedi. Dört kollu yığın dondurulmadı. FAZ 23 üç kollu yığının onay farkı bir videoydu. Bu faz onu yeni bir bağımsız testte yeniden yarıştırmadı.

## Literatürle eşdeğer koşullarda başarı nedir?

Eşdeğer koşullar kurulmadı. Sernani ve diğerleri, IEEE Access 2021, DOI 10.1109/ACCESS.2021.3131315, 16 karelik parça doğruluğu bildirir. Bizim birimimiz video ve olay grubudur. Becerra-Suarez ve diğerlerinin AIRTLab ve RLVS sayıları onların ayrımına aittir. RLVS indirilmedi. Aktı ve diğerlerinin kendi tespit skorları bu taslağa sayı olarak yazılmadı. VID içi 0,962705, makalenin kendi test protokolü değildir ve literatür sıralamasına girmez.

Bu çalışmanın kendi kilitli AIRTLab testinde dondurulmuş HGB BA 0,746377 ve F1 0,826087'dir. Bu, yeni başlıkların testi değildir.

## Zamansal olay lokalizasyonu yapılabiliyor mu?

Hayır. CONFIRMED aralık 0. UBI-Fights indirilmedi. VID ve Surveillance Fight video etiketidir. Araç ve kuyruk durur. mAP yazılmadı.
