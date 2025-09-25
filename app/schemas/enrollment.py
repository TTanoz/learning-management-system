from datetime import datetime
from pydantic import BaseModel, ConfigDict

class EnrollmentCreate(BaseModel):
    course_id: int

class EnrollmentRead(EnrollmentCreate):
    user_id: int
    enrolled_at: datetime
    model_config = ConfigDict(from_attributes=True)
