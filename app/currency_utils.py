"""Rupee-string parsing and rendering, in integer paise.

Every amount that crosses this service is a string like "100.00" — exactly
two decimal places, no currency mark, no sign. Parsing turns it into integer
paise; rendering turns paise back into that same shape. Nothing here floats.
"""

import re

from app.exceptions import SplitBillError

_AMOUNT_RE = re.compile(r"^\d+\.\d{2}$")


def to_paise(value) -> int:
    """Parse "100.00" into 10000. Anything else is a 400."""
    if not isinstance(value, str) or not _AMOUNT_RE.match(value):
        raise SplitBillError("amount must look like 100.00")
    rupees, paise = value.split(".")
    return int(rupees) * 100 + int(paise)


def money(paise: int) -> str:
    """Render 10000 as "100.00"."""
    return f"{paise // 100}.{paise % 100:02d}"
