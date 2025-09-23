from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel


class ItemBase(BaseModel):
    item_code: str
    name: str
    description: Optional[str] = None
    uom_base: str
    enable_batch: bool = False
    enable_expiry: bool = False
    default_expiry_days: Optional[int] = None
    weight: Optional[Decimal] = None
    volume: Optional[Decimal] = None


class ItemCreate(ItemBase):
    pass


class ItemUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    uom_base: Optional[str] = None
    enable_batch: Optional[bool] = None
    enable_expiry: Optional[bool] = None
    default_expiry_days: Optional[int] = None
    weight: Optional[Decimal] = None
    volume: Optional[Decimal] = None


class ItemOut(ItemBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True
