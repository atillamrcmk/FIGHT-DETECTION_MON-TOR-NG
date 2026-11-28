# Hata analizi

Yanlış pozitif 29. Yanlış negatif 74. Listeler `false_positives.csv` ve `false_negatives.csv` içindedir. Görüntü izlenmeden bir karedeki eylemin nedeni iddia edilmez.

Yanlış pozitiflerin maksimum risk ortalaması 70.000. Yanlış negatiflerin maksimum risk ortalaması 36.201.

Yanlış pozitiflerde gözlem oranı 0 olan video 0. Yanlış negatiflerde 0.

Olası teknik hipotezler, neden olarak kilitlenmeden:

- Şiddetsiz hızlı hareketler, canlı hattın hareket ve ajitasyon skorunu alarm eşiğine taşıyabilir. AIRTLab bu hareketleri bilerek içerir.
- Kişi tespiti azsa etkileşim kuralı iki iz gerektirir ve skor düşük kalabilir.
- Duvar saati beklemesi alarm sayısını birleştirir. Video etiketi ilk tetiğe bağlı olduğu için bu birleşme etiketi değiştirmez.
- Video etiketi karelerin hepsinin şiddet olduğu anlamına gelmez. Kısa bir alarm bütün videoyu VIOLENT sayar.
