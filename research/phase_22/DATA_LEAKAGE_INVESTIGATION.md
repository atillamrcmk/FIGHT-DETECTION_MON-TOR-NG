# Veri ayrımı incelemesi

İddialar ya okunan koda ya da bu depoda yalnızca eğitim videoları üzerinde yapılan ölçüme dayanır.

## Sernani notebook

Okunan notebook, `violent` ve `non-violent` altında `cam1` ile `cam2` klasörlerini tek bir parça havuzuna alır. Her video, örtüşmeyen 16 karelik parçalara bölünür ve her parçaya bir etiket yazılır. Çapraz doğrulama çağrısı `StratifiedShuffleSplit(n_splits=nsplits, train_size=0.8, random_state=rState)` şeklindedir. Bu çağrıda grup anahtarı yoktur.

Kodun yaptığı işlem şudur: parça, video veya kamera bir arada tutulmadan karılır. Aynı videonun iki parçasının veya aynı olayın iki kamerasının ayrı kümelere düşmesi bu çağrının sonucudur. Bunu gizli bir hata olarak değil, yayımlanan parça protokolü olarak kaydediyorum. Veri artırmanın bölümden önce mi sonra mı yapıldığı bu notebook okumasında satır satır doğrulanmadı. Aktör kimliği kodda bir bölme anahtarı olarak görünmedi.

## Becerra-Suarez ve Üstek

Becerra-Suarez metni video düzeyinde bölüm ve "data leakage" olmadığını yazar. Bu ifade, aynı videonun karelerinin ayrılmamasını anlatır. Aynı olayın iki kamerası için bir kural çıkarılan metinde yoktur. Kaynak kod bu oturumda incelenmedi. Bu nedenle sızıntı iddiası kurulmadı.

Üstek metni pencereleri kişi izlerinden üretir. Olay grubu veya kamera kısıtı tarif edilmez. Depo çalıştırılmadığı için kod düzeyinde iddia yok.

## Bizim bölüm

`airtlab_seed42.json` her olay grubunu tek bir kümeye koyar. İki kamera birlikte kalır. Test kümesi bu incelemede açılmadı.

## EXP-SPLIT: eğitim kümesinde grup ile video bölümü

Dondurulmuş modelin hiperparametreleri değiştirilmeden, yalnız 210 eğitim videosu kullanıldı. Beş kat:

- GroupKFold dengeli doğruluk ortalaması: 0,726580. Katlar: 0,767857, 0,714286, 0,785714, 0,660714, 0,704327.
- Videolar üzerinde `StratifiedKFold(shuffle=True, random_state=42)` ortalaması: 0,733757. Katlar: 0,767857, 0,625000, 0,750000, 0,762963, 0,762963.

Video katlarında, bir katın eğitim ve tutulan tarafında aynı olay grubunun görünme sayılarının toplamı 172'dir. Beş kata bölününce kat başına yaklaşık 34,4 gruptur. Grup bütünlüğü bozulur.

Dengeli doğruluk farkı 0,007177'dir. Bu özellik kümesi ve bu model için video düzeyinde karışık bölüm, grup bölümüne göre büyük bir iyimser sapma üretmedi. Farkın küçük olması, Sernani parça protokolünün de zararsız olduğu anlamına gelmez. Orada birim, özellik ve örnek sayısı farklıdır.

Sonuç dosyası: `research/results/EXP-007-REGULARIZED-HGB/regularized_results.json`, alan `split_protocol_on_train`.
