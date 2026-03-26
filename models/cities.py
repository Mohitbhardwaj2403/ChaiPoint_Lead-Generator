"""City list helper — lives in its own module to avoid import cycles with `models.__init__`."""

from __future__ import annotations

from typing import List

from .schemas import City


def all_city_values() -> List[str]:
    """All city labels in enum definition order."""
    return [c.value for c in City]
