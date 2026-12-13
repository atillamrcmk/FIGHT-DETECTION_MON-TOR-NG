# Çok modlu birleştirme

Geliştirme seçimi, sıkı iç içe GroupKFold ile poz + EfficientNet-B0 + R3D yığınını tekil EfficientNet'in üstünde bulmuştu: kat BA 0,933182 karşı 0,912727. Onayda yığın 0,875000, EfficientNet 0,857143. Fark bir videodur. Bu onay seçimi değiştirmedi.

Harici sıfır-atışta meta-model yalnızca AIRTLab seçim dışı-kat skorlarıyla oturtuldu. Surveillance Fight skorları ağırlık öğrenmedi.

| Karşılaştırma | Nokta BA farkı | Grup bootstrap ortalama | %95 aralık | Sıfırı dışlar mı |
| --- | ---: | ---: | --- | --- |
| Yığın eksi EfficientNet | 0,026667 | 0,025957 | −0,020274 ile 0,069914 | Hayır |
| Yığın eksi ResNet18 | −0,006667 | −0,007110 | −0,058065 ile 0,045915 | Hayır |
| Yığın eksi canlı kural | 0,000000 | −0,001752 | −0,074702 ile 0,066286 | Hayır |

Yığın, harici kümede en yüksek nokta tahmin olan ResNet18'i geçmedi. ResNet18 yığının içinde değildir. Yığının ek maliyeti bu harici kümede ölçülmüş bir kazanç değildir. Geliştirme seçimindeki aday değiştirilmedi, çünkü harici skor seçim protokolüne girmez. Canlı motora ve dondurulmuş HGB dosyasına yazılmadı.

Akış özellikleri FAZ 23'te RGB yığınına alınmamıştı. Bu fazda da alınmadı.
