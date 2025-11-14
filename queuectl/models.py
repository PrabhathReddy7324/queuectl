# queuectl/models.py
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
import json
import uuid

def now_iso():
    return datetime.now(timezone.utc).isoformat()

@dataclass
class Job:
    id: str
    command: str
    state: str = "pending"
    attempts: int = 0
    max_retries: int = 3
    created_at: str = None
    updated_at: str = None
    last_error: str = None
    run_after: str = None  # ISO timestamp when job can be picked

    def __post_init__(self):
        if self.created_at is None:
            self.created_at = now_iso()
        if self.updated_at is None:
            self.updated_at = self.created_at
        if self.run_after is None:
            self.run_after = self.created_at

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def new(command: str, job_id: str = None, max_retries: int = 3):
        return Job(
            id=(job_id or str(uuid.uuid4())),
            command=command,
            max_retries=max_retries
        )
