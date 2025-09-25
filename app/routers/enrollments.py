from typing import Annotated, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import get_current_user
from app.models.user import User, Roles
from app.models.course import Course
from app.models.enrollment import Enrollment
from app.schemas.enrollment import EnrollmentCreate, EnrollmentRead

router = APIRouter(prefix="/enrollments", tags=["enrollments"])

def require_teacher(me: Annotated[User, Depends(get_current_user)]) -> User:
    if me.role != Roles.teacher:
        raise HTTPException(status_code=403, detail="Only teachers can perform this action")
    return me

def require_student(me: Annotated[User, Depends(get_current_user)]) -> User:
    if me.role != Roles.student:
        raise HTTPException(status_code=403, detail="Only students can perform this action")
    return me

@router.post("", response_model=EnrollmentRead, status_code=status.HTTP_201_CREATED)
def enroll_to_course(payload: EnrollmentCreate, db: Annotated[Session, Depends(get_db)],
                     me: Annotated[User, Depends(require_student)]):
    course = db.get(Course, payload.course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    exists = (db.query(Enrollment).filter(Enrollment.user_id == me.id, Enrollment.course_id == course.id).first())
    if exists:
        raise HTTPException(status_code=409, detail="Already enrolled")
    if course.capacity is not None:
        current = db.query(func.count(Enrollment.id)).filter(Enrollment.course_id == course.id).scalar() or 0
        if current >= course.capacity:
            raise HTTPException(status_code=409, detail="Course is full")
    enr = Enrollment(user_id = me.id, course_id = course.id)
    db.add(enr)
    db.commit()
    db.refresh(enr)
    return enr

@router.get("/my", response_model=List[EnrollmentRead])
def my_enrollments(
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_student)],
):
    return(db.query(Enrollment).filter(Enrollment.user_id == me.id).order_by(Enrollment.id.desc()).all())

@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def unenroll_self(
    course_id: int,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_student)],
):
    enr = (
        db.query(Enrollment)
        .filter(Enrollment.user_id == me.id, Enrollment.course_id == course_id)
        .first()
    )
    if not enr:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    db.delete(enr)
    db.commit()
    return

@router.get("/courses/{course_id}", response_model=List[EnrollmentRead])
def course_enrollments(
    course_id: int,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_teacher)],
):
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    return (
        db.query(Enrollment)
        .filter(Enrollment.course_id == course_id)
        .order_by(Enrollment.id.asc())
        .all()
    )

@router.delete("/courses/{course_id}/students/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def kick_student(
    course_id: int,
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_teacher)],
):
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    if course.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    enr = (
        db.query(Enrollment)
        .filter(Enrollment.course_id == course_id, Enrollment.user_id == user_id)
        .first()
    )
    if not enr:
        raise HTTPException(status_code=404, detail="Enrollment not found")
    db.delete(enr)
    db.commit()
    return