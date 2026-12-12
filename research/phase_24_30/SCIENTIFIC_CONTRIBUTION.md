# Bilimsel katkı

Sorular ölçülen sonuçlarla cevaplanır. Boş kalan deney, desteklenen iddia değildir.

1. İlk algoritmaya göre gelişme, AIRTLab kilitli testinde vardır. Baseline dengeli doğruluk 0,595109. Dondurulmuş HGB 0,746377. Farkın grup aralığı sıfırı dışlar. Surveillance Fight sıfır-atışında aynı HGB 0,613333, canlı kural 0,710000 ve HGB eksi kural aralığı sıfırın altındadır. Gelişme veri kümesine bağlıdır. Her kameraya genellenmez.

2. Çok veri setli eğitim başarıyı artırıyor mu? Ölçülmedi. İzinli ikinci geliştirme kümesi yoktur. Artış iddiası yoktur.

3. Farklı kamera görüntülerinde genelleme sağlanıyor mu? AIRTLab içinde CAM-01 eğitiminden CAM-02 değerlendirmesine EfficientNet dengeli doğruluk 0,642857. Surveillance Fight, farklı bir alandır ve geliştirme onayının altındadır. Genelleme sağlandı iddiası desteklenmez.

4. RGB ve poz birbirini tamamlıyor mu? Geliştirme seçiminde yığın, tekil EfficientNet'in üstündedir. Onay farkı bir videodur. Harici kümede yığın eksi EfficientNet aralığı sıfırı içerir. Tamamlama, bu harici kümede gösterilmedi.

5. 3B video modeli zamansal katkı sağlıyor mu? R3D-18 seçim BA 0,853333, EfficientNet 0,912727. Harici R3D 0,660000. Yığına geliştirme katında eklenince kat ortalaması yükselmişti. Harici kümede R3D'siz yığın ölçülmedi. Zamansal katkı iddiası harici kümede desteklenmez.

6. Hibrit model en iyi tekil modeli geçiyor mu? Geliştirme seçiminde, o protokolün tekil görüntü adayı olan EfficientNet'i geçer. Harici kümede en yüksek nokta tahmin ResNet18'dır ve yığın onu geçmez. Aralık sıfırı içerir. Hibrit, harici kazanan ilan edilmedi.

7. Görüntü bozulmasına dayanıklılık artırıldı mı? Hayır. Merkez kapanmasında dengeli doğruluk 0,553571. Yeni bir eğitim denenmedi.

8. Model yeniden eğitim olmadan başka kümede çalışıyor mu? Evet, skor üretebiliyor. Surveillance Fight üzerinde şans düzeyinin üstünde nokta tahminler vardır. Geliştirme skorları korunmaz. Canlı kuralı anlamlı biçimde geçen bir derin model yoktur.

9. Zamansal olay lokalizasyonu ölçülebiliyor mu? Hayır. CONFIRMED aralık 0. Temporal mAP yok.

10. Literatüre göre katkı nedir? Aynı AIRTLab grup ayrımında, aynı video biriminde ve aynı harici kümede yeniden üretilmiş bir literatür skoru yoktur. Sernani ve diğerleri kare parçası doğruluğu bildirir. Becerra-Suarez ve diğerleri kendi ayrımını kullanır. Bizim eklenen ölçüm, yazar deposundan alınan 300 gözetim klibinde sekiz dondurulmuş adayın sıfır-atış skorudur. Bu, literatürün en iyisi olduğumuz anlamına gelmez. Kurum kaydı üzerinde doğrulama değildir.

Skorlar olay olasılığı veya kişi riski değildir. Kimlik, niyet ve disiplin kararı üretilmedi.
