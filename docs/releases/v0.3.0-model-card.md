# v0.3.0 model card

## Scope

This is a FACED-only validation report for the first baseline model.
No independent cross-dataset accuracy is claimed in this release.

## Method

- Features: 70 differential-entropy features.
- Labels: last 30 seconds before each subject-specific FACED `102` event marker, mapped through the official Code.zip `video2label()` source.
- Evaluation: leave-one-subject-out over FACED subjects.
- Classifier: balanced logistic regression with fixed C=1.0.
- Probability method: native logistic softmax probabilities.

## Results

- Labeled epochs: 44664
- Folds: 123
- Overall accuracy: 0.1983
- Balanced accuracy: 0.1959
- Macro F1: 0.1884
- Expected calibration error: 0.0132
- Sensitivity overall accuracy without sub091: 0.1983
- Sensitivity balanced accuracy without sub091: 0.1958

Confusion matrix:

[[1189, 338, 739, 599, 246, 322, 428, 270, 655], [469, 709, 692, 459, 338, 344, 691, 408, 682], [536, 335, 1644, 406, 212, 291, 601, 350, 400], [795, 394, 745, 795, 275, 332, 489, 287, 679], [634, 505, 637, 498, 411, 259, 757, 321, 772], [678, 368, 831, 510, 233, 544, 630, 387, 600], [511, 611, 989, 487, 376, 433, 1705, 581, 692], [480, 427, 752, 408, 279, 399, 819, 599, 617], [611, 416, 515, 506, 318, 297, 556, 298, 1263]]

## Limits

- FACED-only validation.
- No independent cross-dataset accuracy yet.
- Projection cohorts are expected to have domain shift.
- Emotion labels are elicitation labels, not ground-truth inner states.
