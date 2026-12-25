"""MeterLens AI: electricity-meter photo reading + billing-dispute
protection (synthetic-data proof of concept)."""
from .billing import check_reading, dispute_summary, estimate_bill_pkr
from .reader import read_meter
from .render import render_meter

__version__ = "1.0.0"
__all__ = ["read_meter", "render_meter", "check_reading",
           "dispute_summary", "estimate_bill_pkr", "__version__"]
