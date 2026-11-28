from __future__ import annotations

import json
from pathlib import Path

from research.experiments.exp001_baseline.metrics import classification_metrics


def write_phase_docs(root: Path, result: Path, train: list[dict], validation: list[dict], train_done: dict, val_done: dict, majority: str) -> str:
    phase = root / "research" / "phase_03"
    audit = json.loads((result / "dataset_audit.json").read_text(encoding="utf-8"))
    train_m = train_done["metrics"]
    val_m = val_done["metrics"]
    (phase / "DATA_LEAKAGE_AUDIT.md").write_text(_leakage(audit), encoding="utf-8")
    (phase / "BASELINE_RESULTS.md").write_text(_results(train, validation, train_m, val_m, majority), encoding="utf-8")
    (phase / "STATISTICAL_EVALUATION.md").write_text(_stats(train_done, val_done), encoding="utf-8")
    (phase / "CAMERA_CONSISTENCY_REPORT.md").write_text(_cameras(train, validation, train_done, val_done), encoding="utf-8")
    (phase / "ERROR_ANALYSIS.md").write_text(_errors(train, validation), encoding="utf-8")
    summary = _summary(train, validation, train_m, val_m, majority, train_done, val_done)
    (phase / "EXP001_SUMMARY_TR.md").write_text(summary, encoding="utf-8")
    return summary


def _fmt(value) -> str:
    if value is None:
        return "tanımsız"
    if isinstance(value, int):
        return str(value)
    return f"{float(value):.3f}"


def _metric_table(metrics: dict) -> str:
    names = [
        "tp", "fp", "tn", "fn", "accuracy", "balanced_accuracy", "precision", "recall", "specificity",
        "f1", "macro_f1", "mcc", "false_positive_rate", "false_negative_rate", "roc_auc", "pr_auc",
    ]
    lines = ["| Metrik | Değer |", "| --- | ---: |"]
    for name in names:
        lines.append(f"| {name} | {_fmt(metrics.get(name))} |")
    return "\n".join(lines)


def _results(train, validation, train_m, val_m, majority) -> str:
    return f"""# EXP-001 sonuçları

Pozitif sınıf VIOLENT. Tahmin, en az bir alarm tetiğidir. ROC-AUC ve PR-AUC maksimum risk skorunu kullanır. Test kümesi çalıştırılmadı.

Eğitimde değerlendirilen video {train_m['evaluated']}. Dışarıda bırakılan başarısız {train_m['failed_excluded']}. Gözlem yetersiz {train_m['insufficient_observation']}.

Doğrulamada değerlendirilen video {val_m['evaluated']}. Dışarıda bırakılan başarısız {val_m['failed_excluded']}. Gözlem yetersiz {val_m['insufficient_observation']}.

## Eğitim

{_metric_table(train_m)}

## Doğrulama

{_metric_table(val_m)}

## Çoğunluk sınıfı

Eğitim etiketlerinden çoğunluk sınıfı `{majority}`. Bu bir model değildir. Her videoya bu etiket verilir.

| Küme | Accuracy | Balanced accuracy | F1 | MCC |
| --- | ---: | ---: | ---: | ---: |
| Eğitim, sistem | {_fmt(train_m['accuracy'])} | {_fmt(train_m['balanced_accuracy'])} | {_fmt(train_m['f1'])} | {_fmt(train_m['mcc'])} |
| Eğitim, çoğunluk | {_fmt(train_m['majority_baseline']['accuracy'])} | {_fmt(train_m['majority_baseline']['balanced_accuracy'])} | {_fmt(train_m['majority_baseline']['f1'])} | {_fmt(train_m['majority_baseline']['mcc'])} |
| Doğrulama, sistem | {_fmt(val_m['accuracy'])} | {_fmt(val_m['balanced_accuracy'])} | {_fmt(val_m['f1'])} | {_fmt(val_m['mcc'])} |
| Doğrulama, çoğunluk | {_fmt(val_m['majority_baseline']['accuracy'])} | {_fmt(val_m['majority_baseline']['balanced_accuracy'])} | {_fmt(val_m['majority_baseline']['f1'])} | {_fmt(val_m['majority_baseline']['mcc'])} |

Maksimum risk medyanı, eğitim VIOLENT {_fmt(_median(train, 'VIOLENT'))}, eğitim NON_VIOLENT {_fmt(_median(train, 'NON_VIOLENT'))}. Doğrulama VIOLENT {_fmt(_median(validation, 'VIOLENT'))}, doğrulama NON_VIOLENT {_fmt(_median(validation, 'NON_VIOLENT'))}.

İkincil UYARI işareti birincil F1 hesabına girmez. Eğitimde en az bir UYARI veya ALARM olan video sayısı {sum(1 for row in train if row.get('secondary_warning'))}. Doğrulamada {sum(1 for row in validation if row.get('secondary_warning'))}.
"""


def _stats(train_done, val_done) -> str:
    def block(name, done) -> str:
        lines = [f"## {name}", "", "Birim olay grubudur. Tohum ve tekrar sayısı JSON dosyasındadır.", "", "| Metrik | Alt | Üst | Tanımlı tekrar |", "| --- | ---: | ---: | ---: |"]
        intervals = done["bootstrap"]["intervals"]
        for key, value in intervals.items():
            lines.append(f"| {key} | {_fmt(value['low'])} | {_fmt(value['high'])} | {value['defined_replicates']} |")
        lines.append("")
        lines.append(f"Grup sayısı {done['bootstrap']['groups']}. Tamamlanan tekrar {done['bootstrap']['completed_replicates']}.")
        return "\n".join(lines)

    return "# İstatistik\n\nVideo metrikleri çift kameralı gruplardan gelir. Aralıklar video düzeyindeki metriğin grup bootstrap dağılımıdır. Grup etiketine çökertilmiş ayrı bir karar değildir.\n\n" + block("Eğitim", train_done) + "\n\n" + block("Doğrulama", val_done) + "\n"


def _cameras(train, validation, train_done, val_done) -> str:
    parts = ["# Kamera tutarlılığı", "", "Kare kare zaman eşlemesi yapılmadı. Kişi kimliği eşleştirilmedi.", ""]
    for name, rows, done in (("Eğitim", train, train_done), ("Doğrulama", validation, val_done)):
        cameras = done["cameras"]
        agreed = sum(1 for row in cameras if row["agreement"])
        parts.append(f"## {name}")
        parts.append("")
        parts.append(f"Çift sayısı {len(cameras)}. Tahmin uyumu {agreed}/{len(cameras) if cameras else 0}.")
        outcomes = {key: sum(1 for row in cameras if row["outcome"] == key) for key in ("both_correct", "one_correct", "both_wrong")}
        parts.append(f"İkisi doğru {outcomes['both_correct']}, biri doğru {outcomes['one_correct']}, ikisi yanlış {outcomes['both_wrong']}.")
        diffs = [float(row["max_risk_abs_diff"]) for row in cameras]
        parts.append(f"Maksimum risk mutlak farkının ortalaması {_fmt(sum(diffs) / len(diffs) if diffs else None)}.")
        parts.append("")
        parts.append("| Kamera | Precision | Recall | F1 | n |")
        parts.append("| --- | ---: | ---: | ---: | ---: |")
        for camera in ("CAM-01", "CAM-02"):
            subset = [row for row in rows if row.get("status") == "COMPLETED" and row.get("camera_id") == camera]
            metrics = classification_metrics([row["label"] for row in subset], [row["prediction"] for row in subset])
            parts.append(f"| {camera} | {_fmt(metrics['precision'])} | {_fmt(metrics['recall'])} | {_fmt(metrics['f1'])} | {metrics['evaluated']} |")
        parts.append("")
    return "\n".join(parts)


def _errors(train, validation) -> str:
    rows = [row for row in train + validation if row.get("status") == "COMPLETED"]
    fp = [row for row in rows if row["label"] == "NON_VIOLENT" and row["prediction"] == "VIOLENT"]
    fn = [row for row in rows if row["label"] == "VIOLENT" and row["prediction"] == "NON_VIOLENT"]
    return f"""# Hata analizi

Yanlış pozitif {len(fp)}. Yanlış negatif {len(fn)}. Listeler `false_positives.csv` ve `false_negatives.csv` içindedir. Görüntü izlenmeden bir karedeki eylemin nedeni iddia edilmez.

Yanlış pozitiflerin maksimum risk ortalaması {_fmt(_mean(fp))}. Yanlış negatiflerin maksimum risk ortalaması {_fmt(_mean(fn))}.

Yanlış pozitiflerde gözlem oranı 0 olan video {sum(1 for row in fp if row.get('observation_status') == 'INSUFFICIENT')}. Yanlış negatiflerde {sum(1 for row in fn if row.get('observation_status') == 'INSUFFICIENT')}.

Olası teknik hipotezler, neden olarak kilitlenmeden:

- Şiddetsiz hızlı hareketler, canlı hattın hareket ve ajitasyon skorunu alarm eşiğine taşıyabilir. AIRTLab bu hareketleri bilerek içerir.
- Kişi tespiti azsa etkileşim kuralı iki iz gerektirir ve skor düşük kalabilir.
- Duvar saati beklemesi alarm sayısını birleştirir. Video etiketi ilk tetiğe bağlı olduğu için bu birleşme etiketi değiştirmez.
- Video etiketi karelerin hepsinin şiddet olduğu anlamına gelmez. Kısa bir alarm bütün videoyu VIOLENT sayar.
"""


def _leakage(audit: dict) -> str:
    return f"""# EXP-001 veri sızıntısı denetimi

Split dosyası değiştirilmedi. Test kümesi çalıştırılmadı.

- Video {audit['videos']}, grup {audit['groups']}.
- Karışık bölmeli grup {len(audit['mixed_split_groups'])}.
- Karışık etiketli grup {len(audit['mixed_label_groups'])}.
- Kamera çifti eksiği {len(audit['camera_pair_problems'])}.
- SHA-256 kopyası {len(audit['duplicate_sha256'])}.
- Dondurulmuş ayrımla uyuşmayan satır {audit['split_mismatches']}.
- İki grupta birden görülen dosya adı sayısı {audit['stems_shared_by_multiple_groups']}. Bunlar farklı sınıf klasörlerindedir.
- Aktör metadata: {audit['actor_metadata']}
- Yakın kopya metadata: {audit['near_duplicate_metadata']}

Bu metadata aynı oyuncu kümesinin farklı numaralı kliplerde iki bölmeye düşmesini kapatamaz. Bu bir sınırdır.
"""


def _summary(train, validation, train_m, val_m, majority, train_done, val_done) -> str:
    f1_gap = None
    if train_m["f1"] is not None and val_m["f1"] is not None:
        f1_gap = val_m["f1"] - train_m["f1"]
    return f"""# EXP-001 özeti

## 1. F1, precision ve recall

Doğrulama F1 {_fmt(val_m['f1'])}, precision {_fmt(val_m['precision'])}, recall {_fmt(val_m['recall'])}. Eğitim F1 {_fmt(train_m['f1'])}, precision {_fmt(train_m['precision'])}, recall {_fmt(train_m['recall'])}. Pozitif sınıf VIOLENT. Karar en az bir alarm tetiğidir.

## 2. Eğitim ve doğrulama farkı

Doğrulama F1 eksi eğitim F1 = {_fmt(f1_gap)}. Accuracy eğitim {_fmt(train_m['accuracy'])}, doğrulama {_fmt(val_m['accuracy'])}. Balanced accuracy eğitim {_fmt(train_m['balanced_accuracy'])}, doğrulama {_fmt(val_m['balanced_accuracy'])}.

## 3. Çoğunluk sınıfı

Eğitim çoğunluğu `{majority}`. Doğrulamada sistem balanced accuracy {_fmt(val_m['balanced_accuracy'])}, çoğunluk tahmincisi {_fmt(val_m['majority_baseline']['balanced_accuracy'])}. Sistem F1 {_fmt(val_m['f1'])}, çoğunluk F1 {_fmt(val_m['majority_baseline']['f1'])}. MCC sistem {_fmt(val_m['mcc'])}, çoğunluk {_fmt(val_m['majority_baseline']['mcc'])}. Çoğunluk tahmincisi hiç negatif üretmezse MCC tanımsızdır.

## 4. Yanlış pozitif ve yanlış negatif

Doğrulama FP {val_m['fp']}, FN {val_m['fn']}, FPR {_fmt(val_m['false_positive_rate'])}, FNR {_fmt(val_m['false_negative_rate'])}. Eğitim FP {train_m['fp']}, FN {train_m['fn']}.

## 5. Risk skorları sınıfları ayırıyor mu

ROC-AUC eğitim {_fmt(train_m['roc_auc'])}, doğrulama {_fmt(val_m['roc_auc'])}. PR-AUC eğitim {_fmt(train_m['pr_auc'])}, doğrulama {_fmt(val_m['pr_auc'])}. Sürekli girdi maksimum risktir. Medyan maksimum risk eğitimde VIOLENT {_fmt(_median(train, 'VIOLENT'))}, NON_VIOLENT {_fmt(_median(train, 'NON_VIOLENT'))}. Doğrulamada VIOLENT {_fmt(_median(validation, 'VIOLENT'))}, NON_VIOLENT {_fmt(_median(validation, 'NON_VIOLENT'))}.

## 6. Kamera tutarlılığı

Eğitim çiftlerinde tahmin uyumu {_agree(train_done)}. Doğrulama çiftlerinde {_agree(val_done)}. Bu, karelerin aynı anda aynı kişiyi gösterdiği anlamına gelmez.

## 7. Kritik teknik başarısızlıklar

Birincil eşik tek bir alarm karesini bütün videoya yayar. İki iz şartı, kaçırılan kişilerde etkileşim kuralını kapatır. Klip beklemesi duvar saatine bağlıdır ve alarm sayısını değiştirir. Zamansal referans olmadığı için gecikme ölçülmedi.

## 8. Gözlem kalitesi

Eğitimde gözlem yetersiz video {train_m['insufficient_observation']}. Doğrulamada {val_m['insufficient_observation']}. Bu videoların tahmini alarm kuralından gelir ve ayrıca işaretlenir. Poz kalitesi kare dosyalarındadır. Düşük kaliteyi doğruluk yüzdesi sayma.

## 9. Sonraki deney

Alarm kuralının video etiketine nasıl bağlandığı, hareket ve ajitasyonun şiddetsiz hızlı hareketlerden ayrılması, tespit kaçırmalarının FN ile ilişkisi ve grup düzeyinde aktör tekrarı incelenmelidir. Eşik optimizasyonu ve test kümesi bu deneyin parçası değildir.

## 10. Sınırlar

Sonuçlar video sınıflandırmasıdır, kişi bazlı olay çözümleme başarısı değildir. Zamansal doğruluk ölçülmedi. Test kümesi kullanılmadı. Aynı oyuncu kümesinin bölünmesi metadata ile kapatılamadı. Yakın kopya denetimi SHA-256 ile sınırlıdır. Grafikler gerçek koşu çıktısındandır.

Eğitim videosu {len(train)}. Doğrulama videosu {len(validation)}.
"""


def _median(rows: list[dict], label: str) -> float | None:
    values = sorted(float(row["max_risk_score"]) for row in rows if row.get("status") == "COMPLETED" and row.get("label") == label and row.get("max_risk_score") is not None)
    if not values:
        return None
    mid = len(values) // 2
    if len(values) % 2:
        return values[mid]
    return (values[mid - 1] + values[mid]) / 2


def _mean(rows: list[dict]) -> float | None:
    values = [float(row["max_risk_score"]) for row in rows if row.get("max_risk_score") is not None]
    if not values:
        return None
    return sum(values) / len(values)


def _agree(done: dict) -> str:
    rows = done["cameras"]
    if not rows:
        return "0/0"
    agreed = sum(1 for row in rows if row["agreement"])
    return f"{agreed}/{len(rows)}"
