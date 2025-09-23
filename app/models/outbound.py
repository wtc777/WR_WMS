from datetime import datetime

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.base_class import Base


class OutboundOrder(Base):
    __tablename__ = "out_orders"
    __table_args__ = (UniqueConstraint("order_no", name="uq_order_no"),)

    id = Column(Integer, primary_key=True, index=True)
    order_no = Column(String(60), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("md_warehouses.id"), nullable=False)
    partner_id = Column(Integer, ForeignKey("md_partners.id"), nullable=False)
    status = Column(String(20), default="draft", nullable=False)
    requested_ship_date = Column(Date, nullable=True)
    shipped_at = Column(DateTime, nullable=True)
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    warehouse = relationship("Warehouse")
    partner = relationship("Partner")
    lines = relationship("OutboundOrderLine", back_populates="order", cascade="all, delete-orphan")


class OutboundOrderLine(Base):
    __tablename__ = "out_order_lines"
    __table_args__ = (
        UniqueConstraint("order_id", "line_no", name="uq_out_order_line"),
    )

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("out_orders.id"), nullable=False)
    line_no = Column(Integer, nullable=False)
    item_id = Column(Integer, ForeignKey("md_items.id"), nullable=False)
    quantity = Column(Numeric(18, 4), nullable=False)
    allocated_qty = Column(Numeric(18, 4), default=0, nullable=False)
    picked_qty = Column(Numeric(18, 4), default=0, nullable=False)
    batch_no = Column(String(60), nullable=True)

    order = relationship("OutboundOrder", back_populates="lines")
    item = relationship("Item")
    allocations = relationship(
        "OutboundAllocation",
        back_populates="order_line",
        cascade="all, delete-orphan",
    )
