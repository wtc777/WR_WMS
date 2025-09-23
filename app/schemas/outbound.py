from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel


class OutboundLineBase(BaseModel):
    line_no: int
    item_id: int
    quantity: Decimal
    batch_no: Optional[str] = None


class OutboundLineCreate(OutboundLineBase):
    pass


class OutboundLineOut(OutboundLineBase):
    id: int
    allocated_qty: Decimal
    picked_qty: Decimal

    class Config:
        orm_mode = True


class OutboundOrderBase(BaseModel):
    order_no: str
    warehouse_id: int
    partner_id: int
    requested_ship_date: Optional[date] = None
    remarks: Optional[str] = None


class OutboundOrderCreate(OutboundOrderBase):
    lines: List[OutboundLineCreate]


class OutboundOrderUpdate(BaseModel):
    requested_ship_date: Optional[date] = None
    remarks: Optional[str] = None
    status: Optional[str] = None


class OutboundOrderOut(OutboundOrderBase):
    id: int
    status: str
    shipped_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    lines: List[OutboundLineOut]

    class Config:
        orm_mode = True


class OutboundAllocateLine(BaseModel):
    order_line_id: int
    quantity: Decimal


class OutboundAllocationRequest(BaseModel):
    lines: Optional[List[OutboundAllocateLine]] = None


class OutboundPickLine(BaseModel):
    order_line_id: int
    quantity: Decimal


class OutboundPickRequest(BaseModel):
    lines: List[OutboundPickLine]
