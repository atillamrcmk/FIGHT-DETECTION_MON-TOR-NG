# Harici veri kümeleri ve genelleme

Bu oturumda hiçbir harici video indirilmedi. Çapraz küme skoru üretilmedi. Bağdaştırıcı `research/datasets/external_adapters.py` beş küme için de `blocked` döner ve manifest yazmaz.

## RWF-2000

Cheng, Cai ve Li depo metni videoyu sitede tutmadığını söyler. SMIIP koşulları onaysız yeniden dağıtımı yasaklar. Zenodo 10.5281/zenodo.15687512 kaydı Creative Commons Attribution 4.0 görünür. Aynı içeriğin iki koşulla dolaşması nedeniyle kopya alınmadı. Durum: blocked.

## RLVS

Kaggle kaydı `mohamedmustafa/real-life-violence-situations-dataset` lisansı "Data files © Original Authors" olarak görünür. İstenen atıf Soliman ve diğerleri, ICICIS 2019. Açık bir yeniden kullanım lisansı doğrulanmadı. Becerra-Suarez ve diğerleri bu kümeden AIRTLab'e uyarlamasız aktarımda CNN-Transformer için doğruluk 0,6533 ± 0,0092 ve MCC 0,0505 ± 0,0396 yazar. Bu onların sayısıdır. Durum: blocked.

## UBI-Fights

Degardin ve Proença, desen tanıma mektubunda kümenin araştırma topluluğunca özgürce kullanılabileceğini yazar. Laboratuvar sayfası http://socia-lab.di.ubi.pt/EventDetection/ indirme bağlantısı sunar: 1000 video, 216 kavga, 784 normal, kare düzeyinde etiket, 640×360, 30 fps. Videolar YouTube ve LiveLeak kaynaklıdır. Standart bir lisans adı ve üçüncü taraf klip izni doğrulanmadı. Yaklaşık 80 saatlik kopya indirilmedi. Durum: blocked.

## Hockey Fight

Nievas, Deniz, Bueno ve Sukthankar, CAIP 2011, DOI 10.1007/978-3-642-23678-5_39. Metin 1000 klibin yazarlardan istenerek paylaşıldığını yazar. Kopya alınmadı. Durum: blocked.

## Re-DID

Proje sayfası https://loki.disi.unitn.it/~ReDID/ 30 YouTube videosu tarif eder. Sayfadaki bibtex Rota, Conci, Sebe ve Rehg, ICIP 2015'tir. DOI sayfada yoktur. İndirme koşulu netleşmedi. Durum: blocked.

## Protokol, uygulanmadı

Erişim açılırsa protokol şudur: hedef kümenin resmi test bölümü model seçiminden önce dondurulur. Kaynak kümede eğitilen model hedefte yeniden eğitilmez, eşik aranmaz ve özellik seçilmez. Birim video ise olay veya kamera grubu hedef manifestte varsa korunur. Bu çalıştırılmadığı için genelleme skoru yoktur.

AIRTLab içinde eğitimden doğrulamaya geçiş, harici genelleme değildir. Dondurulmuş modelin doğrulama dengeli doğruluğu 0,798913, kilitli testte 0,746377'dir. Bu düşüş tek bir iç bölümün değişkenliğidir.
