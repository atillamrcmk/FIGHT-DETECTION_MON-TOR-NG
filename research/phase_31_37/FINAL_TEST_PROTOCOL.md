# Nihai test protokolü

Bu dosya protokolü kilitler. Test bu fazda açılmadı. `run_final_test.py` çalıştırılmadı.

## Açılmayacak eski testler

AIRTLab tohum 42 test bölümü 70 video ve 35 gruptur. FAZ 20'de baseline, dondurulmuş HGB ve eğitim çoğunluğu için açıldı. Yeni başlıkların bağımsız kanıtı olarak yeniden açılmaz.

Surveillance Fight 300 klip ve 74 grup, sıfır-atışta skorlandı. Yeni modelin bağımsız kanıtı olarak kullanılmaz. Eşik ve ağırlık öğrenmesine kapalıdır.

## Hazır duran VID bölümü

Dosya: `research/datasets/splits/vid_blurred_seed31.json`.

- Tohum 31, test oranı 0,2, 3020 video.
- Geliştirme 2416, kilitli test 604.
- `training_allowed_on_sealed_test` yanlış.
- `threshold_learning_allowed_on_sealed_test` yanlış.
- Gömme ve skor bu 604 kimlik için yapılmadı.
- Açılış, ayrı ve açık bir kullanıcı onayı ister. Bu fazın genel araştırma izni o onayı vermez.

Grup kuralı dosya başınadır. Katılımcı kimliği yoktur. Aynı gönüllü iki bölüme düşebilir. Makale 72 katılımcı bildirir.

Tam SHA-256 ile 7 çift, bir dosyası geliştirmede ve bir dosyası kilitli testte olacak şekilde aynı baytı paylaşır. Liste `research/datasets/quality_reports/vid_cross_hash.json` içindedir. İleride açılacak bir skorlamada bu 7 kilitli dosya bağımsız örnek sayılmaz. Skor yazılmadan önce dışlanır ya da eşleşen geliştirme kopyasıyla birlikte raporlanır. Sessizce düşürülmez.

## Açılırsa sabit kalacak kurallar

Eşik 0,5, geliştirme seçiminden gelir. VID testi üzerinde eşik aranmaz. Birincil metrik dengeli doğruluktur. Grup, dosya kimliğidir ve tam kopya sınırı ayrıca yazılır. Karşılaştırma, açılıştan önce dondurulmuş tek bir başlıkla yapılır. Açılıştan sonra ağırlık, artırma veya birleştirme değişmez. Sonuç kişi kimliği, suçluluk, niyet veya disiplin kararı olarak yazılmaz.

Bu fazda dondurulacak yeni başlık yoktur. Açılış için aday bırakılmadı.
