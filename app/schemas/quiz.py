from datetime import datetime
from pydantic import BaseModel, ConfigDict, field_validator


class ChoiceIn(BaseModel):
    text: str
    is_correct: bool = False

    @field_validator("text")
    @classmethod
    def _not_empty(cls, v: str) -> str:
        v2 = v.strip()
        if not v2:
            raise ValueError("choice text cannot be empty")
        return v2

class QuestionIn(BaseModel):
    text: str
    order: int
    choices: list[ChoiceIn]

    @field_validator("text")
    @classmethod
    def _q_not_empty(cls, v: str) -> str:
        v2 = v.strip()
        if not v2:
            raise ValueError("question text cannot be empty")
        return v2

class QuizCreate(BaseModel):
    course_id: int
    title: str
    description: str = ""
    due_at: datetime | None = None
    questions: list[QuestionIn]

    @field_validator("title")
    @classmethod
    def _title_not_empty(cls, v: str) -> str:
        v2 = v.strip()
        if not v2:
            raise ValueError("title cannot be empty")
        return v2


class ChoiceRead(BaseModel):
    id: int
    text: str
    is_correct: bool
    model_config = ConfigDict(from_attributes=True)

class QuestionRead(BaseModel):
    id: int
    text: str
    order: int
    model_config = ConfigDict(from_attributes=True)

class QuizRead(BaseModel):
    id: int
    course_id: int
    title: str
    description: str
    is_published: bool
    due_at: datetime | None
    created_at: datetime
    model_config = ConfigDict(from_attributes=True)


class AnswerIn(BaseModel):
    question_id: int
    choice_id: int

class SubmissionRead(BaseModel):
    id: int
    quiz_id: int
    student_id: int
    total_score: int
    submitted_at: datetime
    model_config = ConfigDict(from_attributes=True)
