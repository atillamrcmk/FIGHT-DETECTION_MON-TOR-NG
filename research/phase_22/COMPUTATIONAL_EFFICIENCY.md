# Hesaplama maliyeti

Süreler bu bilgisayarda ölçüldü. RTX 3060 Laptop, 6 GB. Literatürdeki milisaniye ve FPS değerleri ayrı donanımlara aittir ve bu tabloyla sıralanmaz.

## Bu makine

| Ölçüm | Değer |
| --- | --- |
| Dondurulmuş HGB dosyası | 179568 bayt, 15 özellik, 150 iterasyon |
| HGB `predict_proba`, 70 doğrulama videosu | 0,001652 saniye |
| 8 karelik lojistik `predict_proba`, 70 video | 0,001727 saniye, 1281 parametre |
| EfficientNet-B0 parametre sayısı | 5.288.548 |
| GPU'da hazır 16 tensörün ileri geçişi | 0,013998 saniye, tepe VRAM 207.589.888 bayt |
| 280 videonun gömü çıkarımı, çözümleme dahil | 508 saniye, video başına 1,81 saniye |
| EXP-007 ızgara ve iç içe katlar | 83,1 saniye |
| EXP-010 başlık eğitimleri | 9,3 saniye |

İleri geçiş hızı 16 / 0,013998 = 1143 kare/saniye olarak hesaplanır. Tensörler zaten GPU'dadır. Çözümleme, örnekleme ve aktarım yoktur. Uçtan uca hız olarak kullanılmaz.

Poz hattının kilitli testteki ortalama işlem hızı 28,75 FPS'tir. Bu sayı 70 test videosunun tam kare çıkarımına aittir ve RGB ileri geçişiyle aynı iş değildir. FAZ 20'de doğrulama için HGB özellik çıkarımı ve tahmini birlikte 1,422 saniye sürmüştü. Tahminin kendisi bu oturumda 1,65 milisaniyedir. Süreyi çıkarma belirler.

## Literatür, kendi donanımları

Becerra-Suarez 4 karelik ileri geçişi, çözümleme hariç, mean pooling için 9,16 ± 0,96 ms, GRU için 10,10 ± 1,10 ms ve Transformer için 9,57 ± 1,25 ms yazar. Parametre sayıları 4,34, 4,73 ve 5,39 milyondur. Donanım adı çıkarılan metinde yoktur. Üstek, kendi gösteriminde 0,1 saniye ve 10 FPS yazar. Bu sayılar bizim ölçümümüz değildir.
