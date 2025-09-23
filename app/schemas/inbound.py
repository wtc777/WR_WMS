from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel


class ASNLineBase(BaseModel):
    line_no: int
    item_id: int
    expected_qty: Decimal
    batch_no: Optional[str] = None
    expiry_date: Optional[date] = None
    remarks: Optional[str] = None


class ASNLineCreate(ASNLineBase):
    pass


class ASNLineOut(ASNLineBase):
    id: int
    received_qty: Decimal

    class Config:
        orm_mode = True


class ASNBase(BaseModel):
    asn_no: str
    warehouse_id: int
    partner_id: int
    expected_arrival_date: Optional[date] = None
    remarks: Optional[str] = None


class ASNCreate(ASNBase):
    lines: List[ASNLineCreate]


class ASNUpdate(BaseModel):
    expected_arrival_date: Optional[date] = None
    remarks: Optional[str] = None
    status: Optional[str] = None


class ASNOut(ASNBase):
    id: int
    status: str
    created_at: datetime
    updated_at: datetime
    lines: List[ASNLineOut]

    class Config:
        orm_mode = True


class ASNReceiveLine(BaseModel):
    asn_line_id: int
    location_id: int
    quantity: Decimal
    batch_no: Optional[str] = None
    expiry_date: Optional[date] = None


class ASNReceiveRequest(BaseModel):
    lines: List[ASNReceiveLine]
