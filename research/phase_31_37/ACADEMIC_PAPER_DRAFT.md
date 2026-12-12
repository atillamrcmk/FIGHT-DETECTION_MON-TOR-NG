# Akademik taslak

Bu bir yayın değildir. Yazılmayan deney tamamlanmış gibi anlatılmaz. En iyi model iddiası yoktur.

Başlık: Cross-Dataset Training Did Not Improve Violence Detection on the Development Split

Türkçe başlık: Çok veri setli eğitim, geliştirme ayrımında şiddet tespitini iyileştirmedi

## Özet

AIRTLab geliştirme gruplarında seçilen EfficientNet-B0 lojistik başlığı, 16 karenin ortalaması ve standart sapması ile seçim kat dengeli doğruluğunda 0,912727 verir. Aynı protokolde poz, bu başlık ve R3D-18 yığını 0,933182 verir. Onayda yığın 0,875000, EfficientNet 0,857143'tür. Fark bir videodur.

Bu faz, lisansı kayıtlı VID bulanık RGB kümesinin 2416 geliştirme videosunu aynı dondurulmuş özniteliğe ekledi. Birleşik eğitim seçim kat BA'yı 0,849545'e düşürdü. Eşleştirilmiş grup aralığı −0,116071 ile −0,002373 arasındadır. Veri seti ağırlığı daha da düşürdü. İki yönlü aktarım 0,688401 ve 0,632134 verdi. VID içi çapraz doğrulama 0,962705'tir ve canlandırılmış kliplere aittir.

Eğitim sırasında kontrast artırma ve kural skorunun yığına eklenmesi nokta tahminini yükseltti. İki karşılaştırmanın eşleştirilmiş aralıkları sıfırı içerir. Yeni aday dondurulmadı. Kilitli AIRTLab testi ve Surveillance Fight seçime kapalı kaldı. Zamansal mAP ölçülmedi.

## Giriş

Kısa video etiketi, olayın zamanını bulmak ve bir kişinin riskini söylemek ayrı problemlerdir. Bu çalışma video etiketinde kalır. Canlı eşikler ve dondurulmuş histogram gradyan artırma modeli değiştirilmedi. Sistem kimlik, suçluluk, niyet veya disiplin kararı vermez.

## İlgili çalışma

Sernani ve diğerleri AIRTLab üzerinde parça doğruluğu bildirir. Birim bizim video birimimiz değildir. Becerra-Suarez ve diğerleri kendi ayrımında EfficientNet tabanlı sayılar bildirir. RLVS bu çalışmada indirilmedi. Aktı, Tataroğlu ve Ekenel gözetim klibi kümesini paylaşır. Cheng, Cai ve Li RWF-2000 kümesini tanımlar. Videolar resmi depoda yoktur. Mahi, Eshita, Chowdhury, Rahman ve Helaly, Data in Brief, DOI 10.1016/j.dib.2024.110875, 3020 kliplik VID kümesini tanımlar. Veri DOI 10.7910/DVN/N4LNZD. Onların model skorları bu taslağa yazılmadı.

## Malzeme

AIRTLab bölümü tohum 42, olay gruplu, 210, 70 ve 70 videodur. Test 70 videosu açılmadı. Seçim protokolü tohum 23, 84 grup ve 168 video, onay 21 grup ve 42 videodur. VID tohum 31 ile 2416 geliştirme ve 604 kilitli teste ayrıldı. Kilitli VID testi gömülmedi. Surveillance Fight 300 klip, 74 grup, bütünü harici testtir ve bu fazda yeniden skorlanmadı.

VID makalesi 72 katılımcı ve 1510 şiddet, 1510 şiddetsiz klip bildirir. Dosya sayımız bu sınıf sayılarıyla uyuşur. Dosya adında katılımcı kimliği yoktur. 25 dosya çifti aynı SHA-256 değerini paylaşır. 7 çift kilitli bölümü keser.

## Yöntem

Görüntü ağları torchvision ImageNet ağırlıklarıdır. Sınıflandırıcı kimlik alınır. 16 kare gömülür. Lojistik regresyon sınıf ağırlığı dengeli, `max_iter` 2000, `random_state` 42. Birleşik eğitimde veri seti ağırlığı, her kümenin ağırlık toplamını 1 yapar. Artırma yalnız eğitim katlarındadır. Birleştirme iç kat dışı skor kullanır. Birincil metrik dengeli doğruluktur. Eşleştirilmiş grup bootstrap 1000 tekrar ve tohum 23'tür. Eşik 0,5'tir.

Epoch eğitimi yapılmadı. Checkpoint ve erken durdurma `lbfgs` lojistiğine uygulanmaz. RTX 3060 6 GB sınırında tek GPU işi çalıştı. Ölçülen tepe VRAM, VID gömmede 194 MB, artırmada 239 MB düzeyindedir.

## Sonuçlar

Birleşik eğitim genellemeyi artırmadı. Kural kolu eşleştirilmiş aralıkta ek kazanç vermedi. Bozulma artırımı güvenilir bir dayanıklılık kazancı vermedi. Ayrıntılı tablolar bu klasörün sonuç dosyalarındadır. Karşılaştırma CSV'si aynı klasördedir.

## Sınırlar

VID içi skor, katılımcı sızıntısı ve tam kopyalar nedeniyle bağımsız bir test değildir. Orta kare dhash yakınlıkları aynı dosya değildir. Tam özet kesişimi kümeler arasında 0'dır. Zamansal etiket yoktur. Harici YouTube kliplerindeki sıfır-atış, önceki fazda kalmıştır ve bu fazın adaylarını seçmez.

## Etik

Videolar yeniden dağıtılmaz. Gerçek kurum kaydı kullanılmadı. Model bir kişi hakkında karar üretmez.
