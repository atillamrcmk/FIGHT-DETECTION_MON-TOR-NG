# İnsan etiketleme kuyruğu

Zamansal doğruluk hesaplanmadı. Aşağıdaki liste doğrulama videolarıdır. Test videoları bilerek dışarıda bırakıldı.

FN 23, FP 5, TP 23, TN 19.

Etiket aracı: `research/scripts/annotate_intervals.py`. Araç model tahmini göstermez. Kayıtlar insan onayından önce tamamlanmış sayılmaz.

Öncelik yanlış negatif ve yanlış pozitiflerdir.

| sample_id | tür | video etiketi | sistem | göreli yol |
| --- | --- | --- | --- | --- |
| AIRTLAB_0005 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam1\102.mp4 |
| AIRTLAB_0010 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam1\107.mp4 |
| AIRTLAB_0022 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam1\14.mp4 |
| AIRTLAB_0027 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam1\19.mp4 |
| AIRTLAB_0029 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam1\20.mp4 |
| AIRTLAB_0041 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam1\31.mp4 |
| AIRTLAB_0046 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam1\36.mp4 |
| AIRTLAB_0072 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam1\6.mp4 |
| AIRTLAB_0078 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam1\65.mp4 |
| AIRTLAB_0088 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam1\74.mp4 |
| AIRTLAB_0093 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam1\79.mp4 |
| AIRTLAB_0120 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\102.mp4 |
| AIRTLAB_0123 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\105.mp4 |
| AIRTLAB_0125 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\107.mp4 |
| AIRTLAB_0137 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\14.mp4 |
| AIRTLAB_0142 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\19.mp4 |
| AIRTLAB_0144 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\20.mp4 |
| AIRTLAB_0150 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\26.mp4 |
| AIRTLAB_0156 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\31.mp4 |
| AIRTLAB_0157 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\32.mp4 |
| AIRTLAB_0161 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\36.mp4 |
| AIRTLAB_0187 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\6.mp4 |
| AIRTLAB_0213 | FN | VIOLENT | NON_VIOLENT | violence-detection-dataset\violent\cam2\83.mp4 |
| AIRTLAB_0258 | FP | NON_VIOLENT | VIOLENT | violence-detection-dataset\non-violent\cam1\34.mp4 |
| AIRTLAB_0266 | FP | NON_VIOLENT | VIOLENT | violence-detection-dataset\non-violent\cam1\41.mp4 |
| AIRTLAB_0284 | FP | NON_VIOLENT | VIOLENT | violence-detection-dataset\non-violent\cam1\58.mp4 |
| AIRTLAB_0337 | FP | NON_VIOLENT | VIOLENT | violence-detection-dataset\non-violent\cam2\51.mp4 |
| AIRTLAB_0344 | FP | NON_VIOLENT | VIOLENT | violence-detection-dataset\non-violent\cam2\58.mp4 |

Kılavuz: `research/phase_02b/ANNOTATION_GUIDELINES_TR.md`.
Sistemin ilk alarm zamanı bir öneridir. Aralık ground truth dosyasına yazılmamıştır.
