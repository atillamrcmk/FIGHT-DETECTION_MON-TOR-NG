# Klasör yapısı

AIRTLab klonu incelendikten sonra yol yazıldı. Uydurma alt dizin yok.

```text
research/datasets/raw/airtlab/
  readme.md
  violence-detection-dataset/
    non-violent/cam1/*.mp4
    non-violent/cam2/*.mp4
    violent/cam1/*.mp4
    violent/cam2/*.mp4
    action-class-occurrences.csv
    non-violent-action-class.csv
    violent-action-class.csv
```

Sayım: non-violent her kamerada 60, violent her kamerada 115, toplam 350. Resmi README ile aynı.

Türetilen dosyalar orijinal ağacın dışında:

- `research/datasets/manifests/airtlab.jsonl`
- `research/datasets/manifests/airtlab.csv`
- `research/datasets/splits/airtlab_seed42.json`
- `research/datasets/quality_reports/airtlab_quality.jsonl`
- `research/datasets/metadata/airtlab_summary.json`
- `research/datasets/metadata/evaluation_contract.json`

RWF-2000: `research/datasets/raw/rwf2000/README.md`. Video yok. Adaptör, video görmeden dosya yolu üretmez ve bu fazda işlemeyi reddeder.

Kod: `research/dataset_tools/`. Etiket aracı: `research/scripts/annotate_intervals.py`.
