# Tekrar üretilebilirlik

- Zaman: 2026-11-28T19:17:37Z
- Git HEAD: `15255f487f993d5512e280aec0fef8355caa29f6`
- İşletim sistemi: Windows-11-10.0.26300-SP0
- Araştırma ortamı: `.venv-research`. Sistem Python’una paket kurulmadı.
- Tohum: 42. Ayrım: `research/datasets/splits/airtlab_seed42.json`.
- EXP-001 konfigürasyonu: `research/configs/exp001_frozen_baseline.json`.
- Pose önbelleği Git’e girmez. Model SHA ve konfigürasyon dizesi her npz içindedir.
- Sonuç klasörleri yeniden çalıştırmada korunur. Betikler klasör varsa durur.
- GPU FP32 kullanıldı. FP16 tercih edilmedi.

Sürümleri ortamdan okumak için:

`.\.venv-research\Scripts\python.exe research\scripts\check_environment.py`
