# Disk kullanımı

Ölçüm birimi bayttır. `.git` hariçtir. Git klasörü ayrıca 93,9 MiB ölçüldü ve taahhüt yazılmadığı için aynı kaldı.

## Toplam

| An | Bayt | Yaklaşık |
| --- | --- | --- |
| Temizlik öncesi | 25.591.082.657 | 24.405,6 MiB |
| Kod ve protokol eklendikten, bytecode temizlendikten sonra | 25.592.016.096 | 24.406,5 MiB |
| Geçici ölçüm dosyası silindikten sonra | 25.592.011.947 | 24.406,4 MiB |

Net artış 929.290 bayttır. Artış yeni protokol, yürütücü ve belgelerden gelir. Ham veri ve önbellek küçülmedi.

## Sınıflar

| Sınıf | Önce | Sonra | Dosya önce | Dosya sonra |
| --- | --- | --- | --- | --- |
| Ham veri setleri | 21.131.044.097 | 21.131.044.097 | 3.711 | 3.711 |
| Sanal ortam | 3.857.386.383 | 3.857.386.383 | 32.465 | 32.465 |
| Gömü önbelleği | 455.713.613 | 455.713.613 | 7.709 | 7.709 |
| Pose önbelleği | 101.623.053 | 101.623.053 | 280 | 280 |
| Deney sonuçları | 31.038.022 | 31.038.022 | 803 | 803 |
| YOLO Pose ağırlığı | 6.832.633 | 6.832.633 | 1 | 1 |
| Uygulama dosyaları | 1.065.267 | 1.065.267 | 83 | 83 |
| Kaynak, manifest, rapor | 3.683.462 | yaklaşık 4,70 MiB | 289 | 306 civarı |
| Geçici bytecode | 1.105.579 | yaklaşık 0,71 MiB | 144 | 123 |
| Arşiv | 0 | 0,02 MiB | 0 | 5 |
| Diğer kök dosyalar | 1.590.548 | 1.590.548 | 8 | 8 |

Son sınıf satırlarındaki "yaklaşık" değerler, ikinci ölçümün yuvarlanmış MiB çıktısıdır. Toplam satırı bayt olarak tamdır.

## Gömü önbelleği

| Klasör | MiB | Dosya |
| --- | --- | --- |
| efficientnet_b0_16 | 20,4 | 281 |
| efficientnet_b0_32 | 40,7 | 281 |
| mobilenet_v3_large_16 | 15,3 | 281 |
| phase33 | 127,2 | 2.688 |
| r3d_18_16 | 0,7 | 281 |
| resnet18_16 | 8,1 | 281 |
| surveillance_efficientnet_b0_16 | 21,7 | 300 |
| surveillance_mobilenet_v3_large_16 | 16,3 | 300 |
| surveillance_r3d_18_16 | 0,6 | 300 |
| surveillance_resnet18_16 | 8,5 | 300 |
| vid_efficientnet_b0_16 | 175,0 | 2.416 |

Farklı çözünürlük ve veri seti klasörleri aynı ağırlığın kopyası değildir. Ağırlık dosyalarında tekrar eden SHA-256 bulunmadı.

## Neden önbellek silinmedi

Pose, RGB ve video önbellekleri yayımlanmış deneylerin girdisidir. Tarifler `research/configs/cache_recipes.json` içindedir. Silmek mevcut sayıların bu makinede yeniden üretilmesini, yeniden çıkarım yapmadan imkansız kılar. Bu yüzden `REGENERABLE_CACHE` olarak işaretlendiler ve yerinde bırakıldılar.

Ham veri setleri silinmedi. Dondurulmuş HGB ve başarısız deney sonuçları silinmedi.
