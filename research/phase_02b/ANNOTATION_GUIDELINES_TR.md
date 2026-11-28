# Etiketleme kılavuzu

Video etiketi ile zaman aralığı ayrıdır. `VIOLENT` bir videonun tamamı şiddet demek değildir. Aralıklar insan tarafından yazılır. Model çıktısı referans etiket yapılamaz. Araç model tahmini göstermez.

Aralık etiketleri:

- NORMAL_INTERVAL
- VIOLENT_INTERVAL
- UNCERTAIN_INTERVAL
- UNOBSERVABLE_INTERVAL

Yeni kayıt `review_status=PENDING` olur. Doğrulanmadan CONFIRMED yazılmaz. `annotation_source=MANUAL`. Kimlik, sorumluluk veya suç etiketi yoktur.

Zamanlar milisaniyedir. İkisi de doluysa bitiş başlangıçtan küçük olamaz. Biri boşsa kayıt durur, aralık henüz tamamlanmamıştır.

Araç:

```text
.\.venv-research\Scripts\python.exe research\scripts\annotate_intervals.py
```

Video seçilir, oynatılır, durdurulur, kare kare gidilir, başlangıç ve bitiş işaretlenir, etiket seçilir, kaydedilir. Listeden yükleyip aynı numarayla düzeltmek güncellemedir. Kayıt yeri `research/datasets/annotations/intervals.jsonl`.

Şu an zamansal etiket tamamlanma oranı 0. Manifest `video_label_only` durumundadır.
