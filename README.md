# MeterLens AI — electricity-meter photo reading + billing-dispute protection

MeterLens AI reads a photo of a digital electricity meter, **refuses to
guess** when the photo is unreadable (blur, glare, washed-out digits,
something covering the display) and asks for a retake with a plain
reason, then checks the reading against the household's own history:
consumption spike, drop, reverse reading and meter rollover are caught
and priced in PKR, with a dispute summary in English **and Urdu** that a
family can take to the billing office. Pure Python, PIL + numpy only,
runs on CPU in ~117 ms per photo.

> **Honest data statement.** All evaluation data is **synthetic and
> seeded**: 240 rendered 7-segment meter displays (clean, tilt/offset,
> blur, glare, low contrast, occlusion — mild and severe) and 120 seeded
> household consumption histories. No real meter photo and no real
> household is used. The renderer and the reader's digit templates share
> the same 7-segment geometry family, so the reading numbers below prove
> the pipeline logic (panel detection, template matching, QC gates,
> anomaly checks) — they do **not** prove accuracy on real meter photos.
> PKR tariff slabs are a stated simple assumption, not an official
> DISCO/NEPRA tariff.

## Problem

In Pakistan and across the Gulf, a single misread digit or a photo taken
through glare can turn a normal ~230-unit month into a 1,000-unit bill,
and the household has no proof and no clear words for the dispute.
Meter-reading apps that always output a number make this worse: a
guessed reading on a blurry photo becomes a wrong bill with false
confidence. What households need is a reader that verifies what it can,
says "retake this photo, here is why" when it cannot, and checks the
result against their own normal usage before the bill arrives.

## Method

1. **Render (synthetic data, `meterlens/render.py`)**: 6-digit
   7-segment LCD panels with seeded jitter (panel/digit shade, scale,
   segment thickness, per-digit offset) under 10 conditions. Severe
   variants are unreadable by construction — the correct behaviour is a
   retake request, never a guess.
2. **Locate + QC (`meterlens/quality.py`)**: panel detection by colour
   mask + row/column density (survives corner glare/occlusion), then
   three gates measured inside the panel — blur (Laplacian variance),
   glare (saturated-pixel ratio), contrast (histogram spread). Any gate
   failure returns a specific retake reason.
3. **Read (`meterlens/reader.py`)**: each digit cell is binarized
   against the panel background level and template-matched (IoU over
   0–9 with a small translation search that absorbs tilt/offset). Every
   digit must match confidently (IoU ≥ 0.60) or the whole photo is sent
   back for retake.
4. **Protect (`meterlens/billing.py`)**: units vs previous reading and
   the median of up to 6 history months — spike (>2.5× median and
   >100 units excess), drop (<0.35× median), reverse reading, zero
   consumption; legitimate rollover past 999999 is verified, not
   flagged. Estimated bill and excess-vs-normal-month in PKR under the
   stated slab assumption, plus an English + Urdu dispute summary built
   only from the checked numbers.

## Architecture

```mermaid
flowchart LR
    A[Meter photo] --> B[Panel detection]
    B --> C{QC gates: blur / glare / contrast}
    C -->|fail| D[Retake + plain reason]
    C -->|pass| E[Per-digit template matching]
    E --> F{All digits confident?}
    F -->|no| D
    F -->|yes| G[Verified reading]
    G --> H[Plausibility vs previous + history]
    H --> I[Spike / drop / reverse / rollover check]
    I --> J[PKR bill impact + English/Urdu dispute summary]
    K[Synthetic seeded set: 240 photos, 120 histories] --> A
```

## Screenshots (real run output)

![Synthetic sample meters with verdicts](outputs/sample_meters.png)

![Exact-read accuracy by condition](outputs/accuracy_chart.png)

![QC retake gate by condition](outputs/qc_chart.png)

![Billing anomaly check by case kind](outputs/anomaly_chart.png)

![CLI demo output](outputs/cli_output.png)

## Measured results (synthetic, seed 20261225)

240 synthetic meter photos: 144 readable, 96 unreadable-by-construction.

| Condition | Images | Accepted | Exact-read % on accepted | Digit % | Retake |
|---|---|---|---|---|---|
| clean | 24 | 24 | 100.0 | 100.0 | 0 |
| tilt_offset | 24 | 23 | 100.0 | 100.0 | 1 |
| blur_mild | 24 | 24 | 100.0 | 100.0 | 0 |
| glare_mild | 24 | 24 | 100.0 | 100.0 | 0 |
| low_contrast_mild | 24 | 24 | 100.0 | 100.0 | 0 |
| occlusion_mild | 24 | 24 | 100.0 | 100.0 | 0 |
| blur_severe | 24 | 0 | — | — | 24 |
| glare_severe | 24 | 0 | — | — | 24 |
| low_contrast_severe | 24 | 0 | — | — | 24 |
| occlusion_severe | 24 | 0 | — | — | 24 |

- **Verified reads: 143/143 accepted exact (100.0%)**; 1 readable photo
  (tilt_offset) was conservatively sent back for retake.
- **Unreadable caught: QC precision 0.990, recall 1.000** (tp 96, fp 1,
  fn 0). **Guessed readings on unreadable photos: 0.**
- **Billing anomalies caught: precision 1.000, recall 1.000** over 120
  seeded cases (36 injected spike/drop/reverse all caught; 72 normal
  and 12 rollover months correctly not flagged). Injected anomalies are
  well separated from normal variation by construction — borderline
  real-world cases will score lower.
- **Speed: 116.9 ms/image** on CPU (PIL + numpy, no GPU, no OpenCV).

Full numbers: [`outputs/measured.json`](outputs/measured.json) ·
report: [`outputs/report.md`](outputs/report.md). Worked cases
(verified normal, spike dispute, glare retake) in
[`examples/`](examples/README.md).

## Setup

Linux / macOS:

```bash
git clone https://github.com/AhmadFarazKha/meterlens-ai.git
cd meterlens-ai
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_demo.py     # regenerates outputs/ + examples/
python tests/run_tests.py      # 40 tests, stdlib runner
```

Windows PowerShell:

```powershell
git clone https://github.com/AhmadFarazKha/meterlens-ai.git
cd meterlens-ai
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts\run_demo.py
python tests\run_tests.py
```

## Usage

```bash
# Full synthetic evaluation -> outputs/ (measured.json, charts, report)
python -m meterlens demo

# Render a synthetic meter photo to try the reader on
python -m meterlens sample --reading 048213 --condition glare_severe --out sample.png

# Read a photo; add previous reading + history for the billing check
python -m meterlens read examples/spike_dispute.png \
    --previous 50980 --history 210,235,228,240,225,232
```

The spike example verifies reading 051980, catches 1,000 units against a
~230-unit normal month, estimates PKR 38,700 vs PKR 6,220 for a normal
month (stated slab assumption), and prints the dispute summary in
English and Urdu.

As a library:

```python
from PIL import Image
from meterlens import read_meter, check_reading, dispute_summary

verdict = read_meter(Image.open("meter.jpg"))
if verdict["status"] == "verified":
    case = check_reading(50980, int(verdict["reading"]),
                         [210, 235, 228, 240, 225, 232])
    print(dispute_summary(case)["urdu"])
else:
    print(verdict["retake_reasons"])   # ask for a better photo
```

## Limitations (read before trusting any number)

- **Synthetic displays only.** Renderer and templates share 7-segment
  geometry; real meters (different fonts, analogue dials, dirt, cracked
  glass, perspective) need a trained detection/OCR model and a real
  photo dataset. The QC-gate + retake + anomaly architecture carries
  over; the template matcher is the replaceable part.
- **QC thresholds** were set with wide margins from this synthetic
  mild-vs-severe distribution; re-calibrate on real photos.
- **Anomaly separation** in the seeded histories is cleaner than real
  life (seasonal swings, guests, new appliances); thresholds are stated
  constants in `meterlens/billing.py`, tune per household.
- **PKR slabs are an assumption**, not an official tariff; fixed
  charges, taxes and slab rules differ by DISCO and consumer category.
- Single-frame reading only; no video stabilisation or multi-photo
  voting yet.

## Roadmap

- Real meter-photo dataset (consented, Pakistan/Gulf households) +
  fine-tuned digit detection/OCR behind the same QC gates.
- Perspective correction and analogue-dial support.
- Official tariff tables per DISCO/category; bill-photo cross-check
  (reading on the printed bill vs meter photo).
- WhatsApp-friendly flow: photo in, Urdu verdict + dispute text out.
- Multi-photo voting and monthly self-reading reminders with proof log.

## Author

**Ahmad Faraz Khan** — Senior Full-Stack AI Engineer, Islamabad,
Pakistan; open to AI / Computer Vision / ML roles, remote worldwide and
in Islamabad/Rawalpindi/Pakistan. GitHub:
[@AhmadFarazKha](https://github.com/AhmadFarazKha)

## License

MIT — see [LICENSE](LICENSE).
