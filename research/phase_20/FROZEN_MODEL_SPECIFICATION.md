# Dondurulmuş model

Bu dosya test açılmadan yazıldı. Model dosyası yeniden eğitilmedi.

| Alan | Değer |
| --- | --- |
| Model | `research/results/EXP-003-CLASSICAL/hist_gradient_boosting.joblib` |
| Model SHA-256 | `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796` |
| Boyut | 179568 bayt |
| Feature configuration SHA-256 | `38170249658cfb96b19c936200bde2accac8045a5dbdc8185480da7bc4dee6a5` |
| Split SHA-256 | `314d28e1c6da38e843f3fcf96b9d4f3bdb0d4b81df1c7d693c713b86d1b9d1b8` |
| Manifest SHA-256 | `2d1b98f84864ea4af4b05b0b7421f48f3539a9fe6b0c47b066712546383ed9c3` |
| Git commit | `15255f487f993d5512e280aec0fef8355caa29f6` |
| Karar eşiği | 0.5. `predict` olasılığı bu kesimi kullanır. |
| Eğitim örneği | 210 video, 105 olay grubu |
| Özellik sayısı | 15 |
| Ölçekleyici | Yok |
| max_iter | 150, tamamı kullanıldı |
| learning_rate | 0.08 |
| l2_regularization | 0.0 |
| loss | log_loss |
| max_leaf_nodes | 31 |
| max_depth | sınır yok |
| min_samples_leaf | 20 |
| max_bins | 255 |
| max_features | 1.0 |
| class_weight | balanced |
| random_state | 42 |
| early_stopping | auto, fiilen kapalı |
| Doğrulama özellik ve tahmin süresi | 1.422 saniye, 70 video |
| Doğrulama yalnız `predict` süresi | 0.00485 saniye |
| Eğitim süresi | Orijinal deneyde kaydedilmedi. Yeniden eğitim yapılmadı. |
| Bağımlılık kilidi | `research/phase_20/requirements-final-test.lock.txt` |
| scikit-learn | 1.6.1 |
| joblib | 1.6.0 |
| numpy | 2.5.4 |

Feature configuration özeti: kare bileşenlerinin video içi maksimum ve ortalaması, pose kalitesinin ortalaması, kişi sayısının ortalaması ve kare sayısı. Eksik bileşen 0 yazılır. Bu kuralın kanonik JSON özeti yukarıdaki feature hash’idir.

Joblib dosyası Git izleme dışındadır. Sabitleme hash ile yapılır, commit dosyanın kendisini içermez.
