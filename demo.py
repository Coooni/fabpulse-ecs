from datetime import datetime, timedelta

from fabpulse.escalation_engine import EscalationDispatcher
from fabpulse.etl_sync import ProductionETLSyncService
from fabpulse.models import EscalationPolicy, IncidentCategory, UpstreamFlowRecord
from fabpulse.monitoring_dashboard import MonitoringDashboardService
from fabpulse.tablet_wizard import TabletEscalationWizard


def run_demo() -> None:
    # 1. ETL Sync Service (SQL Server PST -> MySQL KST +17h)
    etl = ProductionETLSyncService()
    t0 = datetime(2026, 2, 10, 8, 0, 0)
    synced = etl.sync_records(
        [
            UpstreamFlowRecord("FL-9001", "EQ-201", "Etch-Line-A", t0, 42),
            UpstreamFlowRecord("FL-9002", "EQ-204", "Dep-Line-B", t0 + timedelta(minutes=15), 35),
        ]
    )
    print(f"[ETL Sync] Synced {synced} flows (PST -> KST +17h normalized, idempotent upsert)")

    # 2. Shop-Floor Tablet MVVM Wizard
    wizard = TabletEscalationWizard(reported_by="op_mina", bay_id="Bay-04")
    wizard.set_step_value("product_line", "Etch-Line-A")
    wizard.next_step()
    wizard.set_step_value("equipment_id", "EQ-201")
    wizard.next_step()
    wizard.set_step_value("category", IncidentCategory.SAFETY)
    wizard.next_step()
    wizard.set_step_value("description", "Vacuum chamber pressure interlock tripped")
    wizard.next_step()
    alarm = wizard.submit(alarm_id=5001, timestamp=t0)
    print(f"[Tablet Wizard] Operator submitted Alarm #{alarm.alarm_id} ({alarm.category.value} | {alarm.bay_id} / {alarm.equipment_id})")

    # 3. Control Center & Escalation Daemon
    dashboard = MonitoringDashboardService()
    dashboard.register_alarm(alarm)

    policies = {
        IncidentCategory.SAFETY: EscalationPolicy(
            category=IncidentCategory.SAFETY,
            tier_recipients=[
                ["oncall.tier1@example.com"],
                ["supervisor.tier2@example.com", "ehs.lead@example.com"],
                ["plant.director@example.com"],
            ],
            sla_minutes_per_tier=15,
        )
    }
    dispatcher = EscalationDispatcher(policies, initial_sms_quota=100)

    # Initial dispatch (Tier 1)
    dispatcher.poll_and_dispatch(dashboard.list_alarms(), now=t0 + timedelta(seconds=3))
    print(f"[Escalation Daemon] EMERGENCY_SEND -> Tier 1 (SMS + Email) | Remaining SMS Quota: {dispatcher.remaining_sms_quota}")

    # SLA breached after 20 minutes -> Auto-escalate to Tier 2
    dispatcher.poll_and_dispatch(dashboard.list_alarms(), now=t0 + timedelta(minutes=20))
    print(f"[Escalation Daemon] SLA breached (20m) -> Auto-escalated #{alarm.alarm_id} to Tier {alarm.current_tier}")

    # Engineer acknowledges at +25m and clears at +55m
    dashboard.acknowledge(5001, "eng_daniel", t0 + timedelta(minutes=25))
    dispatcher.poll_and_dispatch(dashboard.list_alarms(), now=t0 + timedelta(minutes=25, seconds=3))

    dashboard.clear(5001, "eng_daniel", t0 + timedelta(minutes=55))
    dispatcher.poll_and_dispatch(dashboard.list_alarms(), now=t0 + timedelta(minutes=55, seconds=3))

    kpis = dashboard.compute_kpis()
    print(f"[Lifecycle] #5001 ACKNOWLEDGED -> CLEARED | MTTA: {kpis.mtta_minutes}m | MTTR: {kpis.mttr_minutes}m")


if __name__ == "__main__":
    run_demo()
