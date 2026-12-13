# FAZ 24–30 yönetici özeti

Tarih: 2026-11-29. Bu özet ölçülen dosyalara dayanır. Eğitim, eski doğrulama, geliştirme seçimi, geliştirme onayı, kilitli AIRTLab testi ve harici sıfır-atış ayrı tutulmuştur.

## İlk bakış

- Araştırılan veri kümesi: 8. RWF-2000, RLVS, UBI-Fights, Surveillance Camera Fight, Violent-Flows, Hockey Fight, UCF-Crime, Re-DID.
- İndirilen veri kümesi: 1. Yazarların GitHub deposundaki Surveillance Camera Fight kümesi. 300 video, yaklaşık 87 MB. Üçüncü taraf kopya kullanılmadı.
- Geçerli video: 300 klibin tamamı okundu. Şiddet 150, şiddet değil 150. Kaynak grup 74. Eğitimde kullanılmadı.
- Bu fazda eğitilen yeni sinir ağı: 0. Lojistik başlıklar yalnızca AIRTLab seçim gruplarında, önceden yazılmış protokolle oturtuldu.
- Geliştirme seçiminde kalan görüntü adayı: EfficientNet-B0, 16 kare, ortalama ve standart sapma. Seçim dengeli doğruluk 0,912727.
- Geliştirme seçiminde kalan birleştirme adayı: poz, EfficientNet-B0 ve R3D-18 lojistik yığını. Seçim kat ortalaması 0,933182.
- Geliştirme onayında en yüksek F1: yığın 0,931034. EfficientNet onayı 0,912281. Onay, seçimi değiştirmez.
- Harici sıfır-atışta en yüksek nokta tahmin: ResNet18 dengeli doğruluk 0,716667. Bu sayı model seçmez. ResNet18 eksi canlı kural farkının grup bootstrap aralığı sıfırı içerir.
- Harici kümede dondurulmuş HGB, canlı 40/70 kuralının altındadır. Farkın aralığı sıfırı dışlar.
- Görüntü kapanması dayanıklılığı bu fazda artırılmadı. FAZ 23 ölçümü duruyor: merkezi kapanmada dengeli doğruluk 0,553571.
- Zamansal olay lokalizasyonu ölçülmedi. CONFIRMED insan aralığı 0.
- Desteklenen iddia: AIRTLab üzerinde seçilen modeller, yeniden eğitim olmadan bu YouTube gözetim kliplerinde şansın üstünde skor üretir ve geliştirme skorları bu kümeye taşınmaz.
- Desteklenmeyen iddia: literatürün en iyi modeli olmak, kurum kamerasında doğrulanmak, çok veri setli eğitimin yararı, zamansal mAP.

## Sonuçların ayrımı

| Katman | Ne ölçer | Kullanım |
| --- | --- | --- |
| Eğitim içi | HGB eğitim BA 1,000 | Başarı değildir |
| Eski doğrulama | HGB BA 0,798913 | Daha önce görüldü. Bağımsız değildir |
| Geliştirme seçimi | EfficientNet BA 0,912727. Yığın kat BA 0,933182 | Aday burada seçildi |
| Geliştirme onayı | EfficientNet BA 0,857143, F1 0,912281. Yığın BA 0,875000, F1 0,931034 | Bir kez bakıldı. Sıralamayı değiştirmedi |
| Kilitli AIRTLab testi | Yalnızca baseline, dondurulmuş HGB ve çoğunluk. HGB BA 0,746377 | FAZ 20. Bu fazda yeniden açılmadı |
| Harici sıfır-atış | Surveillance Fight, 300 klip, 74 grup | Eğitim, eşik ve model seçimi yok |

## Harici sıfır-atış

Protokol, skorlar görülmeden sabitti: AIRTLab seçim gruplarında oturt, eşik 0,5, hedef kümede eğitim yok, kalibrasyon yok, birleştirme ağırlığı yok. Dosya `research/results/EXP-026-ZERO-SHOT/surveillance_fight.json`. Süre 725,5 saniye. HGB SHA-256 önce ve sonra `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796`.

| Model | Dengeli doğruluk | F1 | MCC | ROC-AUC |
| --- | ---: | ---: | ---: | ---: |
| ResNet18 16 mean+std | 0,716667 | 0,740061 | 0,440529 | 0,774667 |
| Canlı alarm kuralı 40/70 | 0,710000 | 0,666667 | 0,434959 | 0,788889 |
| Poz + RGB + R3D yığını | 0,710000 | 0,732308 | 0,425958 | 0,793067 |
| EfficientNet-B0 16 mean+std | 0,683333 | 0,736842 | 0,401353 | 0,719200 |
| R3D-18 | 0,660000 | 0,681250 | 0,322883 | 0,718933 |
| Poz lojistiği | 0,640000 | 0,571429 | 0,295540 | 0,717289 |
| Dondurulmuş HGB | 0,613333 | 0,579710 | 0,229625 | 0,669778 |
| MobileNetV3-Large | 0,593333 | 0,651429 | 0,197990 | 0,677244 |

Canlı kuralın ROC değeri, alarm sayısından değil, maksimum riskin 100'e bölünmesinden gelir. Bu bir olasılık değildir. Brier skoru boş bırakıldı.

Gruplu eşleştirilmiş bootstrap, 1000 tekrar, tohum 23: ResNet18 eksi EfficientNet, ResNet18 eksi canlı kural, yığın eksi ResNet18, yığın eksi EfficientNet ve yığın eksi canlı kural aralıkları sıfırı içerir. HGB eksi canlı kural ortalaması −0,095678, aralık −0,159231 ile −0,034621, sıfırı dışlar. Harici kümede derin modeller canlı kuralı anlamlı biçimde geçmedi. HGB bu kümede canlı kuralın gerisinde kaldı.

## Önceki modeller

AIRTLab kilitli testinde HGB, kural tabanlı baseline'dan yüksektir: dengeli doğruluk farkı +0,151268, grup bootstrap aralığı 0,017315–0,303586. Bu kazanç Surveillance Fight kümesine taşınmadı. Geliştirme seçimindeki EfficientNet ve yığın, kendi onay skorlarının altındadır: EfficientNet 0,857143'ten 0,683333'e, yığın 0,875000'den 0,710000'e düşer. Aynı mimari ve aynı eşik kullanıldı. Düşüş alan kaymasıdır. 300 klip 300 bağımsız olay değildir.

## Kullanıcı adımı isteyen işler

RWF-2000 için SMIIP yazılı izni, Zenodo kopyası olmadan. RLVS için Kaggle hesabı ve açık yeniden kullanım lisansı. UBI-Fights resmi konağı bu makinede çözülmedi. Violent-Flows formu kişisel bilgi ister. Hockey Fight yazar isteği. UCF-Crime lisans adı yok. Re-DID lisans cümlesi yok. İnsan zaman aralığı hâlâ yok. Ayrıntı `BLOCKERS.md`.
