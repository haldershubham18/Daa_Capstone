"""Core data models.

A Parcel is the unit of work.  Its `value` is a profit score used by the
0/1 knapsack step: urgent, high-priority parcels are worth more.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Parcel:
    parcel_id: str      # unique id, e.g. "P01"
    destination: str    # node name in the road graph
    weight: int         # kg (integer, needed for the DP table)
    priority: int       # 1 (low) .. 5 (urgent)
    deadline_hrs: int   # hours from dispatch by which it must be delivered

    @property
    def value(self) -> int:
        """Profit score: priority dominates, tighter deadline adds a bonus (0..23)."""
        return self.priority * 10 + max(0, 24 - self.deadline_hrs)
