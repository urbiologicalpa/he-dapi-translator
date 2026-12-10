# R4 sign-off checklist — ALL ITEMS OPEN

No signature, approval, enrollment, or status change was performed by the agent.

## Technical prerequisites before H1-controlled use

- [ ] Preserve sealed `control_type`/stratification metadata for blank, invalid, OOD, and in-domain cases.
- [ ] Reject `washout_days < 21` and enforce >=21 full days from populated per-reader UTC timestamps.
- [ ] Add verified score-lock/hash inputs and an explicit human-authorization boundary before any key unblinding.
- [ ] Re-run the complete synthetic R4 contract suite with zero failures/errors.
- [ ] Human confirms reverse instructions say “H&E-like visualization,” never recovered H&E.

## HUMAN-only H1 and study prerequisites

- [ ] Protocol owner reviews and signs the controlled protocol.
- [ ] Human pathologist lead reviews and signs endpoints, rubric, washout, and adjudication.
- [ ] Humans set protocol status to APPROVED only after both signatures.
- [ ] Humans complete OSF registration and freeze endpoints, margins, statistics, multiplicity, and release rule.
- [ ] Humans record ethics/DUA/no-PHI/redistribution determinations.
- [ ] Humans decide and document compensation before enrollment.
- [ ] Humans recruit, verify eligibility/COI, enroll, and train readers; minimum 3, target 5 for full MRMC.
- [ ] Humans approve actual schedules and verify per-reader washout timestamps.
- [ ] Humans confirm completion/deviations, lock final scores, and verify the lock/hash.
- [ ] Authorized human alone unblinds the sealed key after score lock.
- [ ] Human owner makes any release or publication decision separately.

Agent preparation does not check any box above.
