from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps.deps import get_current_admin, get_current_active_user, get_db
from app.core.security import get_password_hash
from app.models.role import Role
from app.models.user import User
from app.schemas.common import BaseResponse
from app.schemas.user import UserCreate, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


@router.get("", response_model=BaseResponse, summary="List users")
def list_users(
    db: Session = Depends(get_db),
    _: None = Depends(get_current_admin),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, gt=0, le=200),
) -> BaseResponse:
    query = db.query(User).offset(skip).limit(limit)
    users = query.all()
    total = db.query(User).count()
    data = {"items": [UserOut.from_orm(user) for user in users], "total": total, "skip": skip, "limit": limit}
    return BaseResponse(data=data)


@router.post("", response_model=BaseResponse, summary="Create user")
def create_user(user_in: UserCreate, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    if db.query(User).filter(User.username == user_in.username).first():
        raise HTTPException(status_code=400, detail="Username already exists")
    if user_in.email and db.query(User).filter(User.email == user_in.email).first():
        raise HTTPException(status_code=400, detail="Email already exists")
    role = db.get(Role, user_in.role_id)
    if not role:
        raise HTTPException(status_code=400, detail="Role not found")
    user = User(
        username=user_in.username,
        full_name=user_in.full_name,
        email=user_in.email,
        role_id=user_in.role_id,
        is_active=user_in.is_active,
        hashed_password=get_password_hash(user_in.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return BaseResponse(data=UserOut.from_orm(user))


@router.get("/{user_id}", response_model=BaseResponse, summary="Get user detail")
def get_user(user_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return BaseResponse(data=UserOut.from_orm(user))


@router.put("/{user_id}", response_model=BaseResponse, summary="Update user")
def update_user(
    user_id: int,
    user_in: UserUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_admin),
) -> BaseResponse:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if user_in.email and user_in.email != user.email:
        if db.query(User).filter(User.email == user_in.email).first():
            raise HTTPException(status_code=400, detail="Email already exists")
        user.email = user_in.email
    if user_in.full_name is not None:
        user.full_name = user_in.full_name
    if user_in.role_id is not None:
        role = db.get(Role, user_in.role_id)
        if not role:
            raise HTTPException(status_code=400, detail="Role not found")
        user.role_id = user_in.role_id
    if user_in.is_active is not None:
        user.is_active = user_in.is_active
    if user_in.password:
        user.hashed_password = get_password_hash(user_in.password)
    db.add(user)
    db.commit()
    db.refresh(user)
    return BaseResponse(data=UserOut.from_orm(user))


@router.delete("/{user_id}", response_model=BaseResponse, summary="Delete user")
def delete_user(user_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    db.delete(user)
    db.commit()
    return BaseResponse(message="User deleted")
