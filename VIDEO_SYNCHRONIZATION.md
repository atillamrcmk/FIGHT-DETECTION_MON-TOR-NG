# Zaman senkronu

Her videonun kendi kare numarası ve milisaniye zamanı ayrı durur. Ortak saat yalnızca kaynak `CONFIRMED` ise kullanılır.

`incident_ms = source_ms + offset_ms`

Ofset üç yoldan önerilir:

- İki kaynağın ISO başlangıç zamanı varsa aralarındaki fark. OpenCV bu zamanı vermez. `ffprobe` varsa `creation_time` okunur. Yoksa alan boş kalır.
- Operatör iki açık kareyi aynı ana işaretler. Referans ofseti onaylı değilse hesap, referans ofsetini 0 saydığını açıkça yazar.
- Her dosyanın ilk 48 karesinin ortalama parlaklığı. Standart sapma yoksa veya korelasyon 0,45 altındaysa durum `INSUFFICIENT` olur ve ofset yazılmaz. Okuma arayüz iş parçacığında yapılmaz.
- Operatörün milisaniye olarak yazdığı kamera kaydırması. Bu da onaydan önce uygulanmaz.

Öneri `synchronization_offsets` tablosuna `PROPOSED` olarak girer. Kaynağın `offset_ms` alanı bu sırada boş kalır. Onay, bu alanı doldurur ve önceki onayı `REPLACED` yapar. Yetersiz öneri onaylanamaz.

PTS, `CAP_PROP_POS_MSEC` monoton artıyorsa kullanılır. Artmıyorsa nominal FPS yazılır ve sağlık notuna düşülür. Nominal FPS ile PTS arasında 500 ms ve üzeri sapma saat kayması olarak not edilir. Ofset bu not yüzünden değiştirilmez.

Ses dalgası okunmaz. Sesle hizalama bu sürümde yoktur.

Kayıt içindeki büyük PTS sıçraması kesinti olarak yazılır. O aralıkta kişi konumu üretilmez.
