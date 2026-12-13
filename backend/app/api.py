import csv
import io
import mimetypes
import uuid
from pathlib import Path

import httpx
from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import config, extraction, parsing, pipeline
from .db import get_db
from .models import Correction, Document, Extraction, Space, Template

router = APIRouter(prefix="/api")


class SpaceIn(BaseModel):
    name: str
    description: str = ""


class SpaceUpdate(BaseModel):
    name: str | None = None
    description: str | None = None
    instructions: str | None = None
    fields: list[dict] | None = None


class Describe(BaseModel):
    description: str


class Publish(BaseModel):
    space_id: int
    name: str
    description: str = ""


class Review(BaseModel):
    fields: dict[str, str | None] = {}
    approve: bool = True


def get_or_404(db, model, item_id):
    item = db.get(model, item_id)
    if not item:
        raise HTTPException(404, f"{model.__name__} not found")
    return item


def space_out(s, extra=None):
    return {
        "id": s.id,
        "name": s.name,
        "description": s.description,
        "instructions": s.instructions,
        "fields": s.fields,
        "created_at": s.created_at,
        **(extra or {}),
    }


def extraction_out(e):
    return {
        "id": e.id,
        "name": e.name,
        "type": e.type,
        "value": e.value,
        "confidence": e.confidence,
        "evidence": e.evidence,
        "error": e.error,
        "status": e.status,
    }


def doc_out(d, detail=False):
    out = {
        "id": d.id,
        "space_id": d.space_id,
        "space_name": d.space.name,
        "filename": d.filename,
        "route": d.route,
        "status": d.status,
        "error": d.error,
        "avg_confidence": d.avg_confidence,
        "created_at": d.created_at,
    }
    if detail:
        out |= {
            "attempts": d.attempts,
            "parsed_text": (d.parsed_text or "")[:30000],
            "extractions": [extraction_out(e) for e in d.extractions],
        }
    return out


@router.get("/health")
def health():
    return {"ok": True}


@router.get("/spaces")
def list_spaces(db: Session = Depends(get_db)):
    rows = db.execute(
        select(
            Space,
            func.count(Document.id),
            func.count(Document.id).filter(Document.status == "review"),
        )
        .outerjoin(Document)
        .group_by(Space.id)
        .order_by(Space.id.desc())
    ).all()
    return [space_out(s, {"document_count": n, "review_count": r}) for s, n, r in rows]


@router.post("/spaces")
def create_space(body: SpaceIn, db: Session = Depends(get_db)):
    if not body.name.strip():
        raise HTTPException(422, "Space name is required")
    space = Space(name=body.name.strip(), description=body.description, instructions="", fields=[])
    db.add(space)
    db.commit()
    return space_out(space)


@router.get("/spaces/{sid}")
def get_space(sid: int, db: Session = Depends(get_db)):
    return space_out(get_or_404(db, Space, sid))


@router.put("/spaces/{sid}")
def update_space(sid: int, body: SpaceUpdate, db: Session = Depends(get_db)):
    space = get_or_404(db, Space, sid)
    if body.name is not None:
        space.name = body.name.strip() or space.name
    if body.description is not None:
        space.description = body.description
    if body.instructions is not None:
        space.instructions = body.instructions
    if body.fields is not None:
        space.fields = extraction.clean_fields(body.fields)
    db.commit()
    return space_out(space)


@router.delete("/spaces/{sid}")
def delete_space(sid: int, db: Session = Depends(get_db)):
    space = get_or_404(db, Space, sid)
    for doc in space.documents:
        Path(doc.stored_path).unlink(missing_ok=True)
    db.delete(space)
    db.commit()
    return {"ok": True}


@router.post("/fields/generate")
def generate_fields(body: Describe):
    if not body.description.strip():
        raise HTTPException(422, "Describe what you want to extract")
    try:
        result = extraction.fields_from_description(body.description)
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"The language model is not reachable: {exc}")
    if not result["fields"]:
        raise HTTPException(422, "No fields could be derived. Try describing the values you need in more detail.")
    return result


@router.get("/marketplace")
def marketplace(db: Session = Depends(get_db)):
    templates = db.scalars(select(Template).order_by(Template.uses.desc(), Template.id)).all()
    return [
        {"id": t.id, "name": t.name, "description": t.description, "instructions": t.instructions, "fields": t.fields, "uses": t.uses}
        for t in templates
    ]


@router.post("/marketplace")
def publish(body: Publish, db: Session = Depends(get_db)):
    space = get_or_404(db, Space, body.space_id)
    if not space.fields:
        raise HTTPException(400, "Save at least one field before publishing")
    template = Template(
        name=body.name.strip() or space.name,
        description=body.description,
        instructions=space.instructions,
        fields=space.fields,
    )
    db.add(template)
    db.commit()
    return {"id": template.id}


@router.post("/spaces/{sid}/apply-template/{tid}")
def apply_template(sid: int, tid: int, db: Session = Depends(get_db)):
    space = get_or_404(db, Space, sid)
    template = get_or_404(db, Template, tid)
    space.fields = [dict(f) for f in template.fields]
    space.instructions = template.instructions
    template.uses += 1
    db.commit()
    return space_out(space)


@router.get("/spaces/{sid}/documents")
def list_documents(sid: int, db: Session = Depends(get_db)):
    get_or_404(db, Space, sid)
    docs = db.scalars(select(Document).where(Document.space_id == sid).order_by(Document.id.desc())).all()
    return [doc_out(d) for d in docs]


@router.post("/spaces/{sid}/documents")
def upload(sid: int, files: list[UploadFile], db: Session = Depends(get_db)):
    space = get_or_404(db, Space, sid)
    if not space.fields:
        raise HTTPException(400, "Define fields for this space before uploading documents")
    created = []
    for file in files:
        ext = Path(file.filename or "").suffix.lower()
        if ext not in parsing.SUPPORTED:
            raise HTTPException(415, f"Unsupported file type '{ext}'. Supported: {', '.join(sorted(parsing.SUPPORTED))}")
        data = file.file.read()
        if len(data) > config.MAX_UPLOAD_MB * 1024 * 1024:
            raise HTTPException(413, f"{file.filename} is larger than {config.MAX_UPLOAD_MB} MB")
        path = Path(config.UPLOAD_DIR) / f"{uuid.uuid4().hex}{ext}"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        doc = Document(
            space_id=space.id,
            filename=file.filename,
            stored_path=str(path),
            mime=mimetypes.guess_type(file.filename)[0] or "application/octet-stream",
        )
        db.add(doc)
        created.append(doc)
    db.commit()
    for doc in created:
        pipeline.submit(doc.id)
    return [doc_out(d) for d in created]


@router.get("/documents/{did}")
def get_document(did: int, db: Session = Depends(get_db)):
    return doc_out(get_or_404(db, Document, did), detail=True)


@router.get("/documents/{did}/file")
def document_file(did: int, db: Session = Depends(get_db)):
    doc = get_or_404(db, Document, did)
    return FileResponse(doc.stored_path, media_type=doc.mime, filename=doc.filename, content_disposition_type="inline")


@router.post("/documents/{did}/reprocess")
def reprocess(did: int, db: Session = Depends(get_db)):
    doc = get_or_404(db, Document, did)
    doc.status = "queued"
    db.commit()
    pipeline.submit(doc.id)
    return doc_out(doc)


@router.delete("/documents/{did}")
def delete_document(did: int, db: Session = Depends(get_db)):
    doc = get_or_404(db, Document, did)
    Path(doc.stored_path).unlink(missing_ok=True)
    db.delete(doc)
    db.commit()
    return {"ok": True}


@router.post("/documents/{did}/review")
def review(did: int, body: Review, db: Session = Depends(get_db)):
    doc = get_or_404(db, Document, did)
    for e in doc.extractions:
        if e.name in body.fields:
            new = (body.fields[e.name] or "").strip() or None
            if new != e.value:
                db.add(Correction(document_id=doc.id, field=e.name, predicted=e.value, corrected=new))
                e.value, e.status, e.confidence, e.error = new, "corrected", 1.0, None
                continue
        if body.approve and e.status == "review":
            e.status, e.error = "approved", None
    if body.approve:
        doc.status = "approved"
    db.commit()
    return doc_out(doc, detail=True)


@router.get("/review-queue")
def review_queue(db: Session = Depends(get_db)):
    docs = db.scalars(select(Document).where(Document.status == "review").order_by(Document.avg_confidence)).all()
    return [doc_out(d) for d in docs]


@router.get("/spaces/{sid}/stats")
def stats(sid: int, db: Session = Depends(get_db)):
    get_or_404(db, Space, sid)
    by_status = dict(
        db.execute(select(Document.status, func.count()).where(Document.space_id == sid).group_by(Document.status)).all()
    )
    auto = db.scalar(select(func.count()).select_from(Document).where(Document.space_id == sid, Document.auto.is_(True)))
    finished = by_status.get("approved", 0) + by_status.get("review", 0)
    per_field = {}
    rows = db.execute(
        select(Extraction.name, Extraction.status, Extraction.confidence).join(Document).where(Document.space_id == sid)
    )
    for name, status, confidence in rows:
        item = per_field.setdefault(name, {"field": name, "total": 0, "confidence": 0.0, "reviewed": 0, "corrected": 0})
        item["total"] += 1
        item["confidence"] += confidence or 0
        item["reviewed"] += status in ("approved", "corrected")
        item["corrected"] += status == "corrected"
    fields = [
        {
            "field": i["field"],
            "total": i["total"],
            "avg_confidence": i["confidence"] / i["total"],
            "reviewed": i["reviewed"],
            "human_agreement": 1 - i["corrected"] / i["reviewed"] if i["reviewed"] else None,
        }
        for i in per_field.values()
    ]
    return {
        "documents": sum(by_status.values()),
        "by_status": by_status,
        "straight_through_rate": auto / finished if finished else None,
        "fields": fields,
    }


@router.get("/spaces/{sid}/export")
def export(sid: int, db: Session = Depends(get_db)):
    space = get_or_404(db, Space, sid)
    names = [f["name"] for f in space.fields]
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["document", "status", *names])
    docs = db.scalars(
        select(Document).where(Document.space_id == sid, Document.status.in_(["approved", "review"])).order_by(Document.id)
    )
    for doc in docs:
        values = {e.name: e.value for e in doc.extractions}
        writer.writerow([doc.filename, doc.status, *[values.get(n) for n in names]])
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="space_{sid}.csv"'},
    )
