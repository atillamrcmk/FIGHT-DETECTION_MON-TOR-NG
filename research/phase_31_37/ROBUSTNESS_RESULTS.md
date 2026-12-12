# Dayanıklılık

Kaynak: `research/results/EXP-033-AUGMENT/results.json` ve `contrast_paired.json`. Artırma yalnız AIRTLab seçim gruplarının eğitim katlarında uygulandı. Onay, kilitli test ve Surveillance Fight okunmadı. Artırılmış kopyalar yeni video sayılmaz. 168 video ve 84 grup durur.

Önceden yazılan uygunluk kuralı: temiz kat BA, temiz taban çizgisinden 0,01'den fazla düşmeyecek ve aynı bozulmadaki kazanç en az 0,02 olacak. Merkez kapanması eğitim artırımı değildir. FAZ 23'te onayda görüldükten sonra seçildiği için bu listeye alınmadı. Rastgele silme, karenin yüzde 20'sinde rastgele bir kutudur.

Gömme 390,28 saniye. Tepe VRAM 238706176 bayt. İki omurga: EfficientNet-B0 ve ResNet18. İkisi de dondurulmuş özniteliktir.

## EfficientNet-B0

Temiz taban kat BA 0,912727. F1 0,941176.

| Politika | Temiz BA | Eşleşen bozulma BA | Temiz modelin bozulmadaki BA | Kazanç | Uygun |
| --- | ---: | ---: | ---: | ---: | --- |
| Düşük ışık | 0,910455 | 0,922727 | 0,908182 | 0,014545 | hayır |
| Kontrast | 0,924242 | 0,891515 | 0,844242 | 0,047273 | nokta kuralı evet |
| JPEG q20 | 0,795455 | 0,924848 | 0,561667 | 0,363182 | hayır |
| Gauss bulanıklığı | 0,698485 | 0,872424 | 0,625455 | 0,246970 | hayır |
| Çözünürlük 160×90 | 0,752576 | 0,898939 | 0,797273 | 0,101667 | hayır |
| Kare düşürme | 0,873182 | 0,882424 | 0,899091 | −0,016667 | hayır |
| Rastgele silme | 0,815606 | 0,880758 | 0,885455 | −0,004697 | hayır |

JPEG, bulanıklık ve düşük çözünürlük, bozulmuş görüntüde yükselirken temiz görüntüyü 0,01 bandının altına indirdi. Bu değiş tokuş benimseme değildir.

Kontrast için eşleştirilmiş grup bootstrap, tohum 23, 1000 tekrar, 84 grup:

- Kontrast politikası eksi temiz politika, temiz videolarda: ortalama 0,013350, aralık −0,032759 ile 0,067712, sıfırı içerir.
- Aynı fark, kontrast uygulanmış videolarda: ortalama 0,045562, aralık −0,006631 ile 0,101783, sıfırı içerir.

Nokta kuralı adayı işaretledi. Eşleştirilmiş aralıklar güvenilir bir kazanç göstermez. Kontrast başlığı dondurulmadı ve temiz EfficientNet başlığının yerine geçmedi.

## ResNet18

Temiz taban kat BA 0,906515. Hiçbir politika uygun değildir. Kontrast, eşleşen bozulmada 0,071970 kazanırken temiz BA'yı 0,858182'ye düşürdü. Kare düşürmede kazanç 0,018182, eşiğin altındadır. Düşük ışık, JPEG, bulanıklık, çözünürlük ve rastgele silme temiz BA'yı 0,01 bandının dışına iter.

## Değişmeyen önceki ölçüm

FAZ 23 onayında merkez kapanması yüzde 50 için dengeli doğruluk 0,553571 durur. Bu faz o ölçümü tekrarlamadı ve kapanma dayanıklılığını artırmadı. Orijinal videolar değiştirilmedi.
