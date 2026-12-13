import time
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import select

from . import models, pipeline
from .api import router
from .db import Base, SessionLocal, engine
from .models import Document
from .seed import seed


def init_schema():
    for attempt in range(30):
        try:
            Base.metadata.create_all(engine)
            return
        except Exception:
            if attempt == 29:
                raise
            time.sleep(2)


@asynccontextmanager
async def lifespan(app):
    init_schema()
    with SessionLocal() as db:
        seed(db)
        for doc in db.scalars(select(Document).where(Document.status.in_(["queued", "processing"]))):
            pipeline.submit(doc.id)
    yield


app = FastAPI(title="docs_extract", lifespan=lifespan)
app.include_router(router)
