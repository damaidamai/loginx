from datetime import datetime
from typing import Optional
from sqlmodel import Field, SQLModel

class TaskBase(SQLModel):
    url: str
    status: str = Field(default="pending") # pending, running, paused, completed, failed
    config: Optional[str] = None # JSON string for config
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

class Task(TaskBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)

class TaskCreate(TaskBase):
    pass

class TaskRead(TaskBase):
    id: int

class ProbeResultBase(SQLModel):
    task_id: int = Field(foreign_key="task.id")
    feasibility_level: str # Testable, Not Supported
    detected_fields: Optional[str] = None # JSON string
    screenshot_path: Optional[str] = None
    analysis_data: Optional[str] = None # JSON string

class ProbeResult(ProbeResultBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
