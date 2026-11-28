# Dayanıklılık

Orijinal videolar değiştirilmedi. Türetilmiş kareler diske yazılmadı. Bozulmuş örnek, kaynak videonun olay grubunda kaldı ve yeni bir kata konmadı. Test kümesi açılmadı.

## Kayıtlı doğrulama özellikleri, 70 video

Dondurulmuş model yeniden eğitilmeden, kayıtlı kare özetleri seyreltildi.

| Koşul | Dengeli doğruluk |
| --- | --- |
| Temiz | 0,798913 |
| Her ikinci kare | 0,765399 |
| Her üçüncü kare | 0,786232 |
| Tohum 42 ile rastgele yarım kare | 0,754529 |
| Poz kalitesi en az 0,5 | 0,798913 |
| Poz kalitesi en az 0,7 | 0,754529 |
| Poz kalitesi en az 0,85 | 0,484601 |

10842 doğrulama karesinin medyan poz kalitesi 0,800430'dur. 0,85 eşiği karelerin çoğunu sildiği için skor çöker. 0,5 eşiğinin altında yalnız 203 kare vardır ve karar değişmez.

Kamera ayrımı, aynı 70 videoda: CAM-01 dengeli doğruluk 0,726449, CAM-02 0,871377. Açı farkı vardır. Bu, kimlik profili değildir.

## Bellek içi bozulma, önceden seçilmiş 8 video

Sıralı grup kimliğine göre ilk 4 şiddet ve ilk 4 şiddet-olmayan doğrulama grubunun ilk videosu, sonuç görülmeden seçildi: AIRTLAB_0005, 0008, 0010, 0022, 0233, 0236, 0244, 0258. Poz modeli bu kareler üzerinde yeniden çalıştı. Süre 524 saniye.

Bu sekiz videonun temiz BA değeri 0,625'tir. Tam doğrulama BA değeri 0,798913 olduğu için yüzdeler birbirinin yerine konamaz. Sekiz videoda bir kararın dönmesi BA değerini 0,125 değiştirir.

| Bozulma | BA | Duyarlılık | Özgüllük | MCC |
| --- | --- | --- | --- | --- |
| Temiz | 0,625 | 0,750 | 0,500 | 0,258 |
| 320×180 sonra geri büyütme | 0,625 | 0,750 | 0,500 | 0,258 |
| Gauss gürültüsü, standart sapma 15 | 0,625 | 0,500 | 0,750 | 0,258 |
| Yatay hareket bulanıklığı, 15 piksel | 0,750 | 0,750 | 0,750 | 0,500 |
| Parlaklık ×0,4 | 0,500 | 0,750 | 0,250 | 0,000 |
| JPEG kalite 20 | 0,500 | 0,750 | 0,250 | 0,000 |
| Her üçüncü karede yeniden çıkarım | 0,500 | 0,750 | 0,250 | 0,000 |

Çözünürlük düşürme bu sekizde BA değerini değiştirmedi. Gauss gürültüsü BA değerini sabit bırakıp hata türünü değiştirdi. Bulanıklıkta BA 0,750'ye çıktı. Sekiz videoda bu bir iyileşme iddiası değildir. Düşük parlaklık, JPEG ve kare atma MCC değerini sıfıra indirdi. Yanlış pozitifler arttı.

Küçük payda nedeniyle tek bir karışıklık hücresi tabloyu değiştirir. Bu tablo yön gösterir, güven aralığı değildir.
