from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps.deps import get_current_active_user, get_current_admin, get_db
from app.models.item import Item
from app.schemas.common import BaseResponse
from app.schemas.item import ItemCreate, ItemOut, ItemUpdate

router = APIRouter(prefix="/items", tags=["items"])


@router.get("", response_model=BaseResponse, summary="List items")
def list_items(
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, gt=0, le=200),
    keyword: str | None = Query(None),
) -> BaseResponse:
    query = db.query(Item)
    if keyword:
        like_keyword = f"%{keyword}%"
        query = query.filter(Item.item_code.ilike(like_keyword) | Item.name.ilike(like_keyword))
    total = query.count()
    items = query.offset(skip).limit(limit).all()
    data = {"items": [ItemOut.from_orm(item) for item in items], "total": total, "skip": skip, "limit": limit}
    return BaseResponse(data=data)


@router.post("", response_model=BaseResponse, summary="Create item")
def create_item(item_in: ItemCreate, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    if db.query(Item).filter(Item.item_code == item_in.item_code).first():
        raise HTTPException(status_code=400, detail="Item code already exists")
    item = Item(**item_in.dict())
    db.add(item)
    db.commit()
    db.refresh(item)
    return BaseResponse(data=ItemOut.from_orm(item))


@router.get("/{item_id}", response_model=BaseResponse, summary="Get item detail")
def get_item(item_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_active_user)) -> BaseResponse:
    item = db.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return BaseResponse(data=ItemOut.from_orm(item))


@router.put("/{item_id}", response_model=BaseResponse, summary="Update item")
def update_item(
    item_id: int,
    item_in: ItemUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_admin),
) -> BaseResponse:
    item = db.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    update_data = item_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(item, field, value)
    db.add(item)
    db.commit()
    db.refresh(item)
    return BaseResponse(data=ItemOut.from_orm(item))


@router.delete("/{item_id}", response_model=BaseResponse, summary="Delete item")
def delete_item(item_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    item = db.get(Item, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    db.delete(item)
    db.commit()
    return BaseResponse(message="Item deleted")
