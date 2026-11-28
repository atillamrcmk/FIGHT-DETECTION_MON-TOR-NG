# Faz 20 özeti

Denetimde grup kesişimi ve test önbelleği bulunmadı. Dondurulmuş model, yayımlanan doğrulama metriklerini yeniden üretti. Test bir kez açıldı. Model dosyası değişmedi.

Eğitim içi GroupKFold balanced accuracy ortalaması 0.726580’dir. Doğrulama F1 0.857143, balanced accuracy 0.798913, MCC 0.592220, ROC-AUC 0.865036. Bu sayılar test sonucu değildir.

Test, 70 video ve 35 grup. Başarısız analiz 0. Boru hattı ortalama FPS 28.75.

| Yöntem | F1 | Balanced accuracy | Precision | Recall | MCC | ROC-AUC | PR-AUC |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | 0.641975 | 0.595109 | 0.742857 | 0.565217 | 0.180579 | 0.627264 | 0.899001 |
| Hist gradient boosting | 0.826087 | 0.746377 | 0.826087 | 0.826087 | 0.492754 | 0.798007 | 0.891486 |
| Çoğunluk | 0.793103 | 0.500000 | 0.657143 | 1.000000 |  |  |  |

Adayın test F1 değeri çoğunluk F1 değerinin üstündedir. Balanced accuracy ve MCC de çoğunluğun 0.500 ve tanımsız değerlerinden yüksektir. Başarı yalnız F1 ile okunmaz.

Baseline’a göre balanced accuracy farkının %95 grup aralığı 0.017315 – 0.303586. F1 farkının aralığı 0.062371 – 0.328233. PR-AUC farkının aralığı -0.086557 – 0.068070.

Eğitim videolarına yeniden bakıldığında model bütün örnekleri ayırmıştır: F1 ve balanced accuracy 1.000. Bu örnek içi sonuçtur.

Doğrulama balanced accuracy 0.799’dan testteki 0.746377 değerine inmiştir. Test PR-AUC, baseline PR-AUC değerinin altındadır. Bu düşüşler gizlenmez.

Ayrıntı `FINAL_TEST_RESULTS.md` ve `STATISTICAL_COMPARISON.md` dosyalarındadır. Bu sonuç AIRTLab video sınıflandırmasıdır. Cezaevi doğrulaması veya üretim onayı değildir.
