# Temizlik raporu

Tarih: 2026-11-29. Kalıcı silme yapılmadı. `git reset`, `git clean` ve uzak depoya itme yapılmadı. Kullanıcının değişiklikleri duruyor: `.gitignore`, `research/AUTONOMOUS_RESEARCH_STATUS.md`, `research/dataset_tools/annotations.py`, `research/scripts/annotate_intervals.py`, `research/tests/test_temporal_intervals.py`.

## Temizlik öncesi kontroller

- Dal: `research/phase-23`, `origin/research/phase-23` ile aynı işaretli taahhüt `8325ebb`.
- Dondurulmuş HGB, temizlik öncesi ve sonrası: `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796`, 179.568 bayt.
- AIRTLab manifesti 350 satır. Surveillance Fight manifesti 300 satır. VID manifesti 3020 satır.
- `vid_blurred_seed31.json` SHA-256: `1c7cc61db643d277db08f4e9e7e0fe9b76f272c23c7e683c26794b6c323aa56b`. Dosya yeniden yazılmadı.
- Surveillance Fight ayrımı `external_test`, eğitim kapalı.
- AIRTLab `airtlab_seed42.json` yerinde.

## Ne temizlendi

Yalnızca `__pycache__` ve `.pytest_cache` silindi. Bunlar yorumlayıcı bytecode'udur. Testler daha sonra kendi bytecode'unu yeniden yazdı. Deney önbelleği, ham video, sonuç ve ağırlık silinmedi.

## Ne arşivlendi

Aktif içe aktarması olmayan dört betik `archive/legacy_experiments` altına taşındı. Eski yolda eğitimi başlatmayan kısa bir yönlendirme bırakıldı. Sonuç klasörleri yerinde:

- Temporal CNN. Seçim dengeli doğruluğu 0,613225.
- Küçük RGB CNN. Seçim dengeli doğruluğu 0,5.
- Farneback akış. Poz ile birleşince 0,755909, yalnız poz 0,764242. Hibrite alınmadı.
- DIS akış. Seçimde poza göre 0,004545 puan. Onay skoru yok. Aktif üç kollu hibrit akış kullanmıyor. Sonuç dosyasındaki `adopted_into_hybrid: true` bayrağı silinmedi.

## Neden daha fazla taşınmadı

`exp002_threshold.search.load_split`, `exp007_regularized.train.matrix` ve `exp010_temporal.train.load_embeddings` sonraki fazlar tarafından içe aktarılıyor. GRU dosyasındaki `_normalize` testi tarafından içe aktarılıyor. Bu dosyalar kayıtta emekli model olarak duruyor, klasörleri taşınmadı.

Faz raporları birbirine bağlı bilimsel kayıt olduğu için `archive/historical_reports` altına taşınmadı. Taşımak bağlantıları koparırdı.

## Korunan bilimsel sayılar

- AIRTLab kilitli test, HGB: F1 0,826087, dengeli doğruluk 0,746377, boru hattı 28,75 FPS.
- AIRTLab geliştirme onayı: EfficientNet-B0 0,857143, üç kollu hibrit 0,875.
- Surveillance Fight harici test, dengeli doğruluk: ResNet18 0,716667, canlı kural 0,71, hibrit 0,71, EfficientNet-B0 0,683333, R3D-18 0,66, HGB 0,613333.
- VID geliştirme çapraz doğrulaması, dengeli doğruluk 0,962705.
- Birleşik VID ve AIRTLab eğitimi, AIRTLab seçim kat ortalamasını 0,912727'den 0,849545'e düşürdü. Bu düşüş benimsenmedi.

Kilitli AIRTLab, Surveillance Fight ve VID testlerinden yeni skor üretilmedi. Yeni model eğitilmedi.

## Geri dönüş

`RESTORE_GUIDE.md`.
