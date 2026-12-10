from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.database.db import Base, SessionLocal, engine
from app.routes import (
    admin_routes,
    auth_routes,
    dashboard_routes,
    item_routes,
    location_routes,
    match_routes,
    notification_routes,
)
from app.services.file_storage import UPLOAD_DIR
from app.services.seed_data import seed_initial_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="The Lost & Found Detective API",
    description="AI-Powered Campus Lost & Found Platform Using Multi-Agent Collaboration",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(UPLOAD_DIR)), name="uploads")

app.include_router(auth_routes.router)
app.include_router(location_routes.router)
app.include_router(item_routes.router)
app.include_router(match_routes.router)
app.include_router(notification_routes.router)
app.include_router(dashboard_routes.router)
app.include_router(admin_routes.router)


@app.get("/api/health")
def health_check():
    return {"status": "healthy", "service": "The Lost & Found Detective"}
