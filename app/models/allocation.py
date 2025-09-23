from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, Numeric
from sqlalchemy.orm import relationship

from app.db.base_class import Base


class OutboundAllocation(Base):
    __tablename__ = "out_allocations"

    id = Column(Integer, primary_key=True, index=True)
    order_line_id = Column(Integer, ForeignKey("out_order_lines.id", ondelete="CASCADE"), nullable=False)
    inventory_id = Column(Integer, ForeignKey("inv_inventory.id", ondelete="CASCADE"), nullable=False)
    quantity = Column(Numeric(18, 4), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    order_line = relationship("OutboundOrderLine", back_populates="allocations")
    inventory = relationship("Inventory")
