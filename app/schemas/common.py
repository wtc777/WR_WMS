from typing import Any, Dict, Optional

from pydantic import BaseModel


class Pagination(BaseModel):
    page: int
    size: int
    total: int


class BaseResponse(BaseModel):
    success: bool = True
    data: Optional[Any] = None
    message: str = "OK"
    meta: Optional[Dict[str, Any]] = None
