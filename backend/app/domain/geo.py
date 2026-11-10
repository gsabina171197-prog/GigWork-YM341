"""Geographic helpers for location based check-in / check-out (Modül G)."""
from __future__ import annotations

import math
from dataclasses import dataclass

EARTH_RADIUS_M = 6_371_000.0


@dataclass(frozen=True)
class GeoPoint:
    lat: float
    lng: float

    def __post_init__(self) -> None:
        if not -90.0 <= self.lat <= 90.0 or not -180.0 <= self.lng <= 180.0:
            raise ValueError("Geçersiz koordinat")


def haversine_m(a: GeoPoint, b: GeoPoint) -> float:
    """Great-circle distance between two points in metres."""
    phi1, phi2 = math.radians(a.lat), math.radians(b.lat)
    dphi = math.radians(b.lat - a.lat)
    dlmb = math.radians(b.lng - a.lng)
    h = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlmb / 2) ** 2
    return 2 * EARTH_RADIUS_M * math.asin(math.sqrt(h))


@dataclass(frozen=True)
class Geofence:
    center: GeoPoint
    radius_m: float = 150.0

    def contains(self, point: GeoPoint, accuracy_m: float = 0.0) -> bool:
        """A point is inside when its distance is within the radius.

        GPS accuracy is *not* added as tolerance; inaccurate fixes are flagged
        separately so that a manual review can decide.
        """
        return haversine_m(self.center, point) <= self.radius_m

    def distance_to(self, point: GeoPoint) -> float:
        return haversine_m(self.center, point)
