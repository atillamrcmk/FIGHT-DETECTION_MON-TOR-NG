# Çok veri setli eğitim

Durum: SKIPPED_WITH_REASON.

İzinli ve indirilmiş tek harici küme Surveillance Camera Fight oldu. Bu küme, ilk skor üretilmeden `external_test` olarak kilitlendi. Eğitim, eşik arama ve model seçimi yazılım kilidiyle reddedilir.

Bu yüzden aşağıdaki stratejiler çalıştırılmadı ve skorları yoktur:

1. Yalnız AIRTLab eğitimi bu fazda yeniden yapılmadı. FAZ 23 seçim skorları duruyor.
2. Yalnız harici küme eğitimi yapılmadı.
3. Birleşik eğitim yapılmadı.
4. Veri kümesi dengeli örnekleme yapılmadı.
5. Kontrollü transfer öğrenmesi yapılmadı. FAZ 23 tek epoch kısmi ince ayar, tutulan dengeli doğruluk 0,500000 ile seçime girmedi. Bu fazda tekrarlanmadı.
6. Bir veri kümesini dışarıda bırakma değerlendirmesi yapılmadı. Dışarıda bırakılacak ikinci bir etiketli geliştirme kümesi yok.

Sıfır-atış, eğitim değildir. Lojistik başlıklar AIRTLab seçim gruplarında oturtuldu ve Surveillance Fight kliplerine uygulandı. Hedef etiketler kayba girmedi.
