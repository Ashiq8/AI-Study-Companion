import math
import datetime
from typing import Tuple, Optional

class SM2Engine:
    @staticmethod
    def calculate_next_review(
        ease_factor: float,
        interval: int,
        repetitions: int,
        quality_score: int
    ) -> Tuple[float, int, int]:
        """
        Calculates Ease Factor, Interval (days), and Repetitions using SM-2 algorithm.
        Quality Score range: 0 (forgot completely) to 5 (perfect recall).
        """
        # Ensure parameters are within reasonable bounds
        ease_factor = max(1.3, ease_factor)
        interval = max(1, interval)
        repetitions = max(0, repetitions)

        if quality_score >= 3:
            if repetitions == 0:
                new_interval = 1
            elif repetitions == 1:
                new_interval = 6
            else:
                new_interval = int(round(interval * ease_factor))
            new_repetitions = repetitions + 1
        else:
            new_repetitions = 0
            new_interval = 1

        # Ease Factor Adjustment formula:
        # EF' = EF + (0.1 - (5 - q) * (0.08 + (5 - q) * 0.02))
        q = quality_score
        ef_delta = 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)
        new_ease_factor = ease_factor + ef_delta
        new_ease_factor = max(1.3, new_ease_factor)

        return new_ease_factor, new_interval, new_repetitions

    @staticmethod
    def calculate_retention(last_review_str: Optional[str], interval: int, current_date_str: str) -> float:
        """
        Calculates memory retention index based on exponential decay: R = e^(-t/S)
        where t is days elapsed since last review and S is the memory strength (interval).
        """
        if not last_review_str:
            return 1.0

        try:
            last_date = datetime.datetime.strptime(last_review_str.split("T")[0], "%Y-%m-%d").date()
            curr_date = datetime.datetime.strptime(current_date_str.split("T")[0], "%Y-%m-%d").date()
            days_elapsed = (curr_date - last_date).days
            days_elapsed = max(0, days_elapsed)
        except Exception:
            days_elapsed = 1

        strength = max(1, interval)
        
        # Calculate retention index
        retention = math.exp(-days_elapsed / strength)
        return max(0.0, min(1.0, retention))
