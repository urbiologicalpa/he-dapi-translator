# P0.6 dapi2he failure map

Val63 at 1024, no test945. Screening evidence only.

## By source

| bin | n | location_F1 | median_centroid_distance_px | gt_he_location_F1 | saturated_fraction |
|---|---|---|---|---|---|
| [12146,53552] | 7 | 0.5045 | 1.3276 | 0.5372 | 0.0008 |
| [15379,50610] | 6 | 0.5611 | 1.4095 | 0.4996 | 0.0007 |
| [15407,49420] | 6 | 0.6110 | 1.4152 | 0.5875 | 0.0000 |
| [16374,46927] | 7 | 0.3647 | 2.0262 | 0.5663 | 0.0000 |
| [16589,45753] | 6 | 0.5126 | 1.4171 | 0.6014 | 0.0001 |
| [16770,48227] | 6 | 0.5830 | 1.3018 | 0.6469 | 0.0000 |
| [17118,50662] | 7 | 0.5191 | 1.6354 | 0.5943 | 0.0000 |
| [17177,49472] | 6 | 0.5904 | 1.2618 | 0.6102 | 0.0000 |
| [17681,52463] | 6 | 0.4723 | 1.7687 | 0.4981 | 0.0000 |
| [17780,53623] | 6 | 0.5054 | 1.3625 | 0.5775 | 0.0000 |

## By density

Quartile cutoffs: low <= 594, high >= 950.5.

| bin | n | location_F1 | median_centroid_distance_px | gt_he_location_F1 | saturated_fraction |
|---|---|---|---|---|---|
| low | 16 | 0.5409 | 1.2860 | 0.5347 | 0.0006 |
| mid | 31 | 0.5480 | 1.4814 | 0.5950 | 0.0000 |
| high | 16 | 0.4432 | 1.7528 | 0.5632 | 0.0000 |

## By he_intensity

Quartile cutoffs: low <= 126.6, high >= 157.6.

| bin | n | location_F1 | median_centroid_distance_px | gt_he_location_F1 | saturated_fraction |
|---|---|---|---|---|---|
| low | 16 | 0.4353 | 1.8262 | 0.5479 | 0.0000 |
| mid | 31 | 0.5472 | 1.4390 | 0.6105 | 0.0000 |
| high | 16 | 0.5504 | 1.2946 | 0.5200 | 0.0006 |

## By nucleus_area_proxy

Quartile cutoffs: low <= 349, high >= 453.9.

| bin | n | location_F1 | median_centroid_distance_px | gt_he_location_F1 | saturated_fraction |
|---|---|---|---|---|---|
| low | 16 | 0.5175 | 1.3602 | 0.5102 | 0.0006 |
| mid | 31 | 0.5208 | 1.5095 | 0.6024 | 0.0000 |
| high | 16 | 0.5193 | 1.6242 | 0.5734 | 0.0000 |

## Failure flags

- `nuclear_displacement`: 0/63
- `saturated_output`: 0/63
- `blank_output`: 0/63
- `possible_tissue_invention`: 0/63

## Atlas cases

- case 01: `worst_location_F1` idx 200 [16374,46927]
- case 02: `worst_centroid_distance` idx 190 [16374,46927]
- case 03: `most_saturated` idx 10 [12146,53552]
- case 04: `worst_GT_HE_F1` idx 180 [15407,49420]

