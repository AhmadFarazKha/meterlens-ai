# MeterLens AI — research notes and honest scorecard

## Why this problem

Electricity billing disputes from misread meters are a daily-life pain
across Pakistan and the Gulf: one wrong digit, a glare-covered photo, or
an estimated reading can multiply a household's bill, and families
usually lack both photo proof and clear wording for the complaint.
Computer-vision meter reading is an established utility use case, but
consumer-facing tools typically always output a number. The scarce,
valuable behaviour is the opposite: **verify or refuse** — quality-gate
the photo, ask for a retake with a reason, and sanity-check the result
against the household's own consumption history before money is at
stake. That combination (CV reading + QC retake gates + anomaly/bill
impact + Urdu dispute summary) is the gap this flagship targets.

## Design choices

- **Template matching over a neural OCR model**: with zero real meter
  photos available, training a model would mean fabricating proof.
  Classical panel detection + 7-segment template matching (PIL + numpy,
  no OpenCV, no GPU) honestly demonstrates the full pipeline and runs
  anywhere at 116.9 ms/image. The reader is deliberately the replaceable
  module; QC gates, anomaly checks and dispute generation are the
  durable product logic.
- **Retake instead of guess**: blur (Laplacian variance), glare
  (saturated-pixel ratio), contrast (histogram spread) and per-digit
  match confidence each veto the reading with a specific reason. On the
  seeded set this caught 96/96 unreadable photos (precision 0.990,
  recall 1.000) with 0 guessed readings, at the cost of 1 conservative
  false retake out of 144 readable photos.
- **Household-relative anomaly checks**: spike/drop thresholds compare
  against the median of the household's own last 6 months, not a global
  average; rollover past 999999 is verified rather than flagged (12/12
  rollover cases correctly unflagged; 36/36 injected spike/drop/reverse
  caught; precision/recall 1.000 on seeded, well-separated cases).
- **Urdu-first dispute output**: the summary a family actually needs is
  in their language, built only from checked numbers, with the tariff
  assumption stated in both languages.

## Honest scorecard (flagship target ≥ 85 — not met, and why)

| Dimension | Score | Reasoning |
|---|---|---|
| Demand | 18/20 | Billing disputes are frequent, emotional, money-critical; utilities, housing societies and consumer apps all need verified self-reading. |
| Gap | 15/20 | Meter OCR exists; verify-or-retake QC + household anomaly + Urdu dispute wording as one consumer flow is genuinely scarce. |
| Integration | 16/20 | Pure PIL+numpy, CLI + library API, CPU-only, embeddable in WhatsApp/web flows; no service or GPU dependency. |
| Proof | 13/20 | Real measured pipeline on 240 seeded photos + 120 histories, 40 tests — but synthetic same-geometry displays cap what this proves. No real-photo accuracy claim is made. |
| Edge | 15/20 | Refusal-to-guess design, rollover verification, PKR impact pricing and bilingual dispute text differentiate it from plain OCR demos. |
| **Total** | **77/100** | Below the 85 flagship bar mainly on proof: a consented real meter-photo set + trained reader behind the same gates is the step that earns the remaining points. Inflating the score without that data would be exactly the false confidence this project exists to prevent. |

## What would raise the score

1. Real photo dataset (even 200–500 consented photos across meter types)
   with the same evaluation harness re-run unchanged.
2. Trained digit detection/OCR replacing template matching, QC gates
   retained and re-calibrated on real distributions.
3. Official per-DISCO tariff tables and a field trial measuring dispute
   outcomes, not just reading accuracy.
