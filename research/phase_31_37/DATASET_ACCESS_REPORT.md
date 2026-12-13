# Veri kümesi erişim raporu

Tarih: 2026-11-29. Lisansı belirsiz küme indirilmedi. Ücretli servis ve kişisel form kullanılmadı. Önceki engeller `research/phase_24_30/DATASET_ACCESS_REPORT.md` içindedir ve bu fazda değişmedi.

## Yeni indirilen küme

| Alan | Kayıt |
| --- | --- |
| Ad | VID, bulanık RGB alt kümesi |
| Makale | Mahi, Eshita, Chowdhury, Rahman, Helaly. Data in Brief. DOI 10.1016/j.dib.2024.110875. Makale lisansı CC BY-NC 4.0 |
| Veri | Harvard Dataverse DOI 10.7910/DVN/N4LNZD. Sürüm kaydı lisansı CC0 1.0. Dosyalar kısıtsız indirildi |
| Kullanım kararı | Daha kısıtlayıcı olan ticari olmayan yerel araştırma. Yeniden dağıtım yok |
| İndirilen | 16 bulanık RGB RAR. Maskeli ve iskelet arşivleri indirilmedi |
| Dosya | 3020 mp4. Manifest `research/datasets/manifests/vid_blurred.jsonl` |
| Etiket | Şiddet 1510, şiddet değil 1510. Kaynak etiketler: nonviolence 1510, classroom_violence 616, street_violence 434, domestic_violence 320, other_violence 140 |
| Alan | Manifest alanı `acted_volunteer_blurred`. Makale, 72 gönüllü katılımcı ve elde taşınan kayıt yazar. Aynı makale 10 şiddet ve 10 şiddetsiz klibin CCTV ile alındığını yazar. 20 dosya adında `anonymized` geçer. Bu 20 dosya ayrıca bir alana ayrılmadı. Bu projenin kurum kaydı değildir |
| Bölüm | Tohum 31, test oranı 0,2. Geliştirme 2416 (şiddet 1211, şiddet değil 1205). Kilitli test 604 (şiddet 299, şiddet değil 305). `training_allowed_on_sealed_test` yanlış |
| Grup kuralı | Bir dosya bir gruptur. Katılımcı kimliği dosya adında yoktur. Aynı kişi katlar arasında kalabilir |
| Kalite bayrağı | 3020 satır `UNCHECKED`. Okunamayan dosya manifest yazılırken elenmedi. Codec alanı UNKNOWN |
| Süre | Gömme 3355,69 saniye. Tepe VRAM 193946112 bayt |

Etiket, dosya adından piksel tahmini ile değil, arşiv klasöründen yazıldı. `49–55_anonymized` ve `non-violence*` dosyaları `nv_b_07` içindedir ve şiddet değildir. `violenceb260–269_anonymized` dosyaları `v_o_b_01` içindedir ve şiddettir.

## Kaynak çakışması

Tam dosya SHA-256:

- VID 3020 dosya, 2995 benzersiz özet. 25 çift aynı baytı paylaşır. Hepsi aynı sınıf etiketine sahiptir.
- Bu 25 çiftin 7'si geliştirme ile kilitli VID testini keser. Kilitli test skorlanmadığı için bu tekrar bir test sonucuna girmedi. İleride açılacak bir testte bu 7 kilitli dosya bağımsız sayılmaz.
- VID ile AIRTLab arasında tam özet kesişimi 0. VID ile Surveillance Fight arasında 0. AIRTLab ile Surveillance Fight arasında 0.

Orta kare 64 bit dhash, Hamming 8 ve altı. Kimlik eşlemesi değildir. VID'den 3020 kare özetlendi.

- AIRTLab ile 7 yakınlık. En küçük Hamming 7. Aynı AIRTLab klibi birden fazla VID klibine düşebilir.
- Surveillance Fight ile 8 yakınlık. En küçük Hamming 6.
- Hamming 0 yok. Tam özet kesişimi 0 olduğu için bu yakınlıklar aynı dosyanın kopyası olarak kaydedilmedi. Klip silinmedi.

Liste `research/datasets/quality_reports/vid_cross_hash.json` içindedir.

## İndirilmeyen kümeler

Önceki sekiz kümenin durumu durur.

| Küme | Bu faz |
| --- | --- |
| RWF-2000 | Resmi depo videoyu gizlilik nedeniyle vermez. Zenodo 10.5281/zenodo.15687512 CC BY kaydı, deponun yeniden dağıtım yasağı ile çelişir. İndirilmedi |
| RLVS | Kaggle. Açık yeniden kullanım lisansı yok. `kaggle.json` yok. İndirilmedi |
| UBI-Fights | Makale araştırma kullanımını yazar. Konak bu makinede çözülmedi. Ayna kullanılmadı. Zamansal etiket bu yüzden gelmedi |
| Violent-Flows | Form kişisel bilgi ister. İndirilmedi |
| Hockey Fight | Yazar izni. İndirilmedi |
| UCF-Crime | Sayfada lisans adı yok. Anomali sınıfları VIOLENT yapılmadı |
| Re-DID | Lisans cümlesi yok. İndirilmedi |
| IEEE DataPort ciddi oyun, DOI 10.21227/hkam-8367 | Sayfa Creative Commons Attribution yazar ve indirme için giriş ister. İndirilmedi |
| IEEE DataPort kampüs, DOI 10.21227/vx78-2y90 | Sayfa Creative Commons Attribution yazar ve giriş ister. Sınıflar tokat, yumruk, tekme ve grup şiddetidir. İkili şiddet etiketine indirgenmedi. İndirilmedi |

Surveillance Fight bütün olarak harici test olarak kilitli kaldı. Yeni eğitime alınmadı.
