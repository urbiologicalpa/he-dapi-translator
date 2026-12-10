# S3-028 recruitment pack manifest

Created/verified: 2026-12-05 UTC  
Scope: agent-prepared recruitment/H1 logistics only. H1 remains pending; protocol
remains DRAFT; no contact, candidate, enrollment, sign-off, key access, GPU/Kaggle,
test945, shared ledger/state/CLAIMS edit, or Git action occurred.

## Deliverable artifacts and SHA-256

| Artifact | Purpose | SHA-256 |
|---|---|---|
| `docs/review_protocol/H1_PATHOLOGIST_RECRUITMENT_PACK.md` | Owner launch card, role/qualifications, compliant routes, selection timeline, COI/no-development, compensation inputs, ethics/DUA/no-PHI, OSF, exact H1 fields, onboarding, contingencies, references/status | `33e55395edb0b09a0059e7b77e6591cb3eefb345eb8536ffd1bec24f2067a513` |
| `docs/review_protocol/recruitment/CANDIDATE_EVALUATION_SCORECARD.md` | Blank hard gates, 70-point evidence rubric, 30-point structured interview, human selection record | `7db566a0029b088d9cdff9fec4ecf4e66843f8c4e7ddb07a773ffcba1974e69a` |
| `docs/review_protocol/recruitment/COI_AND_INDEPENDENCE_DECLARATION.md` | Blank protocol COI fields, no-model-development/confidentiality undertaking, human adjudication | `b43474c7f4ac14ce979665a20245047f42088b0c1c4597ed687aa90d7f29c511` |
| `docs/review_protocol/recruitment/OUTREACH_TEMPLATES.md` | Human-send job advertisement, referral/direct/screening messages, public channel options, pre-send checklist | `efcfad9f0bc3a14c3ed3910da01462f5eea7c85ba6e8d4fc1355dd44b4a7abe4` |
| `docs/review_protocol/recruitment/OWNER_CONTRACT_AND_H1_CHECKLIST.md` | Human recruitment/spend/contract decisions, ethics/IRB/DUA/no-PHI register, OSF actions, I1–I12 and exact H1 sign-off checklist | `f7b3784b1ff08c55a121790f55599ea69bd627dd49a34196451ac54cb66a4787` |
| `docs/review_protocol/recruitment/ONBOARDING_AND_SESSION_SCHEDULE.md` | Pre/post-H1 phase gates, training/readiness plan, relative schedule, scoring/pack/audit controls, incident playbook | `148a5b37b41ddf5d491c364bfe03776b71c9c0bbe48e599fb6d36bbd673c9fbd` |

This manifest is hashed externally in the task return; a cryptographic hash is not
embedded in itself. Candidate records and signatures are intentionally absent.

## Read-only source inputs verified unchanged

| Input | SHA-256 |
|---|---|
| `docs/review_protocol/protocol.json` | `d89755038035ee5f91a2e4a0865b2a2012bf1f98c938671e55b4eb7209b8bdec` |
| `docs/review_protocol/P0_CHECKLIST.md` | `0c4212f5a262791a70f202230c4a172f1c0a01d8f660dc281aae97fd4f8a41c4` |
| `docs/review_protocol/PILOT_PACK_PLAN.md` | `17e03109b6964fde9e733c0f0e3a5023abeb84fe900a5e6b8744360a46f78129` |
| `docs/research/s2_diag/review/REVIEW_READINESS.md` | `91cad50994cc7d6187512ffd9fd12a917ab9db199cff4ae411dd7541a3488fda` |
| `tests/test_review_harness.py` | `a811463f4e6e6962776fb1f5c4743f4981422977b74dcbd98971720f16522465` |

## Verification evidence

Protocol inspection command:

```bash
PYTHONPATH=. .venv/bin/python -c 'from src.review.protocol import load_protocol; p=load_protocol("docs/review_protocol/protocol.json"); d=p.data; assert d["status"]=="DRAFT"; assert d["pre_registration"]["status"]=="NOT_SUBMITTED"; assert not any(d["signoffs"][k] for k in ("protocol_owner","human_pathologist_lead","date_utc")); assert d["case_selection"]["test945"] is False; print({"status":p.status,"validation_errors":p.validation_errors(),"signoffs_empty":True,"pre_registration":d["pre_registration"]["status"],"test945":d["case_selection"]["test945"]})'
```

Observed: `status=DRAFT`, `validation_errors=[]`, all three sign-offs empty,
`pre_registration=NOT_SUBMITTED`, `test945=False`.

Focused harness command/result:

```bash
PYTHONPATH=. .venv/bin/python -m pytest tests/test_review_harness.py -q
# 16 passed in 0.24s
```

Artifact hashes were produced with `sha256sum <paths>` over the exact paths above.
Tests validate fail-closed mechanics only; they do not approve the protocol or
supply readers, ethics/DUA decisions, OSF registration, signatures, or evidence of
model efficacy. No real pack or sealed key was created/opened for this task.
