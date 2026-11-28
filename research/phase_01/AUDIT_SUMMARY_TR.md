# Denetim özeti

Tarih: 28 Kasım 2026. Ayrıntı aynı klasördeki diğer dokuz dosyadadır.

```mermaid
flowchart LR
  video[Video karesi]
  box[1280x720 letterbox]
  yolo[YOLOv8n-pose imgsz 640]
  iz[Merkez takipçisi]
  kural[Kural özellikleri]
  risk[0-100 skor ve seviye]
  olay[Ayrı olay incelemesi]

  video --> box --> yolo --> iz --> kural --> risk
  yolo --> olay
  iz --> olay
```

## 1. Sistem gerçekte ne yapıyor?

Kamera veya dosyadan kare okur. Kareyi 1280×720 alana sığdırır. YOLOv8n-pose ile kişi kutusu ve 17 eklem noktası çıkarır. Kutuları merkez mesafesiyle geçici numaralara bağlar. Hareket, yakınlaşma, küme, ajitasyon, duruş ve hareketsizliği piksel kurallarıyla 0–100 bileşene çevirir. FIGHT veya MONITORING seçimine göre bir risk skoru ve `NORMAL` / `UYARI` / `ALARM` üretir. Alarmda kısa klip ve JPEG kaydedebilir.

Bu bir olay hükmü değildir. Eşikler kalibre edilmemiştir. Klip sınıflandırıcı ağırlığı olmadığı için bu kurulumda devreye girmez.

İkinci çalışma alanı kayıtlı videoyu olay dosyasına koyar, aynı pose modeli ve ayrı bir takip süzgeciyle zaman aralığı gözlemi üretir ve operatör doğrulaması olmadan rapora kesin bulgu yazmaz.

## 2. Hangi algoritmalar kullanılıyor?

- Derin öğrenme: Ultralytics YOLOv8n-pose, checkpoint sürüm alanı 8.0.77, COCO-Pose kaydı, giriş 640.
- Takip: açgözlü en yakın merkez. ByteTrack ve BoT-SORT bağlı değildir.
- Risk: ağırlıklı toplam, sabit bölüm, eşik ve doğrudan `if` kuralları. Formüller `ALGORITHM_ANALYSIS.md` içindedir.
- İsteğe bağlı ve şu an kapalı: 16 kare ortalamalı MobileNetV3-Small ve HSV alev kuralı.

## 3. En güçlü yönler

- Pose çıktısı ile risk gerekçesi ayrılmıştır. Bileşenler loga yazılır.
- Mod ve ağırlıklar `AppConfig` dataclass’ındadır. Dağınıklık tek yerde okunabilir.
- Model dosyası yoksa klip sınıflandırıcı skor uydurmaz.
- Olay modu otomatik metni operatör kararı diye göstermez. Yakınlığı temas sanmaz. Kayıp aralıkta hareket doldurmaz.
- Olay testleri sentetik kuralları kilitler. 28 Kasım 2026’da 21 test geçti.
- Pose ağırlığının dosya adı, checkpoint tarihi ve lisans dizgesi okunabiliyor.

## 4. En kritik eksiklikler

- Etiketli test kümesi, kilitli bağımlılık ve çıkarım tohumu yoktur. Başarı oranı hesaplanamaz.
- Canlı takip, kayıp kutuyu 30 kare daha skora sokar. `min_hits` etkisizdir.
- Eşikler pikseldir ve 1280×720 varsayar. Gövde ölçeği canlı hatta yoktur.
- FIGHT bonusunun sayısal etkisi yaklaşık 1,94 puandır. Asıl alarm çoğu zaman sonraki kurallardan gelir. Bu ayrım deneyde yok.
- MONITORING bölümü 5, ağırlık toplamı 6,5’tir.
- İki belge aynı ürünü farklı anlatır: kök README portföy ve yayımlanmamış saha eşiği der. `project/README.md` cezaevi MVP’si der. Kod demo eşiklerini içerir.

## 5. Gerçekten çalışanlar

Çalışan: pose çıkarımı, merkez takip, FIGHT ve MONITORING skor dalları, klip beklemesi, panel, olay dosyası, çoklu video ekleme, zamansal gözlem üretimi, JSON/CSV/PDF.

Kısmen: senkron önerisi ve onayı, kanıt dosyası. Analiz kendiliğinden kanıt bağını doldurmaz.

Kapalı veya yazılmamış: klip sınıflandırıcı ağırlığı, alev varsayılanı, ByteTrack, BoT-SORT, ses senkronu, temporal eylem modeli.

Test edilmesi gereken: olay arayüzünün iki gerçek videoyla baştan sona oynatma oturumu. Servis yolu INC-002’de çalıştı. Pencere oturumu bu denetimin parçası yapılmadı.

## 6. Ölçülmüş performans

Ortam: Windows 11, i7-11800H, 16 GB RAM, RTX 3060 Laptop 6144 MiB. PyTorch 2.15.0+cpu, CUDA kapalı.

`1.mp4`, 1920×1080’den 1280×720’ye, sonra pose 640, CPU. Isınma sonrası 144 kare:

- Çıkarım ortalama 33,77 ms, medyan 33,63 ms.
- Letterbox dahil ortalama 38,62 ms.
- İşlem FPS 25,892. Çıkarım FPS 29,609.
- Toplam 8,172 s. Döngü sonu RSS 380,0 MB.
- İlk çıkarım 1781,42 ms.

GPU FPS ölçülmedi. Doğruluk ölçülmedi.

## 7. Araştırmadan önce giderilecekler

- Video manifesti, SHA-256, bölme ve lisans.
- Aralık etiketi. Rol etiketi yok.
- Paket kilidi, model özeti, `resize_to`, `imgsz`, cihaz ve git revizyonunun her koşuya yazılması.
- Canlı hat için tohum ve tek skor yolu. `debug_video_report.py` ile `Pipeline` ayrışmamalı.
- Takip çıktısının kayıp karede ne yapılacağının tek karara bağlanması.
- Eşiklerin deney dosyasına taşınması. Ölü alanların silinmesi veya bağlanması: `history_size`, `collapse_aspect_thr`.
- Olumsuz sahneler: temas etmeden yakınlaşma, örtüşme, düşük ışık.

## 8. Bilimsel baseline olabilir mi?

Heuristik baseline adayı olabilir. Yayınlanabilir accuracy baseline’ı olamaz. Karşılaştırma ancak aynı kare listesi, aynı ağırlık özeti ve yazılı eşik dosyasıyla yapılır. Bugünkü 40 ve 70, ölçülmüş çalışma noktası değildir.

## 9. Sonraki aşama ne olmalı?

Yeni model veya yeni özellik değil. Ölçüm sözleşmesi: küçük izinli bir video kümesi, aralık etiketi, dondurulmuş yapılandırma, tekrarlanabilir koşu ve hata tablosu. Ancak ondan sonra bir eşik taraması veya tek bir alternatif takipçi, aynı küme üzerinde karşılaştırılabilir.

## 10. Teknik riskler

- Piksel kuralları çözünürlük veya kamera açısı değişince başka skor üretir.
- Kimlik çaprazlaması etkileşim çiftini yanlış bağlar.
- Hayalet kutu, kişi sayısını ve kümeyi şişirir.
- Doğrudan kurallar, ağırlıklı skordan bağımsız alarm üretir. Ablasyon yapılmadan hangi kuralın alarmı açtığı karışır.
- Checkpoint lisansı `AGPL-3.0` dizgesidir. Araştırma dağıtımı bu dizgeyi ayrıca ele almalıdır. Bu belge hukuk görüşü değildir.
- CPU tekerleği ile GPU tekerleği aynı sayıyı vermeyebilir. Şu an yalnızca CPU ölçülmüştür.
- Özel videolar veri kümesi değildir. INC-002 gözlemleri başarı oranı değildir.
