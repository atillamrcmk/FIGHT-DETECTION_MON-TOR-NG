# Faz 02B özeti

AIRTLab yerel kopyası hazır. Manifest, doğrulama, grup ayrımı, sızıntı denetimi ve boş zamansal etiket altyapısı duruyor. Canlı algoritma, 40/70 eşikleri ve sistem Python ortamı değiştirilmedi. Model eğitilmedi. Test kümesi skorlanmadı. RWF-2000 indirilmedi.

## Sayılar

- Dosya: 350 video, 350 geçerli, 0 bozuk.
- Sınıf: VIOLENT 230, NON_VIOLENT 120.
- Grup: 175. Her grup iki kamera. Ayrım 105 / 35 / 35 grup, videoda 210 / 70 / 70.
- Sınıf içi: şiddet 69 / 23 / 23 grup, şiddetsiz 36 / 12 / 12 grup.
- Süre: 1.971.314 ms, ortalama 5,632 s.
- Çözünürlük 1920x1080, FPS 30, codec h264.
- SHA-256 kopyası yok. Eksik metadata yok.
- Zamansal etiket tamamlanması 0.
- Disk: 2.201.377.111 bayt, `research/datasets/raw/airtlab`.

## Test

Araştırma 21/21. Olay inceleme 21/21.

## Açık işler

- İnsan zamansal etiketleri henüz yazılmadı.
- Aynı oyuncu kümesinin farklı kliplerde iki bölmeye düşme riski makinece kapatılamadı. Depo aktör kimliği vermiyor.
- RWF-2000 videoları resmi sitede yok. İkinci faz indirmeden önce izin ve gerçek dosya düzeni gerekir.
- Kalite sayıları 320 piksel genişlikteki örneklerden gelir. Doğruluk değildir.
- Değerlendirme sözleşmesi yazıldı. Toplu koşu yapılmadı.
