# R4 protocol v1 text — DRAFT FOR HUMAN REVIEW ONLY

Date: 2026-12-08. Rule SHA-256: `41db7af8e5c41edcea62f9507f27095c647461592ae51b09a99993df92cf3c28`.
Parent protocol: `docs/review_protocol/protocol.json`, SHA-256 `d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec`.

**This is prepared text, not an approved or active replacement protocol. The controlled protocol remains v0.3 DRAFT with empty sign-offs. No H1 action has occurred.**

## 1. Scope and claims

Compare blinded real and generated images separately in both directions. Forward endpoints concern nuclear visibility/separability. Reverse outputs are **H&E-like visualizations only**, never “recovered H&E,” diagnostic equivalents, or evidence of clinical validity. Before H1, only synthetic/public dry-run fixtures are permitted. test945 remains sealed.

## 2. Design

- Pilot: 24 cases/direction, variance/rubric estimation only; not release evidence.
- Full study: 80–120 cases/direction, MRMC, minimum 3 and target 5 qualified human pathologists.
- Randomize real/generated slot within balanced blinded pairs. Do not display paired images adjacently.
- Session 1 is an independent first read: no agent suggestion, pair information, aggregate, feedback, or other reader’s scores.
- Session 2 uses the complementary slot and starts at least 21 full days after session 1 ends, proven by UTC timestamps for each reader.
- Record protocol deviations, missingness, abstentions, reader/case uncertainty, agreement, subgroup effects, and minority views.

## 3. Cases and controls

Freeze case selection, source groups, density/intensity strata, and cut points before reading. Include blank/empty, structurally invalid, and valid-but-OOD controls. Invalid inputs require abstention without generated pixels; valid OOD cases require separately reported false-accept/abstention behavior. Blank/negative and OOD controls are excluded from primary estimates and reported separately. No case may be excluded for making a result unfavorable.

## 4. Reader-facing endpoints

Forward: nuclear visibility, separability, count estimate, false nuclei, artifacts, display issues, confidence, action, and free text.

Reverse: nuclear preservation, morphology plausibility, hallucination presence/type, artifacts, saturation/blank appearance, confidence, action, and free text. Instructions must use “H&E-like visualization” wording.

Actions: `accept | amend | reject | escalate | ABSTAIN`. Blank, invalid, OOD, or insufficient-evidence items must permit abstention; abstentions are never silently imputed or dropped.

## 5. Agents, consensus, and dissent

Agents are assistive only and never the reference standard. Offline agents abstain when evidence is unavailable. Any calibration is reported separately on disjoint human-graded data; absent calibration, agents remain logistics-only.

Independent scores precede any Delphi summary. Delphi/cluster methods are limited to subjective items without objective truth; they cannot override real-reference counts or hallucination evidence. Do not force consensus. Preserve minority scores, free-text rationale, cluster membership, unresolved items, and tie-break rationale verbatim.

## 6. Score lock and unblinding

Before key access, humans confirm reader completion/deviations, valid washout timestamps, and score completeness. Lock the final scoring sheets and record a lock manifest containing each scoring-sheet SHA-256, pack SHA-256, sealed-key SHA-256, lock UTC, and authorized human lock record. Any later score change invalidates the lock and stops analysis.

Only an authorized human may unblind, and only after verifying the lock/hash. Agents must not open real keys or use a bare CLI flag as proof of authorization. The current native harness does **not** implement this gate and is blocked for non-dry use.

## 7. Analysis and reporting

Freeze endpoints, non-inferiority margins, multiplicity, statistics, and release rules before unblinding. Use MRMC reader/case uncertainty and paired reader-average effects with the frozen resampling design. Report agreement, abstention, exclusions/deviations, subgroup effects, dissent, and agent calibration separately. Map reporting to CLAIM 2024, TRIPOD+AI, and STARD-AI. Pilot results cannot close release evidence.

## 8. Stop rules

Stop on missing H1/ethics/DUA/compensation/OSF prerequisites, reader or model-identity leak, PHI/COI/key incident, insufficient readers, paired adjacency, invalid washout, unlocked scores, lock/hash mismatch, or non-human unblinding. No non-dry run is permitted while any fail-closed contract test fails.
