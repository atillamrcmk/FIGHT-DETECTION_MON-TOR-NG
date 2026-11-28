# Ortam raporu

Tarih: 28 Kasım 2026. Değerler bu makinede çalışan komutlardan alınmıştır. Tahmin yoktur.

## Komutlar

- `nvidia-smi`
- `python -m pip freeze`
- `research/scripts/check_environment.py`

Yorumlayıcı: `C:\Users\Atilla\AppData\Local\Programs\Python\Python312\python.exe`

## Sistem

| Alan | Değer |
|---|---|
| İşletim sistemi | Windows 11, `check_environment.py`: `Windows-11-10.0.26300-SP0` |
| Python | 3.12.10 |
| İşlemci | `check_environment.py`: Intel64 Family 6 Model 141 Stepping 1. Faz 01 WMI adı: 11th Gen Intel Core i7-11800H @ 2.30 GHz |
| Fiziksel çekirdek | 8 |
| Mantıksal çekirdek | 16 |
| RAM | 16.908.988.416 bayt (`psutil`) |

## GPU

`nvidia-smi` başlığı, 28 Kasım 2026 14:54:

```text
NVIDIA-SMI 497.17       Driver Version: 497.17       CUDA Version: 11.5
GPU 0  NVIDIA GeForce ... WDDM
Memory-Usage 121MiB / 6144MiB
```

`nvidia-smi -L`:

```text
GPU 0: NVIDIA GeForce RTX 3060 Laptop GPU (UUID: GPU-51b8ca2b-568f-4584-8935-f710a928e60b)
```

VRAM satırı 6144 MiB. Sürücü 497.17. `nvidia-smi` içindeki `CUDA Version: 11.5`, sürücünün bildirdiği üst CUDA sürümüdür.

## Python paketleri

| Paket | Sürüm |
|---|---|
| torch | 2.15.0+cpu |
| torchvision | 0.29.2+cpu |
| PyTorch CUDA | `torch.cuda.is_available()` False. `torch.version.cuda` None |
| ultralytics | 8.4.220 |
| opencv-python-headless | 5.1.0.95 |
| numpy | 2.5.5 |

`check_environment.py` CPU tensör toplamını 8.0 buldu. CUDA tensörü çalıştırmadı. Çıktı: `gpu_status=NOT_RUN`, `cpu_option=available`. Betik çökmedi.

`pip freeze` listesinin tamamı:

```text
certifi==2026.11.20
charset-normalizer==3.5.3
contourpy==1.4.0
cycler==0.12.1
filelock==4.2.4
fonttools==4.69.1
fpdf2==2.9.0
fsspec==2026.9.0
idna==3.20
Jinja2==3.1.6
kiwisolver==1.5.1
MarkupSafe==3.0.3
matplotlib==3.11.2
mpmath==1.3.0
networkx==3.7
numpy==2.5.5
opencv-python-headless==5.1.0.95
packaging==26.4
pillow==13.0.0
polars==2.2.0
polars-runtime-32==2.2.0
psutil==7.2.2
pyparsing==3.3.3
python-dateutil==4.0.0
PyYAML==6.0.4
requests==2.34.2
scipy==1.18.1
setuptools==78.1.0
sympy==1.14.0
torch==2.15.0+cpu
torchvision==0.29.2+cpu
typing_extensions==4.16.0
tzdata==2026.6
ultralytics==8.4.220
ultralytics-thop==2.2.5
urllib3==2.8.0
```

Bu liste mevcut kullanıcı ortamıdır. Araştırma sanal ortamı kurulmadı.
