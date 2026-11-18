# Task log template

Copy into `docs/program/logs/SPRINT-<NN>.md` as one line per action:

```
2026-11-17T13:00Z | S1-00X | <role> | <action> | <command or artifact path> | <result> | <next>
```

Rules:
- UTC only. One line per action. No full logs pasted; link the log path.
- Include SHA-256 for data, checkpoints, and metric artifacts.
- Record blockers verbatim.
- Never record secrets, tokens, or PHI.
