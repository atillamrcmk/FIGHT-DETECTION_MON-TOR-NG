# EXP-016 — Önceden eğitilmiş video modeli

Sıfırdan video eğitimi yapılmadı. VideoMAE indirilmedi. R(2+1)D-18 çıkarılmadı. İkisi de R3D-18 pilotu ve tam önbellek bittikten sonra ek bir tam video çözümlemesi gerektirecekti. R3D seçim BA değeri RGB adayının altındadır.

## Pilot

torchvision `R3D_18_Weights.KINETICS400_V1`. Resmi kontrol noktası. Kinetics kliplerinin kendi kaynak koşulları vardır. İki geliştirme videosu. Özellik şekli 1×512. Parametre 33.166.272. İki video 7,246 saniye. Tepe VRAM 223.865.856 bayt. 6 GB sınırın altında kaldı.

Önişleme: 16 eşit aralıklı kare, 128 piksel, 0–1 ölçek. Ortalama `[0,43216, 0,394666, 0,37645]`. Standart sapma `[0,22803, 0,22145, 0,216989]`. `fc` kimlik katmanıdır.

## Tam geliştirme önbelleği

280 eğitim ve doğrulama videosu. Test videosu yok. Süre 624,74 saniye. Tepe VRAM 224.388.096 bayt. Yapılandırma `r3d_18_kinetics400_v1,16,128,frozen`.

Seçim GroupKFold BA 0,853333. Havuzlanmış BA 0,855172. F1 0,900000. MCC 0,710345. Brier 0,085566. Aynı katlarda RGB 16 kare mean_std BA 0,912727.

R3D, tek başına RGB adayının yerine geçmedi. Poz ve RGB ile yığındaki rolü `MULTIMODAL_FUSION_RESULTS.md` dosyasındadır.
