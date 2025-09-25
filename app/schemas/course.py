from pydantic import BaseModel, ConfigDict, field_validator
from datetime import date

class CourseBase(BaseModel):
    title: str
    description: str = ""
    capacity: int | None = None
    start_date: date | None = None
    end_date: date | None = None

    @field_validator("title")
    @classmethod
    def _title_not_empty(cls, v: str) -> str:
        v2 = v.strip()
        if not v2:
            raise ValueError("Title cannot be empty")
        return v2

    @field_validator("capacity")
    @classmethod
    def _capacity_positive(cls, v: int | None) -> int | None:
        if v is not None and v <= 0:
            raise ValueError("Capacity must be greater than 0 or None")
        return v

class CourseCreate(CourseBase):
    pass

class CourseUpdate(BaseModel):
    title: str | None = None
    description: str | None = None
    capacity: int | None = None
    start_date: date | None = None
    end_date: date | None = None

    @field_validator("capacity")
    @classmethod
    def _capacity_positive(cls, v: int | None) -> int | None:
        if v is not None and v <= 0:
            raise ValueError("Capacity must be greater than 0 or None")
        return v

class CourseRead(CourseBase):
    id: int
    teacher_id: int
    model_config = ConfigDict(from_attributes=True)