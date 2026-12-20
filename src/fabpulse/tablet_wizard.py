from datetime import datetime
from typing import Dict, List, Optional

from fabpulse.models import AlarmTicket, IncidentCategory

WIZARD_STEPS = [
    "ProductLine",
    "Equipment",
    "Category",
    "Details",
    "Verify",
]


class WizardValidationError(ValueError):
    """Raised when an operator attempts to advance or submit an incomplete wizard step."""


class TabletEscalationWizard:
    """Touch-first MVVM-style step wizard preventing incomplete shop-floor alarm tickets."""

    def __init__(self, reported_by: str, bay_id: str) -> None:
        self.reported_by = reported_by
        self.bay_id = bay_id
        self.step_index: int = 0
        self.data: Dict[str, object] = {}

    @property
    def current_step(self) -> str:
        return WIZARD_STEPS[self.step_index]

    def set_step_value(self, key: str, value: object) -> None:
        self.data[key] = value

    def can_next(self) -> bool:
        step = self.current_step
        if step == "ProductLine":
            return bool(self.data.get("product_line"))
        if step == "Equipment":
            return bool(self.data.get("equipment_id"))
        if step == "Category":
            return isinstance(self.data.get("category"), IncidentCategory)
        if step == "Details":
            return bool(str(self.data.get("description", "")).strip())
        return False

    def next_step(self) -> str:
        if not self.can_next():
            raise WizardValidationError(f"Step '{self.current_step}' is incomplete.")
        if self.step_index < len(WIZARD_STEPS) - 1:
            self.step_index += 1
        return self.current_step

    def prev_step(self) -> str:
        if self.step_index > 0:
            self.step_index -= 1
        return self.current_step

    def submit(self, alarm_id: int, timestamp: Optional[datetime] = None) -> AlarmTicket:
        if self.current_step != "Verify":
            raise WizardValidationError("Operator must reach 'Verify' step before submitting.")
        return AlarmTicket(
            alarm_id=alarm_id,
            bay_id=self.bay_id,
            equipment_id=str(self.data["equipment_id"]),
            product_line=str(self.data["product_line"]),
            category=self.data["category"],  # type: ignore[arg-type]
            description=str(self.data["description"]),
            reported_by=self.reported_by,
            created_at=timestamp or datetime.utcnow(),
        )
