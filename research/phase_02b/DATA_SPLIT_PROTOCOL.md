# Veri ayrımı

AIRTLab resmi bir train/validation/test ayrımı vermez. Ayrım burada üretildi ve donduruldu.

Kural: `incident_group_id` tek bölmede kalır. Grup, resmi kurala göre aynı sınıf klasörü ve aynı dosya adındaki iki kameradır. Sınıflar ayrı karılır. Oran hedefi grup bazında %60 / %20 / %20. Tohum 42.

Gerçekleşen grup sayıları:

| Sınıf | Grup | Eğitim | Doğrulama | Test |
| --- | ---: | ---: | ---: | ---: |
| VIOLENT | 115 | 69 | 23 | 23 |
| NON_VIOLENT | 60 | 36 | 12 | 12 |
| Toplam | 175 | 105 | 35 | 35 |

Her grup iki video olduğu için video sayıları 210 / 70 / 70. Hedef oranlar bu sette tam tuttu.

Dondurulmuş dosya: `research/datasets/splits/airtlab_seed42.json`. Aynı tohum ikinci üretimde aynı sonucu verir. Test kümesi eşik seçmek veya model seçmek için kullanılmayacak. Bu fazda test kümesi üzerinde toplu ölçüm yapılmadı.

Eşikler 40 ve 70 değiştirilmedi.
