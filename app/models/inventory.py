from datetime import datetime

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.base_class import Base


class Inventory(Base):
    __tablename__ = "inv_inventory"
    __table_args__ = (
        UniqueConstraint(
            "warehouse_id",
            "location_id",
            "item_id",
            "batch_no",
            "expiry_date",
            name="uq_inventory_unique_key",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    warehouse_id = Column(Integer, ForeignKey("md_warehouses.id"), nullable=False)
    location_id = Column(Integer, ForeignKey("md_locations.id"), nullable=False)
    item_id = Column(Integer, ForeignKey("md_items.id"), nullable=False)
    batch_no = Column(String(60), nullable=True)
    expiry_date = Column(Date, nullable=True)
    quantity = Column(Numeric(18, 4), default=0, nullable=False)
    locked_quantity = Column(Numeric(18, 4), default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    warehouse = relationship("Warehouse")
    location = relationship("Location")
    item = relationship("Item")
    transactions = relationship("InventoryTransaction", back_populates="inventory")


class InventoryTransaction(Base):
    __tablename__ = "inv_transactions"

    id = Column(Integer, primary_key=True, index=True)
    inventory_id = Column(Integer, ForeignKey("inv_inventory.id"), nullable=True)
    warehouse_id = Column(Integer, ForeignKey("md_warehouses.id"), nullable=False)
    location_id = Column(Integer, ForeignKey("md_locations.id"), nullable=False)
    item_id = Column(Integer, ForeignKey("md_items.id"), nullable=False)
    batch_no = Column(String(60), nullable=True)
    expiry_date = Column(Date, nullable=True)
    quantity_change = Column(Numeric(18, 4), nullable=False)
    transaction_type = Column(String(30), nullable=False)
    document_type = Column(String(30), nullable=True)
    document_id = Column(Integer, nullable=True)
    document_line_id = Column(Integer, nullable=True)
    reference = Column(String(120), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    inventory = relationship("Inventory", back_populates="transactions")
