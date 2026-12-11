from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import log_action
from ..database import get_db
from ..deps import get_current_user, require_roles
from ..models import ROLES, User
from ..password_utils import validate_password_strength
from ..schemas import UserCreate, UserOut, UserUpdate
from ..security import hash_password

router = APIRouter(prefix="/api/users", tags=["users"])


@router.get("", response_model=list[UserOut])
def list_users(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return db.scalars(select(User).order_by(User.name)).all()


@router.post("", response_model=UserOut, status_code=201)
def create_user(
    body: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    if body.role not in ROLES:
        raise HTTPException(status_code=422, detail="Rol invalid")
    if db.scalar(select(User).where(User.email == body.email.lower())):
        raise HTTPException(status_code=409, detail="Emailul există deja")
    
    # Validare complexitate parolă
    is_valid, msg = validate_password_strength(body.password)
    if not is_valid:
        raise HTTPException(status_code=422, detail=msg)
    
    user = User(
        email=body.email.lower(),
        name=body.name,
        role=body.role,
        password_hash=hash_password(body.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    log_action(
        db,
        user_id=admin.id,
        action="create_user",
        resource_type="user",
        resource_id=user.id,
        details={"email": user.email, "role": user.role},
    )
    
    return user


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: int,
    body: UserUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Utilizator inexistent")
    if body.role is not None:
        if body.role not in ROLES:
            raise HTTPException(status_code=422, detail="Rol invalid")
        user.role = body.role
    if body.name is not None:
        user.name = body.name
    if body.password:
        # Validare complexitate parolă
        is_valid, msg = validate_password_strength(body.password)
        if not is_valid:
            raise HTTPException(status_code=422, detail=msg)
        user.password_hash = hash_password(body.password)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=204)
def delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
):
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="Utilizator inexistent")
    if user.id == admin.id:
        raise HTTPException(status_code=400, detail="Nu îți poți șterge propriul cont")
    
    log_action(
        db,
        user_id=admin.id,
        action="delete_user",
        resource_type="user",
        resource_id=user.id,
        details={"email": user.email},
    )
    
    db.delete(user)
    db.commit()
