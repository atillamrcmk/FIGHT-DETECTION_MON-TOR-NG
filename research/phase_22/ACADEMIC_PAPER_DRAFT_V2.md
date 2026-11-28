# Group-aware evaluation of a lightweight pose model and a frozen image backbone on AIRTLab

## Abstract

We compare a frozen histogram gradient boosting model on pose-track summaries with a frozen ImageNet EfficientNet-B0 under an incident-group split of the AIRTLab clips. The boosting model had been locked before its one test: balanced accuracy 0.746, F1 0.826, MCC 0.493 on 70 videos from 35 groups. A regularized retuning lowered in-sample balanced accuracy from 1.000 to 0.960 and did not raise validation balanced accuracy (0.786 versus 0.799). A paired group bootstrap of the difference included zero. Replacing the group split by a video-level stratified split on the 210 training videos changed mean balanced accuracy only from 0.727 to 0.734, while placing cameras from the same incident on opposite sides of the folds. An 8-frame mean of frozen EfficientNet-B0 embeddings reached validation balanced accuracy 0.832. A 7.2-million-parameter transformer selected by training cross-validation fell to 0.729 on validation. A fusion rule selected on out-of-fold training scores did not change the validation decisions of the image model. These validation figures are not a new locked test, and they are not comparable to chunk-level accuracies near 0.97 or to video-level accuracies near 0.90 obtained under other partitions.

## What this draft does not claim

It does not claim a new state of the art, a first use of pose, group splits, or transformers, or a prison or production deployment. It does not assign intent or identity. The live alarm thresholds and the frozen weight file were not changed. The SHA-256 of that file remains `e2396b3a2041e5c500c9f33a86ae1ab417bc0382287ca50de97ce12138ae5796`.

## Protocol

Each incident keeps both cameras in one split. The seed-42 split has 105, 35, and 35 groups. The test groups stay closed for every new fit, ablation, and fusion weight. The primary development metric is balanced accuracy. Early stopping inside the boosting model is off, because its internal holdout is not group-aware.

## Published numbers are a different unit

Sernani et al. (IEEE Access, 2021, doi:10.1109/ACCESS.2021.3131315) score 16-frame chunks. Their Table 11 means are 0.961 accuracy for C3D plus SVM and 0.9715 accuracy for ConvLSTM, over five stratified shuffle splits of 2829 and 708 chunks. Their notebook pools both cameras and calls `StratifiedShuffleSplit` without a group key. Becerra-Suarez et al. (Frontiers in Computer Science, 2026, doi:10.3389/fcomp.2026.1934449) report video-level AIRTLab accuracy 0.8952 ± 0.0082 for EfficientNet-B0 with mean pooling, with the spread taken across three seeds on one fixed partition. The paper states that this spread is training noise. It does not state an incident-group constraint. Ustek et al. (arXiv:2308.16325) report multiclass sequence accuracy 0.798 for Neutral, Aggressive, and Victim windows, which is not a binary video score. A cited 0.84 accuracy for CAMIL was not present on the DOI page retrieved here and is omitted.

## Development results

On training groups, the frozen boosting hyperparameters score 0.727. The selected regularized setting scores 0.780 inside that same search and 0.762 as a nested outer mean, with outer folds from 0.679 to 0.839. Its single validation balanced accuracy is 0.786.

Person count and clustering dominate permutation importance. Removing person count drops validation balanced accuracy from 0.799 to 0.704. The constant fight-classifier feature changes nothing. CAM-01 validation balanced accuracy is 0.726 and CAM-02 is 0.871.

Frozen EfficientNet-B0, official ImageNet-1K V1 weights, 8-frame mean pooling and a balanced logistic head: training group balanced accuracy 0.865, validation 0.832, F1 0.907, specificity 0.708. Sixteen-frame mean pooling reaches validation 0.842 but was not the training-fold winner. The transformer head has 7,222,017 parameters, training-fold balanced accuracy 0.872, and validation 0.729. Partial fine-tuning of the backbone was not run after that gap.

Calibrated averaging of pose and 8-frame scores won the training out-of-fold comparison (0.887 versus 0.866 for the image model alone) and then matched the image model on validation at 0.832. Equal-weight averaging scored 0.906 on validation and was not selected. Selecting it after that look would spend the validation set.

## Robustness and cost

On all 70 validation videos, dropping every second saved frame lowers balanced accuracy from 0.799 to 0.765. Keeping only frames with pose quality at least 0.85 lowers it to 0.485, because the median pose quality is 0.800. On eight videos chosen before the corruption results, clean balanced accuracy is 0.625. Brightness scaled by 0.4, JPEG quality 20, and keeping every third frame each give balanced accuracy 0.5 and MCC 0 on that subset. One flip changes the subset score by 0.125, so the blur result of 0.75 is not an improvement claim.

The boosting file is 179,568 bytes. Scoring 70 videos is 1.7 ms. The pose pipeline that builds the features ran at 28.75 frames/s on the locked test. Embedding extraction for 280 videos took 508 s. A GPU forward of 16 resident frames took 14.0 ms and peaked at 208 MB. That forward rate is not an end-to-end rate, and it is not compared with published latencies from other machines.

## External sets

RWF-2000, RLVS, UBI-Fights, Hockey Fight, and Re-DID were not downloaded. Licenses or redistribution terms were missing, conflicting, or limited to author approval. No cross-dataset number was produced. The protocol, if a set becomes usable, is to freeze the target test before any source model is chosen and not to refit on the target.

## Conclusion

The locked test result stands. Regularization reduced memorization and did not improve validation. A group split matters for integrity even when, on these 15 features, it changes balanced accuracy by less than one point. A frozen image backbone with mean pooling is the first RGB setup in this repository to exceed the pose model on the development validation set. A large temporal head and a fusion rule did not add a confirmed gain. None of the new scores has been passed through the sealed test.
