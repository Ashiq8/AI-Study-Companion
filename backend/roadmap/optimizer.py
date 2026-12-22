import datetime
from typing import Optional
from roadmap.repository import RoadmapRepository

class RoadmapOptimizer:
    def __init__(self, repository: Optional[RoadmapRepository] = None):
        self.repository = repository or RoadmapRepository()

    def optimize_schedule(self, student_id: str, completed_item_id: str, actual_date_str: str):
        """
        Shifts future study dates when a topic is completed ahead of or behind schedule.
        Calculates delta between scheduled date and actual date, shifting subsequent
        incomplete items by that difference to keep the calendar accurate.
        """
        active_rm = self.repository.get_active_roadmap(student_id)
        if not active_rm:
            return

        r_id = active_rm["id"]
        items = self.repository.get_roadmap_items(r_id)
        
        # Find completed item
        completed_item = None
        for item in items:
            if item["id"] == completed_item_id:
                completed_item = item
                break
                
        if not completed_item:
            return

        # Parse dates
        try:
            sched_date = datetime.datetime.strptime(completed_item["target_date"], "%Y-%m-%d").date()
            actual_date = datetime.datetime.strptime(actual_date_str, "%Y-%m-%d").date()
        except ValueError:
            # Date format issues, skip shift optimization
            return

        delta_days = (actual_date - sched_date).days
        if delta_days == 0:
            return # On track, no shifts needed

        # Shift all subsequent incomplete items
        comp_seq = completed_item["sequence_number"]
        for item in items:
            if item["sequence_number"] > comp_seq and item["status"] != "Completed":
                try:
                    curr_date = datetime.datetime.strptime(item["target_date"], "%Y-%m-%d").date()
                    new_date = curr_date + datetime.timedelta(days=delta_days)
                    self.repository.update_item_date(item["id"], new_date.strftime("%Y-%m-%d"))
                except ValueError:
                    continue
