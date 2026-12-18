import os

from contextlib import asynccontextmanager
from . import database
from .seed import seed_demo_data

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routes import comments, events, moderation

Base.metadata.create_all(engine)  # fine for a take-home; real projects use migrations

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Starter comments, only when the database is empty (see seed.py)
    if os.getenv("SEED_DEMO", "true").lower() != "false":
        with database.SessionLocal() as db:
            seed_demo_data(db)
    yield


app = FastAPI(title="Discussion Threads", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(comments.router)
app.include_router(moderation.router)
app.include_router(events.router)
