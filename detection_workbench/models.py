from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional


VALID_STATUSES = ("idea", "in_progress", "testing", "stable", "deprecated")


@dataclass
class Detection:
    slug: str
    technique_id: str
    tactic: Optional[str] = None
    status: str = "idea"
    hypothesis: Optional[str] = None
    data_source: Optional[str] = None
    threat_context: Optional[str] = None
    sigma_rule_path: Optional[str] = None
    test_data_path: Optional[str] = None
    last_spl: Optional[str] = None
    validation_status: Optional[str] = None
    critique_output: Optional[str] = None
    notes: Optional[str] = None
    id: Optional[int] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc).isoformat()
