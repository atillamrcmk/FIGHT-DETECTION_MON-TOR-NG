# Yönetici özeti

Tarih: 2026-11-29. Proje, gerçek CCTV görüntülerinde fiziksel şiddet tespiti araştırmasına geri çekildi. Yeni model eğitilmedi. Kilitli testler açılmadı. Dondurulmuş model değişmedi. Kalıcı dosya silinmedi.

## Disk

Çalışma ağacı, `.git` hariç, temizlik öncesi 25.591.082.657 bayt idi. Son durumda 25.592.011.947 bayttır. Net artış 929.290 bayttır. Ham videolar, gömü önbelleği, pose önbelleği, deney sonuçları ve sanal ortam aynı boyutta kaldı. Silinen tek sınıf yorumlayıcı bytecode'uydu. Testler onun bir kısmını yeniden yazdı. Asıl yer 19.015 MiB VID, 3.678,69 MiB sanal ortam ve 434,60 MiB gömü önbelleğidir. Önbellek, yayımlanmış deneylerin yeniden üretimi için bırakıldı.

## Düzen

Dört emekli betik arşivlendi: Temporal CNN, küçük RGB CNN, Farneback akış ve DIS akış. Eski yollarda eğitimi başlatmayan yönlendirme duruyor. Sonuç dosyaları yerinde. GRU, transformer ve düzenlenmiş HGB betikleri başka kod tarafından içe aktarıldığı için taşınmadı. Kayıtta emekli olarak işaretlendi.

Yeni deneyler tek yürütücüden geçer: `python -m research.runner`. Görevler doğrulama, eğitim kilidi, değerlendirme, önbellek tarifi, kıyas, metrik ve rapordur. Eğitim bu aşamada kapalıdır ve komut bunu `blocked` olarak döndürür.

Aktif araştırma adayı 6'dır: matematiksel risk motoru, YOLO Pose, ResNet18, EfficientNet-B0, R3D-18 ve üç kollu hibrit. Dondurulmuş bilimsel referans Hist Gradient Boosting'dir. SHA-256 `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796` olarak yeniden okundu.

## Veri

AIRTLab 350 video, Surveillance Camera Fight 300 video ve VID 3020 video duruyor. Eski VID ayrımı değiştirilmedi. Yeni `vid_development_v2` protokolü 2391 videoyu eğitilebilir sayar, 25 aynı bayt kopyasını karantinaya alır ve 604 kilitli videoyu manifestine yazmaz. Yedi karantina, kilitli testin bayt ikizidir. Dosyalar silinmedi.

Korunan sayılar: AIRTLab HGB F1 0,826087 ve dengeli doğruluk 0,746377, boru hattı 28,75 FPS. Geliştirme onayı EfficientNet-B0 0,857 ve hibrit 0,875. Surveillance Fight harici dengeli doğruluk ResNet18 0,717, canlı kural 0,710, hibrit 0,710, EfficientNet-B0 0,683, R3D-18 0,660, HGB 0,613. VID geliştirme çapraz doğrulaması 0,962705. Birleşik VID ve AIRTLab eğitiminin AIRTLab başarısını düşürdüğü kayıt duruyor.

## Yapı

Canlı uygulama `project/app` olarak kaldı. FIGHT ve MONITORING içe aktarıldı. Eşikler 40 ve 70. Testler 75 geçti, 1 atlandı. Önceki 66 geçti, 1 atlandı kaydına 9 yeni test eklendi. Eski testler gevşetilmedi.

Kısa kliplerden saat başına saha yanlış alarmı türetilmez. Farklı makale protokollerindeki accuracy değerleri bu deponun dengeli doğruluğuyla sıralanmaz.

## Açık sorunlar

- VID katılımcı kimliği dosya adında yoktur. v2 yalnız aynı bayt gruplarını kapatır.
- Orta kare dhash yakınlıkları doğrulanmış kopya değildir.
- DIS sonuç dosyası hibrite alındı bayrağını taşır. Aktif üç kollu hibrit akış kullanmaz. Bayrak silinmedi.
- Canlı MobileNet kavga ağırlığı dosyası yoktur. Matematiksel motor onsuz çalışır.
- Kökteki `Picture9.png` ve `Picture10.png` kod tarafından kullanılmıyor. Silinmedi.
- Grafik penceresi ve pose çıkarımı bu oturumda elle oynatılmadı.
- SlowFast 6 GB belleğe sığmayabilir.

## Sonraki üç model

1. X3D-M. 6 GB bütçede doğruluk ve maliyet sorusu için en uygun resmi video ağı.
2. R(2+1)D-18. Torchvision ile yeniden üretilebilir, mevcut R3D-18 karşılaştırmasının kontrollü devamı.
3. SlowFast R50, yalnız yığın 1 ve karışık kesinlikte 6 GB içine sığarsa.

Üçü de bu fazda indirilmedi. Eğitim, VID v2 eğitilebilir listesi ve CCTV kıyas protokolü yazılmadan başlatılmamalıdır. Kilitli testler seçim için kullanılamaz.
