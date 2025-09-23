from datetime import datetime

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db.base_class import Base


class StockTransfer(Base):
    __tablename__ = "wm_transfer"
    __table_args__ = (UniqueConstraint("reference_no", name="uq_transfer_ref"),)

    id = Column(Integer, primary_key=True, index=True)
    reference_no = Column(String(60), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("md_warehouses.id"), nullable=False)
    from_location_id = Column(Integer, ForeignKey("md_locations.id"), nullable=False)
    to_location_id = Column(Integer, ForeignKey("md_locations.id"), nullable=False)
    status = Column(String(20), default="draft", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    confirmed_at = Column(DateTime, nullable=True)

    warehouse = relationship("Warehouse")
    from_location = relationship("Location", foreign_keys=[from_location_id])
    to_location = relationship("Location", foreign_keys=[to_location_id])
    lines = relationship("StockTransferLine", back_populates="transfer", cascade="all, delete-orphan")


class StockTransferLine(Base):
    __tablename__ = "wm_transfer_lines"

    id = Column(Integer, primary_key=True, index=True)
    transfer_id = Column(Integer, ForeignKey("wm_transfer.id"), nullable=False)
    line_no = Column(Integer, nullable=False)
    item_id = Column(Integer, ForeignKey("md_items.id"), nullable=False)
    batch_no = Column(String(60), nullable=True)
    quantity = Column(Numeric(18, 4), nullable=False)
    expiry_date = Column(Date, nullable=True)

    transfer = relationship("StockTransfer", back_populates="lines")
    item = relationship("Item")
