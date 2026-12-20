from datetime import datetime
from typing import Dict, List, Optional

from fabpulse.models import AlarmState, AlarmTicket, DashboardKPI, IncidentCategory


class MonitoringDashboardService:
    """Tracks live shop-floor alarm states and computes MTTA/MTTR operational KPIs."""

    def __init__(self) -> None:
        self._alarms: Dict[int, AlarmTicket] = {}

    def register_alarm(self, alarm: AlarmTicket) -> AlarmTicket:
        self._alarms[alarm.alarm_id] = alarm
        return alarm

    def acknowledge(self, alarm_id: int, engineer: str, now: datetime) -> AlarmTicket:
        alarm = self._alarms[alarm_id]
        alarm.state = AlarmState.ACKNOWLEDGED
        alarm.acknowledged_by = engineer
        alarm.acknowledged_at = now
        return alarm

    def clear(self, alarm_id: int, engineer: str, now: datetime) -> AlarmTicket:
        alarm = self._alarms[alarm_id]
        alarm.state = AlarmState.CLEARED
        alarm.cleared_by = engineer
        alarm.cleared_at = now
        return alarm

    def list_alarms(self) -> List[AlarmTicket]:
        return list(self._alarms.values())

    def compute_kpis(self) -> DashboardKPI:
        items = list(self._alarms.values())
        mtta_vals: List[float] = []
        mttr_vals: List[float] = []
        for a in items:
            if a.acknowledged_at:
                mtta_vals.append((a.acknowledged_at - a.created_at).total_seconds() / 60.0)
            if a.cleared_at:
                mttr_vals.append((a.cleared_at - a.created_at).total_seconds() / 60.0)

        return DashboardKPI(
            total_alarms=len(items),
            open_alarms=sum(1 for a in items if a.state == AlarmState.OPEN),
            acknowledged_alarms=sum(1 for a in items if a.state == AlarmState.ACKNOWLEDGED),
            cleared_alarms=sum(1 for a in items if a.state == AlarmState.CLEARED),
            mtta_minutes=round(sum(mtta_vals) / len(mtta_vals), 1) if mtta_vals else None,
            mttr_minutes=round(sum(mttr_vals) / len(mttr_vals), 1) if mttr_vals else None,
        )

    def count_by_category(self) -> Dict[IncidentCategory, int]:
        counts: Dict[IncidentCategory, int] = {}
        for a in self._alarms.values():
            counts[a.category] = counts.get(a.category, 0) + 1
        return counts
