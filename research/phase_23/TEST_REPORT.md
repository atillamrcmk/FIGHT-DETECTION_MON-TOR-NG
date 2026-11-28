# Test raporu

Komut, izole yorumlayıcı `.venv-research` ile çalıştı:

`python -m pytest research/tests project/app/incident_analysis/tests -q --tb=line`

Sonuç: 57 geçti, 1 atlandı, 1 uyarı. Süre yaklaşık 8 saniye.

Atlanan test `research/tests/test_infra.py:134`. Gerekçe: bu yorumlayıcıda CUDA var. Bu, CUDA yokken çalışması gereken bir denetimdir.

Uyarı: `TestSplitBlocked` bir `RuntimeError` alt sınıfıdır ve pytest onu test sınıfı sanır. Toplama uyarısıdır. Test başarısızlığı değildir.

Bu fazda eklenen testler `research/tests/test_phase23_split.py` ve `research/tests/test_temporal_intervals.py` aynı koşuya dahildir. İkincisi, PENDING aralığın skor üretmediğini ve sentetik CONFIRMED bir fikstürde IoU hesabını denetler. Gerçek insan aralığı yoktur.

Kilitli FAZ 20 testi yeniden çalıştırılmadı. `method_metrics.json` duruyor. 70 test videosu açılmadı.
