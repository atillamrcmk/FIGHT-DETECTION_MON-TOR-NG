# Ölçüm protokolü

## Ortak kurallar

- Model: `project/yolov8n-pose.pt`. SHA-256 koşu dosyasına yazılır.
- Ayar: `research/configs/baseline_fight_cpu.json`. Canlı varsayılanlar: imgsz 640, conf 0.25, IoU 0.45, letterbox 1280×720, uyarı 40, alarm 70.
- Isınma: 10 işlenen kare ortalamaya girmez.
- Model yükleme süresi `model_load_s` alanındadır. Kare gecikmesine eklenmez.
- `frame_stride` 1. Her kare okunur.
- Tekrar sayısı yapılandırmadaki `repeats`. Bu fazdaki koşular 1 tekrardır. Tekrarlar arası varyans yoktur.
- Ultralytics `sync` ölçüm sürecinde kapatılır. Kare gönderilmez.
- GPU bellek CUDA koşusunda `max_memory_allocated` ile okunur. CPU koşusunda durum `NOT_RUN`.

## Pose

Aşamalar, aynı kare üzerinde ayrı saat:

1. `VideoCapture.read` çözme
2. Canlı letterbox artı Ultralytics ön işlemesi
3. İleri geçiş
4. NMS ve nokta ölçekleme

Ortalama FPS, ölçülen kare sayısının toplam kare süresine bölümüdür. Çözme bu FPS değerinin içindedir. Çıkarım gecikmesi ayrıca yazılır.

CUDA cihazında ileri geçiş iki CUDA olayı ve eşitleme ile ölçülür. CPU'da `perf_counter` kullanılır.

## Hat

Aşamalar: okuma, letterbox, `PoseDetector.detect`, `CentroidTracker.update`, özellikler, `FightRiskEngine` ve doğrudan sinyal sayımı, bellek içi olay sözlüğü.

Arayüz çizimi yoktur. Disk logu yoktur. Klip sınıflandırıcı ağırlığı olmadığı için çağrılmadı. Skor 0, canlı hattaki kapalı modelle aynıdır. Doğrudan sinyal kuralları, model kapalıyken çalışan daldır.

`PoseDetector.detect` süresi pose benchmark'taki inference süresiyle toplanmaz. Biri paket süre, diğeri ayrılmış ileri geçiştir.

## Bu fazda alınan koşular

Video `Downloads\1.mp4`, 1920×1080, 145 kare, 30 FPS. Isınma sonrası 135 kare. Hata 0.

Pose `EXP-20261128T115931Z-1fd841c7`, CPU, deterministic uygulandı:

| Aşama | Ortalama ms |
|---|---|
| Çözme | 8,301 |
| Ön işlem | 7,698 |
| İleri geçiş | 35,637 |
| Son işlem | 1,290 |
| Toplam | 52,927 |

İleri geçiş medyan 35,535 ms, p95 39,284 ms, en küçük 30,185 ms, en büyük 40,929 ms. Toplam yol FPS 18,894. Model yükleme 0,410 s. RSS tepe örneklemesi 537.411.584 bayt. GPU bellek `NOT_RUN`.

Hat `EXP-20261128T115955Z-8c1dcc60`, CPU:

| Aşama | Ortalama ms |
|---|---|
| Okuma | 8,634 |
| Letterbox | 5,613 |
| PoseDetector.detect | 37,571 |
| Takip | 0,045 |
| Özellik | 2,308 |
| Risk | 0,023 |
| Olay sözlüğü | 0,002 |
| Toplam | 54,195 |

Toplam yol FPS 18,452. Model yükleme 0,140 s. RSS 529.760.256 bayt. GPU `NOT_RUN`. Arayüz dahil değil.

CUDA isteği `EXP-20261128T120017Z-9d8f3272`: durum `NOT_RUN`. Gecikme yok.

Faz 01'deki 33,77 ms ve 25,9 FPS, 1 ısınma karesi ve letterbox ile birlikte `predict` paketidir. Bu faz 10 kare ısınır, aşamaları ayırır ve toplam FPS'e çözmeyi katar. Sayılar aynı protokol değildir.

Doğruluk ölçülmedi.
