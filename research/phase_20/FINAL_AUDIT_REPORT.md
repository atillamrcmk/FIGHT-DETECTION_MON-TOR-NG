# Nihai denetim

Tarih: test videoları açılmadan önce. Kaynak: manifest, `airtlab_seed42.json`, EXP-001 eğitim ve doğrulama çıktıları, pose önbelleği, `hist_gradient_boosting.joblib` ve `classical_results.json`.

Kritik hata bulunmadı. Testin açılmasına bu denetim engel değildir.

## Kontroller

| Kontrol | Sonuç |
| --- | --- |
| Eğitim, doğrulama ve test grup kesişimi | Boş. 105 / 35 / 35 grup, 210 / 70 / 70 video. |
| Manifest ile dondurulmuş ayrım | Uyuşmazlık 0. |
| Grup içinde iki sınıf | Yok. |
| Kamera çifti | 175 grubun hepsinde CAM-01 ve CAM-02 var. |
| Test videosu inference veya özellik dosyası | EXP-001 kare dosyalarıyla kesişim 0. |
| Test pose önbelleği | 280 dosyanın test kimlikleriyle kesişimi 0. |
| Öğrenilmiş ölçekleme | Hist gradient boosting ölçekleyici kullanmıyor. Lojistik regresyonun ölçekleyicisi bu adayın parçası değildir. |
| Özellik seçimi | 15 özellik kodda sabittir. Doğrulama ROC-AUC raporlandı, özellik listesinden eleme yapılmadı. Test kullanılmadı. |
| GroupKFold | Beş katta eğitim ve tutulan grup kesişimi yok. Grup anahtarı `incident_group_id`. |
| Seçim kriteri | Doğrulama balanced accuracy. Kural, sonucu yazan betikte ve `classical_results.json` içindedir. Ayrı bir zaman damgalı protokol dosyası EXP-001 kadar erken değildir. Test bu seçime girmedi. |
| Seçimin gerekçesi | Üç aday içinde en yüksek doğrulama balanced accuracy hist gradient boosting’tedir: 0.799. Random forest F1 0.863 ile biraz daha yüksektir. Seçim F1 ile yapılmadı. |
| Yeniden üretim | Dondurulmuş dosya, yayımlanan doğrulama F1, precision, recall, balanced accuracy, MCC, ROC-AUC ve PR-AUC değerlerini birebir verdi. |
| Altı model ortalaması | Tanı ölçümü 0.809. Kayıtlı seçim `hist_gradient_boosting` olarak kaldı. Model dosyası bu sayıdan sonra yeniden eğitilmedi. |
| Erken durdurma | `early_stopping=auto` parametresi duruyor. 210 örnekte `do_early_stopping_` false. `n_iter_` 150. İç doğrulama ayrımı kullanılmadı. |
| Aktör ve yakın kopya | SHA-256 kopya daha önce 0 bulundu. Aktör kimliği yok. Bu ölçülmemiş bir risk olarak duruyor, tespit edilmiş bir kesişim değildir. |

## Doğrulanan doğrulama sayıları

`classical_results.json` içindeki hist gradient boosting:

- F1 0.8571428571428571
- Precision 0.8666666666666667
- Recall 0.8478260869565217
- Balanced accuracy 0.7989130434782609
- MCC 0.5922200922639821
- ROC-AUC 0.865036231884058
- PR-AUC 0.9117797005948804
- Beş kat: 0.7678571428571428, 0.7142857142857142, 0.7857142857142857, 0.6607142857142857, 0.7043269230769231
- Kat ortalaması 0.7265796703296703

Bildirilen üç basamaklı özet bu değerlerin yuvarlanmış halidir.

## Kritik sayılmayan sınırlar

Seçim aynı doğrulama kümesinde yapıldı. Kat ortalaması tek doğrulama noktasından düşüktür. `person_count_mean` ve `frames` sahne düzeni ya da klip uzunluğu taşıyabilir. Bu nedenler testi iptal etmez. Test, seçimi değiştirmek için kullanılmayacak.

## Testten sonraki kayıt

Denetimden sonra test bir kez çalıştı. Model SHA-256 aynı kaldı: `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796`. Eşik 0.5 değiştirilmedi. İkinci geçiş yapılmadı. `run_final_test.py` içindeki `ALLOW_FINAL_TEST` kilidi duruyor.
