# İşlem

EXP-001 doğrulama videolarının ortalama işlem FPS değeri 30.34.
Önceki tek video GPU FP32 pose ölçümü 16.66 ms, tam hat 18.74 FPS’tir. Bu iki sayı aynı deneye ait değildir.
FP16 pose ölçümü 19.43 ms idi. Daha yavaş olduğu için kullanılmadı.

GRU süre 2.937 s, tepe VRAM 38040064 bayt.
TCN süre 1.281 s, tepe VRAM 23291392 bayt.
RGB süre 2.015 s, tepe VRAM 160509440 bayt.

Kayıtlı dosya boyutları:

- logistic_regression: 1825 bayt, SHA-256 `f19cd2128491afa5906d692a50dff799ac84b60c422c42e33170a060364c0b9f`
- random_forest: 1099177 bayt, SHA-256 `dbfe0c994e7c53711a606a976f0805ec55604ca738cfd124e7fb577145a5a097`
- hist_gradient_boosting: 179568 bayt, SHA-256 `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796`
- gru: 92486 bayt, SHA-256 `6078924a7878d653004aaee56cdacd25b702cfe99253edf3bb4ccbc48d0b6349`
- tcn: 56305 bayt, SHA-256 `4536ad8ad4b5e8730619801033a28722f6d735fb4700d6c4e857fdbaf61ae7e4`
- rgb_small: 23281 bayt, SHA-256 `25ee7ed2736a6dbb8e62eb9257f5af7ce52fe3519ae67a3b8440ba3c258c6336`
