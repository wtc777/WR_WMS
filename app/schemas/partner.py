from datetime import datetime
from typing import Optional

from pydantic import BaseModel


class PartnerBase(BaseModel):
    code: str
    name: str
    partner_type: str
    contact: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class PartnerCreate(PartnerBase):
    pass


class PartnerUpdate(BaseModel):
    name: Optional[str] = None
    partner_type: Optional[str] = None
    contact: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None


class PartnerOut(PartnerBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True
