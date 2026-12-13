# Dayanıklılık

Bu fazda yeni bir bozulma eğitimi veya yeni bir bozulma skoru yoktur. FAZ 23 onay kümesi ölçümü değişmeden durur. O küme 21 grup ve 42 videodur. Temiz yeniden gömme dengeli doğruluk 0,857143.

| Bozulma | Dengeli doğruluk | Temiz skora göre |
| --- | ---: | ---: |
| Parlaklık ×0,4 | 0,803571 | −0,053571 |
| Kontrast 0,6 | 0,714286 | −0,142857 |
| JPEG kalite 20 | 0,785714 | −0,071429 |
| Gauss bulanıklığı 11 | 0,821429 | −0,035714 |
| Hareket bulanıklığı 15 piksel | 0,785714 | −0,071429 |
| Gürültü σ15 | 0,875000 | +0,017857, bir video, iyileşme sayılmadı |
| 320×180 sonra geri | 0,821429 | −0,035714 |
| Merkez kapanması %50 | 0,553571 | −0,303571 |
| 8 kare bırakma | 0,875000 | Eğitim 16 kareydi. İyileşme sayılmadı |
| 4 kare bırakma | 0,910714 | Eğitim 16 kareydi. İyileşme sayılmadı |

Merkez kapanması en büyük düşüştür. Hatırlama 0,107143, özgüllük 1,0. ROC 0,908163 kalır. Bu, eşiğin kapanmış görüntüde şiddeti kaçırdığı anlamına gelir. Yeni bir artırma yöntemi bu fazda seçilmedi. Onay kümesi daha önce görüldüğü için kapanma artırımı oradan tasarlanmadı.

Kamera aktarımı da FAZ 23 ölçümüdür. CAM-01 ile eğitip CAM-02 üzerinde EfficientNet dengeli doğruluk 0,642857. Bu, Surveillance Fight sıfır-atışından farklı bir bölünmedir. İkisi birleştirilerek tek bir dayanıklılık skoru üretilmedi.

Surveillance Fight sıfır-atışının kendisi bir alan kayması ölçümüdür. Geliştirme onayı ile harici skor arasındaki düşüş `EXECUTIVE_SUMMARY_TR.md` içindedir. Bu düşüş, kapanma deneyinin yerine geçmez.
