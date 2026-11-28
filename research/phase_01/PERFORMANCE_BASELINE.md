# Performans tabanı

Denetim tarihi: 28 Kasım 2026. Ölçüm doğruluk değildir. Tek özel video üzerinde çalışma süresidir.

## Ortam

| Alan | Değer |
|---|---|
| İşletim sistemi | Windows 11, 10.0.26300 |
| Python | 3.12.10 |
| İşlemci | 11th Gen Intel Core i7-11800H, 8 çekirdek, 16 iş parçacığı, 2,30 GHz |
| RAM | 15,75 GB |
| GPU | NVIDIA GeForce RTX 3060 Laptop, `nvidia-smi` bellek 6144 MiB, sürücü 497.17 |
| İkinci bağdaştırıcı | Intel UHD Graphics. Model buna verilmedi |
| PyTorch | 2.15.0+cpu |
| CUDA | `torch.cuda.is_available()` False. `torch.version.cuda` None |
| OpenCV | 5.1.0 |
| Ultralytics | 8.4.220 |
| Ağırlık | `yolov8n-pose.pt`, 6.832.633 bayt |

GPU kullanımı örneklenmedi. Çıkarım CPU tekerleğinde kaldı. 6144 MiB, sürecin kullandığı bellek değildir.

## Ölçüm

Video: kullanıcının daha önce incelettiği `Downloads\1.mp4`. Depoda izinli bir kıyas videosu yoktur. `data/input` yoktur.

Ayar, canlı hatta uyar: okunan kare 1920×1080, `Pipeline._resize_letterbox` ile 1280×720, sonra `PoseDetector.detect`, `conf=0.25`, `iou=0.45`, `imgsz=640`, `device="cpu"`. Ultralytics `sync` bu ölçümde kapatıldı. Kareler dış servise gönderilmedi.

İlk `predict` ısınma sayıldı ve ortalamadan çıkarıldı. Kalan 144 kare:

| Ölçü | Değer |
|---|---|
| Kare sayısı | 145 |
| Video FPS metadatı | 30 |
| Isınma çıkarımı | 1781,42 ms |
| Çıkarım ortalama | 33,77 ms |
| Çıkarım medyan | 33,63 ms |
| Çıkarım en küçük / en büyük | 29,47 / 39,51 ms |
| Letterbox dahil ortalama | 38,62 ms |
| Letterbox dahil medyan | 38,30 ms |
| Ortalama çıkarım FPS | 29,609 |
| Ortalama işlem FPS | 25,892 |
| Toplam süre | 8,172 s |
| Süreç RSS, model öncesi | 217,8 MB |
| RSS, kurucu sonrası | 238,6 MB |
| RSS, döngü sonu | 380,0 MB |

RSS, `psutil` anlık okumasıdır. İşletim sistemi tepe değeri değildir.

Çıktı kardinalitesi, kimlik doğrulaması değildir: kare başına tespit 2 ile 4, ortalama 2,81. Görülen nokta sayısı 17.

Bu hız yalnızca pose çıkarımı ve letterbox’tur. Takip, risk, çizim, Tkinter, disk kaydı ve olay incelemesinin SQLite yazması dahil değildir. 145 kare kısa bir örnektir. Tekrar koşusu yapılmadı. Varyans koşular arasında bilinmiyor.

GPU yolu bu kurulumda çalıştırılamaz. Ayrı bir GPU FPS iddiası yoktur.
