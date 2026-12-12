# Son test protokolü

AIRTLab'in 70 videoluk kilitli testi FAZ 20'de açıldı. `research/scripts/run_final_test.py` ikinci koşuyu reddeder. Bu fazda açılmadı. Kullanıcının genel onayı, bitmiş testi yeniden skorlamak için kullanılmadı.

Surveillance Fight, skorlardan önce harici test olarak kilitlendi ve sıfır-atışta bir kez skorlandı. Bu skorlar model seçimine girmedi. Eşik 0,5 ve canlı 40/70 değiştirilmedi. Yeni bir doğrulayıcı test ilan edilmedi.

Yeni bir bağımsız test ancak şu koşullarda açılır:

- Manifest ve model hash'leri bu dosyadaki değerlerle aynıdır.
- Eğitim satırı ile test satırının grup kesişimi boştur.
- Surveillance Fight satırı eğitimde yoktur.
- Karar eşikleri önceden yazılmıştır.
- Seçim, harici skora bakılmadan yapılmıştır.
- Komut, mevcut sonuç dosyası varken sessizce üzerine yazmaz.

Şu an çalıştırılacak yeni bir nihai test komutu yoktur.
