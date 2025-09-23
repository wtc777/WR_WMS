from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps.deps import get_current_active_user, get_current_admin, get_db
from app.models.partner import Partner
from app.schemas.common import BaseResponse
from app.schemas.partner import PartnerCreate, PartnerOut, PartnerUpdate

router = APIRouter(prefix="/partners", tags=["partners"])


@router.get("", response_model=BaseResponse, summary="List partners")
def list_partners(
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, gt=0, le=200),
    keyword: str | None = Query(None),
    partner_type: str | None = Query(None),
) -> BaseResponse:
    query = db.query(Partner)
    if keyword:
        like_keyword = f"%{keyword}%"
        query = query.filter(Partner.code.ilike(like_keyword) | Partner.name.ilike(like_keyword))
    if partner_type:
        query = query.filter(Partner.partner_type == partner_type)
    total = query.count()
    partners = query.offset(skip).limit(limit).all()
    data = {
        "items": [PartnerOut.from_orm(partner) for partner in partners],
        "total": total,
        "skip": skip,
        "limit": limit,
    }
    return BaseResponse(data=data)


@router.post("", response_model=BaseResponse, summary="Create partner")
def create_partner(
    partner_in: PartnerCreate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_admin),
) -> BaseResponse:
    if db.query(Partner).filter(Partner.code == partner_in.code).first():
        raise HTTPException(status_code=400, detail="Partner code already exists")
    partner = Partner(**partner_in.dict())
    db.add(partner)
    db.commit()
    db.refresh(partner)
    return BaseResponse(data=PartnerOut.from_orm(partner))


@router.put("/{partner_id}", response_model=BaseResponse, summary="Update partner")
def update_partner(
    partner_id: int,
    partner_in: PartnerUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_admin),
) -> BaseResponse:
    partner = db.get(Partner, partner_id)
    if not partner:
        raise HTTPException(status_code=404, detail="Partner not found")
    update_data = partner_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(partner, field, value)
    db.add(partner)
    db.commit()
    db.refresh(partner)
    return BaseResponse(data=PartnerOut.from_orm(partner))


@router.delete("/{partner_id}", response_model=BaseResponse, summary="Delete partner")
def delete_partner(partner_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    partner = db.get(Partner, partner_id)
    if not partner:
        raise HTTPException(status_code=404, detail="Partner not found")
    db.delete(partner)
    db.commit()
    return BaseResponse(message="Partner deleted")
