from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db.base_class import Base


class Warehouse(Base):
    __tablename__ = "md_warehouses"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), unique=True, nullable=False, index=True)
    name = Column(String(120), nullable=False)
    address = Column(String(255), nullable=True)
    contact = Column(String(120), nullable=True)
    phone = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    zones = relationship("WarehouseZone", back_populates="warehouse", cascade="all, delete-orphan")
    locations = relationship("Location", back_populates="warehouse", cascade="all, delete-orphan")


class WarehouseZone(Base):
    __tablename__ = "md_zones"
    __table_args__ = (UniqueConstraint("warehouse_id", "code", name="uq_zone_code_warehouse"),)

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(50), nullable=False)
    name = Column(String(120), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("md_warehouses.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    warehouse = relationship("Warehouse", back_populates="zones")
    locations = relationship("Location", back_populates="zone")


class Location(Base):
    __tablename__ = "md_locations"
    __table_args__ = (UniqueConstraint("warehouse_id", "code", name="uq_location_code_warehouse"),)

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(100), nullable=False)
    name = Column(String(120), nullable=False)
    warehouse_id = Column(Integer, ForeignKey("md_warehouses.id"), nullable=False)
    zone_id = Column(Integer, ForeignKey("md_zones.id"), nullable=True)
    location_type = Column(String(30), default="STORAGE", nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    warehouse = relationship("Warehouse", back_populates="locations")
    zone = relationship("WarehouseZone", back_populates="locations")
