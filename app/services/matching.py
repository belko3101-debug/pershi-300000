"""Pure functions: does a listing match a filter / a 'hide similar' rule."""
from __future__ import annotations

from app.db.models import Filter, HiddenRule, Listing
from app.services.currency import to_huf


def matches_filter(listing: Listing, f: Filter) -> bool:
    # Districts: unknown district never matches a district-restricted filter
    if f.districts:
        if listing.district is None or listing.district not in f.districts:
            return False
    # Price: listings without a price ("megegyezés szerint") fail a price-bounded filter
    if f.price_min is not None or f.price_max is not None:
        if listing.price_huf is None:
            return False
        if f.price_min is not None and listing.price_huf < to_huf(f.price_min, f.currency):
            return False
        if f.price_max is not None and listing.price_huf > to_huf(f.price_max, f.currency):
            return False
    if f.rooms:
        if listing.rooms is None:
            return False
        bucket = min(max(listing.rooms, 1), 4)  # 0 whole rooms (only halves) -> 1; 4+ -> 4
        if bucket not in f.rooms:
            return False
    # Area: unknown area passes (many cards omit it)
    if listing.area is not None:
        if f.area_min is not None and listing.area < f.area_min:
            return False
        if f.area_max is not None and listing.area > f.area_max:
            return False
    # Optional flags: only exclude when the listing explicitly says the opposite
    if f.furnished is not None and listing.furnished is not None and listing.furnished != f.furnished:
        return False
    if f.pets and listing.pets is False:
        return False
    return True


def _close(a: float | None, b: float | None, tol: float) -> bool:
    if a is None or b is None:
        return True
    return abs(a - b) <= tol * max(a, b)


def matches_hidden(listing: Listing, rule: HiddenRule) -> bool:
    if rule.fingerprint and listing.fingerprint == rule.fingerprint:
        return True
    if rule.district is None or listing.district != rule.district:
        return False
    if rule.rooms is not None and listing.rooms != rule.rooms:
        return False
    if rule.price_huf is None and rule.area is None:
        return False
    return _close(listing.price_huf, rule.price_huf, 0.15) and _close(listing.area, rule.area, 0.10)
