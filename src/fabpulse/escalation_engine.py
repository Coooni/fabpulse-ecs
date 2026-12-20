from datetime import datetime
from typing import Dict, List

from fabpulse.models import (
    AlarmState,
    AlarmTicket,
    AlertEventType,
    AlertMessage,
    EscalationPolicy,
    IncidentCategory,
)


class EscalationDispatcher:
    """Polls active alarms, enforces SLA tier escalation, and tracks SMS gateway quota."""

    def __init__(
        self,
        policies: Dict[IncidentCategory, EscalationPolicy],
        initial_sms_quota: int = 100,
    ) -> None:
        self._policies = policies
        self.remaining_sms_quota = initial_sms_quota
        self.sent_alerts: List[AlertMessage] = []

    def poll_and_dispatch(self, alarms: List[AlarmTicket], now: datetime) -> List[AlertMessage]:
        dispatched: List[AlertMessage] = []
        for alarm in alarms:
            policy = self._policies.get(alarm.category)
            if not policy:
                continue

            if alarm.state == AlarmState.OPEN:
                elapsed_min = max(0.0, (now - alarm.created_at).total_seconds() / 60.0)
                max_tier = len(policy.tier_recipients)
                required_tier = min(max_tier, int(elapsed_min // policy.sla_minutes_per_tier) + 1)
                if required_tier > alarm.last_notified_tier:
                    alarm.current_tier = required_tier
                    alarm.last_notified_tier = required_tier
                    msg = self._emit(
                        alarm,
                        AlertEventType.EMERGENCY_SEND,
                        required_tier,
                        policy.tier_recipients[required_tier - 1],
                        now,
                    )
                    dispatched.append(msg)

            elif alarm.state == AlarmState.ACKNOWLEDGED and not alarm.ack_notified:
                alarm.ack_notified = True
                tier = max(1, min(alarm.current_tier, len(policy.tier_recipients)))
                msg = self._emit(
                    alarm,
                    AlertEventType.ACK_SEND,
                    tier,
                    policy.tier_recipients[tier - 1],
                    now,
                )
                dispatched.append(msg)

            elif alarm.state == AlarmState.CLEARED and not alarm.clear_notified:
                alarm.clear_notified = True
                tier = max(1, min(alarm.current_tier, len(policy.tier_recipients)))
                msg = self._emit(
                    alarm,
                    AlertEventType.CLEAR_SEND,
                    tier,
                    policy.tier_recipients[tier - 1],
                    now,
                )
                dispatched.append(msg)

        return dispatched

    def _emit(
        self,
        alarm: AlarmTicket,
        event_type: AlertEventType,
        tier: int,
        recipients: List[str],
        now: datetime,
    ) -> AlertMessage:
        channels = ["Email"]
        if self.remaining_sms_quota > 0:
            channels.insert(0, "SMS")
            self.remaining_sms_quota -= 1

        msg = AlertMessage(
            alarm_id=alarm.alarm_id,
            event_type=event_type,
            tier=tier,
            channels=channels,
            recipients=list(recipients),
            body=f"[{event_type.value}][T{tier}][{alarm.category.value}] {alarm.bay_id}/{alarm.equipment_id}: {alarm.description}",
            sent_at=now,
        )
        self.sent_alerts.append(msg)
        return msg
