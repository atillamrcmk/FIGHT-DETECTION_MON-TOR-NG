# Literatür incelemesi

Sayılar, bu oturumda açılan birincil metinlerden aktarıldı. Metinde bulunmayan hücre `LITERATURE_BENCHMARK.csv` içinde boş bırakıldı. Yüzde olarak basılan Sernani ortalamaları 100'e bölünerek ondalık biçime getirildi.

## Sernani ve diğerleri, 2021

DOI: 10.1109/ACCESS.2021.3131315. Yazarlar: Paolo Sernani, Nicola Falcionelli, Selene Tomassini, Paolo Contardo, Aldo Franco Dragoni.

Değerlendirme birimi videonun tamamı değil, 16 karelik parçadır. Metin her katta 2829 eğitim ve 708 test parçası kullanıldığını, toplam parça sayısının 3537 olduğunu yazar. Uçtan uca ağlarda eğitim parçasının yüzde 12,5'i doğrulama için ayrılır. Beş katın hepsi stratified shuffle split kullanır.

Table 11, beş katın ortalamasını ve popülasyon standart sapmasını verir:

- C3D + SVM: duyarlılık 0,9706 ± 0,0080, özgüllük 0,9414 ± 0,0151, doğruluk 0,9610 ± 0,0071, F1 0,9710 ± 0,0053, ROC-AUC 0,9930 ± 0,0023.
- C3D + FC: duyarlılık 0,9782 ± 0,0069, özgüllük 0,9112 ± 0,0203, doğruluk 0,9562 ± 0,0042, F1 0,9678 ± 0,0030, ROC-AUC 0,9894 ± 0,0031.
- ConvLSTM: duyarlılık 0,9828 ± 0,0073, özgüllük 0,9483 ± 0,0337, doğruluk 0,9715 ± 0,0102, F1 0,9789 ± 0,0074, ROC-AUC 0,9967 ± 0,0019.

Yazarlar ConvLSTM'in sıfırdan eğitildiğini ve doğrulama ile erken durdurmaya rağmen aşırı öğrenme riski taşıdığını yazar. C3D + SVM, duyarlılık ile özgüllük arasındaki farkı en küçük modeldir.

Bu skorlar video düzeyindeki ve olay grubunu bir arada tutan protokolle aynı iddia değildir.

## Becerra-Suarez ve diğerleri, 2026

DOI: 10.3389/fcomp.2026.1934449. Frontiers kaydındaki yazarlar: Fray L. Becerra-Suarez, Karem Menacho Navarrete, Mónica Díaz, Franccesca A. Recharte-Trucios, Felix R. Landeo-Castillo, Lloy Pinedo.

AIRTLab satırları Table 7'dedir. Modeller her veri kümesinde ayrı eğitilmiştir. Üç tohum (42, 123, 2026) aynı bölüm üzerinde çalışır. Yazarlar, raporlanan değişkenliğin bölüm değişkenliği değil eğitim gürültüsü olduğunu sınırlılık olarak yazar. Metin video düzeyinde bölüm kullandığını söyler. Aynı olayın iki kamerasının ayrılmadığı bu metinde belirtilmez.

4 kare, kendi doğrulama sonuçlarına göre seçilmiştir. AIRTLab Table 7:

- EfficientNet-B0 + mean pooling: doğruluk 0,8952 ± 0,0082, F1 0,9215 ± 0,0043, MCC 0,7664 ± 0,0210, PR-AUC 0,9746 ± 0,0043.
- EfficientNet-B0 + GRU: doğruluk 0,8762 ± 0,0360, F1 0,9059 ± 0,0299, MCC 0,7270 ± 0,0733, PR-AUC 0,9616 ± 0,0156.
- CNN-Transformer: doğruluk 0,8857 ± 0,0143, F1 0,9133 ± 0,0135, MCC 0,7493 ± 0,0299, PR-AUC 0,9684 ± 0,0119.

4 karelik ileri geçiş süreleri, çözümleme ve ön işlem hariç, mean pooling için 9,16 ± 0,96 ms, GRU için 10,10 ± 1,10 ms, Transformer için 9,57 ± 1,25 ms olarak yazılmıştır. Parametre sayıları 4,34, 4,73 ve 5,39 milyondur. Donanım adı çıkarılan metinde yoktu.

RLVS üzerinde eğitilip AIRTLab'e uyarlamasız aktarılan CNN-Transformer, Table 8'de doğruluk 0,6533 ± 0,0092 ve MCC 0,0505 ± 0,0396 verir. Yüksek doğruluk burada dengeli başarı değildir. Bu sayı bizim ölçümümüz değildir.

Kaynak kod bağlantısı çıkarılan makale metninde yoktu.

## CAMIL, 2026

DOI: 10.1016/j.compeleceng.2026.111256. Yazarlar: Shobha Kumari ve Vijay Kumar. Computers & Electrical Engineering, 2026-05-24.

Bu oturumda açılan DOI sayfası AIRTLab doğruluğu içermiyordu. Görev metnindeki yüzde 84 bu tabloya yazılmadı.

## Üstek ve diğerleri, 2023

Okunan metin arXiv:2308.16325, DOI 10.48550/arXiv.2308.16325. Yazarlar: İrem Üstek, Jay Desai, Iván López Torrecillas, Sofiane Abadou, Jinjie Wang, Quentin Fever, Sandhya Rani Kasthuri, Yang Xing, Weisi Guo, Antonios Tsourdos. Konferans kaydı DOI 10.1109/SWC57546.2023.10448548 bu oturumda satır satır okunmadı.

AIRTLab videoları Neutral, Aggressive ve Victim olarak yeniden etiketlenir. Seçilen model 1 saniyelik kişi dizilerinde CNN-BiLSTM'dir. Table I eğitim boyutu (8048, 10, 24), eğitim doğruluğu 0,813, test doğruluğu 0,798. Table II sınıf F1 değerleri Neutral 0,89, Aggressive 0,60, Victim 0,36. Destek toplamı 2046 dizidir. Bu, ikili video doğruluğu değildir. Kod adresi makalede https://github.com/Asami-1/GDP olarak verilir. Depo bu oturumda çalıştırılmadı.

## Bizim kilitli test

Dondurulmuş histogram gradyan artırma modelinin video düzeyinde, olay grubu korunarak ölçülen test dengeli doğruluğu 0,746377'dir. Bu sayı yukarıdaki parça, video veya kişi dizisi skorlarının yerine konamaz.
