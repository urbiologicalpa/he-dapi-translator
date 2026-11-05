# P0.3 detector review

Open `contact_sheet.png` and fill `scoring_sheet.csv`. This validates the
evaluator, not the translator.

Each case has three labeled panels:

1. `DAPI+Otsu`: real DAPI with the classical proxy boundaries.
2. `DAPI+StarDist`: real DAPI with the independent pretrained detector.
3. `H&E+StarDist-HE`: real H&E with the pretrained H&E detector.

For each panel, record approximate `misses`, `splits`, `merges`, and
`false_nuclei`; set `confidence_1to3` (3 = confident) and note dense, blurry, or
ambiguous regions. Do not score synthetic predictions here. The goal is to
establish the detector ceiling and decide whether the StarDist DAPI/HE numbers
are credible enough to anchor Phase 0.
