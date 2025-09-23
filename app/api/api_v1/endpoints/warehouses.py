from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps.deps import get_current_active_user, get_current_admin, get_db
from app.models.warehouse import Location, Warehouse, WarehouseZone
from app.schemas.common import BaseResponse
from app.schemas.warehouse import (
    LocationCreate,
    LocationOut,
    LocationUpdate,
    WarehouseCreate,
    WarehouseOut,
    WarehouseUpdate,
    ZoneCreate,
    ZoneOut,
    ZoneUpdate,
)

router = APIRouter(prefix="/warehouses", tags=["warehouses"])


@router.get("", response_model=BaseResponse, summary="List warehouses")
def list_warehouses(
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, gt=0, le=200),
    keyword: str | None = Query(None),
) -> BaseResponse:
    query = db.query(Warehouse)
    if keyword:
        like_keyword = f"%{keyword}%"
        query = query.filter(Warehouse.code.ilike(like_keyword) | Warehouse.name.ilike(like_keyword))
    total = query.count()
    warehouses = query.offset(skip).limit(limit).all()
    items = [WarehouseOut.from_orm(warehouse) for warehouse in warehouses]
    data = {"items": items, "total": total, "skip": skip, "limit": limit}
    return BaseResponse(data=data)


@router.post("", response_model=BaseResponse, summary="Create warehouse")
def create_warehouse(
    warehouse_in: WarehouseCreate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_admin),
) -> BaseResponse:
    if db.query(Warehouse).filter(Warehouse.code == warehouse_in.code).first():
        raise HTTPException(status_code=400, detail="Warehouse code already exists")
    warehouse = Warehouse(
        code=warehouse_in.code,
        name=warehouse_in.name,
        address=warehouse_in.address,
        contact=warehouse_in.contact,
        phone=warehouse_in.phone,
    )
    db.add(warehouse)
    db.flush()
    if warehouse_in.zones:
        for zone_in in warehouse_in.zones:
            zone = WarehouseZone(code=zone_in.code, name=zone_in.name, warehouse_id=warehouse.id)
            db.add(zone)
    db.flush()
    if warehouse_in.locations:
        for loc_in in warehouse_in.locations:
            location = Location(
                code=loc_in.code,
                name=loc_in.name,
                warehouse_id=warehouse.id,
                zone_id=loc_in.zone_id,
                location_type=loc_in.location_type,
                is_active=loc_in.is_active,
            )
            db.add(location)
    db.commit()
    db.refresh(warehouse)
    return BaseResponse(data=WarehouseOut.from_orm(warehouse))


@router.get("/{warehouse_id}", response_model=BaseResponse, summary="Get warehouse detail")
def get_warehouse(
    warehouse_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
) -> BaseResponse:
    warehouse = db.get(Warehouse, warehouse_id)
    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    return BaseResponse(data=WarehouseOut.from_orm(warehouse))


@router.put("/{warehouse_id}", response_model=BaseResponse, summary="Update warehouse")
def update_warehouse(
    warehouse_id: int,
    warehouse_in: WarehouseUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_admin),
) -> BaseResponse:
    warehouse = db.get(Warehouse, warehouse_id)
    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    update_data = warehouse_in.dict(exclude_unset=True)
    for field, value in update_data.items():
        setattr(warehouse, field, value)
    db.add(warehouse)
    db.commit()
    db.refresh(warehouse)
    return BaseResponse(data=WarehouseOut.from_orm(warehouse))


@router.delete("/{warehouse_id}", response_model=BaseResponse, summary="Delete warehouse")
def delete_warehouse(warehouse_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    warehouse = db.get(Warehouse, warehouse_id)
    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    if warehouse.locations:
        raise HTTPException(status_code=400, detail="Cannot delete warehouse with locations")
    db.delete(warehouse)
    db.commit()
    return BaseResponse(message="Warehouse deleted")


@router.post("/{warehouse_id}/zones", response_model=BaseResponse, summary="Create zone")
def create_zone(
    warehouse_id: int,
    zone_in: ZoneCreate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_admin),
) -> BaseResponse:
    warehouse = db.get(Warehouse, warehouse_id)
    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    if (
        db.query(WarehouseZone)
        .filter(WarehouseZone.warehouse_id == warehouse_id, WarehouseZone.code == zone_in.code)
        .first()
    ):
        raise HTTPException(status_code=400, detail="Zone code already exists in warehouse")
    zone = WarehouseZone(code=zone_in.code, name=zone_in.name, warehouse_id=warehouse_id)
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return BaseResponse(data=ZoneOut.from_orm(zone))


@router.put("/zones/{zone_id}", response_model=BaseResponse, summary="Update zone")
def update_zone(zone_id: int, zone_in: ZoneUpdate, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    zone = db.get(WarehouseZone, zone_id)
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    if zone_in.name is not None:
        zone.name = zone_in.name
    db.add(zone)
    db.commit()
    db.refresh(zone)
    return BaseResponse(data=ZoneOut.from_orm(zone))


@router.delete("/zones/{zone_id}", response_model=BaseResponse, summary="Delete zone")
def delete_zone(zone_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    zone = db.get(WarehouseZone, zone_id)
    if not zone:
        raise HTTPException(status_code=404, detail="Zone not found")
    if zone.locations:
        raise HTTPException(status_code=400, detail="Zone has related locations")
    db.delete(zone)
    db.commit()
    return BaseResponse(message="Zone deleted")


@router.get("/{warehouse_id}/locations", response_model=BaseResponse, summary="List warehouse locations")
def list_locations(
    warehouse_id: int,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_active_user),
    include_inactive: bool = Query(False),
) -> BaseResponse:
    query = db.query(Location).filter(Location.warehouse_id == warehouse_id)
    if not include_inactive:
        query = query.filter(Location.is_active.is_(True))
    locations = query.order_by(Location.code).all()
    return BaseResponse(data=[LocationOut.from_orm(loc) for loc in locations])


@router.post("/{warehouse_id}/locations", response_model=BaseResponse, summary="Create location")
def create_location(
    warehouse_id: int,
    location_in: LocationCreate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_admin),
) -> BaseResponse:
    warehouse = db.get(Warehouse, warehouse_id)
    if not warehouse:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    if (
        db.query(Location)
        .filter(Location.warehouse_id == warehouse_id, Location.code == location_in.code)
        .first()
    ):
        raise HTTPException(status_code=400, detail="Location code already exists in warehouse")
    if location_in.zone_id:
        zone = db.get(WarehouseZone, location_in.zone_id)
        if not zone or zone.warehouse_id != warehouse_id:
            raise HTTPException(status_code=400, detail="Zone does not belong to warehouse")
    location = Location(
        code=location_in.code,
        name=location_in.name,
        warehouse_id=warehouse_id,
        zone_id=location_in.zone_id,
        location_type=location_in.location_type,
        is_active=location_in.is_active,
    )
    db.add(location)
    db.commit()
    db.refresh(location)
    return BaseResponse(data=LocationOut.from_orm(location))


@router.put("/locations/{location_id}", response_model=BaseResponse, summary="Update location")
def update_location(
    location_id: int,
    location_in: LocationUpdate,
    db: Session = Depends(get_db),
    _: None = Depends(get_current_admin),
) -> BaseResponse:
    location = db.get(Location, location_id)
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    update_data = location_in.dict(exclude_unset=True)
    if "zone_id" in update_data and update_data["zone_id"]:
        zone = db.get(WarehouseZone, update_data["zone_id"])
        if not zone or zone.warehouse_id != location.warehouse_id:
            raise HTTPException(status_code=400, detail="Zone does not belong to warehouse")
    for field, value in update_data.items():
        setattr(location, field, value)
    db.add(location)
    db.commit()
    db.refresh(location)
    return BaseResponse(data=LocationOut.from_orm(location))


@router.delete("/locations/{location_id}", response_model=BaseResponse, summary="Delete location")
def delete_location(location_id: int, db: Session = Depends(get_db), _: None = Depends(get_current_admin)) -> BaseResponse:
    location = db.get(Location, location_id)
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    db.delete(location)
    db.commit()
    return BaseResponse(message="Location deleted")
