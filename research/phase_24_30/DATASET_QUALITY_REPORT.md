# Surveillance Camera Fight kalite raporu

Kaynak: `research/datasets/quality_reports/surveillance_fight.json` ve `research/datasets/manifests/surveillance_fight.jsonl`.

| Denetim | Sonuç |
| --- | --- |
| Video | 300 |
| Okunamayan | 0 |
| Şiddet / şiddet değil | 150 / 150 |
| Toplam süre | 646,008 saniye |
| Tam SHA-256 çakışması | 0 |
| Kaynak grup | 74 |
| İki sınıfı birden içeren kaynak | 38 |
| `videos.txt` dışında klip | 30. Her biri `scfd:unlisted:<kök ad>` grubu |
| Orta kare dhash Hamming ≤ 8 çifti | 133 |
| AIRTLab ile Hamming ≤ 8 | 1. SCFD_fi125 ve AIRTLAB_0231, Hamming 7 |
| Yüz veya biyometri eşlemesi | Yapılmadı |
| Atanan bölüm | external_test |
| Eğitim | Yasak |

133 yakın çift, 64 bit dhash ile tek orta kareden gelir. Eşik gevşektir. Aynı kaynaktan kesilen 2 saniyelik klipler birbirinin bağımsız tekrarı değildir. Çiftler silinmedi. SCFD_fi125 ile AIRTLAB_0231 yakınlığı doğrulanmış bir kopya değildir. Klip değerlendirmeden çıkarılmadı.

38 kaynakta hem fight hem noFight klibi vardır. Etiket, kaynak adresinin kısayolu değildir. Yine de aynı YouTube adresinden gelen klipler bağımsız olay sayılmaz. Metrikler klip düzeyindedir. Belirsizlik 74 grup üzerinden bootstrap ile raporlanır.

Ortak şema uygulandı. `fight` → VIOLENT. `noFight` → NON_VIOLENT. Orijinal etiket duruyor. Alan `youtube_surveillance_clip`. Kurum kamerası, dövüş sporu, canlandırma veya genel anomali ile aynı alan değildir.

Resmi bir train/validation/test ayrımı bu depoda yok. Kümenin tamamı, skor üretilmeden `research/datasets/splits/surveillance_fight_external.json` ile kilitlendi. Manifest SHA-256 `74745fc5f29c73e6456b5ff388603d8493ea60acf6748f7c5337c3a57e5c30b7`. `training_allowed` ve `threshold_learning_allowed` false. `research/experiments/phase24/lock.py` bu kümenin eğitim satırına girmesini reddeder. Test `research/tests/test_external_lock.py`.
