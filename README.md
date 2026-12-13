# Kavga Analizi

Kayıtlı güvenlik kamerası videolarını tarayan, olası kavga anlarını bulan ve her an için kısa klip çıkaran masaüstü uygulaması. Son kararı her zaman kullanıcı verir.

- Yalnızca yerel bilgisayarda çalışır. Video dışarı gönderilmez, analiz için internet gerekmez.
- Kimlik, yüz, suçluluk veya sorumluluk hakkında sonuç üretmez.
- Araştırma aşamasındadır, **saha kullanımına hazır değildir**.

![Klip inceleme ekranı](docs/images/3_inceleme.jpg)

*Ekran görüntülerindeki film: Charlie Chaplin, The Champion (1915), kamu malı.*

**İçindekiler:** [Kurulum](#kurulum) · [Kullanım](#kullanım) · [Nasıl çalışır](#nasıl-çalışır) · [Başarı](#başarı) · [Sınırlar](#sınırlar) · [Canlı kamera uygulaması](#canlı-kamera-uygulaması) · [Klasör yapısı](#klasör-yapısı) · [Gizlilik ve sorumluluk](#gizlilik-ve-sorumluluk)

## Kurulum

Windows ve Python 3.12 ile denendi. NVIDIA ekran kartı önerilir.

1. Depoyu indirin ve paketleri kurun:

   ```powershell
   git clone https://github.com/atillamrcmk/FIGHT-DETECTION_MONiTORiNG.git
   cd FIGHT-DETECTION_MONiTORiNG
   py -3.12 -m venv .venv-research
   .venv-research\Scripts\python.exe -m pip install -r research\long_video\requirements.txt
   ```

2. Model dosyasını indirin: [SLOWFAST_8x8_R50.pyth](https://dl.fbaipublicfiles.com/pytorchvideo/model_zoo/kinetics/SLOWFAST_8x8_R50.pyth). `%USERPROFILE%\.cache\torch\hub\checkpoints` klasörüne koyun.
3. `Kavga Analizi.cmd` dosyasına çift tıklayın.

Komut satırı kullanımı ve çıktı dosyaları: [kullanım kılavuzu](research/long_video/README_TR.md).

## Kullanım

**1. Video seçin.** "Dengeli" veya "Hassas" taramayı belirleyip **Analizi başlat** düğmesine basın.

![Video seçme ekranı](docs/images/1_video_sec.jpg)

**2. Taramayı izleyin.** Görüntü ve şüphe grafiği canlı ilerler. Taramayı durdurup sonra kaldığı yerden sürdürebilirsiniz.

![Tarama ekranı](docs/images/2_tarama.jpg)

**3. Klipleri inceleyin.** Her klip için **Kavga var**, **Kavga yok** veya **Emin değilim** seçin. Kararlar kaydedilir.

**4. Kararın nedenini görün.** **Analizi adım adım izle**, modelin baktığı bölgeyi ve verdiği skoru gösterir.

![Adım adım analiz ekranı](docs/images/4_adim_adim.jpg)

## Nasıl çalışır

1. Video 2 saniyelik parçalara bölünür ve her parçada en hareketli bölge bulunur.
2. SlowFast R50 modeli bu bölgeye kavgaya benzerlik skoru verir.
3. Yakın saniyelerin ortalaması eşiği geçince şüpheli an başlar, skor düşünce biter.
4. Her şüpheli an için klip hazırlanır ve kullanıcının kararına sunulur.

Analiz Python ve PyTorch, ekranlar React ve TypeScript ile yazılmıştır. Ayrıntı: [mimari](research/long_video/MIMARI.md).

## Başarı

Ayarlar dondurulduktan sonra modeller test videolarında bir kez ölçüldü. Test 4 canlandırma kavgası ve 1,83 saat uzun normal kayıt içerir.

| Model ("Dengeli") | Bulunan kavga | Saat başına yanlış alarm | Temporal mAP | Hız (RTX 3060 Laptop) |
| --- | --- | --- | --- | --- |
| **SlowFast R50 (uygulamadaki)** | 4 / 4 | 19,6 | 0,318 | Gerçek zamanın 8,1 katı |
| X3D-M | 4 / 4 | 10,4 | 0,236 | 11,8 katı |
| VadCLIP | 2 / 4 | 0 | 0,690 | 20,3 katı |

Yalnızca 4 kavga olduğu için bu tablo genel bir başarı oranı vermez. 4'te 4 sonucunun yüzde 95 güven aralığı 0,51 ile 1,00 arasıdır. Uygulamadaki model geliştirme verisinde seçildi ve test sonucuna bakılarak değiştirilmedi.

Kısa kliplerde ölçülen dengeli doğruluk aşağıdadır. Her satır farklı bir modeldir ve uzun video başarısını göstermez.

| Veri | Model | Sonuç | Not |
| --- | --- | --- | --- |
| Bus Violence (otobüs içi kamera) | SlowFast R50 | yüzde 90,2 | Geliştirme sonucu, bağımsız test değil |
| AIRTLab (laboratuvar, 70 video) | İskelet özellikleri + HGB | yüzde 74,6 | Kilitli test. Kural tabanlı sürüm: yüzde 59,5 |
| Surveillance Camera Fight | ResNet18 | yüzde 71,7 | Bu veriyle eğitilmeden, denenenlerin en iyisi |

Ayrıntı: [sonuç raporu](research/long_video/RAPOR_TR.md) ve [model karşılaştırması](research/long_video/MODEL_KARSILASTIRMA.md).

## Sınırlar

- Yanlış alarm yüksektir. Merdiven çıkanlar ve kapıdan geçen gruplar da işaretlenebilir.
- Klip çıkmaması, kavga olmadığının kanıtı değildir.
- Gerçek olay, gece, kızılötesi ve yoğun kalabalık görüntülerinde ölçüm yapılmadı.
- Skor, doğruluk yüzdesi değildir ve kameradan kameraya değişir.

Yanlış alarmı azaltmak için SlowFast ve VideoMAE V2'yi birleştiren ikinci sürüm hazırlanıyor. Henüz eğitilmedi ve uygulamada kullanılmıyor.

## Canlı kamera uygulaması

`project/` klasöründe ayrı bir uygulama vardır. Kamera, video dosyası veya RTSP yayınında kişileri ve vücut duruşlarını YOLO Pose ile izler, risk skoru üretir ve NORMAL, UYARI veya ALARM gösterir.

| Bölüm | İşi |
| --- | --- |
| FIGHT | Ani hareket, yakınlaşma ve gruplaşmayı değerlendirir |
| MONITORING | Uzun hareketsizlik, çökme ve duruş değişikliğini değerlendirir |
| Olay inceleme | Bir olayın birden fazla videosunu birlikte inceler, JSON, CSV ve PDF rapor yazar |

```powershell
cd project
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m app.main
```

Yalnızca olay incelemeyi açmak için son satırda `app.main` yerine `app.incident_analysis` yazın. Ayrıntı: [olay inceleme kılavuzu](USER_GUIDE_TR.md).

## Klasör yapısı

| Klasör | İçerik |
| --- | --- |
| `research/long_video/` | Kavga Analizi uygulaması |
| `research/` | Deneyler, veri bildirimleri, ayarlar ve sonuçlar |
| `project/` | Canlı kamera ve olay inceleme uygulaması |
| `docs/` | [Araştırma özeti](docs/restructuring/EXECUTIVE_SUMMARY_TR.md), [test kuralları](docs/restructuring/CCTV_BENCHMARK_PROTOCOL.md) ve [yol haritası](docs/restructuring/RESEARCH_ROADMAP.md) |
| `archive/` | Kullanılmayan eski deneyler |

Videolar ve büyük model dosyaları depoda yoktur. Kavga Analizi testleri:

```powershell
.venv-research\Scripts\python.exe -m pytest research\tests\test_long_video.py research\tests\test_web_app.py -q
```

## Gizlilik ve sorumluluk

Bu depo bağımsız bir yazılım ve araştırma çalışmasıdır. Hiçbir kamu kurumunun resmî ürünü değildir ve bir kurumun kamera sistemini, güvenlik düzenini veya prosedürlerini anlatmaz.

Çıktılar yalnızca yetkili personelin inceleyeceği önerilerdir. Kesin olay tespiti, hukuki değerlendirme veya otomatik karar olarak kullanılamaz. Gerçek kurum kullanımı için kurumsal izin, hukuki değerlendirme ve saha doğrulaması gerekir.

## Geliştirici

**Atilla Mercimek**, Yazılım Mühendisi
