# Preprint draft

Files:

- `virtual_histology_preprint.md` — source text (edit this).
- `Virtual_Histology_Preprint.docx` — generated Word manuscript, arXiv-style
  single-column layout with tables, figures, and page footer.
- `figures/` — downscaled failure-atlas figures embedded in the DOCX.

Before submission:

1. Replace the author/affiliation/correspondence placeholders (`B. K.`,
   "author details to be completed").
2. Confirm the target venue's preprint/licensing requirements.
3. Regenerate the DOCX after any Markdown edit (the converter is `scripts/preprint/md_to_docx.py`):

   ```bash
   .venv/bin/python scripts/preprint/md_to_docx.py \
     docs/preprint/virtual_histology_preprint.md \
     docs/preprint/Virtual_Histology_Preprint.docx
   ```

The document reports negative results and keeps the 945-patch test split out of
all model selection. It is research-use only, not a diagnostic claim.
