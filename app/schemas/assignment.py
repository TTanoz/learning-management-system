from datetime import datetime
from pydantic import BaseModel, ConfigDict, field_validator

class AssignmentBase(BaseModel):
    title: str
    description: str = ""
    due_at: datetime | None = None

    @field_validator("title")
    @classmethod
    def _title_not_empty(cls, v: str) -> str:
        v2 = v.strip()
        if not v2:
            raise ValueError("Title cannot be empty")
        return v2
    
class AssignmentCreate(AssignmentBase):
    course_id: int

class AssignmentUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    due_at: datetime | None = None

class AssignmentRead(AssignmentBase):
    id: int
    course_id: int
    model_config = ConfigDict(from_attributes=True)
    