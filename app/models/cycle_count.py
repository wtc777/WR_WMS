from datetime import datetime

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import relationship

from app.db.base_class import Base


class CycleCount(Base):
    __tablename__ = "cc_counts"

    id = Column(Integer, primary_key=True, index=True)
    count_no = Column(String(60), unique=True, nullable=False)
    warehouse_id = Column(Integer, ForeignKey("md_warehouses.id"), nullable=False)
    status = Column(String(20), default="draft", nullable=False)
    scheduled_date = Column(Date, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    warehouse = relationship("Warehouse")
    lines = relationship("CycleCountLine", back_populates="count", cascade="all, delete-orphan")


class CycleCountLine(Base):
    __tablename__ = "cc_count_lines"

    id = Column(Integer, primary_key=True, index=True)
    count_id = Column(Integer, ForeignKey("cc_counts.id"), nullable=False)
    location_id = Column(Integer, ForeignKey("md_locations.id"), nullable=False)
    item_id = Column(Integer, ForeignKey("md_items.id"), nullable=False)
    batch_no = Column(String(60), nullable=True)
    system_qty = Column(Numeric(18, 4), nullable=False)
    counted_qty = Column(Numeric(18, 4), nullable=True)
    difference_qty = Column(Numeric(18, 4), nullable=True)
    status = Column(String(20), default="pending", nullable=False)

    count = relationship("CycleCount", back_populates="lines")
    location = relationship("Location")
    item = relationship("Item")
