# Çok veri setli eğitim

Kaynak: `research/results/EXP-032-MULTI/results.json`. Omurga EfficientNet-B0 ImageNet ağırlığıdır. Sınıflandırıcı katman kimliktir. 16 kare, ortalama ve standart sapma. Üst model `logistic()`, sınıf ağırlığı dengeli, `random_state` 42, `max_iter` 2000. Veri seti dengeli satırlarda sınıf ağırlığı kapatıldı ve örnek ağırlığı kullanıldı. Her veri setinin eğitim satırlarının ağırlık toplamı 1'dir.

VID kilitli 604 video gömülmedi ve skorlanmadı. AIRTLab kilitli testi ve Surveillance Fight okunmadı. Grup, AIRTLab'te olay grubu, VID'de dosyadır. Katlar AIRTLab seçim gruplarını tutar. VID geliştirme satırları, birleşik stratejilerde her katın eğitimine girer.

Yeni sinir ağı eğitilmedi. `lbfgs` lojistiğinde epoch, checkpoint ve erken durdurma yoktur. Bu bilinçli olarak uygulanmadı. İnce ayar yok.

ResNet18, R3D-18 ve poz başlıkları VID üzerinde çalıştırılmadı. Geliştirmede seçilmiş omurga EfficientNet-B0 idi. Bu omurgada birleşik eğitim AIRTLab seçimini anlamlı düşürünce diğer omurgalar eklenmedi. Onların VID başarısı ölçülmedi ve iddia edilmez.

## AIRTLab seçim katları

Birincil metrik kat ortalaması dengeli doğruluktur. Havuz satırı aynı tahminlerin birleştirilmiş halidir.

| Strateji | Kat BA | Havuz BA | F1 | MCC | ROC-AUC | Brier | ECE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Yalnız AIRTLab | 0,912727 | 0,912382 | 0,941176 | 0,828212 | 0,977429 | 0,057068 | 0,049778 |
| Birleşik, sınıf dengeli | 0,849545 | 0,851097 | 0,900901 | 0,708214 | 0,948589 | 0,088748 | 0,051655 |
| Veri seti dengeli | 0,768333 | 0,767241 | 0,890688 | 0,655093 | 0,972100 | 0,135976 | 0,239269 |
| Veri seti ve sınıf dengeli | 0,780455 | 0,779937 | 0,893443 | 0,662536 | 0,972100 | 0,135546 | 0,237846 |

Yalnız AIRTLab havuzu: TP 104, FP 7, TN 51, FN 6. Bu sayı FAZ 23 EfficientNet seçimini yeniden üretir.

Birleşik sınıf dengeli havuz: TP 100, FP 12, TN 46, FN 10.

Veri seti dengeli havuz: TP 110, FP 27, TN 31, FN 0. Duyarlılık 1, özgüllük 0,534483. ECE 0,239269. Ağırlık dengelemesi kararı düzeltmedi.

Benimseme kuralı, skorlar görülmeden yazıldı: birleşik model, yalnız AIRTLab kat ortalamasını en az 0,02 geçecek ve eşleştirilmiş aralık sıfırı dışlayacak. Ölçülen fark ters yöndedir. Ortalama −0,059392. Aralık −0,116071 ile −0,002373. `excludes_zero` doğru ve işaret negatiftir. `adopted` yanlış.

## VID içi çapraz doğrulama

2416 geliştirme videosu, dosya başına grup, 5 kat. Kat BA 0,962705. Havuz BA 0,962707. F1 0,963444. Kesinlik 0,948042. Duyarlılık 0,979356. Özgüllük 0,946058. MCC 0,925998. ROC-AUC 0,989315. PR-AUC 0,985917. Brier 0,028547. ECE 0,015577. TP 1186, FP 65, TN 1140, FN 25.

Bu sayı canlandırılmış, yüzü bulanık gönüllü kliplerine aittir. Katılımcı kimliği katları ayırmaz. 18 tam kopya çifti geliştirme içindedir ve aynı bayt iki katta durabilir. Gözetim genellemesi olarak okunmaz. Kilitli VID testi değildir.

## Aktarım

| Eğitim | Değerlendirme | BA | F1 | MCC | ROC-AUC | Brier |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| VID geliştirme | AIRTLab seçim | 0,688401 | 0,708333 | 0,358400 | 0,740596 | 0,257647 |
| AIRTLab seçim | VID geliştirme | 0,632134 | 0,536941 | 0,289944 | 0,726533 | 0,289010 |

VID'den AIRTLab'e: TP 68, FP 14, TN 44, FN 42. AIRTLab'ten VID'e: TP 516, FP 195, TN 1010, FN 695. İki yön de yalnız AIRTLab seçim skorunun altındadır. Bu, iki geliştirme kümesi üzerinde bırak-bir-küme-dışarı ölçümüdür. Bağımsız test değildir.
