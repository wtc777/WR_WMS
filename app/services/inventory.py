from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import Optional

from sqlalchemy.orm import Session

from app.models.inventory import Inventory, InventoryTransaction


def get_or_create_inventory(
    db: Session,
    *,
    warehouse_id: int,
    location_id: int,
    item_id: int,
    batch_no: Optional[str],
    expiry_date: Optional[date],
) -> Inventory:
    query = db.query(Inventory).filter(
        Inventory.warehouse_id == warehouse_id,
        Inventory.location_id == location_id,
        Inventory.item_id == item_id,
    )
    if batch_no is None:
        query = query.filter(Inventory.batch_no.is_(None))
    else:
        query = query.filter(Inventory.batch_no == batch_no)
    if expiry_date is None:
        query = query.filter(Inventory.expiry_date.is_(None))
    else:
        query = query.filter(Inventory.expiry_date == expiry_date)
    inventory = query.first()
    if not inventory:
        inventory = Inventory(
            warehouse_id=warehouse_id,
            location_id=location_id,
            item_id=item_id,
            batch_no=batch_no,
            expiry_date=expiry_date,
            quantity=Decimal("0"),
            locked_quantity=Decimal("0"),
        )
        db.add(inventory)
        db.flush()
    return inventory


def add_transaction(
    db: Session,
    *,
    inventory: Optional[Inventory],
    warehouse_id: int,
    location_id: int,
    item_id: int,
    batch_no: Optional[str],
    expiry_date: Optional[date],
    quantity_change: Decimal,
    transaction_type: str,
    document_type: Optional[str] = None,
    document_id: Optional[int] = None,
    document_line_id: Optional[int] = None,
    reference: Optional[str] = None,
) -> InventoryTransaction:
    transaction = InventoryTransaction(
        inventory_id=inventory.id if inventory else None,
        warehouse_id=warehouse_id,
        location_id=location_id,
        item_id=item_id,
        batch_no=batch_no,
        expiry_date=expiry_date,
        quantity_change=quantity_change,
        transaction_type=transaction_type,
        document_type=document_type,
        document_id=document_id,
        document_line_id=document_line_id,
        reference=reference,
    )
    db.add(transaction)
    return transaction


def adjust_inventory(
    db: Session,
    *,
    inventory: Inventory,
    quantity_delta: Decimal,
    transaction_type: str,
    document_type: Optional[str] = None,
    document_id: Optional[int] = None,
    document_line_id: Optional[int] = None,
    reference: Optional[str] = None,
) -> Inventory:
    inventory.quantity += quantity_delta
    add_transaction(
        db,
        inventory=inventory,
        warehouse_id=inventory.warehouse_id,
        location_id=inventory.location_id,
        item_id=inventory.item_id,
        batch_no=inventory.batch_no,
        expiry_date=inventory.expiry_date,
        quantity_change=quantity_delta,
        transaction_type=transaction_type,
        document_type=document_type,
        document_id=document_id,
        document_line_id=document_line_id,
        reference=reference,
    )
    db.add(inventory)
    return inventory


def lock_inventory(inventory: Inventory, quantity: Decimal) -> None:
    inventory.locked_quantity += quantity


def unlock_inventory(inventory: Inventory, quantity: Decimal) -> None:
    inventory.locked_quantity -= quantity
    if inventory.locked_quantity < Decimal("0"):
        inventory.locked_quantity = Decimal("0")
