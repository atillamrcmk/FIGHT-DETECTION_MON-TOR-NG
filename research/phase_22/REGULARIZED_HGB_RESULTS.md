# EXP-007 — düzenlileştirilmiş histogram gradyan artırma

Dondurulmuş dosya `research/results/EXP-003-CLASSICAL/hist_gradient_boosting.joblib` okundu, üzerine yazılmadı. Yeni dosya `research/results/EXP-007-REGULARIZED-HGB/hist_gradient_boosting_regularized.joblib`.

Test kümesi kullanılmadı. Erken durdurma kapalıdır. Sklearn'in `validation_fraction` yolu grup bütünlüğünü korumadığı için açılmadı. İç kat 3, dış kat 5, ikisi de `GroupKFold`.

## Izgara

`max_leaf_nodes` 15 veya 31, `min_samples_leaf` 20 veya 50, `learning_rate` 0,05, 0,08 veya 0,1, `l2_regularization` 0, 1 veya 10, `max_depth` 3 veya sınırsız, `max_iter` 80. Dondurulmuş hiperparametre de aday olarak eklendi. Eğitim kümesinin tamamındaki üç katlı grup ortalaması birincil metrik oldu.

Seçilen ayar: `learning_rate` 0,05, `max_iter` 80, `max_leaf_nodes` 15, `max_depth` sınırsız, `min_samples_leaf` 20, `l2_regularization` 1. Eğitim GroupKFold dengeli doğruluğu 0,780495. Aynı skoru `max_leaf_nodes` 31 de verdi. Eşitlikte ızgara sırası 15 yaprak düğümü öne aldı. İkinci bir metrik tie-break olarak kullanılmadı.

## İç içe dış kat

Her dış kat, kendi eğitim grupları üzerinde ızgarayı yeniden seçti.

| Dış kat | Dengeli doğruluk | Seçilen ayarın özeti |
| --- | --- | --- |
| 1 | 0,839286 | derinlik 3, L2 0 |
| 2 | 0,803571 | L2 1, 15 yaprak |
| 3 | 0,785714 | dondurulmuş hiperparametre |
| 4 | 0,678571 | L2 1, 15 yaprak |
| 5 | 0,704327 | öğrenme hızı 0,1, L2 1 |

Dış ortalama 0,762294. Katlar 0,679 ile 0,839 arasındadır. Küçük ve ilişkili örneklemde bu yayılım beklenen bir belirsizliktir. Dış ortalama, dondurulmuş ayarın grup ortalaması 0,726580 ile aynı işlemin sonucu değildir: biri seçim işleminin dış tahminidir, diğeri sabit ayarın kat ortalamasıdır.

## Doğrulama, bir kez

Seçilen ayar 210 videonun tamamında eğitildi ve 70 doğrulama videosunda bir kez skorlandı.

| | Eğitim, örnek içi | Doğrulama |
| --- | --- | --- |
| Dengeli doğruluk | 0,960447 | 0,786232 |
| F1 | 0,962687 | 0,809524 |
| MCC | 0,900116 | 0,545464 |
| Duyarlılık | 0,934783 | 0,739130 |
| Özgüllük | 0,986111 | 0,833333 |
| ROC-AUC | 0,994767 | 0,857790 |
| PR-AUC | 0,997277 | 0,895550 |

Dondurulmuş modelin örnek içi eğitim dengeli doğruluğu 1,000 ve doğrulama dengeli doğruluğu 0,798913'tür. Düzenlileştirme ezberi 1,000'den 0,960'a indirdi. Doğrulama dengeli doğruluğu 0,012681 puan geridedir.

Aynı 35 doğrulama grubunda, düzenlileştirilmiş model eksi dondurulmuş model için 1000 tekrarlı eşli grup bootstrap ortalaması -0,014218'dir. Yüzde 95 aralığı -0,079167 ile 0,063034 arasındadır ve sıfırı içerir. Tohum 42. Bu aralık test kümesine ait değildir.

Düzenlileştirilmiş model dondurulmuş modelin yerine konmadı ve test kümesinde skorlanmadı. Süre 83,1 saniyeydi.
