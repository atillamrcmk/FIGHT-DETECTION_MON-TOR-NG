# Tekrar üretilebilirlik

Her ölçüm şunları `config.json` ve `environment.json` içine yazar:

- Python, NumPy ve PyTorch tohumu. Varsayılan tohum 42.
- İstenirse `torch.use_deterministic_algorithms(True)`.
- CUDA varsa `manual_seed_all`, `cudnn.deterministic=True`, `cudnn.benchmark=False`.
- Model ve video SHA-256.
- Git `commit` ve çalışma ağacının kirli olup olmadığı.
- Paket sürümleri ve `nvidia-smi` metni.

`deterministic: true` tekrar içindir. cuDNN benchmark ve nondeterministik çekirdekler GPU'da daha yüksek hız verebilir. Hız koşusu ile tekrar koşusu ayrı deney kimliğidir. Biri diğerinin sayısını taşımaz.

Sonuç klasörü `EXP-YYYYMMDDTHHMMSSZ-<8 hex>` şeklindedir. Var olan klasörün üzerine yazılmaz.

Bu fazdaki CPU pose koşusunda deterministik bayrak uygulandı (`deterministic_applied: true`). CUDA olmadığı için cuDNN alanları null kaldı. Tekrar sayısı 1 olduğu için aynı videonun ikinci bağımsız koşusu yoktur.

Koşu, ölçüm anındaki kirli git ağacını da kaydeder. Temiz bir bilimsel arşiv için koşu, commit edilmiş bir revizyondan alınmalıdır. Bu faz geliştirme sırasında koştuğu için ağaç kirli olabilir. Commit kimliği `15255f487f993d5512e280aec0fef8355caa29f6` olarak okundu. Bu, araştırma dosyalarının o commit'te olduğu anlamına gelmez.
