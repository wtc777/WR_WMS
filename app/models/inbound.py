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


class ASN(Base):
    __tablename__ = "in_asn"
    __table_args__ = (UniqueConstraint("asn_no", name="uq_asn_no"),)

    id = Column(Integer, primary_key=True, index=True)
    asn_no = Column(String(60), nullable=False, index=True)
    warehouse_id = Column(Integer, ForeignKey("md_warehouses.id"), nullable=False)
    partner_id = Column(Integer, ForeignKey("md_partners.id"), nullable=False)
    expected_arrival_date = Column(Date, nullable=True)
    status = Column(String(20), default="draft", nullable=False)
    remarks = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    warehouse = relationship("Warehouse")
    partner = relationship("Partner")
    lines = relationship("ASNLine", back_populates="asn", cascade="all, delete-orphan")


class ASNLine(Base):
    __tablename__ = "in_asn_lines"
    __table_args__ = (
        UniqueConstraint("asn_id", "line_no", name="uq_asn_line"),
    )

    id = Column(Integer, primary_key=True, index=True)
    asn_id = Column(Integer, ForeignKey("in_asn.id"), nullable=False)
    line_no = Column(Integer, nullable=False)
    item_id = Column(Integer, ForeignKey("md_items.id"), nullable=False)
    expected_qty = Column(Numeric(18, 4), nullable=False)
    received_qty = Column(Numeric(18, 4), default=0, nullable=False)
    batch_no = Column(String(60), nullable=True)
    expiry_date = Column(Date, nullable=True)
    remarks = Column(Text, nullable=True)

    asn = relationship("ASN", back_populates="lines")
    item = relationship("Item")
