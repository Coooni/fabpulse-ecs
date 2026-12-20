from datetime import datetime, timedelta
from typing import Dict, Iterable, List, Optional

from fabpulse.models import LocalFlowRecord, UpstreamFlowRecord

PST_TO_KST_OFFSET = timedelta(hours=17)


class ProductionETLSyncService:
    """Syncs upstream SQL Server flow records into local MySQL with PST->KST normalization."""

    def __init__(self) -> None:
        self._local_store: Dict[str, LocalFlowRecord] = {}
        self.sync_runs: int = 0

    def sync_records(
        self,
        upstream_records: Iterable[UpstreamFlowRecord],
        start_pst: Optional[datetime] = None,
        end_pst: Optional[datetime] = None,
    ) -> int:
        synced = 0
        for rec in upstream_records:
            if start_pst and rec.pst_created_at < start_pst:
                continue
            if end_pst and rec.pst_created_at > end_pst:
                continue
            local = LocalFlowRecord(
                flow_id=rec.flow_id,
                equipment_id=rec.equipment_id,
                product_line=rec.product_line,
                pst_created_at=rec.pst_created_at,
                kst_created_at=rec.pst_created_at + PST_TO_KST_OFFSET,
                cycle_time_minutes=rec.cycle_time_minutes,
            )
            self._local_store[local.flow_id] = local
            synced += 1
        self.sync_runs += 1
        return synced

    def list_local_flows(self) -> List[LocalFlowRecord]:
        return list(self._local_store.values())
