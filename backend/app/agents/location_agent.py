import math
from typing import Any, Dict, Optional
from sqlalchemy.orm import Session

from app.models.models import CampusLocation


class LocationMatchingAgent:
    """
    Location Matching Agent:
    - Compares lost and found campus locations using exact name, configured
      nearby_locations adjacency graph, campus zones, and Haversine GPS distance.
    """

    @staticmethod
    def haversine_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
        r = 6371000.0
        phi1, phi2 = math.radians(lat1), math.radians(lat2)
        dphi = math.radians(lat2 - lat1)
        dlambda = math.radians(lon2 - lon1)
        a = (
            math.sin(dphi / 2.0) ** 2
            + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
        )
        return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))

    def _find_location(self, db: Session, name: str, location_id: Optional[int]) -> Optional[CampusLocation]:
        if location_id:
            loc = db.query(CampusLocation).filter(CampusLocation.id == location_id).first()
            if loc:
                return loc
        if name:
            return (
                db.query(CampusLocation)
                .filter(CampusLocation.name.ilike(name.strip()))
                .first()
            )
        return None

    def compare(
        self,
        db: Session,
        lost_location_name: str,
        lost_location_id: Optional[int],
        found_location_name: str,
        found_location_id: Optional[int],
    ) -> Dict[str, Any]:
        name_a = (lost_location_name or "").strip()
        name_b = (found_location_name or "").strip()

        if name_a and name_b and name_a.lower() == name_b.lower():
            return {
                "score": 1.0,
                "relationship": "exact_match",
                "distance_meters": 0.0,
                "reason": f"Exact location match ({name_a}).",
            }

        loc_a = self._find_location(db, name_a, lost_location_id)
        loc_b = self._find_location(db, name_b, found_location_id)

        if loc_a and loc_b:
            dist = round(
                self.haversine_meters(loc_a.latitude, loc_a.longitude, loc_b.latitude, loc_b.longitude),
                1,
            )
            nearby_a = {n.lower() for n in (loc_a.nearby_locations or [])}
            nearby_b = {n.lower() for n in (loc_b.nearby_locations or [])}
            is_adjacent = (
                loc_b.name.lower() in nearby_a
                or loc_a.name.lower() in nearby_b
            )
            same_zone = loc_a.zone.lower() == loc_b.zone.lower()

            # Smooth distance decay (350m campus characteristic scale)
            dist_score = math.exp(-dist / 350.0)
            if is_adjacent:
                score = max(0.82, min(0.94, 0.72 + 0.22 * dist_score))
                rel = "adjacent_campus_building"
                reason = f"Adjacent campus locations ({loc_a.name} & {loc_b.name}, ~{int(dist)}m apart)."
            elif same_zone:
                score = max(0.55, min(0.82, 0.45 + 0.40 * dist_score))
                rel = "same_campus_zone"
                reason = f"Same campus zone ({loc_a.zone}, ~{int(dist)}m apart)."
            else:
                score = max(0.10, round(0.85 * dist_score, 4))
                rel = "different_zone"
                reason = f"Across campus ({loc_a.zone} vs {loc_b.zone}, ~{int(dist)}m apart)."

            return {
                "score": round(float(score), 4),
                "relationship": rel,
                "distance_meters": dist,
                "reason": reason,
            }

        # String token overlap fallback if custom free-text location names are used
        words_a = set(name_a.lower().split())
        words_b = set(name_b.lower().split())
        if words_a and words_b and (words_a & words_b):
            overlap = len(words_a & words_b) / len(words_a | words_b)
            score = round(0.45 + 0.45 * overlap, 4)
            return {
                "score": score,
                "relationship": "partial_name_overlap",
                "distance_meters": None,
                "reason": f"Partial location match ({name_a} vs {name_b}).",
            }

        return {
            "score": 0.20,
            "relationship": "unknown_distance",
            "distance_meters": None,
            "reason": f"Different reported locations ({name_a} vs {name_b}).",
        }


location_agent = LocationMatchingAgent()
