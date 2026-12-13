# VID kopya çözümü

Eski ayrım `research/datasets/splits/vid_blurred_seed31.json` değiştirilmedi. Kilitli 604 video açılmadı ve skorlanmadı. Dosya silinmedi.

## Bulgu

Manifest SHA-256 grupları, `vid_cross_hash.json` içindeki tam özet gruplarıyla aynıdır. 25 grup, 25 fazla dosya, 7 grup kilitli ayrımı keser. 50 kopya dosyanın bayt özeti yeniden okundu.

Kilitli testi kesen geliştirme kopyaları:

| Geliştirme kopyası, karantina | Kilitli ikiz, açılmadı |
| --- | --- |
| VID_nv_b_698 | VID_nv_b_802 |
| VID_nv_b_1105 | VID_nv_b_1224 |
| VID_nv_b_1106 | VID_nv_b_1225 |
| VID_v_c_b_235 | VID_v_c_b_234 |
| VID_v_o_b_66 | VID_v_o_b_74 |
| VID_v_o_b_98 | VID_v_o_b_99 |
| VID_v_o_b_105 | VID_v_o_b_104 |

Geliştirme içinde kalan 18 çiftte sözlük sırasıyla ilk kimlik eğitilebilir kaldı, ikinci kopya karantinaya alındı. Örnek: `VID_nv_b_751` kalır, `VID_nv_b_762` karantinadadır. Tam liste `research/datasets/splits/vid_quarantine_v2.json` içindedir. Etiket çatışması çıkmadı.

## Yeni protokol

Kimlik: `vid_development_v2`. Dosyalar:

- `research/datasets/splits/vid_development_protocol_v2.json`
- `research/datasets/splits/vid_quarantine_v2.json`
- `research/datasets/manifests/vid_development_v2.jsonl`

Kurallar:

1. Aynı SHA-256 tek içerik grubudur.
2. Grup kilitli testi kesiyorsa geliştirme kopyası eğitilemez. Kilitli kopya eski ayrımda kalır ve okunmaz.
3. Grup yalnızca geliştirmedeyse bir kanonik örnek kalır. Diğer kopyalar bağımsız örnek sayılmaz.
4. Eğitilebilir 2391 videonun iç ayrımı tohum 37 ile yapılır: 1913 iç uyum, 478 iç doğrulama. Bu bir test değildir. Adı `development_inner_validation` olarak yazıldı.
5. Karantina 25 videodur. 7 tanesi kilit kesişimi, 18 tanesi geliştirme içi ek kopyadır. 2416 − 25 = 2391.
6. Paket klasörleri katılımcı grubu değildir. 16 klasör hem geliştirme hem kilitli dosya içerir. Klasörün tamamı karantinaya alınmadı. Böyle bir kural binlerce bağımsız klipi birlikte atardı.

Orta kare dhash yakınlıkları bu protokole karantina olarak girmedi. Aynı dosya oldukları gösterilmedi.

## Kullanım

```text
.\.venv-research\Scripts\python.exe -m research.runner validate-dataset --config research/configs/vid_development_v2.json
```

Eğitim komutu bu aşamada `blocked` döner. Kilitli, karantina, Surveillance Fight ve AIRTLab test satırları `assert_trainable_rows` tarafından reddedilir.

Eski seed 31 ayrımı tarihsel yeniden üretim için duruyor. Yeni model seçimi v2 eğitilebilir listesini kullanmalıdır. v2, kilitli testi açmak için kullanılamaz.
