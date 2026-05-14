import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.bootstrap import ensure_bootstrap_admin
from backend.database import Base, SessionLocal, apply_sqlite_schema_fixes, engine
from backend.routes import admin as admin_routes
from backend.routes import auth as auth_routes
from backend.routes import users as users_routes
from backend.routes import worker as worker_routes

logging.basicConfig(level=logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    apply_sqlite_schema_fixes()
    db = SessionLocal()
    try:
        ensure_bootstrap_admin(db)
    finally:
        db.close()
    yield


app = FastAPI(title="Secret Santa API", lifespan=lifespan)

app.include_router(auth_routes.router, prefix="/api/auth", tags=["auth"])
app.include_router(users_routes.router, prefix="/api/users", tags=["users"])
app.include_router(admin_routes.router, prefix="/api/admin", tags=["admin"])
app.include_router(worker_routes.router, prefix="/api/worker", tags=["worker"])


@app.get("/health")
def health():
    return {"status": "ok"}
