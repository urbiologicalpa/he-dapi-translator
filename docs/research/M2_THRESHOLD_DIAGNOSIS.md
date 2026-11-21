# M2-CAL threshold diagnosis — CPU only, exploratory

Date: 2026-11-19
Checkpoints: M2-CAL e1 (best F1) and e5 (best count)
Script: `scripts/diagnose_m2cal_threshold.py`
Artifacts: `docs/research/m2/threshold_diagnosis.json`,
`docs/research/m2/threshold_nms_diagnosis.json`

## Question

M2-CAL missed gate v2 on count/split/merge. Is that a generator defect or a
detector operating-point artifact? GT segmentation is frozen at the StarDist
default; only the **generated-DAPI** detection threshold/NMS is swept. This is
exploratory on val63 and **cannot promote or change gate v2**; test945 is
untouched.

## Sweep (prob_thresh, default NMS)

| ckpt | prob | F1 | count | density | split | merge |
|---|---:|---:|---:|---:|---:|---:|
| e1 | 0.3 | 0.317 | 0.744 | 0.875 | 0.0866 | 0.0539 |
| e1 | 0.5 | 0.364 | 0.322 | 0.920 | 0.0691 | 0.0686 |
| e1 | **0.7** | **0.399** | **0.202** | **0.955** | **0.0364** | 0.0884 |
| e5 | 0.3 | 0.268 | 0.794 | 0.900 | 0.0750 | 0.0477 |
| e5 | 0.5 | 0.316 | 0.284 | 0.934 | 0.0576 | **0.0627** |
| e5 | 0.7 | 0.346 | 0.274 | 0.942 | 0.0280 | 0.0834 |

At prob 0.7, e1's F1/count/density/split become strong (F1 0.399, count 0.202,
split 0.036), but **merge rises to 0.088**, above the 0.0627 gate. Lowering the
threshold reduces merge but over-counts badly. e5 at 0.5 is the only point with
count, split and merge all within gate, but F1 is 0.316 (<0.3256).

## NMS sensitivity (e1)

| prob | NMS | F1 | count | density | split | merge |
|---:|---:|---:|---:|---:|---:|---:|
| 0.65 | 0.5 | 0.394 | 0.158 | 0.949 | 0.0526 | 0.0825 |
| 0.65 | 0.7 | 0.390 | 0.159 | 0.948 | 0.0574 | 0.0811 |
| 0.70 | 0.5 | 0.398 | 0.193 | 0.955 | 0.0409 | 0.0875 |
| 0.70 | 0.7 | 0.396 | 0.187 | 0.955 | 0.0436 | 0.0867 |

NMS changes merge by <0.01 and does not rescue it.

## Conclusion

- Count over-prediction and split are partly an **operating-point** artifact:
  prob 0.7 removes them and raises F1 substantially.
- Merge is **not** threshold-fixable in the tested range: the point that fixes
  count/split makes merge worse, and NMS does not change that.
- No fixed (prob, NMS) reached all gate thresholds. Do **not** promote a
  threshold-tuned checkpoint; any calibration must be pre-registered and
  confirmed on held-out groups.
- The remaining mechanistic target is **merge/instance separation**, not more
  count calibration. A future M2b should add a merge-aware term or explicit
  instance-separation objective; otherwise stop GPU work.

## Caveat

Threshold selection on val63 is exploratory. It is not a gate result and must
not be used to claim a pass.
