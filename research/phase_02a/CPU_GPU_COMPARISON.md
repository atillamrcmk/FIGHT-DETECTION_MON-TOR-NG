# CPU ve GPU karşılaştırması

Aynı video, aynı ağırlık, aynı 0,25 / 0,45 eşikleri, imgsz 640, letterbox 1280x720. Üç tekrar birleştirildi: 405 ölçülen kare. Isınma kareleri dışarıda. Süreler milisaniye. FPS = 1000 x kare / toplam süre.

Karşılaştırma `.venv-research` içindeki `torch 2.14.1+cu130` ile yapıldı. CPU satırı da bu tekerleğin CPU yoludur. Faz 02A’nın ilk CPU tekerleği ölçümü (`torch 2.15.0+cpu`, tek tekrar, çıkarım ortalaması 35,64 ms) ile toplanmaz. Farklı çalışma zamanıdır.

Pose tablosunda çıkarım, Ultralytics çıkarım adımıdır. Ön işlem ve NMS ayrıdır. Tam hat tablosundaki çıkarım, `PoseDetector.detect` süresidir. Ön işlem ve NMS bu sürenin içindedir. İki tablodaki çıkarım milisaniyeleri birbirine bölünmez.

## Pose

| | CPU FP32 | GPU FP32 | GPU FP16 |
| --- | ---: | ---: | ---: |
| Çıkarım ortalaması | 52,048 | 16,657 | 19,426 |
| Çıkarım P95 | 61,003 | 23,716 | 27,139 |
| Toplam ortalama | 78,022 | 47,681 | 49,351 |
| Toplam P95 | 88,682 | 61,017 | 60,125 |
| FPS | 12,817 | 20,973 | 20,263 |
| RAM tepe RSS | 864,1 MB | 1484,2 MB | 1802,5 MB |
| PyTorch ayrılan tepe | ölçülmedi | 32.192.000 bayt | 16.617.984 bayt |

GPU FP32 / CPU çıkarım hızı: 52,048 / 16,657 = 3,12.

GPU FP32 / CPU uçtan uca FPS: 20,973 / 12,817 = 1,64.

GPU FP16 çıkarımı GPU FP32’den yavaş: 19,426 / 16,657 = 1,17. Küçük YOLOv8n-pose ve bu dizüstü kartta FP16 kazanç vermedi. FP16 yine CPU’dan hızlıdır: 52,048 / 19,426 = 2,68.

Çözme ve letterbox CPU’da kaldığı için çıkarım kazancı FPS’e aynen yansımaz.

## Tam analiz hattı

| | CPU FP32 | GPU FP32 |
| --- | ---: | ---: |
| detect ortalaması | 57,550 | 29,093 |
| detect P95 | 70,736 | 40,288 |
| Toplam ortalama | 81,919 | 53,355 |
| Toplam P95 | 97,304 | 68,010 |
| FPS | 12,207 | 18,742 |
| RAM tepe RSS | 857,2 MB | 1486,5 MB |
| PyTorch ayrılan tepe | ölçülmedi | 26.034.176 bayt |

GPU / CPU detect hızı: 57,550 / 29,093 = 1,98.

GPU / CPU FPS: 18,742 / 12,207 = 1,54.

VRAM sütunu kartın dolu belleği değildir. `torch.cuda.max_memory_allocated` değeridir. Kart 6144 MiB.

## Çıktı

| Çift | Aynı kutu sayısı | Ortalama eşleşen IoU | En düşük |
| --- | ---: | ---: | ---: |
| CPU FP32 – GPU FP32 | 145 / 145 | 0,9998 | 0,9952 |
| GPU FP32 – GPU FP16 | 145 / 145 | 0,9965 | 0,9921 |
| CPU FP32 – GPU FP16 | 145 / 145 | 0,9965 | 0,9919 |

Kayıt: `research/results/cpu_gpu_output_consistency.json`.

Bu IoU, iki cihazın kutu çıktısının birbirine yakınlığını gösterir. Şiddet doğruluğu değildir.
