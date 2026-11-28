# Olay inceleme kılavuzu

## Açılış

Canlı panelden **Olay İnceleme**. Kayıtlı alarm klibi için **Klibi İncelemeye Aktar**. Klip `data/clips` altından seçilir. Orijinal dosya taşınmaz.

Doğrudan:

```text
cd project
python -m app.incident_analysis
```

İlk soru operatör adıdır. Ad, denetim kaydına yazılır. Bu bir hesap sistemi değildir.

## Olay

**Yeni olay** başlık, numara ve tarih ister. Numara boşsa `INC-00N` kullanılır. **Olay aç** kayıtlı dosyayı yükler. **Kaydet** sağdaki notu olaya yazar. **Arşivle** durumu arşiv yapar. **Dışa aktar** video baytı içermeyen JSON yazar. **Sil** türetilmiş kare ve kesitleri siler. Seçtiğiniz orijinal videoyu silmez.

## Video

**Video ekle** bir veya daha fazla MP4, AVI, MKV, MOV seçer. Dosya açılmazsa veya ilk kare okunmazsa kaynak bozuk olarak listelenir ve analiz onu atlar. Sağlık notu FPS veya süre eksikse bunu söyler.

Analiz başlamadan SHA-256 yeniden hesaplanır. Dosya değiştiyse uyarı çıkar. Devam derseniz yeni özet denetim kaydına geçer.

## Senkron

**Senkronizasyon** penceresi öneri üretir. Ortak saat yalnızca **Son öneriyi onayla** ile açılır. Onay yokken birlikte oynatma başlamaz ve kronoloji bu kameraları kaynak saatinde bırakır.

- **Metadatadan öner** kayıtlı başlangıç zamanlarını karşılaştırır. Zaman yoksa ofset yazılmaz.
- **Başlangıcı kaydet** seçili kameraya ISO zaman girer.
- **İşaret noktasından öner** o anda açık iki kareyi aynı an kabul eder.
- **Kaydırmayı öner** yazılan milisaniyeyi onay bekleyen ofset olarak saklar.
- **Görüntüden öner** her dosyanın ilk karelerinin parlaklığını arka planda okur. Sinyal ayırt edici değilse ofset uygulanmaz.

Sesle hizalama yoktur. Saat kayması not edilir, onaylı ofseti değiştirmez.

## Analiz

Cihaz `cpu` veya `cuda`. Kare adımı 1 ise her kare işlenir. **Analizi başlat** pose modelini arka planda yükler. Model dosyası yoksa indirme yapılmaz. **Analizi durdur** işlenen kısmı bırakır.

Sonuçlar otomatik karar değildir. İnceleme bekleyen satırlar kronolojide yıldızlıdır.

## İzleme

Oynat, duraklat, kare geri, kare ileri. Hız 0.25, 0.5, 1 ve 2. Düzen 1, 2, 4 veya tam. Pose, kutu, etiket ve zaman ayrı ayrı kapanır. Kapalıyken görüntü ham karedir. İşaret, o kare analizde işlendiyse çizilir.

Zaman çizelgesinde kısa tıklama o ana gider. Sürükleme aralık seçer. **Aralık tekrarı** ve **Kesit dışa aktar** bu aralığı kullanır. **Ekran görüntüsü** ham kareyi ve varsa işaretli kopyayı ayrı kaydeder.

## Doğrulama

Sağ panelden **Doğrula**, **Reddet** veya **Belirsiz**. Yumruk, tekme veya itme gibi bir ifade yalnızca doğrularken yazılır. Reddet ile birlikte kaydedilmez.

İz listesinden iki veya daha fazla satır seçilip **İzleri birleştir** denir. Bu eşleştirme kimlik tespiti değildir. **Birleştirmeyi geri al** son işlemi çözer.

## Rapor

**Rapor oluştur** seçilen klasöre JSON, CSV ve PDF yazar. Doğrulanan gözlemler ayrı bölümdedir. Bekleyen ve belirsiz kayıtlar otomatik bulgu gibi özetlenmez. PDF, Windows Arial veya Segoe UI fontu ister. Font veya `fpdf2` yoksa JSON yine yazılır ve PDF hatası gösterilir.
