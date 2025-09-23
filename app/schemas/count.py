from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel


class CycleCountLineBase(BaseModel):
    location_id: int
    item_id: int
    system_qty: Decimal
    batch_no: Optional[str] = None


class CycleCountLineCreate(CycleCountLineBase):
    pass


class CycleCountLineOut(CycleCountLineBase):
    id: int
    counted_qty: Optional[Decimal]
    difference_qty: Optional[Decimal]
    status: str

    class Config:
        orm_mode = True


class CycleCountBase(BaseModel):
    count_no: str
    warehouse_id: int
    scheduled_date: Optional[date] = None


class CycleCountCreate(CycleCountBase):
    lines: List[CycleCountLineCreate]


class CycleCountOut(CycleCountBase):
    id: int
    status: str
    completed_at: Optional[datetime]
    created_at: datetime
    lines: List[CycleCountLineOut]

    class Config:
        orm_mode = True


class CycleCountSubmitLine(BaseModel):
    line_id: int
    counted_qty: Decimal


class CycleCountSubmitRequest(BaseModel):
    lines: List[CycleCountSubmitLine]
    adjust_inventory: bool = True
