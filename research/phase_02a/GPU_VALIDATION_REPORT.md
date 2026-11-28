# GPU doğrulama

Tarih: 2026-11-28. Yeni model eğitilmedi. 40 ve 70 eşikleri, FIGHT ve MONITORING kodu değişmedi.

## Ortam

Sistem yorumlayıcısı `Python 3.12.10` ve `torch 2.15.0+cpu` duruyor. `torch.cuda.is_available()` bu yorumlayıcıda False.

İzole ortam `.venv-research`. Kurulu sürümler `requirements-research.lock.txt` içinde.

| Parça | Değer |
| --- | --- |
| Sürücü | 621.40, WDDM |
| CUDA UMD | 13.5 |
| GPU | NVIDIA GeForce RTX 3060 Laptop GPU, 6144 MiB |
| PyTorch | 2.14.1+cu130 |
| torchvision | 0.29.1+cu130 |
| Ultralytics | 8.4.220, `--no-deps` |
| Tekerlek CUDA | 13.0 |

Tekerlek, `https://download.pytorch.org/whl/cu130` dizinindeki Windows `cp312` dosyalarından seçildi. Bu dizindeki en yüksek `torch` `2.14.1`, eşleşen `torchvision` `0.29.1`. pytorch.org sayfasının durağan HTML varsayılanı `cu118` komutudur. Sürücü 13.5 bildirdiği için o komut kullanılmadı. PyTorch CUDA 13 tekerlekleri için Windows sürücü alt sınırı 580.88 olarak yayımlanmıştır. 621.40 bu sınırın üstündedir.

`ultralytics-platform` kurulmadı. Ölçümlerde Ultralytics `sync=False`.

## CUDA işlemi

`torch.arange(8, device="cuda")` toplamı 28.0 ve tensör `cuda:0` üzerinde. `torch.cuda.is_available()` True. Çalışma zamanı sürümü 13.0. Cihaz adı GeForce RTX 3060 Laptop GPU.

## YOLOv8n-pose GPU üzerinde

`project/yolov8n-pose.pt` yüklendi. İlk `predict` sonrası predictor içindeki ağırlıklar `cuda:0`, `float32`. CUDA olaylarıyla ölçülen çıkarım bu ağırlıklarla yapıldı.

FP16 yolunda aynı predictor `half()` sonrası ön işlemi `cuda:0` ve `torch.float16` üretti. Boş karede `torch.cuda.max_memory_allocated` 26.034.688 bayt oldu. Bu, kartın 6144 MiB belleğinin dolu olduğu anlamına gelmez. PyTorch’un ayırdığı tepe değerdir.

## Ölçüm

Aynı video: `C:\Users\Atilla\Downloads\1.mp4`. Aynı eşikler: güven 0.25, IoU 0.45, imgsz 640, letterbox 1280x720, ısınma 10 kare, 3 tekrar, ölçülen 135 kare x 3 = 405 kare. Beş koşu da `COMPLETED`.

| Koşu | Kimlik |
| --- | --- |
| CPU FP32 pose | EXP-20261128T123622Z-f81440e3 |
| GPU FP32 pose | EXP-20261128T123709Z-5d6b6aa5 |
| GPU FP16 pose | EXP-20261128T123743Z-417045b8 |
| CPU tam hat | EXP-20261128T123818Z-05786e09 |
| GPU tam hat | EXP-20261128T123905Z-060ac67f |

Sayılar `CPU_GPU_COMPARISON.md` içindedir. GPU FP32 pose çıkarımı CPU’ya göre 3,12 kat kısadır. Uçtan uca FPS artışı 1,64 kattır. FP16 bu modelde GPU FP32’den yavaş ölçülmüştür.

## Çıktı tutarlılığı

145 karenin tamamında CPU FP32, GPU FP32 ve GPU FP16 kutu sayıları aynıdır. Eşleşen kutu IoU ortalaması CPU–GPU FP32 için 0,9998, GPU FP32–FP16 için 0,9965. Bu bir doğruluk ölçümü değildir.

## Testler

Araştırma testleri 21/21 geçti. Olay inceleme testleri 21/21 geçti. Eski 13 araştırma testi bu 21’in içindedir. Yeni 8 test veri seti katmanına aittir.
