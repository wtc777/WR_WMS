from fastapi import APIRouter

from app.api.api_v1.endpoints import (
    auth,
    inbound,
    imports,
    inventory,
    items,
    outbound,
    partners,
    roles,
    users,
    warehouses,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(roles.router)
api_router.include_router(users.router)
api_router.include_router(items.router)
api_router.include_router(partners.router)
api_router.include_router(warehouses.router)
api_router.include_router(inbound.router)
api_router.include_router(imports.router)
api_router.include_router(outbound.router)
api_router.include_router(inventory.router)
