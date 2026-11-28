# Araştırma durumu

Güncelleme: 2026-11-28T19:17:37Z

| Aşama | Durum | Not |
| --- | --- | --- |
| FAZ 03 EXP-001 | COMPLETED | Doğrulama F1 0.622, BA 0.646. Başarısız video 0. |
| FAZ 04 EXP-002 | COMPLETED | Canlı eşik değiştirilmedi. Ham eşik 70 recall 0. |
| FAZ 05 özellik ve önbellek | COMPLETED | Önbellek 280 dosya. Test yok. |
| FAZ 06 EXP-003 | COMPLETED | Seçilen hist_gradient_boosting, doğrulama BA 0.799. |
| FAZ 07 EXP-004 | COMPLETED | GRU BA 0.599. TCN BA 0.613. İkisi de baseline BA altında. ST-GCN ve PoseConv3D SKIPPED_WITH_REASON. |
| FAZ 08 EXP-005 | COMPLETED | RGB BA 0.500, bütün tahminler NON_VIOLENT. Büyük modeller SKIPPED_WITH_REASON. |
| FAZ 09 EXP-006 | COMPLETED | Seçim `hist_gradient_boosting`. |
| FAZ 10 ablasyon | COMPLETED | Çalışmayan bileşen için satır yok. |
| FAZ 11 zamansal etiket | BLOCKED | İnsan etiketlemesi yok. Kuyruk hazır. Temporal mAP yok. |
| FAZ 12 çok kamera | COMPLETED | Senkronizasyon iddiası yok. |
| FAZ 13 harici veri | BLOCKED | Lisans veya erişim. İndirme yok. |
| FAZ 14 seçim | COMPLETED | Test açılmadı. Aday PENDING_FINAL_TEST. |
| FAZ 15 kayıt | COMPLETED | `research/models/registry.json`. Canlı motor değişmedi. |
| FAZ 16 literatür ve taslak | COMPLETED | Yalnızca doğrulanan kaynak. Taslak yayın değildir. |
| FAZ 17 testler | COMPLETED | 54 geçti, 1 atlandı, 0 kaldı. Ayrıntı `research/final_review/TEST_REPORT.md`. |
| FAZ 18 kaynak | COMPLETED | Tek GPU işi. Disk doldurulmadı. Sistem Python’u değişmedi. |
| FAZ 19 teslim | COMPLETED | `research/final_review`. |

Başlangıç ve bitiş saatleri deney JSON dosyalarında süre olarak durur. Duvar saati toplamı, aradaki bekleme boşluklarını içereceği için GPU süresi olarak yazılmadı.
