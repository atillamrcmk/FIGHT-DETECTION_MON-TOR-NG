# Araştırma hazırlığı

Denetim tarihi: 28 Kasım 2026. Yeni model kurulmadı ve eğitilmedi.

## Baseline olarak kullanım

Canlı hat, dondurulmuş bir kod sürümü ve `yolov8n-pose.pt` özeti ile heuristik bir karşılaştırma çizgisi olabilir. Bilimsel baseline olmak için eksik olanlar:

- Etiketli, sürüm numaralı ve depodan ayrı tutulan test kümesi.
- Eğitim, doğrulama ve testin kişi veya video kimliğiyle ayrılması.
- Çıkarım tohumu. Canlı kodda `manual_seed` yoktur. Eğitim betiğinde vardır.
- Eşiklerin deney kimliğiyle kaydı. Bugün `AppConfig` içine gömülüdür. `FeatureConfig.history_size` ve `collapse_angle_threshold` okunmaz.
- Piksel eşiklerinin çözünürlük ve gövde boyundan bağımsız hâle gelmesi ya da her deneyde çözünürlüğün sabit raporlanması.
- Takip metriği ve olay metriği için aynı videoda referans aralık.
- Olumsuz örnekler: sosyal yakınlaşma, temas olmadan geçiş, düşük ışık, örtüşme.
- Koşu kaydı: git revizyonu, paket kilit dosyası, model SHA-256, cihaz, `imgsz`, `resize_to`.

Olay incelemesi gözlem üretir ve operatör kararı olmadan rapora “doğrulandı” yazmaz. Bu, insan etiketinin ileride veri olmasına uygundur. Şu an etiket şeması bir araştırma protokolü değildir. `P-00N` olay dışına taşmaz. Bu, kalıcı kimlik çalışmasına kapalıdır ve böyle kalmalıdır.

## Tekrar üretilebilirlik

Birim testler sentetiktir ve 28 Kasım 2026’da 21 test, 1,521 saniyede geçti. Video sonucu için aynı komut yoktur. `requirements.txt` sürüm kilidi değildir. CPU ve GPU tekerleği sonucu değiştirir. Ultralytics 8.4.220, checkpoint 8.0.77’yi yükler. Bu çift yazılmadan deney tekrarlanamaz.

`debug_video_report.py`, `Pipeline` ile aynı skorun ikinci kopyasını taşır. İkisi ayrı değişirse deney hangi döngünün sonucu olduğunu kaybetmezse karşılaştırma bozulur.

## Deney altyapısında olması gerekenler

1. Manifest: video kimliği, SHA-256, lisans, çekim koşulu, bölme.
2. Aralık etiketi: başlangıç, bitiş, tür, kaynak kamera. Kişi rolü yok.
3. Dondurulmuş yapılandırma nesnesi ve JSON dökümü.
4. Tek koşu komutu: pose FPS değil, tespit, takip ve olay metrikleri.
5. Ablasyon anahtarları: model skoru kapalı, bonus kapalı, doğrudan kural kapalı, küme kapalı. Bugün bunlar `if` içindedir. Bayrak yoktur.
6. Hata analizi çıktısı: yanlış `UYARI`, kaçırılan etiketli aralık, kimlik değişimi. Sayı ancak etiket varsa.
7. Olay modu ile canlı modun aynı pose önbelleğini paylaşmaması bilinçli bir fark olarak yazılmalı. Karşılaştırma aynı kare listesi üzerinde yapılmalıdır.

Karşılaştırmalı ikinci model ve ablasyon koşusu bu aşamada başlatılmamalıdır. Önce ölçüm sözleşmesi gerekir.
