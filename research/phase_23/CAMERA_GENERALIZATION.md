# EXP-019 — Kamera genellemesi

Kamera kimliği özellik değildir. Aynı olayın iki kamerası seçim ve onay arasında ayrılmaz. Aktarımda paylaşılan grup sayısı 0'dır. Eğitim bir kameranın 84 seçim videosu, değerlendirme diğer kameranın 21 onay videosudur. Biyometrik eşleştirme yok. Skorlar sahne düzeyindedir.

İlk dosya 8 kare ortalama RGB kullanır. Seçilen aday 16 kare mean_std olduğu için aynı protokol bu başlıkla yeniden ölçüldü. Onay grupları EXP-013'te açılmıştı. Bu, yeni bir holdout değildir.

## Seçilen RGB başlığı, onay

| Kamera | Video | BA | F1 | MCC | Özgüllük | Grup bootstrap ortalama | %95 aralık |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| CAM-01 | 21 | 0,892857 | 0,928571 | 0,785714 | 0,857143 | 0,892868 | 0,714286 – 1,000000 |
| CAM-02 | 21 | 0,821429 | 0,896552 | 0,670820 | 0,714286 | 0,820079 | 0,607143 – 1,000000 |

21 çiftte ortalama mutlak skor farkı 0,132137.

## Görülmemiş olay, diğer kamera

| Eğitim | Değerlendirme | RGB BA | RGB özgüllük | RGB MCC | Poz BA |
| --- | --- | ---: | ---: | ---: | ---: |
| CAM-01 | CAM-02 | 0,642857 | 0,285714 | 0,458831 | 0,750000 |
| CAM-02 | CAM-01 | 0,928571 | 0,857143 | 0,894427 | 0,571429 |

CAM-01'de eğitilen RGB, CAM-02'de özgüllüğü 0,285714'e düşer: TP 14, FP 5, TN 2, FN 0. Ters yönde RGB BA 0,928571'tir: TP 14, FP 1, TN 6, FN 0. Aralıklar 21 grupta geniştir. Tek bir yön, kamera kararlılığı göstermez.

8 kare ortalama için aynı aktarım yönleri BA 0,642857 ve 0,785714'tür. Poz karar uyumu ve 8 kare RGB karar uyumu, 21 çiftte 0,857143'tür. Ortalama mutlak skor farkı poz için 0,142155, 8 kare RGB için 0,147253.

Eski doğrulamadaki dondurulmuş HGB kamera farkı bu protokolün sayısı değildir. O ölçüm CAM-01 0,726449 ve CAM-02 0,871377 idi ve daha önce görülen doğrulama kümesindedir.
