# EXP-001 dondurulmuş protokol

Kimlik: `EXP-001-FROZEN-BASELINE`.

Bu metin toplu koşudan önce sabittir. Smoke test sonucuna göre eşik, ağırlık veya karar kuralı değiştirilmez.

## Sınırlar

Mevcut FIGHT hattı olduğu gibi çağrılır. Risk formülü yeniden yazılmaz. Eşikler 40 ve 70 kalır. Model ağırlığı indirilmez ve değiştirilmez. Veri ayrımı değiştirilmez. Test kümesindeki 70 video çalıştırılmaz. Canlı uygulama dosyalarına yazılmaz.

## Karar kuralı

Pozitif sınıf `VIOLENT`dir.

Canlı uygulama `project/app/pipeline.py` içinde kare seviyesini şöyle kurar:

1. `FightRiskEngine.compute` skoru 70 ve üzerindeyse seviye `ALARM`, 40 ve üzerindeyse `UYARI`, aksi halde `NORMAL`dir.
2. Ardından, en az iki iz varken doğrudan sinyal kuralı uygulanır. Kavga modeli kapalıysa etkileşim, hareket, ajitasyon ve kümelenme eşiklerinden gelen sinyal sayısı 3 ve üzerindeyse ve seviye henüz `ALARM` değilse seviye `ALARM` yapılır. Sinyal sayısı 2 ve seviye `NORMAL` ise seviye `UYARI` yapılır.
3. Seviye `ALARM` ise ve `ClipRecorder.can_trigger()` doğruysa `trigger()` çağrılır. Bu bir alarm olayıdır. Bekleme 10 saniye, kayıt sonrası süre 5 saniyedir. İkisi de duvar saatine bağlıdır.

Video tahmini: taze bir kayıt kapısında en az bir `trigger()` olursa `VIOLENT`, aksi halde video okunabildiyse `NON_VIOLENT`.

`UYARI` birincil tahmini değiştirmez. İkincil raporda, en az bir karesi `UYARI` veya `ALARM` olan video ayrıca işaretlenir.

Okunamayan veya hiç karesi işlenemeyen video `FAILED` kalır. Sessizce `NON_VIOLENT` sayılmaz ve metriklerin dışında tutulur.

Hiç poz tespiti olmayan videoda tahmin yine alarm kuralından gelir. Gözlem durumu ayrıca `INSUFFICIENT` yazılır. Tahmin bu yüzden değiştirilmez.

Sürekli skor, ROC-AUC ve PR-AUC için videodaki maksimum risk skorudur. 40/70 ile elde edilen sınıf etiketi bu eğrilerin girdisi değildir.

İlk alarm zamanı, klibin nominal FPS zamanıdır. Zamansal referans etiket olmadığı için kavga başlangıcına göre gecikme değildir.

## Zaman tabanı

Hareket skoru piksel/kare kullanır. Durağanlık, kare sayısını konteyner FPS değerine böler. Sahne hareketi ardışık kare farkıdır. Bu üçü duvar saatine bağlı değildir. Her kare sırayla işlendiği sürece offline hız bunları değiştirmez.

Klip tetikleyicisinin bekleme süresi duvar saatidir. Gerçek zamandan hızlı işleme, video zamanında ayrı düşecek alarm olaylarını tek tetikte birleştirebilir. Boş başlayan bir kapıda ilk `ALARM` karesi tetiklenebildiği için video etiketi bu birleşmeden etkilenmez. Alarm sayısı etkilenebilir. Algoritma bu yüzden değiştirilmedi.

`FightRiskEngine` içinde yumuşatma tamponu yoktur. Kareler arasında taşınan durum izleyici geçmişi, önceki merkezler, önceki anahtar noktalar ve önceki gri karedir. Her video bu durumu sıfırdan kurar. Model bellekte yüklü kalabilir.

## Çalışma ayarı

Cihaz GPU, kesinlik FP32, mod FIGHT, stride 1, imgsz 640, letterbox 1280x720, güven 0.25, IoU 0.45. Yangın override `AppConfig` içinde kapalıdır ve çağrılmaz. Kavga sınıflandırıcı ağırlığı yoksa skor 0 kalır ve kapalı model dalı çalışır. Bu, canlı uygulamanın bugünkü davranışıdır.

Arayüz, anlık görüntü kaydı ve klip dosyası yazılmaz. Alarm kararı aynı `can_trigger` zaman koşullarıyla verilir.

## Değerlendirme

Birincil metrikler video düzeyindedir. Güven aralıkları olay grubu bootstrap’idir. Tohum 42, tekrar 1000. Kamera çiftleri kare kare eşlenmez. Test kümesi kullanılmaz.
