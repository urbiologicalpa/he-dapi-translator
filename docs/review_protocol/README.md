# Pathologist review protocol (DRAFT)

This directory is fail-closed. The harness will not run a non-dry-run
review until `protocol.json` is `APPROVED` and signed by the protocol
owner and a human pathologist lead.

Established-practice basis: MRMC reader design, CLAIM 2024, TRIPOD+AI,
STARD-AI, Delphi where objective ground truth is unavailable, and
hierarchical clustering of raters rather than simple majority vote.

LLM agents are assistive only. They cannot sign off and are not the
reference standard.

Reader-facing files: `schedule.csv` (one image per row) and
`scoring_sheet.csv`. `cases.csv` is the master A/B list; do not give it
to readers. `key.json` is sealed until scores are locked.

Next commands:

```bash
python -m scripts.review.run_multiagent_review pack --manifest cases.jsonl \
  --out /tmp/review_pack --seed 20261114 --copy-files
python -m scripts.review.run_multiagent_review dry-run \
  --protocol docs/review_protocol/protocol.json --pack /tmp/review_pack \
  --out /tmp/review_dryrun
```
