from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import get_current_user
from app.models.user import User, Roles
from app.models.course import Course
from app.schemas.course import CourseCreate, CourseRead, CourseUpdate

router = APIRouter(prefix="/courses", tags=["courses"])

def require_teacher(me: Annotated[User, Depends(get_current_user)]) -> User:
    if me.role != Roles.teacher:
        raise HTTPException(status_code=403, detail="Only teachers can perform this action")
    return me

@router.post(
    "",
    response_model=CourseRead,
    status_code=status.HTTP_201_CREATED,
)
def create_course(
    payload: CourseCreate,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_teacher)],
):
    course = Course(
        title=payload.title,
        description=payload.description,
        teacher_id=me.id,
        capacity=payload.capacity,
        start_date=payload.start_date,
        end_date=payload.end_date,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return course

@router.get("", response_model=list[CourseRead])
def list_courses(db: Annotated[Session, Depends(get_db)]):
    return db.query(Course).order_by(Course.id.desc()).all()

@router.get("/{course_id}", response_model=CourseRead)
def get_course(course_id: int, db: Annotated[Session, Depends(get_db)]):
    c = db.get(Course, course_id)
    if not c:
        raise HTTPException(status_code=404, detail="Course not found")
    return c

@router.patch("/{course_id}", response_model=CourseRead)
def update_course(
    course_id: int,
    payload: CourseUpdate,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_teacher)],
):
    c = db.get(Course, course_id)
    if not c:
        raise HTTPException(status_code=404, detail="Course not found")
    if c.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not allowed")

    if payload.title is not None:
        c.title = payload.title.strip()
    if payload.description is not None:
        c.description = payload.description
    if payload.capacity is not None:
        c.capacity = payload.capacity
    if payload.start_date is not None:
        c.start_date = payload.start_date
    if payload.end_date is not None:
        c.end_date = payload.end_date

    db.add(c)
    db.commit()
    db.refresh(c)
    return c

@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course(
    course_id: int,
    db: Annotated[Session, Depends(get_db)],
    me: Annotated[User, Depends(require_teacher)],
):
    c = db.get(Course, course_id)
    if not c:
        raise HTTPException(status_code=404, detail="Course not found")
    if c.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    db.delete(c)
    db.commit()
    return
