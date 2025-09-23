from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps.deps import get_current_admin, get_current_active_user, get_db
from app.models.role import Role
from app.schemas.common import BaseResponse
from app.schemas.role import RoleCreate, RoleOut, RoleUpdate

router = APIRouter(prefix="/roles", tags=["roles"])


@router.get("", response_model=BaseResponse, summary="List roles")
def list_roles(
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, gt=0, le=200),
) -> BaseResponse:
    query = db.query(Role).offset(skip).limit(limit)
    roles = query.all()
    total = db.query(Role).count()
    data = {"items": [RoleOut.from_orm(role) for role in roles], "total": total, "skip": skip, "limit": limit}
    return BaseResponse(data=data)


@router.post("", response_model=BaseResponse, summary="Create role")
def create_role(role_in: RoleCreate, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    if db.query(Role).filter(Role.name == role_in.name).first():
        raise HTTPException(status_code=400, detail="Role already exists")
    role = Role(name=role_in.name, description=role_in.description, is_system=role_in.is_system)
    db.add(role)
    db.commit()
    db.refresh(role)
    return BaseResponse(data=RoleOut.from_orm(role))


@router.put("/{role_id}", response_model=BaseResponse, summary="Update role")
def update_role(
    role_id: int,
    role_in: RoleUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_admin),
) -> BaseResponse:
    role = db.get(Role, role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    if role_in.description is not None:
        role.description = role_in.description
    db.add(role)
    db.commit()
    db.refresh(role)
    return BaseResponse(data=RoleOut.from_orm(role))


@router.delete("/{role_id}", response_model=BaseResponse, summary="Delete role")
def delete_role(role_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    role = db.get(Role, role_id)
    if not role:
        raise HTTPException(status_code=404, detail="Role not found")
    if role.is_system:
        raise HTTPException(status_code=400, detail="System role cannot be deleted")
    db.delete(role)
    db.commit()
    return BaseResponse(message="Role deleted")
