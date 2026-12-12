# Geri dönüş

Bu düzenleme taahhüt edilmedi ve uzak depoya itilmedi. Geri almak için aşağıdaki adımlar yeterlidir. `git reset --hard` ve `git clean -fdx` kullanmayın. Ham videolar, `.venv-research` ve sonuç klasörleri git tarafından zaten izlenmiyor. Sert temizleme onları siler.

## Arşivlenen betikler

Özgün dosyalar `archive/legacy_experiments` altındadır. Eski yoldaki dosya yalnızca yeni konumu söyleyen kısa bir betiktir.

1. `archive/legacy_experiments/exp004_skeleton/train_tcn.py` dosyasını `research/experiments/exp004_skeleton/train_tcn.py` üzerine kopyalayın.
2. `archive/legacy_experiments/exp005_rgb/train_small.py` dosyasını `research/experiments/exp005_rgb/train_small.py` üzerine kopyalayın.
3. `archive/legacy_experiments/exp015_optical_flow/run.py` ve `dense_dis.py` dosyalarını `research/experiments/exp015_optical_flow/` üzerine kopyalayın.

Sonuç klasörleri taşınmadığı için deney sayıları için ikinci bir geri yükleme gerekmez.

## Yeni protokolü geri almak

Şu dosyalar eskilerin yerine geçmez. Silmek eski protokolü geri getirir:

- `research/datasets/splits/vid_development_protocol_v2.json`
- `research/datasets/splits/vid_quarantine_v2.json`
- `research/datasets/manifests/vid_development_v2.jsonl`

`research/datasets/splits/vid_blurred_seed31.json` değiştirilmedi. Beklenen SHA-256: `1c7cc61db643d277db08f4e9e7e0fe9b76f272c23c7e683c26794b6c323aa56b`.

## Dondurulmuş model

`research/results/EXP-003-CLASSICAL/hist_gradient_boosting.joblib` yazılmadı. Beklenen SHA-256: `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796`. Boyut 179.568 bayt. Dosya kaybolursa bu özete uyan yedekten geri konmalıdır. Yeniden eğitmek aynı dosyayı üretmez.

## Yeni kodu geri almak

Şu yollar bu düzenlemede eklendi. Çalışan uygulamayı geri almak için silinebilirler:

- `research/evaluation/`
- `research/runner/`
- `research/datasets/vid_protocol_v2.py`
- `research/models/registry/`
- `research/configs/cctv_benchmark.json`
- `research/configs/cache_recipes.json`
- `research/configs/vid_development_v2.json`
- `research/tests/test_restructuring.py`
- `conftest.py`
- `docs/restructuring/`
- `archive/`

`conftest.py`, depo kökünden `app` paketinin içe aktarılmasını sağlar. Silinirse test komutuna `project` klasörünü `PYTHONPATH` olarak vermek gerekir.

## Kullanıcı değişiklikleri

Bu oturum şu dosyaları geri almadı: `.gitignore`, `research/AUTONOMOUS_RESEARCH_STATUS.md`, `research/dataset_tools/annotations.py`, `research/scripts/annotate_intervals.py`, `research/tests/test_temporal_intervals.py`.

## Önbellek

Silinmedi. Yeniden üretmek gerekirse komutlar `research/configs/cache_recipes.json` içindedir. Komutların bir kısmı eğitim de başlatabilir. Bu aşamada çalıştırılmadılar.
