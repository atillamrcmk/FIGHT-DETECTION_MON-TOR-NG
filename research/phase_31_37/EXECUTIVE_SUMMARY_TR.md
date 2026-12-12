# FAZ 31–37 yönetici özeti

Tarih: 2026-11-29. Sayılar deney JSON dosyalarından okundu. Başarı uydurulmadı. Eğitim, eski doğrulama, geliştirme seçimi, geliştirme onayı, kilitli AIRTLab testi, Surveillance Fight sıfır-atış, VID geliştirme çapraz doğrulaması ve açılmamış VID test bölümü ayrıdır.

## İlk bakış

- Kullanıcının verdiği AIRTLab ve Surveillance Fight sayıları dosyalarla uyuşur. HGB kilitli test F1 0,826087 ve dengeli doğruluk 0,746377. Geliştirme onayı EfficientNet-B0 0,857143, poz + EfficientNet + R3D 0,875000. Harici sıfır-atış nokta tahminleri ResNet18 0,716667, canlı kural 0,710000, yığın 0,710000, EfficientNet-B0 0,683333, R3D-18 0,660000, poz lojistiği 0,640000, HGB 0,613333, MobileNetV3-Large 0,593333.
- Bu iki test kümesi yeni model seçiminde, eşik aramasında ve ağırlık öğrenmede kullanılmadı.
- Dondurulmuş HGB duruyor. SHA-256 bu oturumda yeniden hesaplandı: `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796`. Boyut 179568 bayt. Canlı 40/70 eşikleri değiştirilmedi.
- Yeni indirilen küme: VID bulanık RGB. 3020 video, 1510 şiddet ve 1510 şiddet değil. Makale DOI 10.1016/j.dib.2024.110875. Veri DOI 10.7910/DVN/N4LNZD. Kullanım, daha kısıtlayıcı olan ticari olmayan araştırma kullanımıdır. Maskeli arşivler indirilmedi.
- VID bölümü gömme işleminden önce kilitlendi. Tohum 31, test oranı 0,2. Geliştirme 2416, kilitli test 604. Kilitli test skorlanmadı.
- Bu fazda eğitilen yeni sinir ağı: 0. EfficientNet-B0 ve ResNet18 dondurulmuş öznitelik olarak kaldı. Üstlerine lojistik regresyon oturtuldu. İnce ayar yok. R3D ve poz, VID üzerinde yeniden eğitilmedi.
- Birleşik VID + AIRTLab eğitimi, AIRTLab seçim kat ortalamasını 0,912727'den 0,849545'e düşürdü. Eşleştirilmiş grup farkı ortalaması −0,059392, yüzde 95 aralık −0,116071 ile −0,002373, sıfırı dışlar. Aday benimsenmedi.
- Kontrast artırma, önceden yazılmış nokta kuralını geçti. Eşleştirilmiş aralıklar sıfırı içerir. Benimsenmedi.
- Kural skorunu ekleyen dört kollu yığının nokta tahmini yüksektir. EfficientNet'e ve mevcut üç kollu yığına göre eşleştirilmiş aralıklar sıfırı içerir. Benimsenmedi. Canlı kural değiştirilmedi.
- VID kümesi içi çapraz doğrulama dengeli doğruluk 0,962705, canlandırılmış gönüllü kliplerine aittir. Gözetim genellemesi değildir. Dosya adlarında katılımcı kimliği yoktur. Makale 72 katılımcı yazar. 25 dosya çifti bayt olarak aynıdır ve 7 çift kilitli bölüm ile geliştirme bölümünü keser.
- Zamansal mAP üretilmedi. CONFIRMED insan aralığı 0.
- Testler: 66 geçti, 1 atlandı, 0 kaldı. `run_final_test.py` çalıştırılmadı.

## Bu fazda benimsenen model

Yeni aday dondurulmadı. Geliştirme görüntü adayı EfficientNet-B0, 16 kare, ortalama ve standart sapma olarak durur. Geliştirme birleştirme adayı FAZ 23 üç kollu yığın olarak durur. İkisi de canlı motora kopyalanmadı. `production_approved` yanlıştır.

JSON dosyalarındaki `adopted: true` alanları nokta kuralının çıktısıdır. FAZ 35 eşleştirilmiş grup bootstrap ister. Aralık sıfırı içerdiği için bu alanlar kayıt defterinde benimseme sayılmaz.

## Katmanlar

| Katman | Ölçülen | Bu fazda kullanım |
| --- | --- | --- |
| Kilitli AIRTLab testi | HGB BA 0,746377, F1 0,826087 | Açılmadı |
| Geliştirme seçimi | EfficientNet kat BA 0,912727 | Karşılaştırma katmanı |
| Geliştirme onayı | Yığın BA 0,875000, EfficientNet 0,857143 | Sıralama değiştirilmedi |
| Surveillance Fight | Sıfır-atış, 300 klip, 74 grup | Seçim ve eşik yok |
| VID geliştirme | 2416 video, dosya başına grup | Eğitim ve çapraz doğrulama |
| VID kilitli test | 604 video | Skorlanmadı |
