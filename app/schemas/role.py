from typing import Optional

from pydantic import BaseModel


class RoleBase(BaseModel):
    name: str
    description: Optional[str] = None


class RoleCreate(RoleBase):
    is_system: bool = False


class RoleUpdate(BaseModel):
    description: Optional[str] = None


class RoleOut(RoleBase):
    id: int
    is_system: bool

    class Config:
        orm_mode = True
