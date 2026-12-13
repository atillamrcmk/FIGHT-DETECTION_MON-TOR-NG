# Zamansal lokalizasyon

Ölçülen zamansal başarı yoktur.

UBI-Fights indirilemedi. Surveillance Fight etiketleri video düzeyindedir. `annotation_type` değeri `video_label_only`. Aralık başlangıcı ve bitişi yoktur. Video etiketinden sahte zaman etiketi üretilmedi. Model skorundan aralık üretilmedi.

`research/experiments/exp021_temporal/interval_eval.py` CONFIRMED ve MANUAL aralık yoksa skor vermez. Durum değişmedi: confirmed 0, human_labeling_complete false.

İnsan aracı `research/scripts/annotate_intervals.py` video oynatır, kare adımı atar, başlangıç ve bitiş işaretler, belirsiz etiketi listeler. Kısayollar: sol ve sağ kare, boşluk oynat, `[` başlangıç, `]` bitiş, Ctrl+S kayıt. Kayıt her zaman PENDING ve MANUAL yazar. Revizyon, aynı kimlik yeniden kaydedilince artar. Model tahmini ekranda yoktur. CONFIRMED işareti bu araçtan verilmez.

İnceleme kartı `research/experiments/phase29/review_cards.py` 300 Surveillance Fight klibi için kart yazdı: `research/results/EXP-029-REVIEW/surveillance_cards.jsonl`. Her kartta önerilen aralık null, inceleme PENDING, model skoru gizli, kamera senkronu UNVERIFIED, kimlik eşlemesi false. Kart bir zaman etiketi değildir.

Aşağıdaki metrikler hesaplanmadı: temporal IoU, olay düzeyi kesinlik, hatırlama, F1, temporal mAP, başlangıç hatası, bitiş hatası, yanlış alarm süresi, kaçırılan olay süresi, saat başına yanlış alarm.
