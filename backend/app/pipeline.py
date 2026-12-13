from concurrent.futures import ThreadPoolExecutor

from sqlalchemy import delete

from . import config, extraction, parsing
from .db import SessionLocal
from .models import Document, Extraction

executor = ThreadPoolExecutor(max_workers=config.WORKERS)


def submit(doc_id):
    executor.submit(process, doc_id)


def process(doc_id):
    with SessionLocal() as db:
        doc = db.get(Document, doc_id)
        if not doc:
            return
        space = doc.space
        doc.status, doc.error = "processing", None
        db.commit()
        try:
            if not space.fields:
                raise ValueError("This space has no fields defined")
            loaded = parsing.load(doc.stored_path, doc.filename)
            if loaded["route"] == "text" and not loaded["text"].strip():
                raise ValueError("No text could be extracted from this file")
            results, attempts = extraction.run(space.fields, space.instructions, **loaded)
        except Exception as exc:
            doc.status, doc.error = "failed", str(exc)[:500]
            db.commit()
            return

        db.execute(delete(Extraction).where(Extraction.document_id == doc.id))
        flagged = False
        for r in results:
            needs_review = bool(r["error"]) or r["confidence"] < config.REVIEW_THRESHOLD
            flagged = flagged or needs_review
            db.add(Extraction(document_id=doc.id, status="review" if needs_review else "auto", **r))
        doc.route = loaded["route"]
        doc.attempts = attempts
        doc.parsed_text = loaded["text"]
        doc.avg_confidence = sum(r["confidence"] for r in results) / len(results)
        doc.status = "review" if flagged else "approved"
        doc.auto = not flagged
        db.commit()
