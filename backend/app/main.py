import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.db import create_db_and_tables
from app import models # Ensure models are registered

# Align app logs with uvicorn (use uvicorn.error handlers/format)
uvicorn_logger = logging.getLogger("uvicorn.error")
logging.getLogger("app").handlers = uvicorn_logger.handlers
logging.getLogger("app.services").handlers = uvicorn_logger.handlers
logging.getLogger("app").setLevel(logging.INFO)
logging.getLogger("app.services").setLevel(logging.INFO)

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(title="Loginx API", version="0.1.0", lifespan=lifespan)

origins = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


from app.api import probe, tasks

app.include_router(probe.router, prefix="/api/probe", tags=["probe"])
app.include_router(tasks.router, prefix="/api/tasks", tags=["tasks"])

@app.get("/")
def read_root():
    return {"message": "Welcome to Loginx API"}

@app.get("/health")
def health_check():
    return {"status": "ok"}
