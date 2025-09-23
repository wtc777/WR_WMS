from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


class InventoryQuery(BaseModel):
    warehouse_id: Optional[int] = None
    location_id: Optional[int] = None
    item_id: Optional[int] = None
    batch_no: Optional[str] = None
    expiry_from: Optional[date] = None
    expiry_to: Optional[date] = None


class InventoryOut(BaseModel):
    id: int
    warehouse_id: int
    location_id: int
    item_id: int
    batch_no: Optional[str]
    expiry_date: Optional[date]
    quantity: Decimal
    locked_quantity: Decimal
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class InventoryTransactionOut(BaseModel):
    id: int
    inventory_id: Optional[int]
    warehouse_id: int
    location_id: int
    item_id: int
    batch_no: Optional[str]
    expiry_date: Optional[date]
    quantity_change: Decimal
    transaction_type: str
    document_type: Optional[str]
    document_id: Optional[int]
    document_line_id: Optional[int]
    reference: Optional[str]
    created_at: datetime

    class Config:
        orm_mode = True
