# Engeller

## Harici kümeler

Beş küme de indirilmedi. Skor yok. Kullanıcının yapacağı işlemler:

1. RWF-2000. SMIIP veya Cheng, Cai ve Li'den yeniden dağıtım iznini yazıyla alın. Depo videoyu barındırmadığını söyler. Zenodo 10.5281/zenodo.15687512 CC BY kaydı, deponun yeniden dağıtım yasağıyla çelişir. İzin tek bir koşulda netleşmeden dosyayı indirmeyin. README'de aktarılan DOI 10.1109/ICPR48806.2021.9412502 bu oturumda yeniden açılmadı.
2. RLVS. Kaggle `mohamedmustafa/real-life-violence-situations-dataset` lisansı "Data files © Original Authors". Soliman ve diğerleri, ICICIS 2019 atfı bir kullanım lisansı değildir. Yazarlardan açık yeniden kullanım izni alın, sonra indirin.
3. UBI-Fights. http://socia-lab.di.ubi.pt/EventDetection/ indirme bağlantısı sunar ve araştırma kullanımından söz eder. Videolar YouTube ve LiveLeak kaynaklıdır. SOC Lab'den üçüncü taraf klip iznini ve lisans adını yazılı alın. Yaklaşık 80 saatlik kopyayı izinsiz indirmeyin.
4. Hockey Fight. Nievas, Deniz, Bueno ve Sukthankar, DOI 10.1007/978-3-642-23678-5_39. Klipler yazar isteğiyle paylaşılır. Yazarlara yazın. Academic Torrents kopyasını kullanmayın.
5. Re-DID. https://loki.disi.unitn.it/~ReDID/ indirme koşulunu ve DOI'yi sayfada göstermez. Rota, Conci, Sebe ve Rehg'den koşulu yazılı alın. YouTube videolarını sayfadan toplamayın.

İzin dosyası depoya konunca bağdaştırıcı `available` yapılabilir. O zamana kadar manifest yazılmaz.

## Çalıştırılmayan modeller

R(2+1)D-18 çıkarılmadı. VideoMAE indirilmedi. R3D-18 seçim BA 0,853333, RGB adayı 0,912727. İkinci bir tam video çözümlemesi ve ek bir kütüphane bu farkı kapatmak için açılmadı.

Kısmi EfficientNet ince ayarının tek kat, tek epoch pilotu tutulan BA 0,500000 verdi. 34 video, 407,23 saniye. Tam ince ayar sürdürülmedi. Dondurulmuş omurga aday olarak kaldı.

## Etiket ve test

İnsan aralık kuyruğu `research/phase_11/LABELING_QUEUE.md` duruyor. `intervals.jsonl` içinde CONFIRMED MANUAL aralık yok. Zamansal mAP hesaplanmadı. Video düzeyi modelin kısa pencerelere uygulanması doğrulanmış lokalizasyon sayılmaz.

Kilitli 70 test videosu açılmadı. Dondurulmuş HGB dosyası değiştirilmedi. SHA-256 bu oturumda yeniden `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796` olarak okundu. Boyut 179.568 bayt.

Eski doğrulamadaki 0,906 eşit ortalama, seçim hedefi yapılmadı.
