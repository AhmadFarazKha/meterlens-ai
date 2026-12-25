"""CLI: demo (full evaluation -> outputs/), read (one photo + optional
billing check), sample (render a synthetic meter photo)."""
from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

from PIL import Image

from .billing import check_reading, dispute_summary
from .evaluate import evaluate
from .reader import read_meter
from .render import CONDITIONS, render_meter
from .visualize import (accuracy_chart, anomaly_chart, cli_capture,
                        qc_chart, sample_grid)

ROOT = Path(__file__).resolve().parent.parent


def _summary_lines(m: dict) -> list[str]:
    h, qc, det = m["headline"], m["qc_reject_unreadable"], \
        m["anomaly_detection"]
    return [
        f"MeterLens AI demo - {m['images']} synthetic meter photos, "
        f"seed {m['seed']}",
        f"readable {h['readable_images']}  unreadable-by-construction "
        f"{h['unreadable_images']}",
        f"verified reads {h['exact_reads']}/{h['accepted']} accepted "
        f"({h['exact_accuracy_on_accepted_pct']}% exact)",
        f"unreadable caught for retake: precision {qc['precision']:.3f} "
        f"recall {qc['recall']:.3f}",
        f"guessed readings on unreadable photos: "
        f"{h['guessed_readings_on_unreadable']}",
        f"billing anomalies caught: precision {det['precision']:.3f} "
        f"recall {det['recall']:.3f} over {m['anomaly_cases']} cases",
        f"speed {h['ms_per_image']} ms/image (PIL + numpy, CPU)",
        "data: SYNTHETIC seeded; PKR slabs are a stated assumption",
    ]


def _write_examples() -> None:
    """Three worked cases: verified normal, spike dispute, glare retake."""
    ex = ROOT / "examples"
    ex.mkdir(exist_ok=True)
    rng = random.Random(4242)
    cases = [
        ("verified_normal", "048213", "clean", 47980,
         [210, 235, 228, 240, 225, 232]),
        ("spike_dispute", "051980", "clean", 50980,
         [210, 235, 228, 240, 225, 232]),
        ("glare_retake", "072915", "glare_severe", 70500,
         [210, 235, 228, 240, 225, 232]),
    ]
    for name, reading, condition, previous, history in cases:
        img = render_meter(reading, condition, rng)
        img.save(ex / f"{name}.png")
        verdict = read_meter(img)
        record = {"case": name, "true_reading_synthetic": reading,
                  "condition": condition, "verdict": verdict}
        if verdict["status"] == "verified":
            case = check_reading(previous, int(verdict["reading"]), history)
            record["billing_check"] = case
            record["dispute_summary"] = dispute_summary(case)
        (ex / f"{name}.json").write_text(
            json.dumps(record, indent=2, ensure_ascii=False),
            encoding="utf-8")


def run_demo() -> dict:
    measured = evaluate()
    out = ROOT / "outputs"
    out.mkdir(exist_ok=True)
    (out / "measured.json").write_text(
        json.dumps(measured, indent=2, ensure_ascii=False),
        encoding="utf-8")
    accuracy_chart(measured["conditions"]).save(out / "accuracy_chart.png")
    qc_chart(measured["conditions"],
             measured["qc_reject_unreadable"]).save(out / "qc_chart.png")
    anomaly_chart(measured["anomaly_by_kind"],
                  measured["anomaly_detection"]).save(
                      out / "anomaly_chart.png")
    sample_grid().save(out / "sample_meters.png")
    lines = _summary_lines(measured)
    cli_capture(lines).save(out / "cli_output.png")
    _write_examples()

    cond_rows = "\n".join(
        f"| {n} | {c['images']} | {c['accepted']} | "
        f"{c['exact_accuracy_accepted_pct'] if c['exact_accuracy_accepted_pct'] is not None else '-'} | "
        f"{c['rejected']} |"
        for n, c in measured["conditions"].items())
    report = f"""# MeterLens AI - evaluation report (synthetic, seeded)

{chr(10).join('- ' + line for line in lines)}

| condition | images | accepted | exact % on accepted | retake |
|---|---|---|---|---|
{cond_rows}

Honest scope: synthetic 7-segment displays rendered and read by the same
geometry family; real meter photos need a trained OCR/detection model
and re-calibrated QC thresholds. PKR slabs are a stated assumption.
"""
    (out / "report.md").write_text(report, encoding="utf-8")
    (out / "report.json").write_text(
        json.dumps(measured, indent=2, ensure_ascii=False),
        encoding="utf-8")
    (out / "report.html").write_text(
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<title>MeterLens AI report</title></head><body>"
        "<h1>MeterLens AI - evaluation report (synthetic, seeded)</h1>"
        + "".join(f"<p>{line}</p>" for line in lines)
        + "<img src='accuracy_chart.png'><img src='qc_chart.png'>"
          "<img src='anomaly_chart.png'><img src='sample_meters.png'>"
          "</body></html>", encoding="utf-8")
    print("\n".join(lines))
    return measured


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="meterlens")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("demo", help="run full synthetic evaluation")
    p_read = sub.add_parser("read", help="read one meter photo")
    p_read.add_argument("image")
    p_read.add_argument("--previous", type=int)
    p_read.add_argument("--history", help="comma-separated monthly units")
    p_sample = sub.add_parser("sample", help="render a synthetic meter")
    p_sample.add_argument("--reading", default="048213")
    p_sample.add_argument("--condition", default="clean",
                          choices=CONDITIONS)
    p_sample.add_argument("--out", default="sample_meter.png")
    args = parser.parse_args(argv)

    if args.cmd == "demo":
        run_demo()
    elif args.cmd == "sample":
        render_meter(args.reading, args.condition,
                     random.Random(7)).save(args.out)
        print(f"saved synthetic {args.condition} meter "
              f"(reading {args.reading}) to {args.out}")
    elif args.cmd == "read":
        verdict = read_meter(Image.open(args.image))
        print(json.dumps(verdict, indent=2, ensure_ascii=False))
        if verdict["status"] == "verified" and args.previous is not None:
            history = ([int(x) for x in args.history.split(",")]
                       if args.history else [])
            case = check_reading(args.previous,
                                 int(verdict["reading"]), history)
            print(json.dumps(case, indent=2, ensure_ascii=False))
            summary = dispute_summary(case)
            print("\n" + summary["english"] + "\n" + summary["urdu"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
