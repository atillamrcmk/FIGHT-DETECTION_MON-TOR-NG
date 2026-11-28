# Takip analizi

Denetim tarihi: 28 Kasım 2026. IDF1, HOTA ve kimlik değişimi ölçülmedi. Etiketli takip videosu yoktur.

## Algoritma

Sınıf: `CentroidTracker` (`app/tracking/tracker.py`).

Her karede mevcut izlerin `age` ve `time_since_update` değerleri artar. Tespit merkezleri ile iz merkezleri arasındaki Öklid mesafe açgözlü eşlenir. Mesafe `max_distance_px` üstündeyse eşleşme durur. Varsayılan `TrackingConfig`: 80 px, `max_age_frames=30`, `min_hits=2`.

Eşleşen iz kutu, güven ve noktaları günceller. `hits` artar, `time_since_update` sıfırlanır. Merkez geçmişi en fazla 200 örnek tutar.

Eşleşmeyen tespit yeni `track_id` alır. Sayaç 1’den başlar ve artar. Silinen numara yeniden verilmez. Bu numara kamera oturumunun içindedir. İsim, yüz veya olaylar arası profil yoktur.

`time_since_update > max_age_frames` olan iz silinir. Kayıp karelerde konum öngörülmez. Son kutu yerinde kalır.

## Canlı hat ile olay hattının farkı

`CentroidTracker.update` dönüşü `list(self.tracks.values())` olur. `min_hits` alana yazılır ve dönüşte kullanılmaz. `time_since_update > 0` olan iz de döner.

`Pipeline.run` bu listeyi hareket, etkileşim ve kişi sayısına sokar. Kayıp iz 30 kare boyunca son kutu olarak sahnede kalabilir. Geçmişe yeni merkez eklenmediği için hareket donar. Kümeleme bu donmuş noktayı hâlâ sayar.

Olay adaptörü `CentroidTrackerAdapter` yalnızca `time_since_update == 0` ve `hits >= min_hits` örneklerini verir. Kayıp aralıkta kutu taşımaz. `create_tracker("bytetrack")` ve `create_tracker("botsort")` `TrackerUnavailable` yükseltir.

## Kamera izolasyonu

Canlı `Pipeline` tek `CentroidTracker` tutar. Kaynak değişince yeni süreç yeni izleyici açar. Aynı anda iki canlı kamera yoktur.

Olay işi her `VideoSource` için ayrı adaptör kurar. Yerel `TRACK-n` ile olay etiketi `P-00N` ayrıdır. Etiket olay içinde kalır. Kameralar arası birleştirme yalnızca `TrackReviewService.merge` ile ve operatör seçimiyle olur. Otomatik yeniden kimlik yoktur.

## Güvenilirliğin düştüğü durumlar

Bunlar kodun davranışından çıkar. Ölçülmüş hata oranı değildir.

- İki merkez 80 px içinde yer değiştirirse açgözlü eşleşme kimliği çaprazlayabilir. Maliyet matrisi Hungarian değildir. Sıra, küçük mesafeyi önce alır.
- Kutu kaybında kimlik 30 kare sonra yeni numarayla doğar. Canlı skorda ara kareler hayalet kutu olarak kalır.
- Eşik pikseldir. `resize_to=(1280, 720)` sonrası 80 px, 1920×1080 kaynakta aynı fiziksel mesafe değildir. Gövde boyuna bölünmez.
- Kalabalıkta birçok çift 80 px altına inerse kimlik karışır. Derinlik veya görünüm özelliği yoktur.
- Bir kişi diğerinin önüne geçip tespiti keserse iz yaşlanır. Tekrar görünce ya eski numaraya ya da yeni numaraya bağlanır. Bu seçim yalnızca merkeze bağlıdır.
- Düşük `conf` tespitleri YOLO eşiği 0,25’i geçtiyse iz olur. Noktaların eksik olması izlemeyi durdurmaz.
- `min_hits=2` canlı listede etkisizdir. Tek karelik yanlış tespit hemen özelliğe girer.

Olay hattı hayalet kutuyu keser ve boşluğu `MISSING_OBSERVATION` yapabilir. Bu, kimlik hatasını ölçmez. Yalnızca örneksiz aralığı işaretler.
