from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps.deps import get_current_active_user, get_db
from app.models.cycle_count import CycleCount, CycleCountLine
from app.models.inventory import Inventory, InventoryTransaction
from app.models.transfer import StockTransfer, StockTransferLine
from app.models.warehouse import Location
from app.schemas.common import BaseResponse
from app.schemas.count import CycleCountCreate, CycleCountOut, CycleCountSubmitRequest
from app.schemas.inventory import InventoryOut, InventoryTransactionOut
from app.schemas.transfer import (
    StockTransferConfirmRequest,
    StockTransferCreate,
    StockTransferOut,
)
from app.services.inventory import adjust_inventory, get_or_create_inventory

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.get("", response_model=BaseResponse, summary="Query inventory balances")
def query_inventory(
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
    warehouse_id: int | None = Query(None),
    location_id: int | None = Query(None),
    item_id: int | None = Query(None),
    batch_no: str | None = Query(None),
) -> BaseResponse:
    query = db.query(Inventory)
    if warehouse_id:
        query = query.filter(Inventory.warehouse_id == warehouse_id)
    if location_id:
        query = query.filter(Inventory.location_id == location_id)
    if item_id:
        query = query.filter(Inventory.item_id == item_id)
    if batch_no:
        query = query.filter(Inventory.batch_no == batch_no)
    total = query.count()
    records = query.order_by(Inventory.warehouse_id, Inventory.location_id).all()
    items = [InventoryOut.from_orm(record) for record in records]
    return BaseResponse(data={"items": items, "total": total})


@router.get("/transactions", response_model=BaseResponse, summary="List inventory transactions")
def list_transactions(
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
    warehouse_id: int | None = Query(None),
    item_id: int | None = Query(None),
    document_type: str | None = Query(None),
    limit: int = Query(100, gt=0, le=500),
) -> BaseResponse:
    query = db.query(InventoryTransaction).order_by(InventoryTransaction.created_at.desc())
    if warehouse_id:
        query = query.filter(InventoryTransaction.warehouse_id == warehouse_id)
    if item_id:
        query = query.filter(InventoryTransaction.item_id == item_id)
    if document_type:
        query = query.filter(InventoryTransaction.document_type == document_type)
    records = query.limit(limit).all()
    return BaseResponse(data=[InventoryTransactionOut.from_orm(record) for record in records])




@router.get("/transfers", response_model=BaseResponse, summary="List stock transfers")
def list_transfers(
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
    status: str | None = Query(None),
) -> BaseResponse:
    query = db.query(StockTransfer).order_by(StockTransfer.created_at.desc())
    if status:
        query = query.filter(StockTransfer.status == status)
    transfers = query.all()
    return BaseResponse(data=[StockTransferOut.from_orm(transfer) for transfer in transfers])

@router.post("/transfers", response_model=BaseResponse, summary="Create stock transfer request")
def create_transfer(
    payload: StockTransferCreate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    if db.query(StockTransfer).filter(StockTransfer.reference_no == payload.reference_no).first():
        raise HTTPException(status_code=400, detail="Transfer reference already exists")
    from_location = db.get(Location, payload.from_location_id)
    to_location = db.get(Location, payload.to_location_id)
    if not from_location or not to_location:
        raise HTTPException(status_code=400, detail="Invalid locations for transfer")
    if from_location.warehouse_id != to_location.warehouse_id or from_location.warehouse_id != payload.warehouse_id:
        raise HTTPException(status_code=400, detail="Locations must belong to warehouse")
    transfer = StockTransfer(
        reference_no=payload.reference_no,
        warehouse_id=payload.warehouse_id,
        from_location_id=payload.from_location_id,
        to_location_id=payload.to_location_id,
        status="draft",
    )
    db.add(transfer)
    db.flush()
    for line_in in payload.lines:
        line = StockTransferLine(
            transfer_id=transfer.id,
            line_no=line_in.line_no,
            item_id=line_in.item_id,
            batch_no=line_in.batch_no,
            expiry_date=line_in.expiry_date,
            quantity=line_in.quantity,
        )
        db.add(line)
    db.commit()
    db.refresh(transfer)
    return BaseResponse(data=StockTransferOut.from_orm(transfer))


@router.post("/transfers/{transfer_id}/confirm", response_model=BaseResponse, summary="Confirm stock transfer")
def confirm_transfer(
    transfer_id: int,
    payload: StockTransferConfirmRequest,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    transfer = db.get(StockTransfer, transfer_id)
    if not transfer:
        raise HTTPException(status_code=404, detail="Transfer not found")
    if transfer.status == "completed":
        raise HTTPException(status_code=400, detail="Transfer already completed")
    line_map = {line.id: line for line in transfer.lines}
    try:
        for confirm_line in payload.lines:
            line = line_map.get(confirm_line.transfer_line_id)
            if not line:
                raise HTTPException(status_code=400, detail=f"Transfer line {confirm_line.transfer_line_id} not found")
            qty = Decimal(confirm_line.quantity)
            if qty <= 0:
                raise HTTPException(status_code=400, detail="Quantity must be positive")
            if qty > Decimal(line.quantity):
                raise HTTPException(status_code=400, detail="Quantity exceeds planned amount")
            from_inventory = (
                db.query(Inventory)
                .filter(
                    Inventory.warehouse_id == transfer.warehouse_id,
                    Inventory.location_id == transfer.from_location_id,
                    Inventory.item_id == line.item_id,
                )
            )
            if line.batch_no:
                from_inventory = from_inventory.filter(Inventory.batch_no == line.batch_no)
            else:
                from_inventory = from_inventory.filter(Inventory.batch_no.is_(None))
            if line.expiry_date:
                from_inventory = from_inventory.filter(Inventory.expiry_date == line.expiry_date)
            else:
                from_inventory = from_inventory.filter(Inventory.expiry_date.is_(None))
            source = from_inventory.first()
            if not source or Decimal(source.quantity or 0) < qty:
                raise HTTPException(status_code=400, detail="Insufficient quantity at source location")
            adjust_inventory(
                db,
                inventory=source,
                quantity_delta=-qty,
                transaction_type="TRANSFER_OUT",
                document_type="TRANSFER",
                document_id=transfer.id,
                document_line_id=line.id,
                reference=transfer.reference_no,
            )
            dest = get_or_create_inventory(
                db,
                warehouse_id=transfer.warehouse_id,
                location_id=transfer.to_location_id,
                item_id=line.item_id,
                batch_no=line.batch_no,
                expiry_date=line.expiry_date,
            )
            adjust_inventory(
                db,
                inventory=dest,
                quantity_delta=qty,
                transaction_type="TRANSFER_IN",
                document_type="TRANSFER",
                document_id=transfer.id,
                document_line_id=line.id,
                reference=transfer.reference_no,
            )
    except Exception:
        db.rollback()
        raise
    transfer.status = "completed"
    transfer.confirmed_at = datetime.utcnow()
    db.add(transfer)
    db.commit()
    db.refresh(transfer)
    return BaseResponse(data=StockTransferOut.from_orm(transfer))


@router.get("/cycle-counts", response_model=BaseResponse, summary="List cycle counts")
def list_cycle_counts(
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
    status: str | None = Query(None),
) -> BaseResponse:
    query = db.query(CycleCount).order_by(CycleCount.created_at.desc())
    if status:
        query = query.filter(CycleCount.status == status)
    counts = query.all()
    return BaseResponse(data=[CycleCountOut.from_orm(count) for count in counts])

@router.post("/cycle-counts", response_model=BaseResponse, summary="Create cycle count task")
def create_cycle_count(
    payload: CycleCountCreate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    if db.query(CycleCount).filter(CycleCount.count_no == payload.count_no).first():
        raise HTTPException(status_code=400, detail="Count number already exists")
    count = CycleCount(
        count_no=payload.count_no,
        warehouse_id=payload.warehouse_id,
        scheduled_date=payload.scheduled_date,
        status="draft",
    )
    db.add(count)
    db.flush()
    for idx, line_in in enumerate(payload.lines, start=1):
        location = db.get(Location, line_in.location_id)
        if not location or location.warehouse_id != payload.warehouse_id:
            raise HTTPException(status_code=400, detail=f"Invalid location for line {idx}")
        line = CycleCountLine(
            count_id=count.id,
            location_id=line_in.location_id,
            item_id=line_in.item_id,
            batch_no=line_in.batch_no,
            system_qty=line_in.system_qty,
        )
        db.add(line)
    db.commit()
    db.refresh(count)
    return BaseResponse(data=CycleCountOut.from_orm(count))


@router.post("/cycle-counts/{count_id}/submit", response_model=BaseResponse, summary="Submit cycle count result")
def submit_cycle_count(
    count_id: int,
    payload: CycleCountSubmitRequest,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    count = db.get(CycleCount, count_id)
    if not count:
        raise HTTPException(status_code=404, detail="Cycle count not found")
    if count.status == "completed":
        raise HTTPException(status_code=400, detail="Cycle count already completed")
    line_map = {line.id: line for line in count.lines}
    try:
        for submit_line in payload.lines:
            line = line_map.get(submit_line.line_id)
            if not line:
                raise HTTPException(status_code=400, detail=f"Count line {submit_line.line_id} not found")
            counted_qty = Decimal(submit_line.counted_qty)
            line.counted_qty = counted_qty
            difference = counted_qty - Decimal(line.system_qty)
            line.difference_qty = difference
            line.status = "counted"
            if payload.adjust_inventory:
                inventory = get_or_create_inventory(
                    db,
                    warehouse_id=count.warehouse_id,
                    location_id=line.location_id,
                    item_id=line.item_id,
                    batch_no=line.batch_no,
                    expiry_date=None,
                )
                adjust_inventory(
                    db,
                    inventory=inventory,
                    quantity_delta=difference,
                    transaction_type="CYCLE_COUNT",
                    document_type="CYCLE_COUNT",
                    document_id=count.id,
                    document_line_id=line.id,
                    reference=count.count_no,
                )
            db.add(line)
    except Exception:
        db.rollback()
        raise
    count.status = "completed"
    count.completed_at = datetime.utcnow()
    db.add(count)
    db.commit()
    db.refresh(count)
    return BaseResponse(data=CycleCountOut.from_orm(count))
