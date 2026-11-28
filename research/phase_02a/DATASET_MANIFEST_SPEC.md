# Veri manifesti

Veri indirilmedi. Örnek dosya `research/datasets/manifests/schema_example.json` boş `samples` listesidir.

Her örnekte zorunlu alanlar:

| Alan | Anlam |
|---|---|
| sample_id | Tekil örnek |
| dataset_name | Küme adı |
| dataset_version | Küme sürümü |
| source_reference | Nereden geldiği |
| license | Lisans. Bilinmiyorsa unknown yazılır, uydurulmaz |
| video_path | Yerel yol. Bayt manifestte durmaz |
| sha256 | Dosya özeti |
| duration_s | Süre |
| fps | Kare hızı |
| width, height | Çözünürlük |
| scene_id | Sahne |
| incident_group_id | Aynı olayın bütün kameraları |
| camera_id | Kamera |
| annotation_status | none, partial veya complete |
| split | train, validation, test veya unassigned |

`validate_manifest` aynı `incident_group_id` için iki farklı `split` görürse hata verir. Amaç, bir olayın kameralarının biri eğitimde biri testte kalmasını engellemektir. Grup kimliği kişi kimliği değildir.

Etiket dosyaları `research/datasets/annotations/` altına konabilir. Bu klasör boştur. Video uzantıları `.gitignore` ile depo dışındadır.
