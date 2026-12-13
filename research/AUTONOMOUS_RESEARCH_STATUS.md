# Araştırma durumu

Güncelleme: 2026-11-29T17:05:00Z

| Aşama | Durum | Not |
| --- | --- | --- |
| FAZ 20 kilitli test | COMPLETED | HGB BA 0,746377. Test yeniden açılmadı. |
| FAZ 21–22 | COMPLETED | Literatür ve protokol. Ayrıntı `research/phase_22`. |
| FAZ 23 | COMPLETED | Seçim EfficientNet BA 0,912727. Yığın kat BA 0,933182. Onay bir video. |
| FAZ 24 erişim | COMPLETED | 8 küme araştırıldı. 1 indirildi. Diğerleri BLOCKED. |
| FAZ 25 manifest | COMPLETED | Surveillance Fight 300 video, 74 grup, external_test kilitli. |
| FAZ 26 sıfır-atış | COMPLETED | `research/results/EXP-026-ZERO-SHOT/surveillance_fight.json`. Seçim değişmedi. |
| FAZ 27 çok küme eğitimi | SKIPPED_WITH_REASON | İkinci geliştirme kümesi yok. |
| FAZ 28 hibrit ve dayanıklılık | COMPLETED | Yeni eğitim yok. FAZ 23 ölçümü ve harici yığın farkı raporlandı. |
| FAZ 29 zaman | BLOCKED | CONFIRMED aralık 0. Kartlar aralık uydurmaz. |
| FAZ 30 rapor | COMPLETED | `research/phase_24_30`. Yeni nihai test açılmadı. |
| FAZ 31 veri | COMPLETED | VID bulanık RGB 3020 video. Kilitli 604 skorlanmadı. |
| FAZ 32 çok küme | COMPLETED | Birleşik eğitim AIRTLab kat BA 0,849545. Benimsenmedi. |
| FAZ 33 dayanıklılık | COMPLETED | Kontrast nokta kuralını geçti. Eşleştirilmiş aralık sıfırı içerir. |
| FAZ 34 birleştirme | COMPLETED | Dört kollu yığın benimsenmedi. 40/70 duruyor. |
| FAZ 35 seçim | COMPLETED | Yeni aday dondurulmadı. Ayrıntı `research/phase_31_37`. |
| FAZ 36 zaman | BLOCKED | CONFIRMED aralık 0. mAP yok. |
| FAZ 37 rapor | COMPLETED | `research/phase_31_37`. VID testi açılmadı. |
| Uzun video taraması | COMPLETED | `research/long_video/RAPOR_TR.md`. Üç yöntem ölçüldü, 4 test olayı. Saha kullanımına hazır değil. Canlı motor değişmedi. |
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
| FAZ 13 harici veri | BLOCKED | 2026-11-28 kaydı. FAZ 24 bir kümeyi indirdi. |
| FAZ 14 seçim | COMPLETED | Test açılmadı. Aday PENDING_FINAL_TEST. |
| FAZ 15 kayıt | COMPLETED | `research/models/registry.json`. Canlı motor değişmedi. |
| FAZ 16 literatür ve taslak | COMPLETED | Yalnızca doğrulanan kaynak. Taslak yayın değildir. |
| FAZ 17 testler | COMPLETED | 54 geçti, 1 atlandı, 0 kaldı. Ayrıntı `research/final_review/TEST_REPORT.md`. |
| FAZ 18 kaynak | COMPLETED | Tek GPU işi. Disk doldurulmadı. Sistem Python’u değişmedi. |
| FAZ 19 teslim | COMPLETED | `research/final_review`. |

Başlangıç ve bitiş saatleri deney JSON dosyalarında süre olarak durur. Duvar saati toplamı, aradaki bekleme boşluklarını içereceği için GPU süresi olarak yazılmadı.
