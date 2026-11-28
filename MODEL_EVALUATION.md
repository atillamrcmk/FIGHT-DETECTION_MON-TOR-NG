# Model değerlendirmesi

Olay incelemesi depodaki `project/yolov8n-pose.pt` dosyasını kullanır. Dosya yoksa YOLO başlatılmaz ve ağırlık indirilmez. Model kimliği dosya adı ile SHA-256 özetinin ilk 16 karakteridir.

Bu çalışma sırasında modelin COCO doğruluğu, kişi tespit başarısı veya olay tespit F1 değeri ölçülmedi. IDF1, HOTA ve kimlik değişimi de ölçülmedi. Etiketli bir takip veya eylem veri kümesi depoda yoktur. Bu yüzden uygulama ve README sayısal doğruluk iddiası taşımaz.

Canlı moddaki isteğe bağlı dövüş sınıflandırıcısı (`models/fight_mobilenetv3_small.pth`) olay incelemesine bağlı değildir.

VideoMAE, SlowFast ve iskelet tabanlı ST-GCN için arayüz bırakıldı. Depoda ağırlık, sınıf listesi veya bu modellere ait lisans dosyası yoktur. Yumruk, tekme veya itme üretecekleri varsayılmadı. Bu ifadeler yalnızca operatör kaydı `CONFIRMED` iken serbest not olarak rapora girebilir.

Cihaz seçimi `cpu` veya `cuda` olur. CUDA yokken GPU seçilirse işlem CPU'ya sessizce düşmez ve hata gösterilir. Bu kurulumda GPU ölçümü yapılmadı.

Heuristik eşikler `AnalysisParams` içindedir. Analiz kaydının yapılandırmasında kare adımı ve takipçi adı durur. Eşikler kalibre edilmiş olasılık değildir.
