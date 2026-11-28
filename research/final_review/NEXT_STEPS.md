# Sonraki adımlar

1. Doğrulama kuyruğundaki videoları `research/scripts/annotate_intervals.py` ile etiketleyin. Sistem önerisini ground truth saymayın.
2. Testi açmak için tek komut, kullanıcı kararıyla: `ALLOW_FINAL_TEST=1` ve `research/scripts/run_final_test.py`. Seçilen model `hist_gradient_boosting`. Test çıktısından sonra eşik değiştirmeyin.
3. Canlı motora araştırma modelini bağlamadan önce mevcut regresyon testleri ve tek atış test sonucu gerekir.
4. Aktör grubu metadata’sı gelirse ayrımı yeniden kurun. Mevcut dondurulmuş ayrımı sessizce değiştirmeyin.
5. Harici küme, lisans metni tek kaynakta netleşmeden indirilmemelidir.
