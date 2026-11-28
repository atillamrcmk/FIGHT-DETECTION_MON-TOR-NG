# Manifest

Kaynak: `research/datasets/manifests/airtlab.jsonl` ve `airtlab.csv`. Üretim `research/scripts/build_airtlab_manifest.py`.

350 satır. Geçersiz satır 0. Eksik metadata 0. SHA-256 kopyası 0.

| Alan | Sonuç |
| --- | --- |
| sample_id | AIRTLAB_0001 … AIRTLAB_0350 |
| dataset_name | airtlab |
| dataset_version | dib-2020-106587 |
| label | VIOLENT 230, NON_VIOLENT 120 |
| incident_group_id | `airtlab:{klasör}:{dosya adı}` |
| groups | 175 |
| camera_id | CAM-01 175, CAM-02 175 |
| scene_id | single-room. Resmi metin tek oda der. Ayrı sahne kimliği yok. |
| fps | 30 |
| çözünürlük | 1920x1080 |
| codec | h264 |
| süre | toplam 1.971.314 ms, ortalama 5.632 s, aralık 2.467–14.467 s |
| annotation_status | hepsi `video_label_only` |
| validation_status | hepsi VALID |
| split | train 210, validation 70, test 70 |

Etiket dönüşümü: `violent` klasörü VIOLENT, `non-violent` klasörü NON_VIOLENT. UNKNOWN üretilmedi. Video etiketi, karelerin tamamının şiddet içerdiği biçiminde yorumlanmaz.

Bilinmeyen alan null bırakıldı. RWF-2000 satırı üretilmedi.
