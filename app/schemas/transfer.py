from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel


class StockTransferLineBase(BaseModel):
    line_no: int
    item_id: int
    quantity: Decimal
    batch_no: Optional[str] = None
    expiry_date: Optional[date] = None


class StockTransferLineCreate(StockTransferLineBase):
    pass


class StockTransferLineOut(StockTransferLineBase):
    id: int

    class Config:
        orm_mode = True


class StockTransferBase(BaseModel):
    reference_no: str
    warehouse_id: int
    from_location_id: int
    to_location_id: int


class StockTransferCreate(StockTransferBase):
    lines: List[StockTransferLineCreate]


class StockTransferOut(StockTransferBase):
    id: int
    status: str
    created_at: datetime
    confirmed_at: Optional[datetime]
    lines: List[StockTransferLineOut]

    class Config:
        orm_mode = True


class StockTransferConfirmLine(BaseModel):
    transfer_line_id: int
    quantity: Decimal


class StockTransferConfirmRequest(BaseModel):
    lines: List[StockTransferConfirmLine]
