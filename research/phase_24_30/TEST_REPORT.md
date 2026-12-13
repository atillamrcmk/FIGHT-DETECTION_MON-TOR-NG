# Test raporu

Tarih: 2026-11-29.

## Birim testler

Komut: `.venv-research` ile `pytest research/tests project/app/incident_analysis/tests -q --tb=line`.

Sonuç: 59 geçti, 1 atlandı, 0 kaldı. Süre 8,44 saniye. Atlanan test `research/tests/test_infra.py` içindeki CUDA yorumlayıcı kontrolüdür. `TestSplitBlocked` için bir PytestCollectionWarning vardır. Bu sınıf bir test değildir.

Yeni kilit testi `research/tests/test_external_lock.py` geçti. Surveillance Fight eğitim satırı reddedilir. Revizyon testi, yeniden kaydın CONFIRMED üretmeden sürüm artırdığını kontrol eder.

## Harici değerlendirme

`research/experiments/phase26/zeroshot_surveillance.py` çıkış kodu 0. Süre 725,52 saniye. Sonuç `research/results/EXP-026-ZERO-SHOT/surveillance_fight.json`. HGB hash önce ve sonra aynıdır. `test_airtlab_used` false. `target_training` false.

Eşleştirilmiş bootstrap aynı dengeli doğrulukları 1e-9 içinde yeniden üretti ve `surveillance_fight_paired.json` yazdı.

## Çalıştırılmayan test

FAZ 20 kilitli AIRTLab testi yeniden çalıştırılmadı. Yeni bir nihai test açılmadı.

## Canlı uygulama

FIGHT ve MONITORING kodu, 40/70 eşikleri ve YOLO ağırlıkları bu fazda değiştirilmedi.
