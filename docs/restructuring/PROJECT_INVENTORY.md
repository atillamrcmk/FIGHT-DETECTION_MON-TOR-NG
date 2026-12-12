# Proje envanteri

Tarih: 2026-11-29. Ölçüm, `.git` hariç çalışma ağacıdır. Eski tarih tek başına silme gerekçesi yapılmadı. Ayrıntılı işlem kaydı `ARCHIVE_MANIFEST.csv` içindedir.

## Karar özeti

| Bileşen | Yol | Boyut | Amaç | Durum | Bağımlılık | Bilimsel önem | İşlem |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Canlı uygulama | `project/app` | 1,02 MiB, 83 dosya | FIGHT, MONITORING, olay inceleme | Çalışıyor | YOLO Pose, OpenCV, tkinter | Ürün kapsamı korunur | KEEP_ACTIVE |
| Pose ağırlığı | `project/yolov8n-pose.pt` | 6,52 MiB | Kişi ve iskelet | Yükleme yolu duruyor | Ultralytics | Aktif aday | KEEP_ACTIVE |
| İsteğe bağlı kavga ağırlığı | `project/models/fight_mobilenetv3_small.pth` | Yok | Klip sınıflandırıcı | Kod var, dosya yok | `FightClipClassifier` dosya yoksa kapanır | Canlı hattı bloklamaz | REVIEW_REQUIRED |
| Ham AIRTLab | `research/datasets/raw/airtlab` | 1.049,9 MiB, 355 dosya | 350 video | Manifest 350 satır | Lisans: `research/phase_02b/DATASET_LICENSES.md` | Kilitli testin kaynağı | KEEP_ACTIVE |
| Ham Surveillance Fight | `research/datasets/raw/surveillance_fight` | 87,3 MiB, 303 dosya | 300 video, harici test | Eğitim yasak | `research/datasets/licenses/surveillance_fight.md` | Harici genelleme | KEEP_ACTIVE |
| Ham VID | `research/datasets/raw/vid` | 19.015,0 MiB, 3052 dosya | 3020 video | Kilitli test açılmadı | `research/datasets/licenses/vid.md` | Geliştirme kaynağı | KEEP_ACTIVE |
| RWF-2000 | `research/datasets/raw/rwf2000` | Boş denecek kadar küçük | İndirilmedi | Lisans kısıtı kayıtlı | `DATASET_LICENSES.md` | Veri yok | KEEP_ACTIVE |
| Manifest ve ayrım | `research/datasets/manifests`, `splits` | 2,5 MiB | Kimlik, etiket, kilit | Seed 31 ve seed 42 duruyor | Testler | Yeniden üretilebilirlik | KEEP_ACTIVE |
| VID v2 | `vid_development_protocol_v2.json`, `vid_quarantine_v2.json`, `vid_development_v2.jsonl` | Protokol dosyaları | İçerik grubu kurallı geliştirme | Skor yok | Eski ayrımı değiştirmez | Yeni protokol | KEEP_ACTIVE |
| Pose önbelleği | `research/datasets/pose_cache` | 96,92 MiB, 280 dosya | EXP-001 iskelet | Sonuçlar buna bağlı | `cache_pose.py` | Silinirse eski deneyler yeniden hesap ister | REGENERABLE_CACHE |
| Gömü önbelleği | `research/datasets/embedding_cache` | 434,60 MiB, 7709 dosya | RGB ve video gömüleri | Yayımlanmış skorların girdisi | Önbellek tarifleri `research/configs/cache_recipes.json` | Silinmedi | REGENERABLE_CACHE |
| Deney sonuçları | `research/results` | 29,60 MiB, 803 dosya | Sayı, konfigürasyon, ağırlık | Başarısız deneyler dahil | Betikler bu yolları okur | Korunur | KEEP_ACTIVE |
| Dondurulmuş HGB | `research/results/EXP-003-CLASSICAL/hist_gradient_boosting.joblib` | 179.568 bayt | Bilimsel referans | SHA-256 değişmedi | Canlı uygulamaya kopyalanmadı | Dondurulmuş | KEEP_ACTIVE |
| Araştırma betikleri | `research/experiments` | Kod ağacının parçası | Tarihsel deneyler | Çoğu sonraki faz tarafından içe aktarılıyor | Testler ve `matrix`, `load_embeddings`, `load_split` | Arşivlenmedi | KEEP_ACTIVE |
| Emekli betikler | `archive/legacy_experiments` | 0,02 MiB, 4 uygulama dosyası | TCN, küçük RGB, optical flow | Aktif içe aktarma yoktu | Sonuç klasörleri yerinde | Kod korunarak taşındı | ARCHIVE |
| Ortak yürütücü | `research/runner`, `research/evaluation` | Yeni | Doğrulama, kilit, metrik, rapor | Eğitim başlatmaz | Mevcut metrik fonksiyonları | Sonraki fazın arayüzü | KEEP_ACTIVE |
| Model kaydı | `research/models/registry/registry.json` | Küçük | 6 aktif aday, 1 dondurulmuş referans | Kopya: `docs/restructuring/ACTIVE_MODEL_REGISTRY.json` | Yok | Portföy | KEEP_ACTIVE |
| Testler | `research/tests`, `project/app/incident_analysis/tests` | Küçük | Regresyon | 75 geçti, 1 atlandı | Uygulama ve protokol | Korundu, yenileri eklendi | KEEP_ACTIVE |
| Sanal ortam | `.venv-research` | 3.678,69 MiB, 32.465 dosya | Araştırma Python'u | Sistem Python'una dokunulmadı | Pytest | Silinmedi | KEEP_ACTIVE |
| Geçici bytecode | `__pycache__`, `.pytest_cache` | Temizlik öncesi 1,05 MiB | Yorumlayıcı önbelleği | Yeniden üretilir | Yok | Deney girdisi değil | SAFE_TEMPORARY_CLEANUP |
| Git geçmişi | `.git` | 93,9 MiB | Dal `research/phase-23` | Kullanıcı değişiklikleri duruyor | Uzak: GitHub, itilmedi | Tarih | KEEP_ACTIVE |
| Kök belgeler | `README.md` ve mimari notlar | Küçük | Ürün anlatımı | Güncellendi, eski raporlar silinmedi | Yok | Tarihsel bağlam | KEEP_ACTIVE |
| Ekran görüntüleri | `Picture9.png`, `Picture10.png` | 1,52 MiB ile birlikte diğer kök artıklar | Kaynakları belirsiz | Kod bunları içe aktarmıyor | Yok | Belirsiz | REVIEW_REQUIRED |
| Faz raporları | `research/phase_*`, `research/final_review` | Küçük | 37 fazın kaydı | Birbirine bağlantılı | Silinmedi, taşınmadı | Bilimsel kayıt | KEEP_ACTIVE |

## Tekrarlayan ağırlık

On bir ağırlık dosyasının SHA-256 değeri hesaplandı. Aynı özetten iki kopya yok. Dondurulmuş HGB ile düzenlenmiş HGB farklı dosyalardır.

## Taşınmayan emekli kod

GRU, transformer başlığı ve düzenlenmiş HGB betikleri sonraki deneyler veya testler tarafından içe aktarılıyor. Kayıtta `retired` olarak işaretlendi, dosya yerinde bırakıldı.
