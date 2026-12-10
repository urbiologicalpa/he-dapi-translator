# S3-017 — literature-grounded hypothesis matrix and decision memo

Date: 2026-11-30 UTC  
Status: **COMPLETE — no gate-crossing intervention is currently justified**  
Decision: **INCONCLUSIVE for the cause of the full-gate failure; S3-022 NOT JUSTIFIED**  
Next action: **one fixed-protocol, 0-GPU oracle candidate-decode test (D-A), then stop and adjudicate**  
Scope: synthesis and pre-registration only. No experiment, model/checkpoint load, test suite, GPU, Kaggle, `test945`, source/config/test edit, shared-ledger edit, or git mutation was performed for this deliverable.

**Post-matrix addendum (2026-12-02):** D-A was executed once after this file was written and stopped at 1/63 rows on the pre-registered RSS hard stop (`INCONCLUSIVE — technical/resource stop`); D-C was executed under S3-024 and passed its correctness probe. Program decision S3-023 is `INCONCLUSIVE`, legacy-baseline branch. See §10. Sections 1–9 remain the record as of 2026-11-30 and are not rewritten.

## 1. Decision and claim boundary

S3-014/015/016 establish two real implementation problems and one unresolved decoder question, but **none supplies a directional prediction that all of gate v2 will cross**. H-C is supported as an objective/wiring defect; H-B is supported as a target/eval mismatch; H-A has operating-point evidence but no raw-candidate evidence; H-E is inconclusive; H-D is unsupported. The four experimental arms remain `DO_NOT_PROMOTE`, and the legacy e200 artifact remains the control/default rather than a gate-passing or release-approved model [E][M1][M2][M2B][M2C][G].

The next decision point is therefore diagnostic, not a training launch. Run D-A once on the fixed M2-CAL e5 operating point. If it does not support recoverable decoder loss, do not substitute another architecture, loss, target rebuild, seed, or threshold sweep. S3-021 should choose **INCONCLUSIVE / legacy-baseline definition** unless new 0-GPU evidence meets the admission rule in §§6–7. No claim in `docs/CLAIMS.md` is changed; maxpmx remains OOD-only; `test945` remains sealed [G][P].

## 2. Frozen protocol, gate, and evidence corrections

### 2.1 Primary protocol and gate

All comparisons must use registered `val1024`, rows `0,10,…,620` from `--num 630 --sample-stride 10`, the same 63 full fields, StarDist `2D_versatile_fluo`, and one-to-one Hungarian matching at IoU ≥0.5. No detector, crop, registration-state, or split substitution is permitted. Gate v2 is:

- micro F1 ≥ **0.32558310827399956** (1.25 × registered legacy);
- density Pearson r ≥ **0.90**;
- mean relative count error ≤ **0.30**;
- split ≤ **0.06395197481358746**;
- merge ≤ **0.06273756187006314**;
- mean p99 ≤ **80**; blank regression = **0**.

Semantic gate-v2 SHA-256: `15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702`; gate pointer file `docs/research/control_matrix/gate_v2.txt` SHA-256 `a51cb0232a11f9c9e7815b348071bcf7c98f52ff46d7700f07d3d13592fe7e7f` [E][GT]. StarDist is a pretrained object-level proxy, not a validated pathology reference standard [E][M4].

### 2.2 Matched evidence snapshot

The following are the fixed canonical representatives recomputed by S3-014, not newly selected checkpoints [E][J]:

| arm | micro F1 | count | density r | split | merge | p99 | gate interpretation |
|---|---:|---:|---:|---:|---:|---:|---|
| M1 e1, center prior | 0.308924 | 0.434046 | 0.786486 | 0.072988 | 0.062515 | 36.56 | F1/count/density/split fail |
| M2-CAL e1, full-field prior | 0.358739 | 0.369472 | 0.916084 | 0.071441 | 0.066531 | 47.63 | count/split/merge fail |
| M2b e6, full-field prior | 0.333355 | 0.327710 | 0.924241 | 0.063751 | 0.066218 | 45.97 | count/merge fail |
| M2c e4, full-field prior | 0.349383 | 0.419165 | 0.918439 | 0.072432 | 0.065779 | 42.76 | count/split/merge fail |

M1's invalid first-63 full-field sensitivity values are excluded; only stride-10 results are admissible [M1C]. M4 found registration provenance mismatches =0, deterministic GT-DAPI StarDist labels on 63/63 repeated rows, and modest blur/gamma sensitivity (mean per-patch count CV 3.31%); this rules out a simple corrupt-label/evaluator explanation but does not prove the remaining model mechanism [M4]. M4's historical narrow M2c recommendation has already been tested: M2c worsened count error from the M2b-e6 parent's 0.327710 to 0.3955–0.4192 and did not repair split/merge, so that route is closed rather than repeatable [M2C][E].

### 2.3 Mandatory correction to the M2b interpretation

`M2B_RESULT.md` called the separation target “functionally active” from epoch-level merge behavior [M2B]. The later code audit proves that the dataset emits `separation`, but `train_paired.py` copies only `fg`, `centre`, and `boundary` into `aux_targets`; `InstanceNucleiLoss` requires the missing `aux["separation"]` key. **The configured M2b/M2c separation-target term was therefore inactive.** The M2b measurements remain valid, but its earlier causal interpretation is superseded: epoch-to-epoch merge changes cannot be attributed to that target [C]. A wiring repair is a correctness prerequisite, not evidence that retraining will cross gate v2.

## 3. Literature frame

The literature motivates measurements, not a claim that a published method transfers to this translator or gate:

- **[L1]** Schmidt et al., *Cell Detection with Star-Convex Polygons*, MICCAI 2018. StarDist predicts object probabilities and radial polygon distances, thresholds candidate pixels, and uses NMS to retain instances. This directly motivates separating candidate-representation failure from candidate-selection/NMS failure. DOI: https://doi.org/10.1007/978-3-030-00934-2_30
- **[L2]** Graham et al., *HoVer-Net: Simultaneous segmentation and classification of nuclei in multi-tissue histology images*, Medical Image Analysis 58 (2019), 101563. Horizontal/vertical centre-distance maps supply instance-rich cues for clustered nuclei in that segmentation task. This motivates explicit instance representations, not a new model arm here. DOI: https://doi.org/10.1016/j.media.2019.101563
- **[L3]** Chen et al., *DCAN: Deep contour-aware networks for object instance segmentation from histology images*, Medical Image Analysis 36 (2017), 135–146. Auxiliary contour supervision separated clustered objects in that task. This supports testing whether interface supervision is actually wired and correctly targeted; it does not predict this repository's F1/count/split/merge response. DOI: https://doi.org/10.1016/j.media.2016.11.004
- **[L4]** Bai and Urtasun, *Deep Watershed Transform for Instance Segmentation*, CVPR 2017 (IEEE pagination 2858–2866). Learned watershed energy represents instances as basins and decoding cuts determine connected instances. This is background for marker/interface diagnostics, not authorization for a watershed architecture arm. DOI: https://doi.org/10.1109/CVPR.2017.305
- **[L5]** Faryna, van der Laak, and Litjens, *Tailoring automated data augmentation to H&E-stained histopathology*, MIDL 2021, PMLR 143:168–178. The paper documents domain-shift sensitivity and evaluates task-specific augmentation on its datasets. Here it motivates direct train/eval distribution measurement only, not augmentation-by-analogy or external-cohort inference. URL: https://proceedings.mlr.press/v143/faryna21a.html

Literature URLs were checked by web search on 2026-11-30. No external numerical result is imported into gate v2.

## 4. Ranked hypothesis matrix

Ranking is by **current internal evidence for a mechanism**, not by expected benefit of an intervention. Test order differs: H-A is first because it is the smallest unresolved no-retrain discriminator.

### Rank 1 — H-C: objective/wiring defect — **SUPPORTED as a defect; full-gate causality UNKNOWN**

**Internal evidence.** The separation target is dropped before the loss, making the intended M2b/M2c interface gradient inactive [C]. The count loss reduces each patch to soft foreground mass: synthetic equal-mass split/merge fixtures have identical loss, while the one-sided variant has exactly zero loss and gradient for the tested missing-nucleus case [C]. Thus it is not an instance-cardinality or topology objective and is blind to missing nuclei in that direction. Empirically, M2c's one-sided form increased overprediction rather than repairing the triad [M2C][E].

**Literature grounding.** Instance-aware centre/contour/energy representations can encode separation in their published segmentation tasks [L2][L3][L4]. They do not validate the present wiring, targets, or gate response.

**Decisive 0-GPU next test (D-C; correctness gate, not an efficacy experiment).** Before any future use of `aux_separation`, route exactly one missing key, `aux_targets["separation"]`, and run a fixed synthetic four-logit batch. Control = current dropped-key path; changed variable = key routing only. Pass requires a finite nonzero separation loss, nonzero gradient at the fourth logit, and unchanged fg/centre/boundary/count terms. Fail closed if any check fails. This confirms repair, not model improvement. No such code or test was run under S3-017.

**Predicted gate movement.** Activating the existing term predicts only **merge downward pressure**; count, split, F1, density, p99, and blank movement are **UNKNOWN**. Restoring a symmetric missing-mass penalty is not a new answer: M2-CAL used the symmetric mass form and still failed [M2]. **No full-gate directional prediction; no S3-022 arm.**

### Rank 2 — H-B: training-target/eval-GT mismatch — **SUPPORTED; intervention effect INCONCLUSIVE**

**Internal evidence.** On the identical eval63 real-DAPI images and native 1024 scale, current Otsu/EDT target construction yields **88,842 centres versus 48,373 cached StarDist GT objects: target/GT =1.836603 (1.8366×), +83.66%**. Targets have more centres on 62/63 patches, while mean foreground is 13.80% lower; centres per foreground area average 2.116× GT. Matching total centre count would require a 45.55% diagnostic reduction, but that arithmetic is not a licence to tune targets to a count [B][BM].

**Literature grounding.** StarDist's eval instances arise from learned object probabilities/radial geometry and NMS, whereas the training targets use Otsu foreground and EDT peaks [L1][B]. Auxiliary contours are useful only when their semantics match the desired instance decomposition [L3].

**Decisive 0-GPU next test (D-B; target feasibility only).** On a fixed, source-stratified registered-train subset, construct candidate targets from the frozen eval StarDist instance definition and compare row identity, foreground, centre count, and internal-interface width against the current targets. Control = hashed current target function; one change = instance-target source/definition. Pre-register the subset and hashes before running. Rebuild is technically justified only if rows align and the same mismatch reproduces; its model effect remains untested. Do not sweep EDT `min_distance`, Otsu offsets, Gaussian widths, or interface widths against val63.

**Predicted gate movement.** Eval-aligned targets should reduce excessive centre/separation supervision, so **count and split have a plausible downward direction**; increased foreground coverage may help density. **Merge may worsen as centres are removed, and IoU-F1 is UNKNOWN.** The audit explicitly provides no all-gate crossing prediction [B]. **No target-rebuild training arm now.**

### Rank 3 — H-A: decoder/operating-point loss — **PARTIAL for operating point; raw decode UNRESOLVED**

**Internal evidence.** Across ten exploratory M2 operating points, split–merge Spearman is −0.9030, while NMS changes merge by at most 0.001335 in the paired comparisons; no point passes all five recorded metrics [E][T1][T2]. The important near-miss is **M2-CAL e5, generated-DAPI `prob_thresh=0.5`, default NMS**: micro F1 **0.31609593263094005**, count **0.2840840895072741**, density **0.9343722099744641**, split **0.05762253339022618**, merge **0.06267755926785568**. It passes count/split/merge/density but fails F1 by **0.00948717564305951**; sweep p99 and blank are **UNKNOWN**, so this is not a full-gate evaluation or a selected operating point [T1][E].

The object evaluator decodes quantized generator DAPI; train-only aux maps are not the evaluator's direct output [C]. Existing aggregates cannot show whether StarDist's pre-NMS candidates contain nuclei later discarded [E][C].

**Literature grounding.** StarDist explicitly separates dense candidate polygon generation from probability thresholding and NMS [L1]. Therefore candidate recall and final-instance recall are distinct, measurable quantities.

**Decisive 0-GPU next test.** D-A in §5 is the immediate smallest test: fixed checkpoint, fixed generated-DAPI threshold, identical raw candidates, default decode as control, and GT-assisted pre-NMS oracle selection as the upper-bound diagnostic. No threshold grid or new checkpoint.

**Predicted gate movement.** If D-A supports H-A, the oracle upper bound predicts **F1 can increase** at the already triad-passing e5/p0.5 point. It does not supply a deployable decoder or a valid gate pass; density/count/split/merge/blank must be recomputed for any subsequent non-oracle decoder, and p99 must be recorded. **No current full-gate prediction and no training arm.** A positive oracle result redirects work to 0-GPU decoder design, not S3-022.

### Rank 4 — H-E: train/eval domain gap — **INCONCLUSIVE**

**Internal evidence.** Experimental-arm errors are diffuse: top-two source groups contribute 26.89–29.81% of FP+FN, source micro-F1 max/min ratios are 1.669–1.721, and FN rate is not monotone across density bins [E]. M4 found no dominant corrupt source and no robust direct-shift association with M2b F1; NCC is a tissue/stain proxy rather than a pure registration measure [M4]. Direct registered-train versus eval63 H&E/DAPI intensity, foreground, and augmentation statistics remain **UNKNOWN** [E].

**Literature grounding.** Domain shift and augmentation effects are dataset/task dependent in histopathology [L5]; their existence elsewhere does not establish H-E here.

**Decisive 0-GPU next test (D-E; independent, artifact-only).** Compare fixed train/eval patch distributions without model loads: H&E channel quantiles, DAPI quantiles, current-target foreground/centre density, source, and registration/NCC. H-E requires both (i) a pre-specified distributional discrepancy and (ii) a corresponding monotone or otherwise pre-specified residual-error pattern within eval strata. A discrepancy alone is not a failure mechanism. Control = existing eval63 rows; changed variable = none (measurement only).

**Predicted gate movement.** **UNKNOWN for every gate item.** No augmentation, resampling, stain normalization, or crop-policy arm is justified until an observed gap has a directional full-gate prediction.

### Rank 5 — H-D: representation/capacity — **NOT SUPPORTED**

**Internal evidence.** M2b object trends are non-monotone, and M2-CAL can already exceed F1/density gates while failing the object triad; M2c also exceeds F1 while count worsens [M2B][M2][M2C][E]. These results do not identify fixed 512/ngf64 capacity as the binding constraint. Published U-Net-based instance segmenters do not constitute capacity evidence for this generator or dataset [L1][L2].

**Conditional 0-GPU sanity test (D-D; deferred, not decisive for capacity).** A ten-registered-train-patch overfit test with unchanged architecture/objective can detect broken optimization, but successful overfitting would not predict val63 gate crossing and failure would still confound capacity with objective/target defects. It must not be used to justify M3 by itself. Use a pre-registered step cap, fixed patches, same-train-patch StarDist object readout, and the host memory envelope; stop at the cap.

**Predicted gate movement.** **UNKNOWN for F1 and the entire triad.** No capacity, longer-schedule, or architecture arm.

## 5. Immediate next test: D-A pre-registration (0 GPU; not yet run)

### Hypothesis

At fixed M2-CAL e5 generated images and `prob_thresh=0.5`, a material subset of default-decoded false negatives already has a geometrically valid pre-NMS StarDist candidate; candidate selection, rather than absent image evidence, limits F1.

### Fixed inputs and control

- Checkpoint: `/home/bikash/kaggle_m2cal_output/checkpoints/he2dapi_m2cal_512/checkpoint_epoch5.pt`, SHA-256 `0d0d5e81bb712bf3d9d07e9325a0680789916f6b5b75520e461bf3f63af4a82b`.
- Existing control evidence: `docs/research/m2/threshold_diagnosis.json`, SHA-256 `145c11ae2b4075073dc6963b9bfc6dc1fc61d06a3ea406d82a8da70a7fbabe29`; e5/p0.5 values in §4 [T1].
- Existing default-point evidence: `docs/research/m2/m2_e5_fullprior_val1024.json`, SHA-256 `66b40ed26c4fc104055ea0553656960a2259713e702718e2387f76cfc08a0871` [M2E5].
- Data/protocol: §2.1 only; GT decode remains frozen at the audited default probability `0.479071463157368`, NMS `0.3`; generated-DAPI probability is fixed at `0.5`, NMS `0.3` [B].
- Control = default StarDist candidate selection/NMS on the **identical raw candidate set**. One changed variable = GT-assisted oracle candidate selection before/instead of default NMS. Matching remains Hungarian IoU ≥0.5.
- If generated images/raw candidates are not cached, regenerate them only from the pinned checkpoint and data above; hash generated images and raw candidate arrays. No other checkpoint or operating point.

### Readouts and decision rule

1. Persist per-GT-object candidate matches, per-image candidate/final counts, default TP/FP/FN, oracle TP/FP/FN, and instance areas. This also fills S3-014's object-size/match-table gap for this fixed point [E].
2. Primary readouts: oracle micro F1 and the fraction of default FN GT objects with at least one pre-NMS candidate at IoU ≥0.5.
3. **SUPPORT decoder-recoverable loss only if both:** oracle micro F1 ≥0.32558310827399956 **and** ≥50% of default FN GT objects have such a pre-NMS candidate. Otherwise D-A = `SCREEN_FAIL` for decoder-dominant loss.
4. Technical inability to obtain identical raw candidates, verify checkpoint/data hashes, or reproduce the control = `INCONCLUSIVE`; do not replace the test with another threshold sweep.
5. Oracle output is an upper bound using GT and is **never** a gate result, selected model, or deployable decoder. A positive result permits only a separately pre-registered deterministic non-oracle decode screen. That screen must report every gate-v2 item on the same 63 patches before any arm discussion.

### Rule hash

SHA-256 of the following exact UTF-8 line (no trailing newline) is `88805b0e692092b25dc1d0ce2406b35a1b111450a61ad5c66d6f2abaf85ba2b6`:

```text
S3-017-D-A-v1|fixed_checkpoint=M2-CAL-e5|split=registered-val1024|rows=0,10,...,620|n=63|GT=StarDist-2D_versatile_fluo-default-frozen|generated_prob_thresh=0.5|control=default-StarDist-NMS-on-identical-raw-candidates|one_change=GT-assisted-pre-NMS-oracle-selection|matching=Hungarian-IoU>=0.5|support=oracle_micro_F1>=0.32558310827399956_AND_default_FN_with_preNMS_match_fraction>=0.5|budget=0_T4h|RSS_target<=768MiB|RSS_hard_stop=1GiB|stop=first_complete_result_or_technical_resource_stop|forbid=threshold_grid,checkpoint_shopping,seed_shopping,test945
```

### Budget, host, stop, and seal

- Budget **0 T4h**; CPU only; no Kaggle. Target ≤768 MiB RSS, hard stop 1 GiB; require MemAvailable ≥800 MB and SwapFree ≥200 MB before a model/detector load [H].
- Stop after the first complete fixed result. Stop before execution on hash/protocol mismatch, resource-limit risk, or unavailable raw-candidate parity. No retries that alter scientific parameters.
- No threshold/NMS grid, checkpoint expansion, seed shopping, target changes, or training. No `test945`; sealed-test policy is `not_read`.
- Current host preflight is **BLOCKED** for training/Kaggle pulls (SwapFree 217 MB <300 MB in the S3-009 report); D-A is a conditional light CPU diagnostic, not authorization to ignore its memory envelope [H]. S3-017 itself loaded no model.

## 6. Immediate 0-GPU work versus any future arm

### Immediate queue (in order)

1. **D-A oracle candidate decode** — primary, smallest unresolved mechanism test; execute once under §5.
2. **D-C wiring correctness probe** — mandatory before interpreting or reusing separation loss; no efficacy claim and no automatic retrain.
3. **D-B frozen target-feasibility audit** — only if target work remains on the table after D-A; no target-parameter tuning and no automatic retrain.
4. **D-E direct train/eval statistics** — independent artifact-only check; useful for ruling H-E in/out, not an augmentation launch rationale.
5. **D-D tiny-overfit sanity** — deferred; it cannot independently support capacity/M3.

D-C/D-B/D-E may be logistics/implementation preparations, but each execution needs its own fixed subset, controls, output paths, hashes, resource envelope, and stop rule. None was executed here.

### Future ≤1.5 T4h arm

**No arm is proposed.** A wiring-only arm, target-rebuild arm, composite loss, capacity increase, augmentation change, or alternative instance representation would currently be model-arm roulette because none predicts every gate item. In particular, “merge should improve” or “count/split should decrease” is insufficient when F1 and the coupled triad have repeatedly moved in opposite directions [E][M2][M2B][M2C].

A future arm becomes discussable only with: (i) two independent tests supporting the same mechanism; (ii) a fixed 0-GPU screen giving a directional prediction for **F1, count, density, split, merge, p99, and blank**, including known failure margins; (iii) one changed variable and the same registered val1024/StarDist/63 protocol; (iv) S3-021 done, H8 human approval, SAFE preflight; and (v) ≤1.5 T4h with ≥3.14 T4h reserve [P][H]. A positive oracle alone fails condition (ii) because it is GT-assisted.

SHA-256 of the following exact UTF-8 arm-admission line (no trailing newline) is `5847b7b8820912a5cf7cb099223c90872c2d9d81629622b56387cb171e22ae68`:

```text
S3-017-ARM-ADMISSION-v1|require=two_independent_tests_same_mechanism_AND_fixed_0GPU_screen_directionally_predicts_every_gate_v2_item|gate_sha256=15497d67aaf61d6e96f301cb27592eaf9af519fb897cbf087fb9052662ba2702|one_changed_variable|same_registered_val1024_StarDist_63_protocol|budget<=1.5T4h_and_reserve>=3.14T4h|require=S3-021_done_H8_approved_preflight_SAFE|otherwise=INCONCLUSIVE_legacy_baseline|test945=sealed
```

## 7. Decision memo and program stop rules

**Recommendation to S3-021:** record the mechanism for a full-gate intervention as **INCONCLUSIVE**, while retaining H-C and H-B as confirmed defects requiring correctness documentation. Execute D-A before considering any decoder implementation. Do not open S3-022. Define the legacy baseline with its matched-protocol metrics, proxy limitations, and explicit non-promotion status; this is a stop-and-report path, not a release claim [G][P].

Stop rules:

1. **No arm without a directional full-gate crossing prediction.** Narrow mechanistic directions are insufficient.
2. **D-A negative or technically non-parity result:** stop decoder work; no alternative checkpoint/threshold search under the same test.
3. **D-A positive:** stop after reporting; pre-register a deterministic non-oracle decode screen. Do not spend GPU merely because an oracle crosses F1.
4. **D-C/D-B repairs:** stop at correctness/feasibility evidence. They do not automatically unlock retraining.
5. **H-E/H-D:** stop unless their pre-specified measurements support the mechanism and the arm-admission rule is met; no M3 or augmentation by intuition.
6. **Global:** no extensions of M1/M2/M2b/M2c, no seed/epoch/threshold shopping, no gate-v2 edits, no detector/crop/registration comparisons, no test945, no promotion or claim upgrade.
7. **Resource stop:** obey §5 and the host gate; technical resource failure is not a scientific negative and must not be relabeled as one.

## 8. Handoff

- **What changed:** the four failed arms are now interpreted through three completed audits; M2b/M2c's separation mechanism is known to have been unwired, the 1.8366× target-centre mismatch is quantified, and the one-sided count objective's missing-nucleus blindness is explicit.
- **What it means:** real defects exist, but their repair has no established joint F1/count/split/merge direction. The M2-e5/p0.5 triad-passing/F1-failing point is a diagnostic control, not a candidate or full-gate pass.
- **Next decision point:** D-A result. If negative, choose INCONCLUSIVE/legacy baseline. If positive, decide whether to pre-register a non-oracle 0-GPU decoder screen. **S3-022 remains unjustified in either case without the additional admission evidence above.**

## 9. Exact internal evidence registry

All hashes below were recomputed with `sha256sum` during S3-017. These files were read-only inputs.

| ID | Exact path | SHA-256 |
|---|---|---|
| P | `docs/program/SPRINT-02_PLAN.md` | `c2fbc2adfeed01ead3ed38d9d5ac8207e8130141d48714e99e4fe1410eb007e8` |
| E | `docs/research/s2_diag/eval/ERROR_FORENSICS.md` | `05ea6dba038e93d1d5feec7b4fa82a75321e49f07b6ade18de2a88a61abe2b1c` |
| J | `docs/research/s2_diag/eval/error_forensics_20261130.json` | `92cb878fa684acf732e3c9a078723fc9a48c79b49907309be2e26037524f68f1` |
| B | `docs/research/s2_diag/data/TARGET_AUDIT.md` | `70db10c4452bb3c2f8faa5000c497a36901fc759a3c6caedb32718f785383cfc` |
| BM | `docs/research/s2_diag/data/manifest.json` | `782b1b81399539a1bd31d7235dc3866a385af2c148b9b6ded183c8609382dd32` |
| C | `docs/research/s2_diag/ml/CODE_AUDIT.md` | `f031729770834a5410e7992ddc11e1bf1ed051b4b6768cd9578032b02b857e0d` |
| M1 | `docs/research/M1_SOFTPRIOR_RESULT.md` | `a4657d524b7e49e9b62b896488bc5a95614bd9a367c82ceb158ebb79838367f7` |
| M1C | `docs/research/m1/CORRECTION_FULLPRIOR.md` | `f43b525f0a7c58404255d34ec2223689536cca3b47b5a7e9748199d672a00ac6` |
| M2 | `docs/research/M2_CAL_RESULT.md` | `5685c628dd03ca92f2a1c96467a91504c6aef5c0868c36d1e5284c893ccd23a3` |
| M2B | `docs/research/M2B_RESULT.md` | `c9d5ddf496f22e4bd7e452882bbb2ea28606b22f6335151a0b1431f38e8a16f5` |
| M2C | `docs/research/M2C_RESULT.md` | `64084ba40c3c4acd2893ef9b718c2d4f6546f635f7cd32cf8a678ad44509f057` |
| M4 | `docs/research/M4_DATA_AUDIT.md` | `aa4c015f9b925cd7aa84477945f4bbd759a0dafed0b874599dcb4ef3df38bbad` |
| T | `docs/research/M2_THRESHOLD_DIAGNOSIS.md` | `4bec2aedc8b2d95f585a2654b8de39d0e4e8807f13b16936d7163adba76d307b` |
| T1 | `docs/research/m2/threshold_diagnosis.json` | `145c11ae2b4075073dc6963b9bfc6dc1fc61d06a3ea406d82a8da70a7fbabe29` |
| T2 | `docs/research/m2/threshold_nms_diagnosis.json` | `2fc747d9c6cf748378eb52851bee651a3f6a8615f1219c687241be3a89c26fde` |
| M2E5 | `docs/research/m2/m2_e5_fullprior_val1024.json` | `66b40ed26c4fc104055ea0553656960a2259713e702718e2387f76cfc08a0871` |
| GT | `docs/research/control_matrix/gate_v2.txt` | `a51cb0232a11f9c9e7815b348071bcf7c98f52ff46d7700f07d3d13592fe7e7f` |
| H | `docs/research/s2_diag/host/HOST_GATE.md` | `dfc3e970c57e4ed87097b4001c89ec97f5d2d18f1aed54534112dd98d5d30d16` |
| G | `docs/CLAIMS.md` | `df771f1d5d968dc009b8d2bfd4a29e3f03de773c28d0861e057c4416ac11487d` |

Verification of this deliverable after writing:

```bash
sha256sum docs/research/s2_diag/research/HYPOTHESIS_MATRIX.md
```

The final artifact SHA-256 belongs in the handoff rather than embedded self-referentially in this file.

## 10. Post-matrix addendum — 2026-12-02

Sections 1–9 above are the pre-execution record. Two pre-registered follow-ups have now run, and the program has adjudicated them. Neither result changes the hypothesis ranking or authorizes S3-022.

### 10.1 What executed after the matrix

| ID | Action | Result | Evidence |
|---|---|---|---|
| D-C / S3-024 | Routed the single missing `aux_targets["separation"]` key; fixed synthetic four-logit probe plus three-logit/no-target control | **PASS as correctness only**: 16 focused tests passed; separation loss finite/positive; fourth-logit gradient finite/nonzero; fg/centre/boundary/count terms unchanged. Still train-only; not decoded at inference | `docs/research/s2_diag/ml/DC_WIRING_REPAIR.md` |
| D-A / S3-023 | Ran the frozen oracle-candidate decode once at M2-CAL e5, generated-DAPI `prob_thresh=0.5`, default NMS | **INCONCLUSIVE — technical/resource stop**: row 0 completed; peak RSS **1285.9 MiB** > **1 GiB** hard stop; wall **597.41 s**; exit 2. No aggregate JSON. Row-0 traces are audit-only and must not be extrapolated | `docs/research/s2_diag/eval/da/ORACLE_DECODE_RESULT.md`; `docs/research/S3_DA_ADJUDICATION.md` |
| S3-027 | Packaged legacy e200 as the internal, non-promoted research baseline | **DONE**; legacy remains control/default, not a gate pass or release | `docs/research/LEGACY_BASELINE_TECHNICAL_REPORT.md` |

D-A row-0 audit-only trace (not a result): 11,587 raw candidates; default 680 predictions / 86 TP / 594 FP / 274 FN; oracle 107 / 107 TP / 0 FP / 253 FN; 22 of 274 default FN GT objects had a pre-NMS candidate at IoU ≥0.5. Row-0 F1 (default 0.1654, oracle 0.4582) and recovery fraction (0.0803) are **not** aggregate estimates.

### 10.2 Updated hypothesis status

| ID | Status after D-A/D-C | Rank |
|---|---|---|
| H-C objective/wiring defect | **Confirmed defect** (separation was unwired; count is foreground mass, not cardinality). D-C repaired the wiring as correctness evidence. **Full-gate causal effect remains UNKNOWN.** | 1 |
| H-B target/eval mismatch | **Confirmed mismatch** (88,842 targets vs 48,373 GT objects, 1.8366×; 62/63 patches). **Intervention effect INCONCLUSIVE.** | 2 |
| H-A decoder/operating-point loss | **Partial** (e5/p0.5 passes count/split/merge/density but fails F1 by 0.00949). Raw pre-NMS recoverability is **UNRESOLVED**: D-A stopped before aggregate parity/readouts. | 3 |
| H-E train/eval domain gap | **INCONCLUSIVE**; no monotone residual-error pattern established. | 4 |
| H-D representation/capacity | **NOT SUPPORTED**; native-scale 512 central crop, fully convolutional, errors not density-monotone. | 5 |

The M2b/M2c interpretation correction stands: the separation term was inactive during those runs, so their epoch-level merge changes cannot be attributed to it.

### 10.3 Single most decisive remaining test

**D-A-R: one resource-compliant rerun of the identical frozen D-A rule** (same checkpoint `0d0d5e81…`, same H5 `2f339c4c…`, same prior `0f44524c…`, same `prob_thresh=0.5`, same NMS 0.3, same Hungarian IoU ≥0.5), reusing only the validated `row_000000.npz` cache and adding a streaming/one-row memory bound that does **not** change a scientific parameter. This is the only remaining 0-GPU test that directly discriminates H-A and could redirect work to a deterministic non-oracle decoder screen.

- It requires explicit program direction; S3-023 forbids automatic resume.
- A technical fix is a resource change, not a new scientific variable, but it must be recorded as a dated amendment to the D-A rule before execution.
- If a compliant rerun cannot be mounted, close H-A as `INCONCLUSIVE` and keep the legacy baseline. Do **not** substitute a threshold sweep, a new checkpoint, or a target rebuild for this test.
- Secondary 0-GPU option if D-A-R is closed: D-B frozen target-feasibility audit (no model load, low RSS). It can confirm/reproduce H-B but cannot by itself predict a full-gate crossing.

### 10.4 Post-matrix artifact hashes

Recomputed 2026-12-02 with `sha256sum`:

| Artifact | SHA-256 |
|---|---|
| `docs/research/s2_diag/ml/DC_WIRING_REPAIR.md` | `b2c509f384e1cff5bc29aec1a0a02c16db2fda092af89d4593d5be5948cfc5fd` |
| `docs/research/s2_diag/eval/da/ORACLE_DECODE_RESULT.md` | `c40cf24e289dd040537b641f0f6213dcd76b5fdf6e95d5037ab27b2186f789a7` |
| `docs/research/S3_DA_ADJUDICATION.md` | `116212413c2f4b8c427d31ebd543f576e118b2a6cfb24e670bfc39f7b50ddf54` |
| `docs/research/LEGACY_BASELINE_TECHNICAL_REPORT.md` | `fd0cc639d7a86028a6ef0efa3470c11b8809c2bd75cfb4db8aa42d031050ce6f` |
| `scripts/research/s2_oracle_decode.py` | `d39b71fd5bc70c9c4170c9d34bef4b234f81ec5a52abaf76aa8fe46d9d46bed3` |
| `docs/research/s2_diag/eval/da/cache/row_000000.npz` | `29309a2ec6c21dc8c9327474c0714b918f4fb13887b29d1fdc38350012fcdcff` |
| `src/models/train_paired.py` (after D-C) | `3598b1ea68dca8b637a8377e528bca8e53aae3f3d3f917b7a7447b2fc0ed1f81` |
| `tests/test_s2_code_audit.py` (after D-C) | `c138b45d984b4fa2a2f4addc806e80f0b8efe28cb9886ebf754a52ee6f6277c2` |

Note: `docs/CLAIMS.md` was modified by another role after §9's hash was taken; §9 records the file as read during S3-017, not its current state. No claim status is upgraded here.

### 10.5 Handoff

- **What changed:** the separation target is now correctly wired (correctness only); the decoder oracle test was attempted and stopped on its own resource rule; legacy e200 is packaged as the internal baseline.
- **What it means:** H-C and H-B are real defects, but neither has demonstrated a joint gate crossing. H-A remains the only untested route to an F1 increase, and its test is resource-blocked rather than scientifically negative.
- **Next decision point:** authorize a memory-bounded D-A-R under the identical rule, or close as `INCONCLUSIVE` and stop at the legacy baseline. No GPU arm, no threshold/checkpoint shopping, no `test945`, no promotion.

### 10.6 Verified citation registry (opened 2026-11-30, re-checked 2026-12-02)

These sources motivate measurements only; none is imported as a numerical result into gate v2.

| ID | Citation | Supports | Link |
|---|---|---|---|
| L1 | Schmidt, Weigert, Broaddus, Myers. *Cell Detection with Star-Convex Polygons.* MICCAI 2018, 265–273 | Candidate probability + radial geometry + NMS are separable stages | https://doi.org/10.1007/978-3-030-00934-2_30 |
| L2 | Graham et al. *HoVer-Net: Simultaneous segmentation and classification of nuclei in multi-tissue histology images.* Medical Image Analysis 58 (2019) 101563 | Explicit instance cues help clustered nuclei | https://doi.org/10.1016/j.media.2019.101563 |
| L3 | Chen et al. *DCAN: Deep contour-aware networks for object instance segmentation from histology images.* Medical Image Analysis 36 (2017) 135–146 | Auxiliary contour supervision for clustered objects | https://doi.org/10.1016/j.media.2016.11.004 |
| L4 | Bai, Urtasun. *Deep Watershed Transform for Instance Segmentation.* CVPR 2017 (IEEE pp. 2858–2866) | Learned watershed energy / basin decoding | https://doi.org/10.1109/CVPR.2017.305 |
| L5 | Faryna, van der Laak, Litjens. *Tailoring automated data augmentation to H&E-stained histopathology.* MIDL 2021, PMLR 143:168–178 | Domain-shift sensitivity is dataset/task dependent | https://proceedings.mlr.press/v143/faryna21a.html |
| L6 | Bian, Philips, Cootes, Fergie. *HEMIT: H&E to Multiplex-immunohistochemistry Image Translation with Dual-Branch Pix2pix Generator.* arXiv:2403.18501v2 (2024) | Source dataset/protocol context; same-slide alignment | https://arxiv.org/abs/2403.18501 |
| L7 | Kofler et al. *blob loss: instance imbalance aware loss functions for semantic segmentation.* arXiv:2205.08209v3 (2022/2023) | Region losses can miss instance imbalance; instance-level losses target F1/detection | https://arxiv.org/abs/2205.08209 |
| L8 | Rachmadi, Poon, Skibbe. *Improving Segmentation of Objects with Varying Sizes in Biomedical Images using Instance-wise and Center-of-Instance Segmentation Loss Function.* MIDL 2024, PMLR 227:286–300 | Instance-wise + centre losses address instance imbalance | https://proceedings.mlr.press/v227/rachmadi24a.html |
| L9 | Kervadec et al. *Boundary loss for highly unbalanced segmentation.* MIDL 2019, PMLR 102:285–296 | Boundary/interface terms complement regional losses | https://proceedings.mlr.press/v102/kervadec19a.html |
| L10 | Tonks et al. *Can virtual staining for high-throughput screening generalize?* arXiv:2407.06979v3 (2024) | Virtual-staining generalization is shift- and cell-type-dependent | https://arxiv.org/abs/2407.06979 |

**UNKNOWN:** MC-NuSeg, `10.1007/978-3-031-96628-6_19` — publisher client challenge prevented verification; not cited as evidence. The StarDist FAQ, StarDist `nms.py`, and bin2cell segmentation docs were also opened in S3-017 but are implementation documentation, not peer-reviewed evidence, and are not used as numerical support.
