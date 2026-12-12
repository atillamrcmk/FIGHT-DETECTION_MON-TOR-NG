# Video modelleri

Bu fazda yeni bir video ağı eğitilmedi. R3D-18, FAZ 23'te dondurulmuş Kinetics-400 ağırlığıyla çıkarılmıştı. Aynı başlık Surveillance Fight üzerinde sıfır-atışta skorlandı.

| Model | Geliştirme seçimi BA | Harici BA | Karar |
| --- | ---: | ---: | --- |
| R3D-18 | 0,853333 | 0,660000 | Seçilmedi. EfficientNet seçim skorunun altında |
| R(2+1)D-18 | Çalıştırılmadı | Yok | Harici liste kapandıktan sonra eklenmedi |
| MC3-18 | Çalıştırılmadı | Yok | Aynı gerekçe |
| VideoMAE | İndirilmedi | Yok | FAZ 23'te de indirilmedi |
| X3D, MoViNet, Video Swin, TimeSformer | Çalıştırılmadı | Yok | Düşük kaynaklı pilot için ikinci bir geliştirme kümesi ve ayrı protokol gerekir |

R3D harici skorunun EfficientNet harici skorundan düşük olması, 3B modelin zamansal katkı sağladığı iddiasını desteklemez. Seçim katında yığına R3D eklemek kat ortalamasını 0,903636'dan 0,933182'ye çıkarmıştı. Bu geliştirme gözlemidir. Harici kümede yığının yalnız R3D'siz hali ayrıca ölçülmedi. Harici yığın BA 0,710000, EfficientNet BA 0,683333. Eşleştirilmiş aralık sıfırı içerir.

Önceden eğitilmiş ağırlıklar torchvision kayıtlarıdır: görüntü ağları IMAGENET1K_V1, R3D-18 KINETICS400_V1. Bu fazda lisans metni yeniden okunmadı. Ağırlık dosyalarının SHA-256 değerleri FAZ 23 kayıtlarındadır: EfficientNet `7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934`, MobileNetV3-Large `8738ca797c879b547d18bbd15da5736ff2557b2036a9af72225393ca61759a04`, ResNet18 `f37072fd47e89c5e827621c5baffa7500819f7896bbacec160b1a16c560e07ec`. R3D dosya özeti bu fazda yeniden hesaplanmadı.
