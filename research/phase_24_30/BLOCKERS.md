# Engeller

Her madde en fazla üç deneme kuralına uyularak kapatıldı. Çalışma Surveillance Fight değerlendirmesiyle sürdü.

| Küme | Durum | Neden | Kullanıcının yapacağı iş |
| --- | --- | --- | --- |
| RWF-2000 | BLOCKED | Resmi depo videoyu gizlilik gerekçesiyle kaldırıyor. Yeniden dağıtım SMIIP onayı ister | SMIIP Lab yazılı iznini almak. Zenodo CC BY kopyasını bu izin olmadan indirmemek |
| RLVS | BLOCKED | Kaggle hesabı yok. Lisans satırı telif ibaresidir, açık araştırma izni değildir | Hesabı ve API anahtarını kendisi kurmak. Yazarlardan yeniden kullanım iznini yazıyla netleştirmek |
| UBI-Fights | BLOCKED | socia-lab.di.ubi.pt çözülmedi. WebFetch 504, yerel DNS hatası | Erişilebilir resmi adresi veya yazarın gönderdiği arşivi sağlamak. Üçüncü taraf ayna kullanmamak |
| Violent-Flows | BLOCKED | FTP parolası kişisel form ister | Formu kendi adına doldurmak. Bu oturum kişisel bilgi göndermedi |
| Hockey Fight | BLOCKED | Yazar talebi | Nievas ve diğerlerine akademik talep. Spor sonucunu gözetim sonucu saymamak |
| UCF-Crime | BLOCKED | Lisans adı yok. Tam indirme yasak. Anomali sınıfları birleştirilmeyecek | Lisans metnini göstermek. Yalnızca lisansı açık ve görevle uyumlu bir alt küme tanımlamak |
| Re-DID | BLOCKED | İndirme var, lisans cümlesi yok | Lisans veya yazar izni |
| Zaman etiketi | BLOCKED | CONFIRMED aralık 0 | `research/scripts/annotate_intervals.py` ile insan aralığı. Model skoru gösterilmez. Kayıt PENDING kalır |
| Çok veri setli eğitim | SKIPPED_WITH_REASON | İzinli ikinci bir geliştirme kümesi yok. Tek inen küme external_test | Yukarıdaki kümelerden biri geliştirme izniyle gelmeden eğitimi başlatmamak |
| VideoMAE, X3D, MoViNet, Swin, TimeSformer, R(2+1)D, MC3 | SKIPPED_WITH_REASON | Önceden ilan edilen sıfır-atış listesi kapandı. Yeni mimari, harici skor görüldükten sonra seçime eklenmedi | Ayrı bir geliştirme protokolü ilan etmek. Harici skora bakarak seçmemek |
| Kapanma artırma eğitimi | SKIPPED_WITH_REASON | Kapanma zayıflığı, daha önce görülen onay kümesinde ölçüldü. Onay kümesinden yöntem seçmek sızıntıdır | Yeni artırma ancak seçim katında, onay ve harici skor görülmeden ilan edilirse |
| Tepe RAM | Ölçülmedi | Bu koşu RAM sayacı yazmadı | Sayı uydurulmadı |

Canlı FIGHT ve MONITORING, 40/70 eşikleri ve dondurulmuş HGB dosyası değiştirilmedi.
