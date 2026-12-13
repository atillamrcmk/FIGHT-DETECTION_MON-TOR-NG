# Test raporu

Tarih: 2026-11-29. Yorumlayıcı: `.venv-research`, Python 3.12. Sistem Python değiştirilmedi.

Komut, depo kökünden:

```text
.\.venv-research\Scripts\python.exe -m pytest research\tests project\app\incident_analysis\tests -q --tb=line
```

Sonuç: 75 geçti, 1 atlandı, 0 kaldı. Süre 7,89 saniye. Çıkış kodu 0.

Önceki kayıt 66 geçti, 1 atlandıydı. Fark, `research/tests/test_restructuring.py` içindeki 9 yeni testtir. Eski testler duruyor. Eşik, kilit veya başarısız test gevşetilmedi. Atlanan test, önceki fazdaki CUDA yorumlayıcı kontrolüdür.

Uyarı değişmedi: `research/experiments/exp001_baseline/audit.py` içindeki `TestSplitBlocked` bir pytest sınıfı olarak toplanamıyor. Bu bir başarısızlık değildir.

## Bu fazda doğrulananlar

- FIGHT ve MONITORING `AppConfig.validate()` ile kabul edilir. Uyarı eşiği 40, alarm eşiği 70.
- `FightRiskEngine` ve `MonitoringRiskEngine` içe aktarılır.
- `project` klasöründen `app.main` ve `app.pipeline` içe aktarılır. Grafik penceresi açılmadı.
- `project/yolov8n-pose.pt` dosyası duruyor.
- Dondurulmuş HGB SHA-256 yeniden hesaplandı: `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796`.
- VID v2 eğitilebilir, karantina ve kilitli kümeler kesişmez. Geliştirme manifestinde kilitli kimlik yoktur. Seed 31 dosyasının baytları protokol kurulurken değişmedi.
- Yürütücü `validate-dataset` için `valid` döndü. `train` için `blocked` döndü ve eğitim başlamadı.
- Kilitli VID, Surveillance Fight ve AIRTLab test skor isteği reddedilir.
- Kısa klipte saat başına yanlış alarm `null` döner. Uzun referans video biriminde verilen sayım hesaplanabilir.
- Birincil metrik dengeli doğruluktur.

`research/scripts/run_final_test.py` çalıştırılmadı. Kilitli testler açılmadı.

## Açık doğrulama sınırı

Tk penceresi elle tıklanmadı. FIGHT ve MONITORING bir video dosyası üzerinde kare kare oynatılmadı. Bu, birim testlerin ve içe aktarma dumanının kapsamı dışındadır. Pose modeli yüklenip bir kare üzerinde çalıştırılmadı. Böyle bir çalıştırma kilitli test skoru üretmezdi fakat bu oturumda GPU veya uzun çıkarım başlatılmadı.
