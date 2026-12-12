# Akademik taslak, sürüm 3

Bu bir yayın değildir. Yazılmayan deney tamamlanmış gibi anlatılmaz.

Başlık: Robust Multimodal Video Violence Detection: A Cross-Dataset Evaluation of Spatial, Pose and Spatiotemporal Representations

Türkçe başlık: Dayanıklı Çok Modlu Video Şiddet Tespiti: Uzamsal, İskelet ve Uzamsal-Zamansal Temsillerin Veri Setleri Arası Değerlendirilmesi

## Özet

AIRTLab videolarında, olay gruplarını bölen bir seçim protokolüyle dondurulmuş görüntü ve poz adayları karşılaştırıldı. Seçilen tekil görüntü adayı EfficientNet-B0, 16 kare, ortalama ve standart sapma havuzudur. Seçim dengeli doğruluk 0,912727. Aynı protokolde poz, bu görüntü adayı ve R3D-18 lojistik yığını seçim kat ortalamasında 0,933182 verdi. Onay farkı bir videodur. Yazarların paylaştığı 300 kısa gözetim klibinde, aynı başlıklar yeniden eğitim olmadan skorlandı. En yüksek harici nokta tahmin ResNet18 için 0,716667 oldu. Eşleştirilmiş grup aralığı, bu farkın canlı 40/70 kuralından veya EfficientNet'ten ayrıldığını göstermedi. Dondurulmuş histogram gradyan artırma modeli aynı kliplerde canlı kuralın altında kaldı. Çok veri setli eğitim ve zamansal mAP ölçülmedi.

## Giriş

Kısa video kliplerinde şiddet etiketi, olayın başlangıcını bulmak ve bir kişinin riskini söylemek ayrı problemlerdir. Bu çalışma sahne düzeyindeki video etiketinde kalır. Canlı eşikler ve dondurulmuş klasik model değiştirilmedi.

## İlgili çalışma

Sernani ve diğerleri AIRTLab üzerinde 16 karelik parçalar bildirir. Bu birim bizim video ve grup birimimiz değildir. Becerra-Suarez ve diğerleri kendi video ayrımında EfficientNet tabanlı modeller bildirir. RLVS'ten AIRTLab'e uyarlamasız aktarım onların ölçümüdür. RLVS bu çalışmada indirilmedi. Aktı ve diğerleri gözetim klibi kümesini yazar deposunda paylaşır. Onların tespit skorları bu taslağa sayı olarak yazılmadı. Cheng, Cai ve Li RWF-2000 kümesini tanımlar. Videolar resmi depoda yoktur ve burada kullanılmadı.

## Araştırma soruları

On soru `SCIENTIFIC_CONTRIBUTION.md` içindedir. Desteklenen ve desteklenmeyen iddialar orada ayrılır.

## Malzeme ve yöntem

Görüntü ağları torchvision ImageNet ağırlıklarıdır. Sınıflandırıcı katman kimlik olarak alınır. 16 kare gömülür, ortalama ve standart sapma birleştirilir, dengeli lojistik regresyon oturtulur. R3D-18 Kinetics-400 ağırlığıdır. Poz özellikleri mevcut iskelet hattından gelir ve dövüş sınıflandırıcısı kapalıdır, bu yüzden `fight_model_score` sıfırdır. Eşik 0,5. Canlı kural uyarı 40 ve alarm 70 kullanır. Birincil metrik dengeli doğruluktur.

## Veri kümeleri

AIRTLab geliştirme ve kilitli test ayrımı tohum 42 ile olay gruplarına göredir. Test 70 videosu bu fazda açılmadı. Surveillance Fight 300 klip, 150 ve 150, 74 kaynak grup, toplam 646,008 saniye. Alan YouTube gözetim klibidir. Diğer yedi küme indirilmedi.

## Değerlendirme protokolü

Seçim, AIRTLab eğitim gruplarının tohum 23 bölümünde GroupKFold ile yapılır. Onay bir kez skorlanır. Harici küme eğitim ve eşik öğrenmesine kapalıdır. Harici skor sıralamayı değiştirmez.

## Temel modeller

Canlı alarm kuralı, dondurulmuş HGB, poz lojistiği, EfficientNet-B0, MobileNetV3-Large, ResNet18, R3D-18 ve üç kollu lojistik yığın skorlandı.

## Önerilen yöntem

Bu faz yeni bir mimari önermez. FAZ 23 seçimi korunur. Harici sonuç, o seçimin her gözetim klibine taşınmadığını gösterir.

## Deneysel sonuçlar

Geliştirme ve kilitli test sayıları FAZ 20 ve FAZ 23 raporlarındadır. Bu faz onları yeniden üretmek için deneyi tekrarlamadı.

## Veri kümeleri arası değerlendirme

Yalnızca AIRTLab'ten Surveillance Fight'a sıfır-atış ölçülmüştür. Matris `CROSS_DATASET_MATRIX.csv`. Diğer hedefler engellidir ve boştur.

## Dayanıklılık

Yeni dayanıklılık deneyi yoktur. Merkez kapanması dengeli doğruluk 0,553571 olarak FAZ 23'te durur.

## Hesaplama

300 klibin gömülmesi model başına yaklaşık 59–71 saniye sürdü. Poz hattı 426,6 saniye sürdü. Tepe VRAM gömme sırasında 139–223 MB ölçüldü. Tepe RAM yazılmadı.

## Ablasyon

Bu fazda yeni ablasyon yoktur. Harici yığının R3D'siz hali ölçülmedi.

## Tartışma

Geliştirmede önde olan model, harici nokta tahminde önde değildir. Aralıklar bu sıralama farkını ayırmaz. Canlı kural yüksek özgüllük ve düşük hatırlama ile durur. Derin modeller daha çok şiddet klibini yakalar ve daha çok yanlış pozitif üretir. HGB'nin AIRTLab test kazancı bu kliplere geçmemiştir.

## Etik

Kimlik, biyometri, niyet, suç veya disiplin kararı üretilmedi. Skorlar olay olasılığı değildir. YouTube klipleri yeniden dağıtılmaz. Kurum kaydı kullanılmadı.

## Sınırlar

Tek harici küme. Klipler bağımsız olay değildir. İnsan zaman aralığı yoktur. Literatür skorları farklı birimlerdedir. İnce ayar pilotu daha önce çökmüştür ve tekrarlanmamıştır.

## Sonuç

Dondurulmuş adaylar başka bir gözetim klip kümesinde çalıştırılabildi. Geliştirme başarısı o kümede korunmadı. Çok veri setli eğitim ve zamansal lokalizasyon için izinli ek veri ve insan aralığı gerekir.

## Kaynaklar

`REFERENCES.bib` ve `LITERATURE_BENCHMARK.csv`.
