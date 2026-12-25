# MeterLens AI - evaluation report (synthetic, seeded)

- MeterLens AI demo - 240 synthetic meter photos, seed 20261225
- readable 144  unreadable-by-construction 96
- verified reads 143/143 accepted (100.0% exact)
- unreadable caught for retake: precision 0.990 recall 1.000
- guessed readings on unreadable photos: 0
- billing anomalies caught: precision 1.000 recall 1.000 over 120 cases
- speed 117.2 ms/image (PIL + numpy, CPU)
- data: SYNTHETIC seeded; PKR slabs are a stated assumption

| condition | images | accepted | exact % on accepted | retake |
|---|---|---|---|---|
| blur_mild | 24 | 24 | 100.0 | 0 |
| blur_severe | 24 | 0 | - | 24 |
| clean | 24 | 24 | 100.0 | 0 |
| glare_mild | 24 | 24 | 100.0 | 0 |
| glare_severe | 24 | 0 | - | 24 |
| low_contrast_mild | 24 | 24 | 100.0 | 0 |
| low_contrast_severe | 24 | 0 | - | 24 |
| occlusion_mild | 24 | 24 | 100.0 | 0 |
| occlusion_severe | 24 | 0 | - | 24 |
| tilt_offset | 24 | 23 | 100.0 | 1 |

Honest scope: synthetic 7-segment displays rendered and read by the same
geometry family; real meter photos need a trained OCR/detection model
and re-calibrated QC thresholds. PKR slabs are a stated assumption.
