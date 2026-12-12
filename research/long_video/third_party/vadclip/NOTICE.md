# VadCLIP

Kaynak: https://github.com/nwpu-zxr/VadCLIP, commit `c41067f07d252efcda18008bea367886070c33b0`, lisans Apache-2.0 (`LICENSE`).
CLIP bileşeni OpenAI CLIP kodudur (MIT, https://github.com/openai/CLIP) ve aynı depodan alınmıştır.

Makale: Wu, Zhou, Pang, Zhou, Yan, Wang, Zhang. VadCLIP: Adapting Vision-Language Models for Weakly Supervised Video Anomaly Detection. AAAI 2024. arXiv:2308.11681.

Yapılan değişiklikler:

- `src/clip/clip.py` alınmadı. Bu dosya ağdan ağırlık indirir. ViT-B/16 katmanı doğrudan kurulur ve ağırlığı yazarların kontrol noktasından gelir.
- `encode_textprompt`, metin yerine belirteç dizisi alır.
- `layers.py` sabit `cuda` yerine modelin aygıtını kullanır. Deneme bloğu çıkarıldı.
- `simple_tokenizer.py` içindeki `ftfy` ve `regex` bağımlılığı kaldırıldı. Kullanılan etiketler yalnızca ASCII harftir.

Ağ yapısı ve sayısal işlemler değiştirilmedi.
