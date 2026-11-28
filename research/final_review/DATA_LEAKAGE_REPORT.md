# Veri sızıntısı

Ayrıntılı grup denetimi `research/phase_02b/DATA_LEAKAGE_AUDIT.md` dosyasındadır.

- Gruplar tek bölmededir. İki kamera ayrılmamıştır.
- SHA-256 kopya bulunmamıştır.
- Test kümesi skorlanmamıştır. Pose önbelleğinde 280 dosya vardır. Önbellek betiği test bölünmesinde duracak biçimde yazılmıştır. Ön bellek kimlikleri ile 70 test videosu kesişimi sayıldı: 0.
- Aynı dosya adının iki sınıfta bulunması ayrı grup olarak tutulmuştur.
- Aktör kimliği makinece okunur değildir. Aynı oyuncuların farklı kliplerde iki bölmeye düşmesi mümkündür ve ölçülmemiştir.
- Model tahmini ground truth yapılmamıştır.
- Etiketler sonuç iyileştirmek için değiştirilmemiştir.
