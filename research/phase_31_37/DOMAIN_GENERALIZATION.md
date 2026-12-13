# Alan genellemesi

Bu fazda IRM, grup DRO veya yeni bir alan genelleme mimarisi eğitilmedi. Ölçülen işlemler şunlardır: tek küme, birleşik küme, veri seti ağırlığı, sınıf ağırlığı ve iki yönlü aktarım. Hepsi dondurulmuş EfficientNet-B0 öznitelikleri ve lojistik başlık üzerindedir.

## Ne görüldü

AIRTLab seçiminde yalnız AIRTLab eğitimi kat BA 0,912727 verir. Aynı başlığa VID geliştirme videolarını eklemek kat BA'yı 0,849545'e indirir. Eşleştirilmiş grup aralığı bütünüyle negatiftir. Veri seti ağırlığı düşüşü büyütür. Kat BA 0,768333 ve 0,780455.

VID üzerinde eğitip AIRTLab seçiminde skorlamak 0,688401 verir. AIRTLab seçiminde eğitip VID geliştirmede skorlamak 0,632134 verir. İki alan, aynı dondurulmuş öznitelikte birbirinin yerine geçmez.

VID içi 0,962705, aynı canlandırma dağılımının içidir. Surveillance Fight sıfır-atışında aynı EfficientNet başlığı 0,683333 vermişti. O sayı bu fazda yeniden ölçülmedi ve seçim için kullanılmadı. Üç sayı üç ayrı katmandır.

## Grup sınırları

AIRTLab grupları olay grubudur. Aynı olayın iki kamerası ayrılmaz. VID grupları dosyadır. Makale 72 katılımcı bildirir. 3020 dosya 72 kişiye bölünürse aynı kişi eğitim ve değerlendirmede kalabilir. Bu, VID içi skoru şişirebilir. Katılımcı kimliği dosyalarda olmadığı için düzeltme uygulanmadı.

Tam kopyalar ayrı bir sızıntıdır. 25 çift aynı SHA-256 değerini paylaşır. 7 çift kilitli VID bölümüne taşar. Kilitli bölüm skorlanmadı. Geliştirme içindeki kopyalar katlar arasında kalabilir.

Orta kare dhash yakınlıkları tam dosya eşleşmesi değildir. Ayrıntı `DATASET_ACCESS_REPORT.md`.

## Seçim kararı

Alanlar arası eğitim, AIRTLab geliştirme başarısını artırmadı. Yeni bir genelleme modeli dondurulmadı. Surveillance Fight ve iki kilitli test, bu karardan sonra da seçim kanıtı olarak kullanılmadı.
