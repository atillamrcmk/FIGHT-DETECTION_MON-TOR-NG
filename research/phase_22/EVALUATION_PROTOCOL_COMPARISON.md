# Değerlendirme protokolleri

Üç protokol aynı iddiayı ölçmez.

| Protokol | Birim | Bölüm | Pozitif sınıf | Bu oturumdaki kaynak |
| --- | --- | --- | --- | --- |
| Sernani 2021 | 16 karelik parça | 5 kez stratified shuffle, grup anahtarı yok | violent parça | Makale Table 11 ve yayımlanan notebook |
| Becerra-Suarez 2026, Table 7 | video | video düzeyinde, sabit bölüm, 3 eğitim tohumu | violent video | Makale metni |
| Üstek 2023 | 1 saniyelik kişi dizisi | olay grubu tarif edilmedi | Neutral, Aggressive, Victim | arXiv Table I ve II |
| Bu depo, kilitli test | video | tohum 42, 105/35/35 olay grubu, iki kamera birlikte | VIOLENT | `research/results/FINAL-TEST` |

Sernani doğruluğu 0,9715, bir videonun yüzde 97 olasılıkla doğru sınıflandığı anlamına gelmez. Aynı videonun art arda parçaları eğitim ve testte ayrı durabilir. Becerra-Suarez doğruluğu 0,8952 video düzeyindedir, fakat çıkarılan metin AIRTLab üzerinde kameraların aynı olayda tutulduğunu söylemez ve standart sapma üç tohumdan gelir. Üstek doğruluğu 0,798 üç sınıflı dizi doğruluğudur. Aggressive sınıfının F1 değeri 0,60'tır.

Bizim kilitli test 70 video ve 35 olay grubu üzerinde bir kez çalıştı. Birincil metrik dengeli doğruluktur. Dondurulmuş modelde bu değer 0,746377, F1 0,826087, MCC 0,492754, ROC-AUC 0,798007 ve PR-AUC 0,891486'dır. Eğitim kümesindeki GroupKFold dengeli doğruluk ortalaması 0,726580'dir.

Bu satırlar arasında "daha yüksek yüzde" bilimsel üstünlük kanıtı olarak kullanılmadı.
