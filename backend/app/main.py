import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routes import comments, events, moderation

Base.metadata.create_all(engine)  # fine for a take-home; real projects use migrations

app = FastAPI(title="Discussion Threads")
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(comments.router)
app.include_router(moderation.router)
app.include_router(events.router)
