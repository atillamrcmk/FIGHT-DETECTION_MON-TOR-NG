# Veri sızıntısı denetimi

Denetim `airtlab.jsonl` üzerinden yapıldı.

- 175 grubun her biri tam olarak bir bölmededir. Eğitim ve test grup kesişimi boştur.
- Hiçbir grupta iki sınıf birden yoktur.
- Her grupta CAM-01 ve CAM-02 birlikte durur. Aynı eylemin iki kamerası ayrılmamıştır.
- SHA-256 ile kopya video bulunmadı.
- 60 dosya adı hem violent hem non-violent altında vardır. Resmi kural aynı etiket şartını koyduğu için bunlar tek gruba bağlanmadı. `airtlab:violent:1` ile `airtlab:non-violent:1` ayrı olaylardır.
- Resmi ayrım olmadığı için mevcut bir ayrım bozulmadı. Üretilen ayrım `airtlab_seed42.json` içinde donduruldu.
- Test kümesi bu fazda skorlanmadı.

Açık risk: eylem CSV’lerindeki aktör grubu kimliği ayrı bir grup anahtarı yapılmadı. Kamera çifti gruplandı. Aynı oyuncu kümesinin farklı numaralı kliplerde iki bölmeye düşmesi mümkündür. Depo bu kümeyi makinece okunur bir aktör kimliği olarak vermez. Bu sınır sonraki etiketlemede not edilmelidir.
