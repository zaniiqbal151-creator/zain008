"""
Shared tariff calculation used by both the backend API and the ML training
pipeline (ml/train.py imports this module directly so the model is trained
against the exact same billing logic the API uses at inference time).
"""

from config import Config


def calculate_bill(units_kwh: float) -> float:
    """Apply the tiered TARIFF_SLABS to a total kWh figure and return the bill."""
    if units_kwh <= 0:
        return round(Config.TARIFF_FIXED_CHARGE, 2)

    remaining = units_kwh
    lower_bound = 0.0
    total = 0.0

    for upper_bound, rate in Config.TARIFF_SLABS:
        slab_width = upper_bound - lower_bound
        slab_units = min(remaining, slab_width)
        if slab_units <= 0:
            break
        total += slab_units * rate
        remaining -= slab_units
        lower_bound = upper_bound
        if remaining <= 0:
            break

    total += Config.TARIFF_FIXED_CHARGE
    return round(total, 2)
