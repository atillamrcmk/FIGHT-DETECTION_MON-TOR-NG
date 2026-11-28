# Veritabanı

Dosya: `project/data/incidents/incidents.sqlite`. Bu klasör `.gitignore` içindedir. Video baytları tablolara yazılmaz.

Migration `schema_migrations` sürüm 1 ile açılır. Betik `CREATE TABLE IF NOT EXISTS` kullandığı için ikinci açılış aynı şemayı korur. Yazma işlemleri `BEGIN IMMEDIATE` ile gruplanır. Hata `ROLLBACK` eder.

Tablolar:

| Tablo | İçerik |
|---|---|
| incidents | Numara, başlık, tarih, açıklama, durum, not, sürüm |
| video_sources | Kamera, yol, codec, FPS, süre, sağlık, SHA-256, senkron durumu |
| synchronization_offsets | Öneri ve onay geçmişi |
| local_tracks | Yerel iz, P etiketi, belirsizlik |
| reviewed_track_groups | Operatörün birleştirdiği izler |
| reviewed_track_group_members | Grup üyeleri |
| observations | Otomatik zaman aralıkları |
| incident_events | Kronoloji kayıtları ve ilişkiler |
| evidence_items | Ham kare, işaretli kare, kesit yolu ve özeti |
| operator_annotations | Not ve doğrulama sonrası ifade |
| analysis_runs | İlerleme, iptal, model, hata |
| audit_logs | Kritik işlemler. Olay silinse de kalır |
| frame_tracks | Oynatma işaretlemesi. İşaretlenmemiş karede kutu çizilmez |
| pts_index | Kare numarası ve PTS |
| review_ops | İz birleştirme geri alma yığını |

`frame_tracks` ve `pts_index` önerilen çekirdek listeye oynatma için eklendi. Orijinal kare ile işaretli kare ayrı kanıt türleridir: `raw_frame` ve `annotated_frame`.
