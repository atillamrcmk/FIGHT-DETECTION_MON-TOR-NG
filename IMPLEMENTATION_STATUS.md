# Uygulama durumu

Tarih: 28 Kasım 2026. Canlı `project/app/pipeline.py` değiştirilmedi. Giriş `project/app/main.py` duruyor. Panele iki düğme eklendi.

## Fazlar

| Faz | Durum |
|---|---|
| 1 Altyapı, olay dosyası, video inceleme, SQLite, oynatıcı | Çalışır |
| 2 Tek kamera pose, iz, kalite, zamansal gözlem, iptal | Çalışır. Pose, model dosyası varsa analiz işinde kullanılır |
| 3 Çok kamera, ofset, onay, operatör iz birleştirme | Çalışır. Ses senkronu yok |
| 4 Kronoloji, kanıt, doğrulama, çelişki, denetim | Çalışır |
| 5 Çok kanallı zaman çizelgesi, filtre, hız, düzen, kesit | Çalışır. Tkinter panelleri sürüklenebilir |
| 6 JSON, CSV, PDF, test, bu belgeler | Çalışır. IDF1 / HOTA / F1 ölçülmedi |

## Bilinçli sınırlar

- ByteTrack ve BoT-SORT adaptör sınırı var, çalışan takipçi centroid.
- VideoMAE, SlowFast ve ST-GCN bağlı değil.
- Yüz tanıma, olaylar arası profil ve otomatik rol etiketi yok.
- Kalite bantları doğruluk yüzdesi değildir.
- Erişim kontrolü yerel operatör adıdır. Parola veya rol sunucusu yoktur.
- Silme, türetilmiş dosyayı sıfırlayıp kaldırır. Disk üzerinde adli silme iddiası yoktur.
- Oynatma, her dosyayı kendi FPS değeriyle ilerletir. Ortak saat, onaylı ofsetle arama yapar. Uzun oynatmada saat kayması analiz ofsetini değiştirmez.
- GPU yolu CUDA yoksa hata verir. Bu makinede CUDA ölçülmedi.
- Gerçek çok kameralı kayıt üzerinde elle tamamlanmış bir inceleme oturumu bu teslimde yoktur.

## Çalıştırma

```text
cd project
python -m app.incident_analysis
python -m unittest discover -s app/incident_analysis/tests -q
```

Bağımlılıklar `project/requirements.txt` içindedir. Olay modülünün ek paketi PDF için `fpdf2` dir.
