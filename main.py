from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.api_v1.api import api_router
from app.core.config import settings
from app.db import base  # noqa: F401
from app.db.session import SessionLocal, engine
from app.services.initial_data import init_db

app = FastAPI(title=settings.project_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_hosts,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    base.Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        init_db(db)


app.include_router(api_router, prefix=settings.api_v1_str)


@app.get("/", summary="Health check")
def read_root() -> dict[str, str]:
    return {"message": "Lightweight WMS API is running"}
