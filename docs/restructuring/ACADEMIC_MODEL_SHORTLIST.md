# Akademik model kısa listesi

Bu fazda model indirilmedi ve eğitilmedi. Aşağıdaki başarılar kendi protokollerine aittir. Bu deponun dengeli doğruluk sayılarıyla sıralanmaz.

Mevcut altı aday ve dondurulmuş HGB yerinde kalır. Listeye, sayı artsın diye model eklenmedi.

## İncelenen yöntemler

### R(2+1)D-18

- Kaynak: Tran, Wang, Torresani, Ray, LeCun, Paluri. A Closer Look at Spatiotemporal Convolutions for Action Recognition. CVPR 2018.
- DOI: 10.1109/CVPR.2018.00675
- Kod: `pytorch/vision`, `torchvision.models.video.r2plus1d_18`
- Lisans: PyTorch BSD-3-Clause
- Ön eğitim: Kinetics-400, `R2Plus1D_18_Weights.KINETICS400_V1`
- CCTV: Özgün makale Kinetics üzerindedir. Ciampi ve diğerleri, Sensors 2022, DOI 10.3390/s22218345, Surveillance Camera Fight üzerinde eğitip Bus Violence üzerinde sınamıştır. RGB accuracy 0,6620 ± 0,0602. RWF-2000 ön eğitiminden Bus Violence aktarımı RGB accuracy 0,5477 ± 0,0232.
- Protokol: Beş rastgele eğitim ve doğrulama bölümü, en iyi accuracy modelinin tüm Bus Violence kümesinde sınanması. Bizim grup kilidi ve dengeli doğruluk protokolümüz değildir.
- Donanım: Yaklaşık 31 milyon parametre. 16 kare, 112 veya 224 çözünürlük, yığın 2 ve karışık kesinlik RTX 3060 6 GB için gerçekçi bir başlangıçtır.
- Yeniden üretim: Yüksek. Tek resmi torchvision ağırlığı vardır.
- Bu depoda: Faz 23'te çıkarım yapılmadığı kayıtlıdır. Mevcut R3D-18'in ayrıştırılmış halidir.

### I3D

- Kaynak: Carreira, Zisserman. Quo Vadis, Action Recognition? CVPR 2017.
- DOI: 10.1109/CVPR.2017.502
- Kod: `deepmind/kinetics-i3d`
- Lisans: Apache-2.0
- Ön eğitim: Kinetics, ImageNet şişirmesi
- CCTV: Özgün sonuç Kinetics üzerindedir. İki akımlı sürüm optik akış ister.
- Donanım: RGB akışı 6 GB içine sığabilir. Akış akışı ek hesap ve bellek ister.
- Yeniden üretim: Orta. Resmi kod TensorFlow dönemine aittir.
- Karar: Aktif kısa listeye alınmadı. Bu depoda Farneback akışı hibrite katkı vermedi. RGB I3D, R(2+1)D ve X3D yanında ek bir soru cevaplamaz.

### SlowFast

- Kaynak: Feichtenhofer, Fan, Malik, He. SlowFast Networks for Video Recognition. ICCV 2019.
- DOI: 10.1109/ICCV.2019.00630
- Kod: `facebookresearch/SlowFast`
- Lisans: Apache-2.0
- Ön eğitim: Kinetics ağırlıkları depoda yayımlanmıştır
- CCTV: Ciampi ve diğerleri, Surveillance Camera Fight ön eğitiminden Bus Violence RGB accuracy 0,7596 ± 0,0509 ve F1 0,6955 ± 0,0999 raporlar. Aynı makale bunun gerçek saha için yeterli genelleme olmadığını yazar.
- Donanım: SlowFast R50 standart tarifi çoğu zaman 8 GB üstüne çıkar. 6 GB için yalnız yığın 1, kısa klip ve karışık kesinlik denenebilir. Sığmazsa daha büyük varyanta geçilmez.
- Yeniden üretim: Orta. Konfigürasyon ve torchvision sürümüne duyarlıdır.
- Bu depoda: Faz 8'de 6 GB gerekçesiyle indirilmedi.

### X3D

- Kaynak: Feichtenhofer. X3D: Expanding Architectures for Efficient Video Recognition. CVPR 2020.
- DOI: 10.1109/CVPR42600.2020.00028
- Kod: `facebookresearch/pytorchvideo` ve SlowFast deposu
- Lisans: Apache-2.0
- Ön eğitim: Kinetics X3D-S ve X3D-M ağırlıkları yayımlanmıştır
- CCTV: Özgün makale Kinetics üzerindedir. Hakemli bir CCTV dengeli doğruluğu bu kısa listeye yazılmadı. Öğrenci depolarındaki RWF-2000 accuracy değerleri protokolümüzle karşılaştırılamaz.
- Donanım: X3D-M yaklaşık 3 milyon parametredir. 16 kare ile RTX 3060 6 GB için en rahat video adayıdır. X3D-XL seçilmez.
- Yeniden üretim: İyi, sürüm sabitlenirse.

### Video Swin Transformer

- Kaynak: Liu, Ning, Cao, Wei, Zhang, Lin, Hu. Video Swin Transformer. CVPR 2022.
- DOI: 10.1109/CVPR52688.2022.00320
- Kod: `SwinTransformer/Video-Swin-Transformer`
- Lisans: MIT
- Ön eğitim: Kinetics ağırlıkları vardır
- CCTV: Ciampi tablosunda RWF-2000 ön eğitiminden Bus Violence RGB accuracy 0,5496 ± 0,0157. Makale transformer dahil yöntemlerin zor sahnede yetersiz kaldığını yazar.
- Donanım: Swin-T yığın 1 ile sınırda olabilir. Swin-B 6 GB için uygun değildir.
- Bu depoda: Temporal transformer başlığı doğrulamada 0,729167 dengeli doğrulukta kaldı ve benimsenmedi.
- Karar: Kısa listeye alınmadı.

## Önerilen üç aday

Sıra, bu deponun dört sorusuna ve 6 GB bütçeye göredir.

1. X3D-M. Doğruluk ve hesap maliyeti sorusunu bu kartta ölçebilecek resmi, küçük video ağıdır. Kinetics ön eğitimi vardır. Hakemli CCTV sayısı iddia edilmez.
2. R(2+1)D-18. Torchvision üzerinden yeniden üretilebilir. Mevcut R3D-18'in sonraki kontrollü karşılaştırmasıdır. 6 GB içinde ince ayar için uygun başlangıçtır.
3. SlowFast R50, koşullu. Ciampi çalışmasında gözetim kamerası eğitiminden otobüs görüntüsüne en yüksek accuracy bu ailede görünür. Ancak protokol bizimki değildir. Tepe VRAM 6 GB sınırını aşarsa aday durur. Daha büyük modele geçilmez.

Üçü de ancak `vid_development_v2` eğitilebilir listesinde ve CCTV kıyas protokolünde çalıştırılmalıdır. AIRTLab kilitli testi, Surveillance Fight ve VID kilitli testi seçim için kullanılamaz.
