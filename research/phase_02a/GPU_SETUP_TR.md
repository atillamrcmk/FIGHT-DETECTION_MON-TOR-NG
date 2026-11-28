# GPU kurulumu

Kurulum 2026-11-28 tarihinde `.venv-research` içinde yapıldı. Sistem Python ortamındaki `torch==2.15.0+cpu` değiştirilmedi. Ayrıntılı ölçüm `GPU_VALIDATION_REPORT.md` ve `CPU_GPU_COMPARISON.md` dosyalarındadır.

Gerçekleşen seçim: sürücü 621.40, `nvidia-smi` CUDA UMD 13.5, tekerlek `torch==2.14.1+cu130` ve `torchvision==0.29.1+cu130`. Kaynak `https://download.pytorch.org/whl/cu130`. Aşağıdaki 497.17 / CUDA 11.5 bölümü sürücü güncellenmeden önceki plandır. O plan uygulanmadı.

## Neden ayrı ortam

RTX 3060 Laptop kartı duruyor. Kurulu PyTorch tekerleği `+cpu`. `torch.cuda.is_available()` False. CUDA tekerleğini bu ortama kurmak çalışan uygulamayı değiştirir. Hedef ortam adı `.venv-research`. Klasör `.gitignore` içindedir.

## Sürücü ile tekerlek uyumu

Kaynaklar:

- Bu makine: `nvidia-smi` sürücü 497.17, `CUDA Version: 11.5`.
- PyTorch 2.6.0 Windows tekerlekleri, resmi önceki sürüm sayfası: CUDA 11.8, 12.4 ve 12.6. Adres: https://docs.pytorch.org/get-started/previous-versions/
- NVIDIA CUDA uyumluluk tablosu: CUDA 12.x için en düşük sürücü `>= 525`. CUDA 11.x küçük sürüm uyumluluğu Windows için `>= 452.39`. Adres: https://docs.nvidia.com/deploy/cuda-compatibility/latest/minor-version-compatibility.html
- CUDA 11.8 sürüm notu, araç setiyle gelen Windows sürücüsü 522.06. Arşiv: https://docs.nvidia.com/cuda/archive/11.8.0/pdf/CUDA_Toolkit_Release_Notes.pdf

Sonuç:

- `cu124` ve `cu126` bu sürücüyle kurulmamalı. 497.17, CUDA 12 alt sınırı 525'in altında.
- `cu118` resmi 2.6.0 listesindeki tek CUDA 11 tekerleğidir. Küçük sürüm uyumluluğu 11.x uygulamayı 452.39 ve üzeri sürücüde sınırlı özellik ile çalıştırabilir. Araç seti notu ise 522.06 sürücüyü yazar. 497.17 üzerinde `cu118` çalışacağı burada iddia edilmez. Kurulumdan sonra `check_environment.py` `cuda_available=True` demezse deneme başarısızdır.
- Önce NVIDIA sürücüsünü RTX 3060 Laptop için güncellemek gerekir. Güncel sürücü numarası bu raporda uydurulmadı. Kurulumdan sonra `nvidia-smi` yeniden okunur. `CUDA Version` satırı 12.4 ise `cu124`, 12.6 ise `cu126` komutu seçilir. Satır 11.5 kalırsa CUDA 12 tekerleği kurulmaz.

PyTorch Windows sayfası Python 3.9–3.12 der. Bu makine 3.12.10. Tekerlek dosyasının `cp312` olarak indirildiği bu fazda doğrulanmadı. `pip` eşleşme bulamazsa başka sürüm tahmin edilmez.

## Onaydan sonra, sürücü güncellendikten sonra

Mevcut yorumlayıcıyla yeni ortam:

```text
cd C:\Users\Atilla\Desktop\Projeler\kavga_analiz
& "$env:LOCALAPPDATA\Programs\Python\Python312\python.exe" -m venv .venv-research
```

`nvidia-smi` CUDA 12.4 gösterirse, resmi 2.6.0 satırı:

```text
.\.venv-research\Scripts\python.exe -m pip install torch==2.6.0 torchvision==0.21.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124
```

CUDA 12.6 için indeks `cu126`, CUDA 11.8 denemesi için indeks `cu118` olur. Üçü de aynı sayfadaki 2.6.0 Windows komutlarıdır. Aynı anda kurulmaz.

Ultralytics, PyPI torch'unu bu ortamın üstüne yazmasın:

```text
.\.venv-research\Scripts\python.exe -m pip install ultralytics==8.4.220 --no-deps
.\.venv-research\Scripts\python.exe -m pip install numpy opencv-python-headless pyyaml pillow matplotlib scipy psutil polars ultralytics-thop
```

Doğrulama:

```text
.\.venv-research\Scripts\python.exe research\scripts\check_environment.py
.\.venv-research\Scripts\python.exe research\benchmarks\benchmark_pose.py --config research\configs\baseline_fight_cpu.json --video <video> --device cuda
```

`cuda_available` false ise ölçüm `NOT_RUN` kalır. Sıfır gecikme yazılmaz.

## Açık iş

GPU sanal ortamı ve CUDA ölçümü bu fazda yapılmadı. Kullanıcı onayı ve uygun sürücü bekleniyor.
