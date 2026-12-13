# Test raporu

Tarih: 2026-11-29. Ortam `.venv-research`. Sistem Python değiştirilmedi.

Komut:

`.\.venv-research\Scripts\python.exe -m pytest research\tests project\app\incident_analysis\tests -q --tb=line`

Sonuç: 66 geçti, 1 atlandı, 0 kaldı. Süre 29,68 saniye. Çıkış kodu 0.

Uyarı: `research/experiments/exp001_baseline/audit.py` içindeki `TestSplitBlocked` bir pytest sınıfı olarak toplanamadı. Bu, önceki fazdaki PytestCollectionWarning ile aynıdır. Test zayıflatılmadı.

Atlanan test, `research/tests/test_infra.py` CUDA yorumlayıcı kontrolüdür.

Bu faza ait birim testleri `research/tests/test_phase32_split.py` ve `research/tests/test_phase33_corruptions.py` içindedir. Bölüm ayrımı, etiket, kilitli satır reddi ve artırma kuralları bu koşuya dahildir.

`research/scripts/run_final_test.py` çalıştırılmadı. AIRTLab kilitli testi ve VID kilitli testi açılmadı.

Dondurulmuş HGB SHA-256 koşudan sonra yeniden hesaplandı ve `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796` olarak durdu.
