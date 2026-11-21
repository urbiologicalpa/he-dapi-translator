# Tooling strategy — micro-sam and OpenResearch

Date: 2026-11-20 UTC
Status: **ASSESSED / NO GPU SPENT / PILOT DECISIONS RECORDED**
Scope: place micro-sam and alphaXiv/OpenResearch into the H&E→DAPI program
without changing gate v2, the canonical ledger, or the Kaggle budget.

## Decision

1. **M2b remains the next GPU arm.** The threshold diagnosis already showed the
   residual merge defect is not fixable by changing the StarDist operating
   point. M2b should add one merge-aware mechanism and keep gate v2 frozen.
2. **micro-sam is an offline/secondary tool, not the gate evaluator.** Use it
   for a cheap diagnostic on real vs generated DAPI, for annotation/QC, and
   conditionally for better H&E priors or DAPI instance targets. Do not swap
   StarDist `2D_versatile_fluo` in gate v2 mid-stage.
3. **OpenResearch is a research-operations and literature layer, not compute.**
   It has no Kaggle backend. Use `orx discover`/`orx paper` for literature and
   a sidecar experiment tree for M2b/M3; keep `docs/program` as the canonical
   budget/ledger.
4. **Do not combine micro-sam and a new loss in the same arm.** That would
   change two variables and make the result uninterpretable.

## Why this is timely

- M2-CAL corrected count directionally (e5 count 0.3382) but lost F1 (0.3107);
  the e1 checkpoint still passes F1/density but fails count/split/merge.
- CPU threshold diagnosis: e1 at prob 0.7 reaches F1 0.3995, count 0.2016,
  density 0.9554, split 0.0364, but merge **0.0884**. e5 at 0.5 reaches merge
  0.0627 but F1 0.3161. NMS changes merge by <0.01. **No fixed operating point
  passes.**
- M1's auxiliary boundary target is an **outer contour** (`fg & ~eroded`), not
  the internal interfaces between touching nuclei. That is a plausible reason
  the existing boundary loss did not address merge. M2b should target internal
  separation explicitly.

## micro-sam fit matrix

| Job | Fit | Mode | Gate impact | Decision |
|---|---|---|---|---|
| Secondary segmentation of real/generated DAPI | High | offline diagnostic | none | **D1, after M2b** |
| Annotation / correction / QC in napari | High | product add-on | none | later; not runtime default |
| Better H&E nuclei prior | Medium | offline prior builder | none until a separate arm | conditional MS-1 |
| DAPI instance teacher for merge loss | Medium–high | offline target builder | none until a separate arm | conditional MS-2 |
| Primary gate evaluator | Low | would invalidate comparability | breaks gate | **do not do** |
| Runtime production dependency | Low now | PyTorch/SAM2/napari is heavy | product risk | defer |

### Version and constraints (verified 2026-11-20)

- PyPI `micro-sam==2.0.1`, **MIT** package license, Python >=3.11; depends on
  `torch>=2.5`, `sam2==1.1.0`, `napari<0.11`, PyQt6 on Linux, `torch-em`,
  `trackastra`, etc.
- micro-sam v2 is SAM2-based; models include `hvit_t_cells`, `hvit_b_cells`,
  `hvit_l_cells` for light microscopy. PathoSAM histopathology models
  (`vit_b_histopathology`, `vit_l_histopathology`, `vit_h_histopathology`) are
  in the v1 subpackage and are SAM1-era.
- CPU works for 2D interactive segmentation and classifiers, but automatic
  segmentation/training are slower; docs recommend >8 GB RAM and a GPU for
  practical automatic/3D work. This box has 3.7 GB RAM and no GPU, so local
  automatic micro-sam is **not** a safe default.
- Model weights are downloaded separately (BioImage.IO/Zenodo/Hugging Face).
  Package MIT does not automatically settle model-weight licenses; verify
  before shipping a product dependency.
- On Kaggle, install into an isolated environment and do not rely on the
  kernel's base Torch. A one-off T4 diagnostic is acceptable; product runtime
  is not.

## OpenResearch fit

- CLI **0.2.28** installed as an unmanaged binary at
  `$HOME/.local/openresearch-cli/orx` (no PATH change, no auto-updater);
  telemetry disabled with `orx telemetry off`.
- Thin OpenCode skill installed at
  `$HOME/.config/opencode/skills/orx/SKILL.md`; future sessions can use
  `orx discover` / `orx paper`.
- Useful now: `orx discover keyword|embedding|openalex|biorxiv|pubmed` and
  `orx paper` for literature; `orx skill` for the experiment-tree protocol.
- Useful later: a **sidecar** project per GPU arm, with experiments as a tree,
  frozen run commands, and local logs/artifacts. This matches the program’s
  existing one-variable-per-arm rule.
- Not useful as: Kaggle launcher (no Kaggle backend), canonical budget ledger,
  secret store, or a replacement for `docs/LIVE_STATE.md`.
- Constraints: project creation is dashboard/chat-driven (`orx up`), local
  SQLite store is under `~/.local/share/openresearch`, runs time out after
  4 h on managed backends, and the desktop app is heavy for WSL. Pilot from a
  separate clone/worktree, never from the canonical checkout.

## Literature signals (OpenResearch `orx discover`, 2026-11-20)

- μSAM2 (bioRxiv `10.64898/2026.11.12.766082`): SAM2 adapted to 2D/3D light
  and electron microscopy; strong automatic/interactive segmentation,
  classification, tracking; napari. Supports micro-sam as a serious secondary
  segmentation/annotation tool.
- Robustness benchmark (bioRxiv `10.64898/2026.08.21.746302`): across 36
  corruption types, clean-image performance did not predict robustness, and
  **StarDist was more robust than many foundation-model counterparts**. This
  supports keeping StarDist as the frozen gate.
- MaskMerge (alphaXiv `2610.22921`): cross-instance token fusion is a real
  failure mode in instance segmentation; instance-aware constraints preserve
  boundaries. Supports a separation-aware M2b.
- GDBA-Net (alphaXiv `2610.20073`): frozen SAM2 encoder + semantic/frequency
  adapters improves cross-domain nuclei segmentation. A candidate for a later
  micro-sam-based prior/teacher arm, not for M2b.
- COMB (alphaXiv `2609.10914`) and DynaCell (alphaXiv `2611.02324`): virtual
  staining evaluation is moving toward tiling consistency and
  phenotype/segmentation-aware metrics. Relevant to M4 evaluation, not gate v2.

## Experiment queue

Planned spend is **≤3.75 T4h of the 5.93 T4h remaining**, one GPU job at a
time. Nothing below is launched by this memo.

| ID | Question | Change | Budget | Decision rule |
|---|---|---|---:|---|
| **M2b / SEP** | Does internal-instance separation supervision fix merge without losing M2 count gains? | Add internal watershed separation target + fourth aux channel/loss to M2; seed e1; 6 epochs; keep count 2.0. | ≤1.5 T4h | Promote only if **all** gate v2 thresholds pass; primary merge ≤0.0627. No extension. |
| **D1 / MS-EVAL** | Is merge a generation defect or a StarDist limitation? | Run micro-sam `hvit_b_cells` AIS/APG on real DAPI and generated e1/e5 DAPI over the 63 registered val patches; compare micro F1/count/split/merge to StarDist. No training. | ≤0.25 T4h | Run after M2b; if micro-sam separates e1 merges, detector headroom exists but gate stays frozen; if it also merges, generation is the bottleneck. |
| **MS-1 / PRIOR** | Can PathoSAM refine the H&E prior beyond StarDist? | Prompt PathoSAM v1 `vit_b_histopathology` with StarDist centers on a stratified subset; compare prior masks/count/downstream proxy. | ≤1.0 T4h | Only if D1/M2b leaves prior quality as the bottleneck; separate arm; no gate change. |
| **MS-2 / TARGET** | Are micro-sam DAPI instances better training targets than Otsu/watershed? | Build `hvit_b_cells` AIS instance targets for train/val; audit against StarDist; train a separate M4-style arm. | ≤1.0 T4h | Only after M2b; never combine with M2b in one run. |
| **OR-1 / SIDECAR** | Does an OpenResearch experiment tree improve provenance for GPU arms? | Sidecar clone for M2b; root baseline + child experiments; commands frozen; logs/artifacts local. | 0 GPU | Keep `docs/program` authoritative; abandon if it duplicates ledger without adding evidence. |

## Guardrails

- Gate v2 SHA `15497d67…` and StarDist `2D_versatile_fluo` remain frozen.
- No test945 read; no promotion; no public/clinical claim; no commit without an
  explicit request.
- No concurrent Kaggle runs; `bash scripts/crash_guard.sh --preflight` before
  any push/pull.
- No Kaggle token, HF token, or private data in an OpenResearch project,
  prompt, log, or shared `.orx` file.
- No micro-sam model weights committed to the repo; keep downloads in
  `~/.cache` or a Kaggle working directory.
- Any gate-relevant claim still comes from the frozen StarDist evaluator.

## Immediate next actions

1. Freeze `docs/M2B_LAUNCH.md` (separation target/loss, config, seed, stop
   rules) before touching GPU.
2. Implement the internal separation target + loss behind a flag; add focused
   tests; run a 1–2 step CPU smoke.
3. Launch M2b first (gate-relevant); run D1 only after it completes, and only
   if the micro-sam environment can be built reproducibly on Kaggle without
   breaking the T4 Torch stack. Otherwise defer micro-sam to the offline
   annotation/prior workstream.
4. Record M2b/D1 in `docs/program/TASKS.json` and reserve the budget before
   launch.

## Sources

- micro-sam: <https://github.com/computational-cell-analytics/micro-sam>
- micro-sam docs: <https://computational-cell-analytics.github.io/micro-sam/>
- OpenResearch: <https://github.com/alphaXiv/OpenResearch>
- OpenResearch install/docs: <https://openresearch.sh/docs/install>
- OpenResearch experiments: <https://openresearch.sh/docs/experiments>
- OpenResearch agents: <https://openresearch.sh/docs/agents>
