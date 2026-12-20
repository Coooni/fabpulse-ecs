from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import List, Optional


class IncidentCategory(str, Enum):
    SAFETY = "Safety"
    CYBER_SECURITY = "CyberSecurity"
    TROUBLESHOOTING = "Troubleshooting"
    SHORTAGE = "Shortage"
    QUALITY = "Quality"
    FACILITY = "Facility"
    DIRECT = "Direct"


class AlarmState(str, Enum):
    OPEN = "Open"
    ACKNOWLEDGED = "Acknowledged"
    CLEARED = "Cleared"


class AlertEventType(str, Enum):
    EMERGENCY_SEND = "EMERGENCY_SEND"
    ACK_SEND = "ACK_SEND"
    CLEAR_SEND = "CLEAR_SEND"


@dataclass(frozen=True)
class UpstreamFlowRecord:
    flow_id: str
    equipment_id: str
    product_line: str
    pst_created_at: datetime
    cycle_time_minutes: int


@dataclass(frozen=True)
class LocalFlowRecord:
    flow_id: str
    equipment_id: str
    product_line: str
    pst_created_at: datetime
    kst_created_at: datetime
    cycle_time_minutes: int


@dataclass
class AlarmTicket:
    alarm_id: int
    bay_id: str
    equipment_id: str
    product_line: str
    category: IncidentCategory
    description: str
    reported_by: str
    created_at: datetime
    state: AlarmState = AlarmState.OPEN
    current_tier: int = 1
    acknowledged_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    cleared_at: Optional[datetime] = None
    cleared_by: Optional[str] = None
    last_notified_tier: int = 0
    ack_notified: bool = False
    clear_notified: bool = False


@dataclass(frozen=True)
class EscalationPolicy:
    category: IncidentCategory
    tier_recipients: List[List[str]]  # Index 0 = Tier 1, Index 1 = Tier 2, ...
    sla_minutes_per_tier: int = 15


@dataclass(frozen=True)
class AlertMessage:
    alarm_id: int
    event_type: AlertEventType
    tier: int
    channels: List[str]
    recipients: List[str]
    body: str
    sent_at: datetime


@dataclass(frozen=True)
class DashboardKPI:
    total_alarms: int
    open_alarms: int
    acknowledged_alarms: int
    cleared_alarms: int
    mtta_minutes: Optional[float]
    mttr_minutes: Optional[float]
