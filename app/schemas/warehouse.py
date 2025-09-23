from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class ZoneBase(BaseModel):
    code: str
    name: str


class ZoneCreate(ZoneBase):
    pass


class ZoneUpdate(BaseModel):
    name: Optional[str] = None


class ZoneOut(ZoneBase):
    id: int
    warehouse_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class LocationBase(BaseModel):
    code: str
    name: str
    warehouse_id: int
    zone_id: Optional[int] = None
    location_type: str = "STORAGE"
    is_active: bool = True


class LocationCreate(LocationBase):
    warehouse_id: Optional[int] = None


class LocationUpdate(BaseModel):
    name: Optional[str] = None
    zone_id: Optional[int] = None
    location_type: Optional[str] = None
    is_active: Optional[bool] = None


class LocationOut(BaseModel):
    id: int
    code: str
    name: str
    warehouse_id: int
    zone_id: Optional[int]
    location_type: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        orm_mode = True


class WarehouseBase(BaseModel):
    code: str
    name: str
    address: Optional[str] = None
    contact: Optional[str] = None
    phone: Optional[str] = None


class WarehouseCreate(WarehouseBase):
    zones: Optional[List[ZoneCreate]] = None
    locations: Optional[List[LocationCreate]] = None


class WarehouseUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    contact: Optional[str] = None
    phone: Optional[str] = None


class WarehouseOut(WarehouseBase):
    id: int
    created_at: datetime
    updated_at: datetime
    zones: List[ZoneOut] = []
    locations: List[LocationOut] = []

    class Config:
        orm_mode = True
