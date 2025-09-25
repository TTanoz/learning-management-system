from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.deps import get_current_user
from app.models.user import User, Roles
from app.models.course import Course
from app.models.assignment import Assignment
from app.schemas.assignment import AssignmentCreate, AssignmentRead, AssignmentUpdate

router = APIRouter(prefix="/assignments", tags=["assignments"])

def require_teacher(me: Annotated[User, Depends(get_current_user)]) -> User:
    if me.role != Roles.teacher:
        raise HTTPException(status_code=403, detail="Only teachers can perform this action")
    return me

@router.post("", response_model=AssignmentRead, status_code=status.HTTP_201_CREATED)
def create_assignment(payload: AssignmentCreate, db: Annotated[Session, Depends(get_db)],
                      me: Annotated[User, Depends(require_teacher)]):
    course= db.get(Course, payload.course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course Not Found")
    if course.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not Allowed")
    
    a = Assignment(course_id = course.id,
                   title = payload.title,
                   description = payload.description,
                   due_at = payload.due_at)
    
    db.add(a); db.commit(); db.refresh(a)
    return a


@router.get("/courses/{course_id}", response_model=list[AssignmentRead])
def list_course_assignments(course_id: int, db: Annotated[Session, Depends(get_db)],
                            me: Annotated[User, Depends(get_current_user)]):
    course = db.get(Course, course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return (db.query(Assignment).where(Assignment.course_id == course_id).order_by(Assignment.id.desc()).all())

@router.patch("/{assignment_id}", response_model=AssignmentRead)
def update_assignments(assignment_id: int, payload: AssignmentUpdate, db: Annotated[Session, Depends(get_db)],
                       me: Annotated[User, Depends(require_teacher)]):
    a = db.get(Assignment, assignment_id)
    if not a:
        raise HTTPException(status_code=404, detail="Assignment not found")
    
    course = db.get(Course, a.course_id)
    if not course or course.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not Allowed")
    
    if payload.title is not None: a.title = payload.title.strip()
    if payload.description is not None: a.description = payload.description
    if payload.due_at is not None: a.due_at = payload.due_at

    db.add(a); db.commit(); db.refresh(a)

    return a

@router.delete("/{assignment_id}", status_code= status.HTTP_204_NO_CONTENT)
def delete_assignment(assignment_id: int, db: Annotated[Session, Depends(get_db)],
                      me: Annotated[User, Depends(require_teacher)]):
    a = db.get(Assignment, assignment_id)
    if not a:
        raise HTTPException(status_code=404, detail="Assignment not found")
    
    course = db.get(Course, a.course_id)
    if not course or course.teacher_id != me.id:
        raise HTTPException(status_code=403, detail="Not Allowed")
    db.delete(a); db.commit()
    return

