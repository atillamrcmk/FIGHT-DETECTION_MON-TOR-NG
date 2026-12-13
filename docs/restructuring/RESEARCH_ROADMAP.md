# Araştırma yol haritası

Odak: gerçek CCTV görüntülerinde fiziksel şiddetin sahne düzeyinde tespiti. Çıktı, insan incelemesine yardımcı sınıflandırma ve gözlemdir. Kimlik, suçluluk, niyet ve disiplin sorumluluğu bu yolun parçası değildir.

Canlı FIGHT, MONITORING ve olay inceleme korunur. Yeni izleme araştırması, çok kameralı yeniden kurma ve yeni arayüz bu yolun dışındadır.

## Sorular

1. Açık ve izinli akademik kümelerde hangi mevcut aday daha yüksek dengeli doğruluk verir?
2. Hangi aday AIRTLab geliştirme protokolünden VID v2 iç doğrulamasına, ve ancak önceden kilitlenmiş harici bir kümeye, daha az düşerek geçer?
3. Düşük çözünürlük, bulanıklık, ışık ve kare düşmesi altında hangi aday daha az düşer? EXP-033 bozulma sonuçları başlangıç kaydıdır. Yeni skor, kilitli testten alınmaz.
4. Hangi aday dengeli doğruluk ile video başına süre, tepe VRAM ve tepe RAM arasında daha iyi denge kurar?

## Sıradaki iş

1. Yeni model indirmeden ve eğitmeden, mevcut altı adayı CCTV kıyas tablosuna aynı sütunlarla geçirin. Eksik maliyet ölçüsü boş kalır.
2. VID eğitimi yalnız `vid_development_v2` eğitilebilir 2391 videoda yapılır. Karantina ve kilitli 604 video girmez.
3. İlk yeni eğitim, kısa listedeki X3D-M için ayrı bir konfigürasyonla ve `research.runner` üzerinden planlanır. Bu faz onu başlatmadı.
4. R(2+1)D-18 ikinci kontrollü video karşılaştırmasıdır.
5. SlowFast ancak yığın 1 ve karışık kesinlikte 6 GB içine sığarsa üçüncü aday olur.
6. Harici Surveillance Fight ve kilitli AIRTLab testleri, model ve eşik dondurulduktan sonra tek bir önceden yazılmış protokolle açılabilir. Bu yol haritası o açılışı yapmaz.

## Bilinen sınır

VID geliştirme çapraz doğrulamasındaki 0,962705, AIRTLab ve Surveillance Fight üzerindeki sayılardan yüksek bir iç ölçüdür. Birleşik eğitim AIRTLab seçim kat ortalamasını düşürmüştür. Yüksek iç sayı genelleme kanıtı değildir.

VID katılımcı kimliği dosya adında yoktur. v2 yalnız aynı bayt gruplarını kapatır. Gönüllü sızıntısı tamamen ölçülmüş değildir.

Kısa kliplerden saat başına saha yanlış alarmı yazılmaz.
