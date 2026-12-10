# Sprint 04 execution decision — S3-033

Date: 2026-12-05 UTC  
Decision: **Scenario A active for BOTH directions; 0 additional T4h; no GPU arm,
publishing, production, test945, or human approval simulated**

## Authorized now

1. **S3-034 / P0-1 (ml-engineer):** repair bidirectional distribution identity
   and package behavior; build but do not publish packages. Focused tests and an
   updated same-SHA matrix are required.
2. **S3-035 / R2 (data-engineer):** freeze and execute the preprocessing parity
   fixture matrix (grayscale/replicated RGB/blue-only/luma-discordant), <=512
   MiB and <=30 min, rule SHA-256
   `7dbe63cbafc141cd0fce6073d71ce01fe567ae16acd65a268d52f906687f1f2c`.

These jobs address product correctness and evidence provenance; neither is a
model-quality claim.

## Queued behind authorized work

- **P0-2:** exact selected-artifact ONNX export/parity after S3-034 and host
  clearance.
- **P0-5:** staging/promotion digest integrity after P0-2.
- **P0-4a/P0-4b:** persistent synthetic provenance and QC/OOD/abstention.
- **P0-3:** fail-closed WSI worker controls; real WSI UAT needs separate
  resources and must not run on the weak host.
- **R3A/R3B/R4/R5:** reverse failure, counterfactual, synthetic human-review dry
  run, and OOD protocols after R1/R2.

## Explicit owner resource decisions still blocked

- **D-A-R:** one separate-process, frozen-science 63-row CPU execution, <=1 GiB
  job-tree RSS and <=12 h, rule SHA-256
  `759b9daaa024c3d6a576e07dd382f63ce288fbd9f44bfb6e3bb268b9b8bc4d51`.
- **Reverse R1:** selected-generator identity plus direct full-val630 FID/LPIPS,
  <=1 GiB RSS and <=12 h, rule SHA-256
  `4c4505fbe7c3f2039bb5eb0547fc7f14d1399b3bfb898879ef4d2d32c423033c`.

No heavy model-load job starts without the owner's CPU-window approval and SAFE
host review. The two jobs are sequential, never concurrent on this host.

## Budget and human decisions

Current use remains **4.36/9 T4h**, with 4.64 remaining. No Scenario B/C spend
is selected. The illustrative 24 T4h expanded cap remains inactive unless the
owner explicitly approves it; even then, each scientific arm needs its own
complete directional gate prediction and approval.

The pathologist/H1 recruitment pack is ready. The owner must name human
protocol/recruitment leads, authorize outreach and compensation, and complete
selection, ethics/DUA, OSF, protocol content, and both signatures. Agents do not
contact readers or sign H1.
