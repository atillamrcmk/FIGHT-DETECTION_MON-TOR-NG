# Takip ve inceleme

Kamera başına ayrı `CentroidTracker` oturumu çalışır. Adaptör yalnızca `time_since_update == 0` ve `hits >= min_hits` olan kutuları örnek kabul eder. Kayıp karelerde son kutu ileri taşınmaz.

`create_tracker("bytetrack")` ve `create_tracker("botsort")` `TrackerUnavailable` yükseltir. Arayüzde seçenek olarak gösterilmezler. Ultralytics takipçileri ham `Results` nesnesine bağlıdır. Bu sürümde normalize edilmiş tespitlere bağlanmadılar.

Yerel iz numarası `TRACK-n` ile olay etiketi `P-00N` ayrıdır. Etiket yalnızca o olayın içindedir. Yeni olayda `P-001` yeniden başlar ve önceki olaydaki kişiye bağlanmaz.

Farklı kameralar otomatik birleştirilmez. Operatör iki veya daha fazla izi seçer. Grup notu bunun kimlik tespiti olmadığını söyler. Son birleştirme veya ayırma geri alınır.

Yüksek kutu örtüşmesi gözleme "kimlik belirsiz" sınırı olarak yazılır. İz kimliği bu yüzden sessizce değiştirilmez.

Görüntü kenarında kesilen veya uzun süre görülmeyen aralık `MISSING_OBSERVATION` olur. Açıklama, o aralık için hareket üretilmediğini söyler.
