# Test raporu

Depoda bu çalışmadan önce otomatik test yoktu. Yeni testler `project/app/incident_analysis/tests/test_core.py` içindedir.

Çalıştırma, `project` klasöründen:

```text
python -m unittest discover -s app/incident_analysis/tests -q
```

Sonuç, 28 Kasım 2026, Python 3.12.10, NumPy 2.5.5, OpenCV 5.1.0 headless:

```text
Ran 21 tests in 1.531s
OK
```

Bozuk `.mp4` denemesinde OpenCV `moov atom not found` yazar. Test bunu yakalar, sağlık durumunu `CORRUPT` sayar ve dosya özetinin değişmediğini kontrol eder.

Kapsanan davranışlar:

- Yürüme ve koşma benzeri aralıklar
- Takip boşluğunda hareket uydurmama
- Yakınlığın tek başına temas sayılmaması
- Kol hareketi ile olası temas
- Temassız yakınlaşma
- Üç kişilik gruplaşma
- Düşük ışıkta sınıf üretmeme
- Kamera kaymasında koşma bastırma
- Rol dili üretmeme
- Çelişen kameraların ikisinin de kalması
- Onaysız senkronun ortak saat sayılmaması
- Olay kaydı, geri alma, yeniden açma
- Olaylar arası etiket bağının olmaması
- Reddedilen otomatik yumruk ifadesi ve PDF içinde Türkçe metin
- Analiz iptali
- ByteTrack ve BoT-SORT için hazır olmama
- Centroid kimliğinin kısa harekette kalması
- Canlı `Pipeline(cfg).run()` çağrısının yerinde kalması

Ölçülmeyenler: IDF1, HOTA, kimlik değişimi, precision, recall, F1, zamansal lokalizasyon hatası. Etiketli video kümesi yok. Arayüz penceresi açılıp araç çubuğu kuruldu. Sentetik AVI'den bir kare okundu. Çok kameralı uzun kayıt üzerinde elle izlenen bir oturum bu rapora girmedi.
