# Uzun CCTV kaydı tarama modülü

Kayıtta olası fiziksel şiddet aralıklarını önerir, her aralık için inceleme klibi üretir ve kararı insana bırakır. Yerel ve internetsiz çalışır. Canlı uygulamadan bağımsızdır.

Sonuçlar: [RAPOR_TR.md](RAPOR_TR.md). Yöntemler: [MODEL_KARSILASTIRMA.md](MODEL_KARSILASTIRMA.md). Yapı: [MIMARI.md](MIMARI.md).

## Uygulama

Proje kökündeki `Kavga Analizi.cmd` dosyasına çift tıklayın.

1. **Video seç**, sonra **Analizi başlat**. Tarama ekranda canlı görünür, durdurulup sürdürülebilir.
2. Her klip için **Kavga var**, **Kavga yok** veya **Emin değilim** seçin. Sıradaki klip kendiliğinden açılır.
3. **Analizi adım adım izle** modeli o bölümde yeniden çalıştırır: baktığı bölge, skor ve karar görünür.

Yeni analizler `research/results/LONG-VIDEO/app` klasörüne yazılır. Sunucu yalnızca bu bilgisayardan erişilir, internet gerekmez. Pencere Edge veya Chrome ile açılır. Ekranlar React ile yazılmıştır (`web/src`); değişiklikten sonra `web\derle.cmd` çalıştırılır. Derleme için Node gerekir (`pip install nodejs-wheel-binaries`), kullanım için gerekmez.

## Komut satırı

Komutlar proje kökünden çalışır.

```powershell
.venv-research\Scripts\python.exe -m research.long_video analyze "kayit.mkv" --job "isler\kayit1"
```

Aynı komut yarım kalan işi sürdürür. Çalışan iş `Ctrl+C` ile veya başka bir pencereden durdurulur:

```powershell
.venv-research\Scripts\python.exe -m research.long_video stop --job "isler\kayit1"
```

Aralıklar izlenir ve onaylanır veya reddedilir:

```powershell
.venv-research\Scripts\python.exe -m research.long_video review-ui --job "isler\kayit1"
```

| Komut | İşi |
| --- | --- |
| `analyze` | Tarar, aralık ve klip üretir. `--profile` yöntemi seçer, `--device cpu` GPU'suz çalıştırır |
| `app` | Uygulamayı açar |
| `live` | Analizi tek pencerede adım adım gösterir, dosyaya yazmaz |
| `finalize` | Videoyu yeniden taramadan başka profille sonuç üretir (aynı model ve pencere) |
| `status`, `list` | İş durumu ve aralık listesi |
| `review` | Komut satırından karar yazar: `--event`, `--decision ONAY|RET|BELIRSIZ`, `--reviewer`, `--note` |

## Profiller

`research/configs/long_video.json` dosyasında dondurulmuştur. `dengeli` az yanlış alarm, `tarama` yüksek yakalama için seçildi. Ad biçimi `<model>_dengeli` ve `<model>_tarama` şeklindedir.

## Çıktılar

| Dosya | İçerik |
| --- | --- |
| `events.json` | Aralıklar, kaynak SHA-256, model kimliği, ayar, incelenemeyen süreler, kaynak kullanımı |
| `events.csv` | Aralık tablosu ve son insan kararı (Excel ile açılır) |
| `scores.csv` | Zamana göre skor |
| `clips/*.mp4`, `clips/*.json` | Klip ve kaynakla bağı: başlangıç, bitiş, kaynak ve klip SHA-256 |
| `review.jsonl` | Bütün insan kararları. Satır silinmez |
| `job.json`, `chunks/` | Devam için iş durumu |

Tespit olmaması, olay olmadığının kanıtı değildir. Bu uyarı her çıktıda yer alır.

## Model ağırlıkları

Modül internetten indirme yapmaz. Ağırlık eksikse hata verip durur. İnternetsiz bir bilgisayara kurarken dosyalar elle taşınır.

SlowFast ve X3D-M dosyaları (`SLOWFAST_8x8_R50.pyth`, `X3D_M.pyth`) `%USERPROFILE%\.cache\torch\hub\checkpoints` klasöründe durur. Bu bilgisayarda hazırdır. `TORCH_HOME` ortam değişkeni klasörü değiştirir.

VadCLIP profilleri için yazarların iki dosyası `research/long_video/weights/` klasörüne konur. Dosyalar depoya eklenmez.

| Dosya | Kaynak | SHA-256 |
| --- | --- | --- |
| `vadclip_xd.pth` | [XD-Violence modeli](https://stuxidianeducn-my.sharepoint.com/:u:/g/personal/pengwu_stu_xidian_edu_cn/EYlNnn_xfVxBtQZuQgngrMsBHY-i8QHTVOs7PmryzQ2MyA?e=99nxnR) | `a676c14d794a7046f7636041e601a5d9a2bef03708dbc4cae90f8b37ac2af2b4` |
| `vadclip_ucf.pth` | [UCF-Crime modeli](https://stuxidianeducn-my.sharepoint.com/:u:/g/personal/pengwu_stu_xidian_edu_cn/Eaz6sn40RmlFmjELcNHW1IkBV7C0U5OrOaHcuLFzH2S0-Q?e=x8wtVe) | `d064aba05190ce5f6652151e6259b24ca6dda83a1e6289bf343afb6f905a2c79` |

## Testler

```powershell
.venv-research\Scripts\python.exe -m pytest research\tests\test_long_video.py research\tests\test_web_app.py -q
```

Ölçümler ortak yürütücüdedir: `python -m research.runner evaluate-long-video --config <dosya>`. Dosyada `stage` alanı `development`, `test`, `live_engine` veya `report` olur. Test aşaması bir kez çalışır.
