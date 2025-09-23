from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps.deps import get_current_active_user, get_db
from app.models.inventory import Inventory
from app.models.outbound import OutboundAllocation, OutboundOrder, OutboundOrderLine
from app.schemas.common import BaseResponse
from app.schemas.outbound import (
    OutboundAllocationRequest,
    OutboundOrderCreate,
    OutboundOrderOut,
    OutboundOrderUpdate,
    OutboundPickRequest,
)
from app.services.inventory import adjust_inventory, lock_inventory, unlock_inventory

router = APIRouter(prefix="/outbound", tags=["outbound"])


@router.get("/orders", response_model=BaseResponse, summary="List outbound orders")
def list_orders(
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, gt=0, le=200),
    status: str | None = Query(None),
    keyword: str | None = Query(None),
) -> BaseResponse:
    query = db.query(OutboundOrder)
    if status:
        query = query.filter(OutboundOrder.status == status)
    if keyword:
        like_keyword = f"%{keyword}%"
        query = query.filter(OutboundOrder.order_no.ilike(like_keyword))
    total = query.count()
    orders = query.order_by(OutboundOrder.created_at.desc()).offset(skip).limit(limit).all()
    items = [OutboundOrderOut.from_orm(order) for order in orders]
    data = {"items": items, "total": total, "skip": skip, "limit": limit}
    return BaseResponse(data=data)


@router.post("/orders", response_model=BaseResponse, summary="Create outbound order")
def create_order(order_in: OutboundOrderCreate, db: Session = Depends(get_db), _: None = Depends(get_current_active_user)) -> BaseResponse:
    if db.query(OutboundOrder).filter(OutboundOrder.order_no == order_in.order_no).first():
        raise HTTPException(status_code=400, detail="Order number already exists")
    order = OutboundOrder(
        order_no=order_in.order_no,
        warehouse_id=order_in.warehouse_id,
        partner_id=order_in.partner_id,
        requested_ship_date=order_in.requested_ship_date,
        remarks=order_in.remarks,
        status="draft",
    )
    db.add(order)
    db.flush()
    for line_in in order_in.lines:
        line = OutboundOrderLine(
            order_id=order.id,
            line_no=line_in.line_no,
            item_id=line_in.item_id,
            quantity=line_in.quantity,
            batch_no=line_in.batch_no,
        )
        db.add(line)
    db.commit()
    db.refresh(order)
    return BaseResponse(data=OutboundOrderOut.from_orm(order))


@router.get("/orders/{order_id}", response_model=BaseResponse, summary="Get outbound order")
def get_order(order_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_active_user)) -> BaseResponse:
    order = db.get(OutboundOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return BaseResponse(data=OutboundOrderOut.from_orm(order))


@router.put("/orders/{order_id}", response_model=BaseResponse, summary="Update outbound order")
def update_order(
    order_id: int,
    order_in: OutboundOrderUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    order = db.get(OutboundOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status not in {"draft", "released"}:
        raise HTTPException(status_code=400, detail="Only draft orders can be updated")
    update_data = order_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(order, field, value)
    db.add(order)
    db.commit()
    db.refresh(order)
    return BaseResponse(data=OutboundOrderOut.from_orm(order))


@router.post("/orders/{order_id}/allocate", response_model=BaseResponse, summary="Allocate inventory for order")
def allocate_order(
    order_id: int,
    request: OutboundAllocationRequest | None = None,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    order = db.get(OutboundOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status not in {"draft", "released"}:
        raise HTTPException(status_code=400, detail="Order is not eligible for allocation")
    request_lines = {line.order_line_id: Decimal(line.quantity) for line in request.lines} if request and request.lines else None
    try:
        for line in order.lines:
            if request_lines is not None and line.id not in request_lines:
                continue
            if line.allocated_qty and Decimal(line.allocated_qty) > 0:
                raise HTTPException(status_code=400, detail="Order already allocated; deallocate before reallocating")
            target_qty = request_lines[line.id] if request_lines is not None else Decimal(line.quantity)
            remaining = Decimal(target_qty)
            inventories = (
                db.query(Inventory)
                .filter(Inventory.warehouse_id == order.warehouse_id, Inventory.item_id == line.item_id)
            )
            if line.batch_no:
                inventories = inventories.filter(Inventory.batch_no == line.batch_no)
            inventories = inventories.order_by(Inventory.expiry_date.is_(None), Inventory.expiry_date, Inventory.created_at)
            for inventory in inventories:
                available = Decimal(inventory.quantity or 0) - Decimal(inventory.locked_quantity or 0)
                if available <= 0:
                    continue
                qty = available if available < remaining else remaining
                lock_inventory(inventory, qty)
                allocation = OutboundAllocation(order_line_id=line.id, inventory_id=inventory.id, quantity=qty)
                db.add(allocation)
                remaining -= qty
                if remaining <= 0:
                    break
            if remaining > 0:
                raise HTTPException(status_code=400, detail=f"Insufficient inventory for line {line.line_no}")
            line.allocated_qty = Decimal(line.allocated_qty or 0) + Decimal(target_qty)
            db.add(line)
    except Exception:
        db.rollback()
        raise
    order.status = "allocated"
    db.add(order)
    db.commit()
    db.refresh(order)
    return BaseResponse(data=OutboundOrderOut.from_orm(order))


@router.post("/orders/{order_id}/pick", response_model=BaseResponse, summary="Pick allocated inventory")
def pick_order(
    order_id: int,
    request: OutboundPickRequest,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    order = db.get(OutboundOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status not in {"allocated", "picking"}:
        raise HTTPException(status_code=400, detail="Order is not allocated")
    request_lines = {line.order_line_id: Decimal(line.quantity) for line in request.lines}
    try:
        for line in order.lines:
            if line.id not in request_lines:
                continue
            pick_qty = request_lines[line.id]
            if pick_qty <= 0:
                raise HTTPException(status_code=400, detail="Pick quantity must be positive")
            remaining = pick_qty
            for allocation in list(line.allocations):
                if remaining <= 0:
                    break
                inventory = allocation.inventory
                consume_qty = Decimal(allocation.quantity)
                if consume_qty <= 0:
                    continue
                qty = consume_qty if consume_qty < remaining else remaining
                unlock_inventory(inventory, qty)
                adjust_inventory(
                    db,
                    inventory=inventory,
                    quantity_delta=-qty,
                    transaction_type="PICK",
                    document_type="ORDER",
                    document_id=order.id,
                    document_line_id=line.id,
                    reference=order.order_no,
                )
                allocation.quantity = Decimal(allocation.quantity) - qty
                if allocation.quantity <= 0:
                    db.delete(allocation)
                else:
                    db.add(allocation)
                remaining -= qty
            if remaining > 0:
                raise HTTPException(status_code=400, detail=f"Not enough allocated quantity for line {line.line_no}")
            line.picked_qty = Decimal(line.picked_qty or 0) + pick_qty
            line.allocated_qty = sum(Decimal(alloc.quantity) for alloc in line.allocations)
            db.add(line)
    except Exception:
        db.rollback()
        raise
    if all(Decimal(line.picked_qty or 0) >= Decimal(line.quantity or 0) for line in order.lines):
        order.status = "picked"
    else:
        order.status = "picking"
    db.add(order)
    db.commit()
    db.refresh(order)
    return BaseResponse(data=OutboundOrderOut.from_orm(order))


@router.post("/orders/{order_id}/ship", response_model=BaseResponse, summary="Confirm shipment")
def ship_order(order_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_active_user)) -> BaseResponse:
    order = db.get(OutboundOrder, order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if not all(Decimal(line.picked_qty or 0) >= Decimal(line.quantity or 0) for line in order.lines):
        raise HTTPException(status_code=400, detail="Order has unpicked lines")
    order.status = "shipped"
    order.shipped_at = datetime.utcnow()
    db.add(order)
    db.commit()
    db.refresh(order)
    return BaseResponse(data=OutboundOrderOut.from_orm(order))
