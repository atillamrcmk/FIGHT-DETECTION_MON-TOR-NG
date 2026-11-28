# Analiz hattı

İş `AnalysisJobService` içindeki arka plan iş parçacığındadır. Tkinter yalnızca ilerlemeyi okur.

1. Kaynak bütünlük özeti kayıtlı SHA-256 ile karşılaştırılır. Fark varsa kaynak atlanır.
2. Bozuk, desteklenmeyen veya eksik dosya atlanır ve hataya yazılır.
3. Video kare kare okunur. Tüm kareler belleğe alınmaz.
4. YOLO Pose tespiti, kamera takipçisi ve sıkıştırılmış iz örneği üretilir.
5. Örnekler zaman aralıklarına ayrılır. Eşik, ardışık örneklerin medyan aralığının 2,5 katıdır ve 400 ms altına inmez.
6. Aralıklar hareket, etkileşim ve kalite katmanından geçer.
7. Bekleyen otomatik kayıtlar yenisiyle değişir. `CONFIRMED` ve `REJECTED` kayıtlar korunur. Aynı tür ve aynı izlerle çakışan yeni kayıt yeniden açılmaz.
8. Onaylı senkronu olan kameralar arasında ilişki kurulur. Çelişen iki kayıt da durur.

Gözlem türleri: yürüme, koşma benzeri hareket, durma, yön değiştirme, yakınlaşma, uzaklaşma, ani kol, ani bacak, olası temas, duruş değişikliği, düşme benzeri hareket, yere yakın pozisyon, hareketsizlik, gruplaşma, ayrılma, belirsiz hareket, eksik gözlem.

Olası temas için üçü birden gerekir: vücut boyuna göre yakınlık, kutu örtüşmesi, aynı pencerede hızlı kol veya bacak. Yalnızca yakınlık temas üretmez. Metin bunun kesin temas olmadığını söyler.

Kalite alanları yüzde değildir: pose, takip, video, senkron, hareket gözlemi, operatör durumu. Bantlar Düşük, Orta, Yüksek veya Uygulanamaz.

Kare adımı 1'den büyükse ara kareler işlenmez ve bu analiz kaydına yazılır. Atlanan kareler için hareket uydurulmaz.

İptal, işlenen öneki kaydeder ve kalan süre için gözlem açmaz.

`TemporalActionModel` arayüzü `NoTemporalActionModel` ile durur. `predict` sonucu kayda geçmez.
