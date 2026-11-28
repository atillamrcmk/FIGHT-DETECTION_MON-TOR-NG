# Testler

2026-11-28.

Araştırma testleri: 21 geçti, 0 kaldı. Süre 3,857 s. Bunun 13’ü önceki altyapı, 8’i bu fazdadır.

Yeni testler `research/tests/test_datasets.py`:

- Manifest ve etiket dönüşümü
- Bozuk dosyanın silinmemesi
- SHA-256
- Grup ayrımının tekrar üretimi ve eğitim/test kesişiminin boş olması
- Tanınmayan klasör ve indirilmemiş RWF-2000
- Eksik metadata’nın null kalması
- Aralık kaydı, düzeltme ve geçersiz aralığın reddi
- Yinelenen SHA-256 bildirimi

Olay inceleme testleri: 21 geçti, 0 kaldı. Süre 3,001 s. OpenCV’nin kasıtlı bozuk dosyada `moov atom not found` yazması beklenen kontroldür.

Eski 34 test bu iki kümenin önceki 13+21 parçasıdır. İkisi de geçti. Ek 8 test de geçti.

Test kümesi videoları üzerinde model çalıştırılmadı.
