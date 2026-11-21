# Correction: invalid M1 full-field sensitivity files

Date: 2026-11-19

The files `sp1_e{1,2,3,4,5,14}_fullprior_object_val1024.json` in this directory
were produced with `--num 63` on rows 0..62 of
`hemit_val_registered_he_nuclei_1024_eval63.h5`.

That H5 has only 63 populated rows, at **indices 0,10,20,…,620**; rows 1..62
are blank. The run therefore fed zero/blank priors for 56 of 63 patches and is
**not** a full-field-prior measurement.

Correct command:

```bash
--h5 data/processed/hemit_val_registered_1024.h5 \
--num 630 --sample-stride 10 --patch-size 1024 --detector stardist
```

The corrected M1-e1-seeded result (produced by M2-CAL epoch 1, same checkpoint)
is F1 0.3587, count 0.3695, density 0.9161, split 0.0714, merge 0.0665, p99
47.63. The M1 verdict **DO_NOT_PROMOTE** is unchanged. See
`docs/research/M2_CAL_RESULT.md`.

Do not cite the invalid JSONs or the old 0.4830/0.0789 full-field numbers.
