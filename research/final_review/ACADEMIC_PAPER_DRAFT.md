# Hybrid Spatiotemporal Video Analysis for Uncertainty-Aware Incident Review

Türkçe başlık: Belirsizlik Farkındalıklı Olay İncelemesi için Hibrit Uzamsal-Zamansal Video Analizi

Bu metin tamamlanmış makale değildir. Test kümesi sonucu yoktur. Yazılmayan deney uydurulmamıştır.

## 1. Abstract

AIRTLab kliplerinde dondurulmuş bir kural tabanlı kavga alarmı ölçüldü. Doğrulama balanced accuracy 0.646, F1 0.622, precision 0.821, recall 0.500, MCC 0.283. Aynı özellik özetleriyle eğitilen hist gradient boosting doğrulama balanced accuracy 0.799 verdi ve seçilen aday oldu. GRU, zamansal CNN ve küçük RGB CNN bu metriği geçmedi. Eşit ağırlıklı birleştirme, eşiği aşan modeller tek modele üstün gelmediği için seçilmedi. Zamansal lokalizasyon doğruluğu ölçülmedi.

## 2. Introduction

Amaç, video düzeyinde şiddet benzeri davranış ile normal hareketi ayırmaktır. Sistem kişilerin suçunu, niyetini veya disiplin sorumluluğunu atamaz. Çalışma izinli araştırma kümesiyle sınırlıdır.

## 3. Related Work

Doğrulanan kaynaklar `research/phase_16/LITERATURE.md` ve `REFERENCES.bib` içindedir. Doğrulanamayan ürün adları yöntem veya başarı oranı olarak yazılmadı. Başka makalelerin başarı oranları bu sistemin başarısı değildir.

## 4. Research Questions

Video düzeyinde etiketle kural tabanlı alarm, klasik modeller ve kısa diziler birbirinden ayrılıyor mu? Birleştirme tek modelden iyi mi? Bu soruların yanıtı yalnızca doğrulama kümesindedir.

## 5. Materials and Methods

Canlı hat YOLOv8n-pose, 17 nokta, centroid tracking ve FightRiskEngine kullanır. Eşikler 40 ve 70’tir. Alarm kararı, taze durumda en az bir ALARM olayıdır. Araştırma modelleri bu kararı değiştirmez. Klasik modeller video başına bileşenlerin en büyük ve ortalama değerlerini kullanır. Ölçek ve model eğitimi eğitim kümesine sığar. GRU ve TCN en yüksek tespit güvenindeki kişinin normalize eklem dizisini kullanır. Eksik eklemler sıfırlanır, güven kanalı saklanır. RGB model 8 örnek kareyi 160×90 çözünürlükte sıfırdan işler.

## 6. Dataset and Evaluation Protocol

AIRTLab, Bianculli ve diğerleri, doi:10.1016/j.dib.2020.106587. Yerel dondurulmuş ayrım tohum 42 ile 105/35/35 gruptur. İki kamera aynı gruptadır. Pozitif sınıf VIOLENT. Test kapalıdır. Doğrulama balanced accuracy seçim metriğidir.

## 7. Baseline System

Doğrulama: accuracy 0.600, balanced accuracy 0.646, precision 0.821, recall 0.500, specificity 0.792, F1 0.622, MCC 0.283, ROC-AUC 0.667, PR-AUC 0.902. Grup bootstrap balanced accuracy aralığı 0.518–0.772. F1 aralığı 0.452–0.765. Çoğunluk F1 değeri 0.793 recall 1 nedeniyle yüksektir.

## 8. Proposed Methods

Önerilen aday, video özeti özellikler üzerinde hist gradient boosting modelidir. GRU, TCN ve RGB araştırıldı ve seçilmedi. Hibrit ortalama, protokol gereği seçilmedi. Kayıt: `hist_gradient_boosting`.

## 9. Experimental Results

Seçilen doğrulama F1 0.857, precision 0.867, recall 0.848, balanced accuracy 0.799, MCC 0.592, ROC-AUC 0.865, PR-AUC 0.912. GroupKFold ortalaması 0.727. GRU balanced accuracy 0.599. TCN 0.613. RGB 0.500. Eşiği aşan üç klasik modelin eşit ortalaması 0.787. Bütün üyelerin tanı ortalaması 0.809. İkinci sayı daha yüksektir ve seçilmemiştir. Kural, sonuçtan önce zayıf modelleri dışarıda bırakmıştır.

## 10. Ablation Study

Ayrıntı `ABLATION_STUDY.md` dosyasındadır. Eşik 70 ham motorda recall 0 verir. Doğrudan sinyal kuralı canlı alarmın kaynağıdır. Yumuşatma adayı canlı kuralı geçmedi.

## 11. Computational Performance

Ayrıntı `PERFORMANCE_ANALYSIS.md` dosyasındadır. İskelet eğitimleri saniyeler sürdü ve 6 GB sınırının çok altında bellek kullandı.

## 12. Discussion

Klasik model, kuralın kullandığı özetlerin eşikten daha iyi sıralanabildiğini gösterir. Tek doğrulama noktası kat ortalamasından iyimser olabilir. İskelet dizisi video etiketiyle zayıf kaldı. Düşük çözünürlüklü RGB örnekleri ayrıştırmadı. Bu sonuçlar gerçek CCTV başarısı değildir.

## 13. Ethical Considerations

Çıktı inceleme desteğidir. Otomatik suç, niyet veya disiplin kararı üretmez. Kişiler kameralar arasında biyometrik olarak eşleştirilmez. Kurum kayıtları üzerinde yetkisiz deney yapılmadı.

## 14. Limitations

Zamansal ground truth yoktur. Aktör sızıntısı ölçülmedi. Test sonucu yoktur. Harici küme yoktur. Epoch ve model seçimi aynı doğrulama kümesini kullanır. Çoğunluk sınıfı F1’i yüksektir ve tek başına başarı sayılmaz.

## 15. Conclusion

Dondurulmuş canlı kural ölçüldü. Doğrulama balanced accuracy ölçütünde hist gradient boosting aday olarak donduruldu. Hibrit model seçilmedi. Test ve insan etiketleri açık işlerdir.

## 16. References

`REFERENCES.bib` dosyasına bakın. Doğrulanmayan kaynak eklenmedi.
