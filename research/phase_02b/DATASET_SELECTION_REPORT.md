# Veri seti seçimi

İlk deney seti AIRTLab’dir. RWF-2000 ikinci değerlendirme için not edildi ve indirilmedi. Kurum kaydı kullanılmadı.

## AIRTLab

- Resmi kaynak: https://github.com/airtlab/A-Dataset-for-Automatic-Violence-Detection-in-Videos
- Varsayılan dal: `master`. Son itme tarihi API kaydında 2021-12-17.
- Akademik kaynak: Bianculli ve diğerleri, Data in Brief 33 (2020) 106587. doi:10.1016/j.dib.2020.106587
- Video sayısı: depoda 350 MP4. Yerel sayım da 350.
- Sınıflar: violent 230, non-violent 120. İki kamera, her sınıfta eşit.
- Biçim: MP4, ölçülen codec `h264`, 1920x1080, 30 fps.
- Süre: ölçülen toplam 1.971.314 ms, ortalama 5.632 s, en kısa 2.467 s, en uzun 14.467 s.
- Etiket: klasör adı. Video düzeyi. Kare düzeyi etiket yok.
- Kamera: cam1 Asus Zenfone Selfie ZD551KL, cam2 TOPOP Action Cam OD009B. Aynı oda.
- Eşleşme: resmi `readme.md` aynı etiket ve aynı dosya adını aynı eylem sayar. Örnek `non-violent/cam1/1.mp4` ile `non-violent/cam2/1.mp4`. Dosya adının tek başına eşleşme kanıtı olduğu varsayılmadı. `violent/1.mp4` ile `non-violent/1.mp4` ayrı gruplardır. 60 sayısal ad iki sınıfta da vardır ve iki ayrı gruptadır.
- Resmi train/validation/test ayrımı yok. CSV dosyaları eylem sınıflarını listeler.
- İndirme: GitHub API depo boyutu 1.074.649 KB. Yerel kopya ölçüldü: 384 dosya, 2.201.377.111 bayt. Hedef `research/datasets/raw/airtlab`.
- Uygunluk: iki kameralı, kısa, etiketli ve sahte pozitif üretebilecek hızlı hareketler içeriyor. Mevcut pose hattı bu kliplerde çalıştırılabilir. Bu fazda çalıştırılmadı.
- Sınırlar: oyuncuların canlandırması, tek oda, sabit iki kamera, video etiketi karelerin hepsinin şiddet olduğu anlamına gelmez, resmi test ayrımı yoktur.

## RWF-2000

- Resmi kaynak: https://github.com/mchengny/RWF2000-Video-Database-for-Violence-Detection
- Akademik kaynak: Cheng, Cai, Li, ICPR 2020, doi:10.1109/ICPR48806.2021.9412502
- README: YouTube gözetim görüntülerinden 5 saniyelik, 30 fps klipler. 2000 klip, 300.000 kare. Etiketler Violent ve Non-Violent. Eğitim ve doğrulama arasında yinelenen içerik çıkarılmış.
- README sınıf sayılarını ayrı ayrı vermez. Bu raporda 1000/1000 yazılmadı.
- Videolar sitede yok. Gerekçe gizlilik. Boyut bu yüzden ölçülemedi.
- Lisans metni değiştirmeyi, yeniden dağıtmayı ve ticari kullanımı SMIIP onayı olmadan yasaklar. Ruh sağlığına veya mahremiyete zarar verecek kullanım yasaktır.
- Bu fazda indirilmedi. Klasör `research/datasets/raw/rwf2000` boş bir açıklama dosyası içerir.
