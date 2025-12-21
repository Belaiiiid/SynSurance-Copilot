from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional


@dataclass
class AgentExecution:
    agent_name: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration_ms: Optional[int] = None
    status: str = "success"
    error_message: Optional[str] = None


@dataclass
class ProcessingReport:
    draft_id: str
    total_duration_ms: int
    agents_executed: List[AgentExecution] = field(default_factory=list)
    pii_detected: int = 0
    pii_redacted: int = 0
