from typing import Annotated
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import get_current_user
from app.models.user import User, Roles
from app.models.assignment import Assignment, Submission
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.schemas.submission import SubmissionCreate, SubmissionRead, GradeIn

router = APIRouter(prefix="/submissions", tags=["submissions"])

def require_teacher(me: Annotated[User, Depends(get_current_user)]) -> User:
    if me.role != Roles.teacher:
        raise HTTPException(status_code=403, detail="Only teachers can perform this action")
    return me

def require_student(me: Annotated[User, Depends(get_current_user)]) -> User:
    if me.role != Roles.student:
        raise HTTPException(status_code=403, detail="Only students can perform this action")
    return me

@router.post("", response_model=SubmissionRead, status_code=status.HTTP_201_CREATED)
def submit_assignment(
    payload: SubmissionCreate,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_student)],
):
    a = db.get(Assignment, payload.assignment_id)
    if not a:
        raise HTTPException(status_code=404, detail="Assignment not found")

    enr = (
        db.query(Enrollment)
        .filter(Enrollment.user_id == me.id, Enrollment.course_id == a.course_id)
        .first()
    )
    if not enr:
        raise HTTPException(status_code=403, detail="You are not enrolled to this course")

    if a.due_at and datetime.now(timezone.utc) > a.due_at:
        raise HTTPException(status_code=409, detail="Deadline passed")

    exists = (
        db.query(Submission)
        .filter(Submission.assignment_id == a.id, Submission.student_id == me.id)
        .first()
    )
    if exists:
        raise HTTPException(status_code=409, detail="Already submitted")

    s = Submission(
        assignment_id=a.id,
        student_id=me.id,
        content=payload.content,
    )
    db.add(s); db.commit(); db.refresh(s)
    return s

@router.get("/my", response_model=list[SubmissionRead])
def my_submissions(
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_student)],
):
    return (
        db.query(Submission)
        .filter(Submission.student_id == me.id)
        .order_by(Submission.id.desc())
        .all()
    )

@router.get("/assignments/{assignment_id}", response_model=list[SubmissionRead])
def list_submissions_for_assignment(
    assignment_id: int,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_teacher)],
):
    a = db.get(Assignment, assignment_id)
    if not a:
        raise HTTPException(status_code=404, detail="Assignment not found")

    course = db.get(Course, a.course_id)
    if not course or course.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    return (
        db.query(Submission)
        .filter(Submission.assignment_id == assignment_id)
        .order_by(Submission.id.asc())
        .all()
    )

@router.post("/{submission_id}/grade", response_model=SubmissionRead)
def grade_submission(
    submission_id: int,
    payload: GradeIn,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_teacher)],
):
    s = db.get(Submission, submission_id)
    if not s:
        raise HTTPException(status_code=404, detail="Submission not found")

    a = db.get(Assignment, s.assignment_id)
    course = db.get(Course, a.course_id) if a else None
    if not a or not course or course.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    s.grade = payload.grade
    s.graded_at = datetime.now(timezone.utc)
    s.grader_id = me.id

    db.add(s); db.commit(); db.refresh(s)
    return s