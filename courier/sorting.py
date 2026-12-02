"""Parcel prioritisation: Merge Sort (chosen) + two comparison sorts for Phase 4."""
from __future__ import annotations

from .models import Parcel


def parcel_sort_key(p: Parcel):
    """Earliest deadline first; for equal deadlines the higher priority goes first."""
    return (p.deadline_hrs, -p.priority)


def _identity(x):
    return x


# ----------------------------------------------------------------------------
# Merge sort - the algorithm used by the planner.
#   Time : O(n log n) in best, average AND worst case
#   Space: O(n)
#   Stable: parcels with identical keys keep their original input order.
# ----------------------------------------------------------------------------
def merge_sort(items, key=_identity):
    pairs = [(key(x), x) for x in items]      # compute each key only once
    return [x for _, x in _merge_sort_pairs(pairs)]


def _merge_sort_pairs(pairs):
    if len(pairs) <= 1:
        return pairs
    mid = len(pairs) // 2
    left = _merge_sort_pairs(pairs[:mid])
    right = _merge_sort_pairs(pairs[mid:])
    out, i, j = [], 0, 0
    while i < len(left) and j < len(right):
        if left[i][0] <= right[j][0]:          # '<=' keeps the sort stable
            out.append(left[i])
            i += 1
        else:
            out.append(right[j])
            j += 1
    out.extend(left[i:])
    out.extend(right[j:])
    return out


# ----------------------------------------------------------------------------
# Insertion sort - O(n^2) worst/average, O(n) best.  Baseline for comparison.
# ----------------------------------------------------------------------------
def insertion_sort(items, key=_identity):
    a = list(items)
    for i in range(1, len(a)):
        cur = a[i]
        k = key(cur)
        j = i - 1
        while j >= 0 and key(a[j]) > k:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = cur
    return a


# ----------------------------------------------------------------------------
# Quick sort (middle pivot, 3-way split) - O(n log n) average, O(n^2) worst.
# The classic in-place version is not stable.  Comparison algorithm for Phase 4.
# ----------------------------------------------------------------------------
def quick_sort(items, key=_identity):
    a = list(items)
    if len(a) <= 1:
        return a
    pivot = key(a[len(a) // 2])
    less = [x for x in a if key(x) < pivot]
    equal = [x for x in a if key(x) == pivot]
    more = [x for x in a if key(x) > pivot]
    return quick_sort(less, key) + equal + quick_sort(more, key)


def prioritize_parcels(parcels):
    """Phase 2, step 1: return parcels ordered most-urgent-first using merge sort."""
    return merge_sort(parcels, key=parcel_sort_key)
