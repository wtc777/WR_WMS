from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps.deps import get_current_active_user, get_db
from app.models.inbound import ASN, ASNLine
from app.models.item import Item
from app.models.warehouse import Location
from app.schemas.common import BaseResponse
from app.schemas.inbound import ASNCreate, ASNOut, ASNReceiveRequest, ASNUpdate
from app.services.inventory import adjust_inventory, get_or_create_inventory

router = APIRouter(prefix="/inbound", tags=["inbound"])


@router.get("/asn", response_model=BaseResponse, summary="List ASN headers")
def list_asn(
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, gt=0, le=200),
    status: str | None = Query(None),
    keyword: str | None = Query(None),
) -> BaseResponse:
    query = db.query(ASN)
    if status:
        query = query.filter(ASN.status == status)
    if keyword:
        like_keyword = f"%{keyword}%"
        query = query.filter(ASN.asn_no.ilike(like_keyword))
    total = query.count()
    asns = query.order_by(ASN.created_at.desc()).offset(skip).limit(limit).all()
    items = [ASNOut.from_orm(asn) for asn in asns]
    data = {"items": items, "total": total, "skip": skip, "limit": limit}
    return BaseResponse(data=data)


@router.post("/asn", response_model=BaseResponse, summary="Create ASN")
def create_asn(asn_in: ASNCreate, db: Session = Depends(get_db), _: None = Depends(get_current_active_user)) -> BaseResponse:
    if db.query(ASN).filter(ASN.asn_no == asn_in.asn_no).first():
        raise HTTPException(status_code=400, detail="ASN number already exists")
    asn = ASN(
        asn_no=asn_in.asn_no,
        warehouse_id=asn_in.warehouse_id,
        partner_id=asn_in.partner_id,
        expected_arrival_date=asn_in.expected_arrival_date,
        remarks=asn_in.remarks,
        status="draft",
    )
    db.add(asn)
    db.flush()
    for line_in in asn_in.lines:
        if not db.get(Item, line_in.item_id):
            raise HTTPException(status_code=400, detail=f"Item {line_in.item_id} not found")
        line = ASNLine(
            asn_id=asn.id,
            line_no=line_in.line_no,
            item_id=line_in.item_id,
            expected_qty=line_in.expected_qty,
            batch_no=line_in.batch_no,
            expiry_date=line_in.expiry_date,
            remarks=line_in.remarks,
        )
        db.add(line)
    db.commit()
    db.refresh(asn)
    return BaseResponse(data=ASNOut.from_orm(asn))


@router.get("/asn/{asn_id}", response_model=BaseResponse, summary="Get ASN detail")
def get_asn(asn_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_active_user)) -> BaseResponse:
    asn = db.get(ASN, asn_id)
    if not asn:
        raise HTTPException(status_code=404, detail="ASN not found")
    return BaseResponse(data=ASNOut.from_orm(asn))


@router.put("/asn/{asn_id}", response_model=BaseResponse, summary="Update ASN header")
def update_asn(
    asn_id: int,
    asn_in: ASNUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    asn = db.get(ASN, asn_id)
    if not asn:
        raise HTTPException(status_code=404, detail="ASN not found")
    if asn.status == "completed":
        raise HTTPException(status_code=400, detail="Completed ASN cannot be modified")
    update_data = asn_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(asn, field, value)
    db.add(asn)
    db.commit()
    db.refresh(asn)
    return BaseResponse(data=ASNOut.from_orm(asn))


@router.post("/asn/{asn_id}/receive", response_model=BaseResponse, summary="Receive ASN items")
def receive_asn(
    asn_id: int,
    request: ASNReceiveRequest,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    asn = db.get(ASN, asn_id)
    if not asn:
        raise HTTPException(status_code=404, detail="ASN not found")
    if asn.status not in {"draft", "receiving"}:
        raise HTTPException(status_code=400, detail="ASN is not open for receiving")
    line_map = {line.id: line for line in asn.lines}
    try:
        for receive_line in request.lines:
            line = line_map.get(receive_line.asn_line_id)
            if not line:
                raise HTTPException(status_code=400, detail=f"ASN line {receive_line.asn_line_id} not found")
            location = db.get(Location, receive_line.location_id)
            if not location or location.warehouse_id != asn.warehouse_id:
                raise HTTPException(status_code=400, detail="Invalid location for warehouse")
            remaining = Decimal(line.expected_qty or 0) - Decimal(line.received_qty or 0)
            if receive_line.quantity <= 0:
                raise HTTPException(status_code=400, detail="Quantity must be positive")
            if receive_line.quantity > remaining:
                raise HTTPException(status_code=400, detail="Quantity exceeds expected")
            batch_no = receive_line.batch_no or line.batch_no
            expiry_date = receive_line.expiry_date or line.expiry_date
            inventory = get_or_create_inventory(
                db,
                warehouse_id=asn.warehouse_id,
                location_id=receive_line.location_id,
                item_id=line.item_id,
                batch_no=batch_no,
                expiry_date=expiry_date,
            )
            adjust_inventory(
                db,
                inventory=inventory,
                quantity_delta=Decimal(receive_line.quantity),
                transaction_type="RECEIPT",
                document_type="ASN",
                document_id=asn.id,
                document_line_id=line.id,
                reference=asn.asn_no,
            )
            line.received_qty = Decimal(line.received_qty or 0) + Decimal(receive_line.quantity)
            line.batch_no = batch_no
            line.expiry_date = expiry_date
            db.add(line)
    except Exception:
        db.rollback()
        raise
    if all(Decimal(line.received_qty or 0) >= Decimal(line.expected_qty or 0) for line in asn.lines):
        asn.status = "completed"
    else:
        asn.status = "receiving"
    db.add(asn)
    db.commit()
    db.refresh(asn)
    return BaseResponse(data=ASNOut.from_orm(asn))
