# Veri seti denetimi

Ham dosyalar değiştirilmedi ve silinmedi. Kilitli testler açılmadı. Skor üretilmedi.

## Sayımlar

| Veri seti | Manifest satırı | Ham klasör | Rol |
| --- | --- | --- | --- |
| AIRTLab | 350 | 355 dosya, 1.049,9 MiB | Geliştirme ve kilitli test. Seed 42, grup ayrımı |
| Surveillance Camera Fight | 300 | 303 dosya, 87,3 MiB | Tamamı harici test. 74 kaynak grubu |
| VID bulanık RGB | 3020 | 3.052 dosya, 19.015,0 MiB | Geliştirme 2416, kilitli test 604 |
| RWF-2000 | İndirilmedi | Yer tutucu | Lisans yeniden dağıtımı kısıtlıyor |

AIRTLab ve Surveillance Fight klasörlerindeki fazla dosyalar video değildir: lisans, readme ve benzeri metinler.

## Lisans ve erişim

- AIRTLab. Atıf Bianculli ve diğerleri, Data in Brief 33 (2020), DOI 10.1016/j.dib.2020.106587. GitHub lisans alanı boştur. Kullanım dayanağı depo yayın sözleşmesidir. Kayıt: `research/phase_02b/DATASET_LICENSES.md`.
- Surveillance Camera Fight. Aktı, Tataroğlu, Ekenel, IPTA 2019, DOI 10.1109/IPTA.2019.8936070. Yazılım deposu MIT. Videolar YouTube kesitidir ve yeniden dağıtılmaz. Kayıt: `research/datasets/licenses/surveillance_fight.md`. Ayrım: `research/datasets/splits/surveillance_fight_external.json`. Eğitim ve eşik öğrenme kapalı.
- VID. Veri DOI 10.7910/DVN/N4LNZD. Makale DOI 10.1016/j.dib.2024.110875, makale lisansı CC BY-NC 4.0. Dataverse kaydı CC0 1.0 döndü. Bu çalışma daha kısıtlayıcı olan araştırma ve ticari olmayan kullanımı esas alır. Kayıt: `research/datasets/licenses/vid.md`. Yüz bulanık RGB kullanılmıştır. Maske ve iskelet arşivleri indirilmemiştir. Gönüllü canlandırmasıdır, kurum kamerası değildir.

## Kilitler

- AIRTLab test grupları `airtlab_seed42.json` içindedir. Yeni optimizasyonda kullanılmaz.
- Surveillance Fight `external_test` olarak dondurulmuştur. `assert_training_rows` bu satırları reddeder.
- VID kilitli 604 kimlik `vid_blurred_seed31.json` içindedir. Dosya SHA-256 `1c7cc61db643d277db08f4e9e7e0fe9b76f272c23c7e683c26794b6c323aa56b`. Yeni protokol bu kimlikleri geliştirme manifestine yazmaz ve skorlamaz.

## Çapraz veri kimliği

Tam SHA-256 kesişimi: VID-AIRTLab 0, VID-Surveillance Fight 0, AIRTLab-Surveillance Fight 0.

Orta kare dhash yakınlığı, Hamming 8 ve altı, kimlik eşlemesi değildir. VID-AIRTLab 7 yakınlık, VID-Surveillance Fight 8 yakınlık. En küçük Hamming 6. Bu çiftler karantinaya alınmadı. Kayıt `REVIEW_REQUIRED` olarak `research/datasets/quality_reports/vid_cross_hash.json` içindedir.

## VID içeriği

3020 dosyanın 2995 benzersiz SHA-256 değeri vardır. 25 grup aynı bayttır ve her grup iki dosyadır. 50 dosyanın özeti bu oturumda yeniden hesaplandı ve manifestle uyuştu. Ayrıntı `VID_DUPLICATE_RESOLUTION.md` içindedir.

VID dosya adlarında katılımcı kimliği yoktur. Eski ayrımın kendi notu, aynı gönüllünün iki ayrımı kesebileceğini söyler. Bunu dosya adından onarmak mümkün değildir. Yeni protokol yalnızca kanıtlanmış aynı bayt gruplarını içerik grubu sayar.
