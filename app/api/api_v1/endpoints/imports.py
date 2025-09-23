from datetime import datetime
from decimal import Decimal
from typing import Dict, List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from openpyxl import load_workbook
from sqlalchemy.orm import Session

from app.api.deps.deps import get_current_active_user, get_db
from app.models.inbound import ASN, ASNLine
from app.models.item import Item
from app.models.outbound import OutboundOrder, OutboundOrderLine
from app.models.partner import Partner
from app.models.warehouse import Warehouse
from app.schemas.common import BaseResponse

router = APIRouter(prefix="/import", tags=["import"])


def _read_excel(file: UploadFile) -> List[List]:
    try:
        workbook = load_workbook(file.file, read_only=True, data_only=True)
    except Exception as exc:  # pragma: no cover - parsing error
        raise HTTPException(status_code=400, detail="Invalid Excel file") from exc
    sheet = workbook.active
    rows = []
    for row in sheet.iter_rows(min_row=2, values_only=True):
        if all(cell is None for cell in row):
            continue
        rows.append(list(row))
    workbook.close()
    return rows


@router.post("/items", response_model=BaseResponse, summary="Import items from Excel")
def import_items(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    rows = _read_excel(file)
    created = 0
    updated = 0
    for row in rows:
        item_code = str(row[0]).strip() if row[0] else None
        if not item_code:
            continue
        data = {
            "name": row[1] or item_code,
            "uom_base": row[2] or "EA",
            "enable_batch": bool(int(row[3])) if row[3] is not None else False,
            "enable_expiry": bool(int(row[4])) if row[4] is not None else False,
            "default_expiry_days": int(row[5]) if row[5] is not None else None,
            "description": row[6] if len(row) > 6 else None,
        }
        item = db.query(Item).filter(Item.item_code == item_code).first()
        if item:
            for key, value in data.items():
                setattr(item, key, value)
            updated += 1
        else:
            item = Item(item_code=item_code, **data)
            db.add(item)
            created += 1
    db.commit()
    return BaseResponse(data={"created": created, "updated": updated})


@router.post("/in/asn", response_model=BaseResponse, summary="Import ASN from Excel")
def import_asn(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    rows = _read_excel(file)
    grouped: Dict[str, List[List]] = {}
    for row in rows:
        asn_no = str(row[0]).strip() if row[0] else None
        if not asn_no:
            continue
        grouped.setdefault(asn_no, []).append(row)
    created = 0
    try:
        for asn_no, lines in grouped.items():
            if db.query(ASN).filter(ASN.asn_no == asn_no).first():
                continue
            warehouse_code = str(lines[0][1]).strip() if len(lines[0]) > 1 and lines[0][1] else None
            partner_code = str(lines[0][2]).strip() if len(lines[0]) > 2 and lines[0][2] else None
            warehouse = db.query(Warehouse).filter(Warehouse.code == warehouse_code).first()
            partner = db.query(Partner).filter(Partner.code == partner_code).first()
            if not warehouse or not partner:
                raise HTTPException(status_code=400, detail=f"Invalid warehouse or partner for ASN {asn_no}")
            asn = ASN(
                asn_no=asn_no,
                warehouse_id=warehouse.id,
                partner_id=partner.id,
                status="draft",
            )
            db.add(asn)
            db.flush()
            for row in lines:
                line_no = int(row[3]) if len(row) > 3 and row[3] is not None else len(asn.lines) + 1
                item_code = str(row[4]).strip() if len(row) > 4 and row[4] else None
                item = db.query(Item).filter(Item.item_code == item_code).first()
                if not item:
                    raise HTTPException(status_code=400, detail=f"Item {item_code} not found for ASN {asn_no}")
                qty = Decimal(row[5]) if len(row) > 5 and row[5] is not None else Decimal("0")
                batch_no = str(row[6]).strip() if len(row) > 6 and row[6] else None
                expiry_raw = row[7] if len(row) > 7 else None
                expiry_date = None
                if isinstance(expiry_raw, datetime):
                    expiry_date = expiry_raw.date()
                elif isinstance(expiry_raw, str) and expiry_raw:
                    try:
                        expiry_date = datetime.fromisoformat(expiry_raw).date()
                    except ValueError as exc:
                        raise HTTPException(status_code=400, detail="Invalid expiry date format") from exc
                asn_line = ASNLine(
                    asn_id=asn.id,
                    line_no=line_no,
                    item_id=item.id,
                    expected_qty=qty,
                    batch_no=batch_no,
                    expiry_date=expiry_date,
                )
                db.add(asn_line)
            created += 1
    except Exception:
        db.rollback()
        raise
    else:
        db.commit()
    return BaseResponse(data={"created": created})


@router.post("/out/order", response_model=BaseResponse, summary="Import outbound orders from Excel")
def import_outbound_orders(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    rows = _read_excel(file)
    grouped: Dict[str, List[List]] = {}
    for row in rows:
        order_no = str(row[0]).strip() if row[0] else None
        if not order_no:
            continue
        grouped.setdefault(order_no, []).append(row)
    created = 0
    try:
        for order_no, lines in grouped.items():
            if db.query(OutboundOrder).filter(OutboundOrder.order_no == order_no).first():
                continue
            warehouse_code = str(lines[0][1]).strip() if len(lines[0]) > 1 and lines[0][1] else None
            partner_code = str(lines[0][2]).strip() if len(lines[0]) > 2 and lines[0][2] else None
            warehouse = db.query(Warehouse).filter(Warehouse.code == warehouse_code).first()
            partner = db.query(Partner).filter(Partner.code == partner_code).first()
            if not warehouse or not partner:
                raise HTTPException(status_code=400, detail=f"Invalid warehouse or partner for order {order_no}")
            order = OutboundOrder(
                order_no=order_no,
                warehouse_id=warehouse.id,
                partner_id=partner.id,
                status="draft",
            )
            db.add(order)
            db.flush()
            for row in lines:
                line_no = int(row[3]) if len(row) > 3 and row[3] is not None else len(order.lines) + 1
                item_code = str(row[4]).strip() if len(row) > 4 and row[4] else None
                item = db.query(Item).filter(Item.item_code == item_code).first()
                if not item:
                    raise HTTPException(status_code=400, detail=f"Item {item_code} not found for order {order_no}")
                qty = Decimal(row[5]) if len(row) > 5 and row[5] is not None else Decimal("0")
                batch_no = str(row[6]).strip() if len(row) > 6 and row[6] else None
                line = OutboundOrderLine(
                    order_id=order.id,
                    line_no=line_no,
                    item_id=item.id,
                    quantity=qty,
                    batch_no=batch_no,
                )
                db.add(line)
            created += 1
    except Exception:
        db.rollback()
        raise
    else:
        db.commit()
    return BaseResponse(data={"created": created})
