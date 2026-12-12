# Yeniden üretim

Ortam: `.venv-research`. Sistem Python değiştirilmedi. Bu fazda doğrulanan sürümler önceki oturum kaydındadır: PyTorch 2.14.1+cu130, torchvision 0.29.1+cu130, Ultralytics 8.4.220. GPU: NVIDIA GeForce RTX 3060 Laptop, 6144 MiB. Sürücü ve güç ayarı değiştirilmedi.

## Dondurulanlar

- HGB: `research/results/EXP-003-CLASSICAL/hist_gradient_boosting.joblib`
- SHA-256: `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796`
- AIRTLab ayrımı: `research/datasets/splits/airtlab_seed42.json`
- FAZ 23 seçimi: `research/datasets/splits/phase23_selection_seed23.json`
- Harici kilit: `research/datasets/splits/surveillance_fight_external.json`
- Manifest SHA-256: `74745fc5f29c73e6456b5ff388603d8493ea60acf6748f7c5337c3a57e5c30b7`

## Sıfır-atış

Komut, depo kökünden:

    $env:PYTHONPATH = "<repo>;<repo>\project"
    .\.venv-research\Scripts\python.exe -u research\experiments\phase26\zeroshot_surveillance.py

Sonuç dosyası varsa komut durur. Dosyayı silip yeniden skorlamak, protokolü ikinci kez açmak olur. Bunu yapmayın.

Eşleştirilmiş aralık, GPU açmadan:

    .\.venv-research\Scripts\python.exe -u research\experiments\phase26\paired_surveillance.py

Bu komut kilitli dengeli doğruluğu yeniden üretemezse durur.

## Test

    .\.venv-research\Scripts\python.exe -m pytest research\tests project\app\incident_analysis\tests -q --tb=line

2026-11-29 sonucu: 59 geçti, 1 atlandı, 0 kaldı. Atlanan test, CUDA yorumlayıcısı içindir. Kilitli AIRTLab testi çalıştırılmadı.

Ham videolar, poz önbelleği ve HGB dosyası Git'e konmaz. Surveillance Fight yeniden dağıtılmaz.
