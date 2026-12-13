# CCTV kıyas protokolü

Kimlik: `cctv_violence_benchmark_v1`. Makine kaydı: `research/configs/cctv_benchmark.json`. Hesap: `research.evaluation.cctv_metrics`.

Bu protokol, başka bir makalenin accuracy veya parça düzeyi F1 sayısıyla aynı ölçüm değildir. Farklı ayrım, etiket birimi veya veri setindeki sayı doğrudan sıralanmaz.

## Birim

Varsayılan birim, etiketi video olan kısa kliptir. Pozitif sınıf `VIOLENT` olur. Karar eşiği, değerlendirilen bölmede öğrenilmiş olmalıdır. Kilitli test, eşik aramak için kullanılamaz.

## Birincil metrik

Dengeli doğruluk: duyarlılık ve özgüllüğün aritmetik ortalaması.

## İkincil metrikler

- F1
- Duyarlılık (recall)
- Kesinlik (precision)
- Özgüllük
- MCC
- ROC-AUC
- PR-AUC
- Video başına analiz süresi
- Tepe VRAM
- Tepe RAM
- Başarısız analiz oranı: başarısız analiz / denenen analiz

## Yalnızca uzun referans videoda

Şu iki ölçü, olay zamanı işaretlenmiş uzun videoda ayrıca raporlanabilir:

- Saat başına yanlış alarm
- Tespit gecikmesi

`evaluation_unit` değeri `short_clip` iken bu alanlar `null` döner. Kısa kliplerin yanlış pozitif sayısı saat başına saha alarmına ölçeklenmez. Mevcut AIRTLab, Surveillance Fight ve VID klipleri bu ölçü için kaynak değildir.

## Karşılaştırma kuralları

1. Aynı protokol, aynı kilitleme ve aynı metrik olmadan iki model sıralanmaz.
2. AIRTLab kilitli testi, Surveillance Fight harici testi ve VID kilitli testi model seçmek veya eşiği oynatmak için açılmaz.
3. VID geliştirme eğitimi `vid_development_v2` eğitilebilir listesini kullanır. Seed 31 tarihsel kayıttır.
4. İç doğrulama bir test başarısı olarak yazılmaz.
5. Çıktı sahne sınıfı ve inceleme gözlemidir. Kimlik, suçluluk, niyet ve disiplin kararı üretilmez.
6. Canlı FIGHT eşikleri 40 ve 70, bu kıyasın parçası olarak değiştirilmez.

## Kaynak ve maliyet

Her satır model kimliğini, veri setini, ayrımı, eşik kuralını, video sayısını, grup sayısını, birincil metriği, ikincil metrikleri, video başına süreyi, tepe belleği ve başarısız analiz oranını yazar. Uzun video alanları boş kalabilir. Boş alan, kısa klipten türetilmiş sayı ile doldurulmaz.
