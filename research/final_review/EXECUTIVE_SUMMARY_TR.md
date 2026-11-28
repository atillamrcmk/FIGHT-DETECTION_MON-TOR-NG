# Yönetici özeti

Rapor zamanı: 2026-11-28T19:17:37Z. Git: `15255f487f993d5512e280aec0fef8355caa29f6`.

Bu dosya ölçülmüş doğrulama sonuçlarını toplar. Test kümesi açılmadı. Sayılar test başarısı değildir.

## Tamamlanan aşamalar

- FAZ 03 EXP-001 dondurulmuş canlı kural, eğitim 210 ve doğrulama 70 video.
- FAZ 04 EXP-002 eşik araması, kayıtlı skorlarla. Canlı 40/70 değiştirilmedi.
- FAZ 05 özellik ayrışması ve 280 videoluk pose önbelleği.
- FAZ 06 EXP-003 lojistik regresyon, random forest, hist gradient boosting.
- FAZ 07 EXP-004 GRU ve zamansal CNN.
- FAZ 08 EXP-005 küçük RGB CNN. SlowFast, VideoMAE ve R(2+1)D indirilmedi.
- FAZ 09 EXP-006 eşit ağırlık kuralı.
- FAZ 10 mevcut bileşenlerin ablasyonu.
- FAZ 11 etiket kuyruğu. İnsan etiketlemesi yapılmadı.
- FAZ 12 kamera karşılaştırması. Senkronizasyon varsayılmadı.
- FAZ 13 harici kümeler belgelendi, indirilmedi.
- FAZ 14 model dondurma, test açılmadan.
- FAZ 16 doğrulanan kaynaklar ve taslak.

## Tamamlanamayan aşamalar

- Nihai test kümesi. Bilerek kilitli.
- İnsan zamansal etiketleri. Araç hazır, etiket sayısı sıfır.
- ST-GCN, PoseConv3D, SlowFast, VideoMAE, R(2+1)D. Kaynak ve veri boyutu nedeniyle atlandı.
- XGBoost ve LightGBM. Sanal ortama kurulmadı. HistGradientBoosting duruyor.
- RWF-2000, Hockey, UCF-Crime, Re-DID. Lisans veya erişim nedeniyle indirilmedi.
- Singapur AVATAR, BriefCam, Amped FIVE, IncidentGraph ve doğrulanamayan DenseNet121 çalışmaları. Birincil kaynak bağlanamadı.

## Sayılar

- Toplam karşılaştırılan doğrulama satırı: rapor CSV’sindedir.
- Başarısız video analizi EXP-001’de: 0 eğitim, 0 doğrulama.
- Mevcut baseline doğrulama F1: 0.622
- Mevcut baseline precision: 0.821
- Mevcut baseline recall: 0.500
- Mevcut baseline balanced accuracy: 0.646
- Mevcut baseline MCC: 0.283
- Seçilen aday: `hist_gradient_boosting`
- Seçilen doğrulama F1: 0.857
- Seçilen precision: 0.867
- Seçilen recall: 0.848
- Seçilen balanced accuracy: 0.799
- Seçilen MCC: 0.592
- Seçilen ROC-AUC: 0.865
- Seçilen PR-AUC: 0.912
- Baseline ile balanced accuracy farkı: +0.153
- Baseline ile F1 farkı: +0.236

Çoğunluk sınıfı doğrulama F1 değeri 0.793 ve recall değeri 1’dir. Bu yükseklik bütün videoları VIOLENT saymaktan gelir. Balanced accuracy 0.500’dür. MCC tanımsızdır. Aday, çoğunluk kuralından balanced accuracy ve MCC ile ayrılır.

## Seçimin sınırı

Hist gradient boosting GroupKFold eğitim balanced accuracy değerleri: 0.768, 0.714, 0.786, 0.661, 0.704. Ortalama 0.727. Tek doğrulama noktası 0.799 bu ortalamanın üstündedir. Random forest kat ortalaması 0.663. Fark, 70 videoluk doğrulamanın gürültülü olduğunu gösterir. Test sonucu yoktur.

## Diğer modeller

- GRU doğrulama balanced accuracy 0.599, F1 0.731, ROC-AUC 0.585. Süre 2.937 saniye. Tepe VRAM 38040064 bayt.
- TCN doğrulama balanced accuracy 0.613, F1 0.563, ROC-AUC 0.716. Süre 1.281 saniye. Tepe VRAM 23291392 bayt.
- RGB küçük CNN bütün doğrulama videolarını NON_VIOLENT saydı. Balanced accuracy 0.500, ROC-AUC 0.509.
- Birleştirmeye girenler: logistic_regression, random_forest, hist_gradient_boosting. Seçim: `hist_gradient_boosting`.
- Eşiği aşan modellerin eşit ortalaması balanced accuracy 0.787. Tek modelden yüksek olmadığı için seçilmedi.
- Bütün modellerin eşit ortalaması balanced accuracy 0.809. Bu sayı seçim kuralından önce tanı ölçümü olarak ayrıldı. Kural, baseline altında kalan modeli ortalamaya almaz. Sonuç görüldükten sonra kural değiştirilmedi.

## İşlem

- Doğrulama videolarında EXP-001 ortalama işlem FPS: 30.34. Bu, tek videoluk önceki 18.74 FPS ölçümünden ayrıdır.
- Pose önbelleği: 280 dosya. Test videosu yazılmadı.
- GRU ve TCN eğitimi saniyeler sürdü. RGB de kısa sürdü. Ağır bir eğitim bütün süreyi almadı.
- Boş disk: 362.5 GB.

## Testler

54 test geçti, 1 test atlandı, 0 test kaldı. Ayrıntı `TEST_REPORT.md`. Atlanan test, CUDA olmayan yorumlayıcıyı kontrol eder. Bu ortamda CUDA olduğu için çalıştırılmadı.

## Akademik durum

Taslak yaşayan bir metindir. Nihai test olmadığı için yayın değildir. Zamansal mAP yazılmadı. Dünya birinciliği veya kesin üstünlük yazılmadı.

## İnsan işi

`research/phase_11/LABELING_QUEUE.md` yanlış negatif ve yanlış pozitif doğrulama videolarını sıralar. `research/scripts/annotate_intervals.py` model tahmini göstermez. Etiketler tamamlanmış sayılmaz.

## Nihai testten önce

- Seçilen model testte bir kez ölçülecek. Eşik test görüldükten sonra değişmeyecek.
- Komut kilitli: `research/scripts/run_final_test.py`.
- Canlı FIGHT ve MONITORING kodu değiştirilmedi.
- Aktör kimliği metadata’da yok. Aynı oyuncuların bölmeler arası sızıntısı ölçülemedi.
