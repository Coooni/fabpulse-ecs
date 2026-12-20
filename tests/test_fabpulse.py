import unittest
from datetime import datetime, timedelta

from fabpulse.escalation_engine import EscalationDispatcher
from fabpulse.etl_sync import ProductionETLSyncService
from fabpulse.models import (
    AlertEventType,
    EscalationPolicy,
    IncidentCategory,
    UpstreamFlowRecord,
)
from fabpulse.monitoring_dashboard import MonitoringDashboardService
from fabpulse.tablet_wizard import TabletEscalationWizard, WizardValidationError


class TestFabPulseECS(unittest.TestCase):
    def test_etl_timezone_normalization_and_idempotent_upsert(self) -> None:
        etl = ProductionETLSyncService()
        t_pst = datetime(2026, 2, 10, 7, 0, 0)
        rec = UpstreamFlowRecord("FL-1", "EQ-10", "Line-A", t_pst, 30)
        etl.sync_records([rec])
        etl.sync_records([rec])  # Idempotent duplicate sync

        flows = etl.list_local_flows()
        self.assertEqual(len(flows), 1)
        self.assertEqual(flows[0].kst_created_at, t_pst + timedelta(hours=17))

    def test_etl_date_range_backfill_filtering(self) -> None:
        etl = ProductionETLSyncService()
        t0 = datetime(2026, 2, 1, 0, 0, 0)
        records = [
            UpstreamFlowRecord("FL-1", "EQ-1", "A", t0, 10),
            UpstreamFlowRecord("FL-2", "EQ-2", "A", t0 + timedelta(days=5), 20),
            UpstreamFlowRecord("FL-3", "EQ-3", "A", t0 + timedelta(days=10), 30),
        ]
        count = etl.sync_records(records, start_pst=t0 + timedelta(days=3), end_pst=t0 + timedelta(days=7))
        self.assertEqual(count, 1)
        self.assertEqual(etl.list_local_flows()[0].flow_id, "FL-2")

    def test_tablet_wizard_blocks_incomplete_step(self) -> None:
        wizard = TabletEscalationWizard("op_1", "Bay-01")
        with self.assertRaises(WizardValidationError):
            wizard.next_step()

    def test_sla_auto_escalation_and_idempotent_polling(self) -> None:
        t0 = datetime(2026, 2, 10, 10, 0, 0)
        wizard = TabletEscalationWizard("op_1", "Bay-02")
        wizard.set_step_value("product_line", "Etch-A")
        wizard.next_step()
        wizard.set_step_value("equipment_id", "EQ-99")
        wizard.next_step()
        wizard.set_step_value("category", IncidentCategory.SHORTAGE)
        wizard.next_step()
        wizard.set_step_value("description", "Missing O-ring kit")
        wizard.next_step()
        alarm = wizard.submit(101, timestamp=t0)

        policies = {
            IncidentCategory.SHORTAGE: EscalationPolicy(
                IncidentCategory.SHORTAGE,
                [["t1@example.com"], ["t2@example.com"]],
                sla_minutes_per_tier=15,
            )
        }
        dispatcher = EscalationDispatcher(policies, initial_sms_quota=5)

        first = dispatcher.poll_and_dispatch([alarm], now=t0 + timedelta(seconds=3))
        second = dispatcher.poll_and_dispatch([alarm], now=t0 + timedelta(minutes=5))
        escalated = dispatcher.poll_and_dispatch([alarm], now=t0 + timedelta(minutes=16))

        self.assertEqual(len(first), 1)
        self.assertEqual(first[0].tier, 1)
        self.assertEqual(len(second), 0)  # No duplicate spam within SLA
        self.assertEqual(len(escalated), 1)
        self.assertEqual(escalated[0].tier, 2)

    def test_sms_quota_exhaustion_falls_back_to_email_only(self) -> None:
        t0 = datetime(2026, 2, 10, 10, 0, 0)
        wizard = TabletEscalationWizard("op_1", "Bay-03")
        wizard.set_step_value("product_line", "Etch-A")
        wizard.next_step()
        wizard.set_step_value("equipment_id", "EQ-55")
        wizard.next_step()
        wizard.set_step_value("category", IncidentCategory.QUALITY)
        wizard.next_step()
        wizard.set_step_value("description", "Particle count drift")
        wizard.next_step()
        alarm = wizard.submit(202, timestamp=t0)

        policies = {
            IncidentCategory.QUALITY: EscalationPolicy(IncidentCategory.QUALITY, [["qa@example.com"]])
        }
        dispatcher = EscalationDispatcher(policies, initial_sms_quota=0)
        msgs = dispatcher.poll_and_dispatch([alarm], now=t0)
        self.assertEqual(msgs[0].channels, ["Email"])

    def test_ack_clear_lifecycle_and_mtta_mttr_metrics(self) -> None:
        t0 = datetime(2026, 2, 10, 12, 0, 0)
        wizard = TabletEscalationWizard("op_1", "Bay-05")
        wizard.set_step_value("product_line", "Dep-B")
        wizard.next_step()
        wizard.set_step_value("equipment_id", "EQ-77")
        wizard.next_step()
        wizard.set_step_value("category", IncidentCategory.FACILITY)
        wizard.next_step()
        wizard.set_step_value("description", "CDA pressure drop")
        wizard.next_step()
        alarm = wizard.submit(303, timestamp=t0)

        dashboard = MonitoringDashboardService()
        dashboard.register_alarm(alarm)
        policies = {
            IncidentCategory.FACILITY: EscalationPolicy(IncidentCategory.FACILITY, [["fac@example.com"]])
        }
        dispatcher = EscalationDispatcher(policies)
        dispatcher.poll_and_dispatch(dashboard.list_alarms(), t0)

        dashboard.acknowledge(303, "eng_lee", t0 + timedelta(minutes=10))
        ack_msgs = dispatcher.poll_and_dispatch(dashboard.list_alarms(), t0 + timedelta(minutes=10))
        self.assertEqual(ack_msgs[0].event_type, AlertEventType.ACK_SEND)

        dashboard.clear(303, "eng_lee", t0 + timedelta(minutes=40))
        clear_msgs = dispatcher.poll_and_dispatch(dashboard.list_alarms(), t0 + timedelta(minutes=40))
        self.assertEqual(clear_msgs[0].event_type, AlertEventType.CLEAR_SEND)

        kpis = dashboard.compute_kpis()
        self.assertEqual(kpis.cleared_alarms, 1)
        self.assertEqual(kpis.mtta_minutes, 10.0)
        self.assertEqual(kpis.mttr_minutes, 40.0)


if __name__ == "__main__":
    unittest.main()
