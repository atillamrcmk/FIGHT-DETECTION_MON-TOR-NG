# EXP-011 — yayımlanmış taban çizgisinin yeniden çalıştırılması

Durum: blocked. C3D + SVM, C3D + FC ve ConvLSTM bu ortamda eğitilmedi.

## Neden

Sernani deposu TensorFlow ve Keras dönemine aittir. C3D aktarımı ayrıca Sports-1M ağırlığı ister. Araştırma ortamı CUDA üzerinde torch 2.14.1 taşır. TensorFlow'u bu ortama kurmak mevcut torch, torchvision ve ultralytics kurulumunu bozma riski taşır. Ayrı bir ortam açıp 3537 parçayı yeniden üretmek bu oturumun bellek ve süre sınırını aşar. Kurulum yapılmadı.

## Protokol farkı, koddan

Notebook her iki kamerayı tek havuza koyar ve parçalar üzerinde `StratifiedShuffleSplit` kullanır. Grup anahtarı yoktur. Her kat 2829 parçaya karşı 708 parçadır. Bizim protokol 210, 70 ve 70 videodur. Olay grubu bölünmez. Birim videodur. Bu iki sayının eşitlenmesi beklenmez.

Table 11 ortalamaları literatür tablosuna, okunan metinden, kendi birimleriyle yazıldı. Yeniden üretim yapılmadığı için o ortalamaların yanına kendi ölçümümüz konmadı.

ConvLSTM'in 0,9715 doğruluğu ve 0,9789 F1 değeri bu depoda tekrar elde edilmiş bir sonuç değildir.
