"""Run the full MeterLens demo: synthetic meter set -> reading/QC/anomaly
evaluation -> outputs/ (measured.json, charts, report) + examples/."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from meterlens.cli import run_demo

if __name__ == "__main__":
    run_demo()
