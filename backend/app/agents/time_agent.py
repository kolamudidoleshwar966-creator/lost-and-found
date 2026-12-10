import math
from datetime import datetime, timezone
from typing import Any, Dict, Optional


class TimeMatchingAgent:
    """
    Time Matching Agent:
    - Parses lost & found date/time strings.
    - Respects physical causality (items are generally found after being lost,
      allowing a small ±2h estimation tolerance for user reporting inaccuracy).
    - Prioritizes items found closely after the reported loss timestamp.
    """

    @staticmethod
    def parse_datetime(date_str: Optional[str], time_str: Optional[str]) -> Optional[datetime]:
        if not date_str:
            return None
        t = (time_str or "12:00").strip()
        if len(t) == 5:
            fmt = "%Y-%m-%d %H:%M"
        else:
            fmt = "%Y-%m-%d %H:%M:%S"
        for candidate_fmt in (fmt, "%Y-%m-%d %I:%M %p", "%Y-%m-%d"):
            try:
                raw = f"{date_str.strip()} {t}".strip() if candidate_fmt != "%Y-%m-%d" else date_str.strip()
                dt = datetime.strptime(raw, candidate_fmt)
                return dt.replace(tzinfo=timezone.utc)
            except ValueError:
                continue
        return None

    def compare(
        self,
        lost_dt: Optional[datetime],
        found_dt: Optional[datetime],
        date_lost: Optional[str] = None,
        time_lost: Optional[str] = None,
        date_found: Optional[str] = None,
        time_found: Optional[str] = None,
    ) -> Dict[str, Any]:
        dt_lost = lost_dt or self.parse_datetime(date_lost, time_lost)
        dt_found = found_dt or self.parse_datetime(date_found, time_found)

        if not dt_lost or not dt_found:
            return {
                "score": 0.50,
                "delta_hours": None,
                "causality_ok": True,
                "reason": "Timestamp incomplete; neutral time compatibility assigned.",
            }

        if dt_lost.tzinfo is None:
            dt_lost = dt_lost.replace(tzinfo=timezone.utc)
        if dt_found.tzinfo is None:
            dt_found = dt_found.replace(tzinfo=timezone.utc)

        delta_hours = (dt_found - dt_lost).total_seconds() / 3600.0

        # Causality check: found significantly before lost (> 2.5h grace window)
        if delta_hours < -2.5:
            abs_h = abs(delta_hours)
            if abs_h <= 24:
                score = max(0.15, 0.45 * math.exp(-abs_h / 12.0))
            else:
                score = 0.05
            return {
                "score": round(score, 4),
                "delta_hours": round(delta_hours, 2),
                "causality_ok": False,
                "reason": f"Found {abs_h:.1f}h before reported lost time (low temporal compatibility).",
            }

        # Within grace window or found after lost
        effective_hours = max(0.0, delta_hours)
        if effective_hours <= 2.0:
            score = 0.98
        elif effective_hours <= 6.0:
            score = 0.90 - 0.02 * (effective_hours - 2.0)
        elif effective_hours <= 24.0:
            score = 0.82 - 0.008 * (effective_hours - 6.0)
        elif effective_hours <= 72.0:
            score = 0.67 - 0.0035 * (effective_hours - 24.0)
        elif effective_hours <= 168.0:
            score = 0.50 - 0.0018 * (effective_hours - 72.0)
        else:
            score = max(0.08, 0.33 * math.exp(-(effective_hours - 168.0) / 240.0))

        if delta_hours < 0:
            human = f"Found ~{abs(delta_hours):.1f}h near estimated loss time"
        elif effective_hours < 1.0:
            human = f"Found {int(round(effective_hours * 60))} mins after loss"
        elif effective_hours < 48.0:
            human = f"Found {effective_hours:.1f} hours after loss"
        else:
            human = f"Found {effective_hours / 24.0:.1f} days after loss"

        return {
            "score": round(max(0.0, min(1.0, score)), 4),
            "delta_hours": round(delta_hours, 2),
            "causality_ok": True,
            "reason": human,
        }


time_agent = TimeMatchingAgent()
