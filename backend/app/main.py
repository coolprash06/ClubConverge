from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import engine, Base, SessionLocal
from app.models.user import User
from app.models.event import Event
from app.seed.users import seed_users
from app.auth import router as auth_router
from app.routers.events import router as events_router
from app.routers.verdicts import router as verdicts_router
from app.models.response import Vote, VolunteerAvailability
from app.models.verdict import Verdict

# Create database tables
Base.metadata.create_all(bind=engine)

# Idempotent DB compatibility check for new AI columns
from sqlalchemy import text
with engine.begin() as conn:
    result = conn.execute(text("PRAGMA table_info(verdicts)")).fetchall()
    if result:
        column_names = [row[1] for row in result]
        if "ai_verdict" not in column_names:
            conn.execute(text("ALTER TABLE verdicts ADD COLUMN ai_verdict TEXT"))
        if "ai_verdict_status" not in column_names:
            conn.execute(text("ALTER TABLE verdicts ADD COLUMN ai_verdict_status VARCHAR DEFAULT 'disabled'"))

from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    db = SessionLocal()
    try:
        seed_users(db)
    finally:
        db.close()
    yield

app = FastAPI(title=settings.APP_NAME, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/api/auth", tags=["auth"])
app.include_router(events_router)
app.include_router(verdicts_router)

@app.get("/health")
def health_check():
    return {"status": "ok"}
