# Sistem mimarisi ve akış

## Bileşenler

```mermaid
flowchart LR
  V[Kaynak video<br/>MP4 AVI MKV<br/>salt okunur] --> R[video.py<br/>parçalı okuma<br/>zaman damgası]
  R --> M[models.py<br/>SlowFast, X3D-M veya VadCLIP<br/>pencere özelliği]
  M --> C[(chunks/*.npz<br/>job.json)]
  C --> S[models.py<br/>pencere skoru]
  S --> E[events.py<br/>zaman çizgisi<br/>aralık]
  E --> K[clips.py<br/>inceleme klibi]
  E --> O[events.json<br/>events.csv<br/>scores.csv]
  K --> U[review_ui.py<br/>insan kararı]
  O --> U
  U --> J[(review.jsonl)]
```

`job.py` bu adımları yönetir. `protocol.py` ve `metrics.py` yalnızca ölçüm içindir, operatör akışında çalışmaz. Canlı uygulama (`project/app`) bu modülü çağırmaz. Modül canlı uygulamadan yalnızca not denetimini (`text_guard`) kullanır.

## Bir işin akışı

```mermaid
flowchart TD
  A[analyze] --> B{Kaynak okunuyor ve<br/>kilitli küme değil mi}
  B -- hayır --> X[Hata, iş başlamaz]
  B -- evet --> C{İş klasörü var mı}
  C -- başka video veya ayar --> X
  C -- yarım iş --> D[Kaldığı pencereden başla]
  C -- yeni --> D2[İlk pencereden başla]
  D --> F[Pencere oku, özellik çıkar, parçayı diske yaz]
  D2 --> F
  F --> G{Durdurma isteği}
  G -- var --> P[PAUSED<br/>aynı komut sürdürür]
  G -- yok --> H{Video bitti mi}
  H -- hayır --> F
  H -- evet --> I[Skorla, yumuşat, aralıkları birleştir]
  I --> L[Klipleri üret, kaynak SHA-256 değerini yeniden denetle]
  L --> N[JSON ve CSV yaz]
  N --> Q[İnsan: ONAY, RET veya BELIRSIZ]
```

## Tasarım kararları

- Bellekte yalnızca geçerli pencere ve birkaç hazır yığın durur. Kayıt uzunluğu belleği artırmaz.
- Zaman, kare sayısından değil dosyadaki zaman damgasından okunur. Kayıttaki boşluk olayı kaydırmaz, `not_analyzed` alanında listelenir.
- Özellik çıkarma ile skorlama ayrıdır. Eşik değişince video yeniden taranmaz.
- Parçalar geçici adla yazılıp yeniden adlandırılır. Yarıda kesilen iş, kesintisiz işle aynı aralıkları verir. GPU yığın sınırları değiştiği için özelliklerde en çok 0,002 yuvarlama farkı görüldü.
- Hareketli alan görünümü kare farkından bulunur. Yüz, beden kimliği veya kişi takibi kullanılmaz.
- Ağırlıklar `weights_only` ile yüklenir. Modül ağ bağlantısı açmaz.
- Olay kimliği zaman aralığından türetilir. Ayar değişince eski insan kararı yeni aralığa taşınmaz.
