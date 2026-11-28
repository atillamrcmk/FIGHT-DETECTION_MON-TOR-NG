# Çapraz veri seti değerlendirmesi

Harici video indirilmedi. Skor üretilmedi. Dondurulmuş HGB, RGB adayı ve yığın adayı hiçbir harici kümede çalıştırılmadı.

Veri gelirse uygulanacak protokol önceden sabittir:

1. Hedef kümenin resmi test bölümü, skor görülmeden dondurulur. Olay veya kamera grubu manifestte varsa aynı bölümde kalır.
2. İlk ölçüm, dondurulmuş HGB dosyasının yeniden eğitim olmadan hedefteki skorudur. Dosya SHA-256 `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796`.
3. RGB ve yığın adayları AIRTLab seçim kuralında dondurulmuştur. Harici test onları seçmez.
4. Eşik ve hiperparametre harici testten öğrenilmez.
5. Alan uyarlaması yapılacaksa ayrı eğitim, geliştirme ve kilitli test bölümleri açılır. Uyarlama, ilk dondurulmuş ölçümün üzerine yazılmaz.

Bu beş adım çalıştırılmadığı için harici genelleme cevapsızdır.
