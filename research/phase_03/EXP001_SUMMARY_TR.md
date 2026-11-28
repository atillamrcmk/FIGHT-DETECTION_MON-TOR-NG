# EXP-001 özeti

## 1. F1, precision ve recall

Doğrulama F1 0.622, precision 0.821, recall 0.500. Eğitim F1 0.699, precision 0.784, recall 0.630. Pozitif sınıf VIOLENT. Karar en az bir alarm tetiğidir.

## 2. Eğitim ve doğrulama farkı

Doğrulama F1 eksi eğitim F1 = -0.077. Accuracy eğitim 0.643, doğrulama 0.600. Balanced accuracy eğitim 0.649, doğrulama 0.646.

## 3. Çoğunluk sınıfı

Eğitim çoğunluğu `VIOLENT`. Doğrulamada sistem balanced accuracy 0.646, çoğunluk tahmincisi 0.500. Sistem F1 0.622, çoğunluk F1 0.793. MCC sistem 0.283, çoğunluk tanımsız. Çoğunluk tahmincisi hiç negatif üretmezse MCC tanımsızdır.

## 4. Yanlış pozitif ve yanlış negatif

Doğrulama FP 5, FN 23, FPR 0.208, FNR 0.500. Eğitim FP 24, FN 51.

## 5. Risk skorları sınıfları ayırıyor mu

ROC-AUC eğitim 0.671, doğrulama 0.667. PR-AUC eğitim 0.923, doğrulama 0.902. Sürekli girdi maksimum risktir. Medyan maksimum risk eğitimde VIOLENT 70.000, NON_VIOLENT 40.000. Doğrulamada VIOLENT 55.000, NON_VIOLENT 40.000.

## 6. Kamera tutarlılığı

Eğitim çiftlerinde tahmin uyumu 74/105. Doğrulama çiftlerinde 25/35. Bu, karelerin aynı anda aynı kişiyi gösterdiği anlamına gelmez.

## 7. Kritik teknik başarısızlıklar

Birincil eşik tek bir alarm karesini bütün videoya yayar. İki iz şartı, kaçırılan kişilerde etkileşim kuralını kapatır. Klip beklemesi duvar saatine bağlıdır ve alarm sayısını değiştirir. Zamansal referans olmadığı için gecikme ölçülmedi.

## 8. Gözlem kalitesi

Eğitimde gözlem yetersiz video 0. Doğrulamada 0. Bu videoların tahmini alarm kuralından gelir ve ayrıca işaretlenir. Poz kalitesi kare dosyalarındadır. Düşük kaliteyi doğruluk yüzdesi sayma.

## 9. Sonraki deney

Alarm kuralının video etiketine nasıl bağlandığı, hareket ve ajitasyonun şiddetsiz hızlı hareketlerden ayrılması, tespit kaçırmalarının FN ile ilişkisi ve grup düzeyinde aktör tekrarı incelenmelidir. Eşik optimizasyonu ve test kümesi bu deneyin parçası değildir.

## 10. Sınırlar

Sonuçlar video sınıflandırmasıdır, kişi bazlı olay çözümleme başarısı değildir. Zamansal doğruluk ölçülmedi. Test kümesi kullanılmadı. Aynı oyuncu kümesinin bölünmesi metadata ile kapatılamadı. Yakın kopya denetimi SHA-256 ile sınırlıdır. Grafikler gerçek koşu çıktısındandır.

Eğitim videosu 210. Doğrulama videosu 70.
