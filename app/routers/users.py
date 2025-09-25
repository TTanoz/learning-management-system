from typing import Annotated, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.user import User, Roles
from app.schemas.user import UserRead
from app.deps import get_current_user
from app.core.security import verify_pw, hash_pw

router = APIRouter(prefix="/users", tags=["users"])

class MeUpdate(BaseModel):
    full_name: Optional[str] = None

class PasswordChange(BaseModel):
    old_password: str
    new_password: str

def require_teacher(current: Annotated[User, Depends(get_current_user)]) -> User:
    if current.role != Roles.teacher:
        raise HTTPException(status_code=403, detail="Only teachers can perform this action")
    return current

@router.get("/me", response_model=UserRead)
def get_me(current: Annotated[User, Depends(get_current_user)]) -> UserRead:
    return current

@router.patch("/me", response_model=UserRead)
def update_me(
    payload: MeUpdate,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> UserRead:
    changed = False
    if payload.full_name is not None:
        new_name = payload.full_name.strip()
        if new_name and new_name != current.full_name:
            current.full_name = new_name
            changed = True

    if not changed:
        return current

    db.add(current)
    db.commit()
    db.refresh(current)
    return current

@router.post("/me/change-password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    payload: PasswordChange,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> None:
    if not verify_pw(payload.old_password, current.password_hash):
        raise HTTPException(status_code=400, detail="Old password is incorrect")
    current.password_hash = hash_pw(payload.new_password)
    db.add(current)
    db.commit()
    return

@router.get("/", response_model=list[UserRead], dependencies=[Depends(require_teacher)])
def list_users(db: Annotated[Session, Depends(get_db)]) -> list[UserRead]:
    return db.query(User).order_by(User.id.asc()).all()

@router.get("/{user_id}", response_model=UserRead)
def get_user(
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    current: Annotated[User, Depends(get_current_user)],
) -> UserRead:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if current.role != Roles.teacher and current.id != user_id:
        raise HTTPException(status_code=403, detail="Not allowed")
    return user