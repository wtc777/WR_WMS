from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Integer, Numeric, String

from app.db.base_class import Base


class Item(Base):
    __tablename__ = "md_items"

    id = Column(Integer, primary_key=True, index=True)
    item_code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    description = Column(String(255), nullable=True)
    uom_base = Column(String(30), nullable=False)
    enable_batch = Column(Boolean, default=False, nullable=False)
    enable_expiry = Column(Boolean, default=False, nullable=False)
    default_expiry_days = Column(Integer, nullable=True)
    weight = Column(Numeric(12, 3), nullable=True)
    volume = Column(Numeric(12, 3), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
