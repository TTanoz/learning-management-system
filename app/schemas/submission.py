from datetime import datetime
from pydantic import BaseModel, ConfigDict, field_validator

class SubmissionCreate(BaseModel):
    assignment_id: int
    content: str

    @field_validator("content")
    @classmethod
    def _content_not_empty(cls, v: str) -> str:
        v2 = v.strip()
        if not v2:
            raise ValueError("Content cannot be empty")
        return v2
    
class SubmissionRead(BaseModel):
    id: int
    assignment_id: int
    student_id: int
    content: str
    submitted_at: datetime
    grade: int | None
    graded_at: datetime | None
    grader_id: int | None
    model_config = ConfigDict(from_attributes=True)

class GradeIn(BaseModel):
    grade: int

    @field_validator("grade")
    @classmethod
    def _grade_range(cls, g: int) -> int:
        if g < 0 or g > 100:
            raise ValueError("Grade cannot be lesser than 0 and grater than 100")
        return g