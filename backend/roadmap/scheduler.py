import datetime
from typing import List, Dict, Any, Optional

class RoadmapScheduler:
    def __init__(self):
        pass

    def schedule_items(self, planned_items: List[Dict[str, Any]], daily_study_hours: float, start_date: Optional[datetime.date] = None) -> List[Dict[str, Any]]:
        """
        Packs topic study times into calendar days.
        Each day can contain multiple topics up to the daily study minutes budget.
        At least one topic is scheduled per day (even if its duration exceeds the daily budget).
        """
        if not start_date:
            start_date = datetime.date.today()

        daily_budget_minutes = max(30.0, daily_study_hours * 60.0)
        
        scheduled_items = []
        current_day_offset = 0
        current_day_minutes_accum = 0.0

        for i, item in enumerate(planned_items):
            duration = float(item["estimated_minutes"])
            
            # If adding this item exceeds the daily budget and we already have items today, push to next day
            if current_day_minutes_accum > 0 and (current_day_minutes_accum + duration) > daily_budget_minutes:
                current_day_offset += 1
                current_day_minutes_accum = 0.0
            
            target_date = start_date + datetime.timedelta(days=current_day_offset)
            
            scheduled_items.append({
                "topic_id": item["topic_id"],
                "title": item["title"],
                "estimated_minutes": int(duration),
                "reason": item["reason"],
                "target_date": target_date.strftime("%Y-%m-%d"),
                "sequence_number": i + 1
            })
            
            current_day_minutes_accum += duration
            
        return scheduled_items
