# Zamansal araştırma

Zamansal doğruluk üretilmedi. CONFIRMED insan aralığı 0. `human_labeling_complete` yanlıştır. Model tahmininden aralık uydurulmadı.

## Veri

UBI-Fights kare düzeyinde etiket iddia eder. Konak çözülmediği için indirilmedi ve değerlendirilmedi. VID video etiketidir. Makale zaman aralığı vermez. Surveillance Fight video etiketidir ve bu fazda zaman etiketine çevrilmedi. AIRTLab kilitli testi açılmadı.

## Araç

`research/scripts/annotate_intervals.py` model skorunu göstermez. Sol ve sağ ok kare adımı, boşluk oynatma, köşeli ayraç başlangıç ve bitiş, Ctrl+S kayıt. Odak giriş kutusundayken kısayol yok sayılır. Her kayıt `review_status` alanını PENDING yapar ve `next_revision()` ile revizyonu artırır. Araç CONFIRMED etiket üretmez.

Kuyruk `research/phase_11/LABELING_QUEUE.md` dosyasındadır. Eski doğrulama hatalarından gelir. Surveillance Fight veya kilitli test hatalarından yeni kuyruk yazılmadı. Kuyruk tamamlandı diye işaretlenmedi.

FAZ 29 inceleme kartları `research/results/EXP-029-REVIEW/surveillance_cards.jsonl` içindedir. `suggested_interval_ms` boştur. `human_review_status` PENDING'dir. `model_score_hidden` doğrudur. `identity_matching` yanlıştır. Bu kartlar zaman etiketi değildir.

## Yöntemler

Kayan pencere, zamansal havuzlama, zamansal CNN, değişim noktası, yumuşatma ve histerezis bu fazda referans aralığa karşı skorlanmadı. Referans aralık olmadan IoU veya mAP yazılmaz.

Olay aralığı, yazılırsa kaynak videonun `sample_id` ve `incident_group_id` alanlarına bağlanır. Sistem kişi kimliği, suçluluk, niyet veya disiplin sorumluluğu üretmez.
