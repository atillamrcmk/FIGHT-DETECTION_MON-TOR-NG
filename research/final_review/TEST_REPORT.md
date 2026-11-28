# Test raporu

Komut, araştırma sanal ortamında çalıştı:

`.venv-research\Scripts\python.exe -m pytest research\tests project\app\incident_analysis\tests -q --tb=line`

Sonuç: 54 geçti, 1 atlandı, 0 kaldı. Süre yaklaşık 7.5 saniye.

İlk çalıştırmada `test_review_report_and_rejected_phrase` kaldı. Nedeni araştırma ortamında `fpdf2` olmamasıydı. Paket `project/requirements.txt` içindedir. Yalnızca `.venv-research` içine kuruldu. Test beklentisi değiştirilmedi. Aynı komut ikinci çalıştırmada geçti.

Atlanan test: `research/tests/test_infra.py::test_cuda_request_on_this_interpreter_is_not_run`. Gerekçe: bu yorumlayıcıda CUDA var. Test, CUDA yokken GPU isteğinin çalıştırılmamasını kontrol eder.

Uyarı: `TestSplitBlocked` adlı istisna sınıfı pytest tarafından test sınıfı sanıldı. Derleme uyarısıdır. Assertion değildir.

Kontrol edilen davranışlar mevcut test dosyalarındadır: deney konfigürasyonu, manifest, grup ayrımı, test kümesinin kilitli betiği, pose normalizasyonunda eksik eklemin sıfırlanması, eşit ağırlık, alarm durumu ve olay analizi regresyonu.

Pose önbelleği ile test kümesi kesişimi ayrıca sayıldı: 0 / 70.

Nihai test betiği kilitsiz çalıştırıldı ve sıfırdan farklı çıkışla durdu. Test videoları işlenmedi.
