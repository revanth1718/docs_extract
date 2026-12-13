# docs_extract

A document extraction platform with a human-in-the-loop review step. Define the fields you need, upload documents, and let a small open LLM extract them. Anything the system is unsure about goes to a review queue, and every correction is stored.

## How it works

1. **Spaces** group documents by type or client. Each space has its own fields, extraction brief, results and statistics.
2. **Fields** come from three places: edit them by hand, describe what you want in plain words and let the LLM turn it into fields plus an extraction brief, or apply a template from the **marketplace** (and publish your own).
3. **Parsing and routing**
   - Images go straight to a vision LLM. Docling OCR runs alongside to verify the answers.
   - PDF, DOCX, PPTX, XLSX and HTML go through Docling to Markdown, then to a text LLM.
   - CSV, TXT, MD, JSON and XML are read directly.
   - Long documents are trimmed to the passages most related to your fields (`MAX_DOC_CHARS`).
4. **Validation with retries.** Each value is checked for type and required status. On failure the model gets the errors and tries again, up to `MAX_RETRIES` times.
5. **Confidence and review.** Values found verbatim in the source score high. Failed validation or missing evidence scores low. Documents with any field under `REVIEW_THRESHOLD` land in the review queue, where the reviewer sees the evidence next to the original and approves or corrects. Corrections are stored in the `corrections` table, and the Statistics tab shows straight-through rate and reviewer agreement per field.

## Run it

```
cp .env.example .env
docker compose up --build
```

- App: http://localhost:3000
- API docs: http://localhost:8000/docs

The first start downloads the LLM models (`ollama-pull`) and the Docling models, so allow a few minutes. Results from the first upload may take longer than later ones.

To use your own model server instead of the bundled Ollama, set `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL` and `VISION_MODEL` in `.env` to any OpenAI-compatible endpoint (vLLM, llama.cpp, LM Studio, a hosted API), then run `docker compose up --build db backend frontend`.

## Configuration

| Variable | Default | Purpose |
|---|---|---|
| `LLM_BASE_URL` | `http://ollama:11434/v1` | OpenAI-compatible endpoint |
| `LLM_MODEL` | `qwen2.5:3b` | Text extraction model |
| `VISION_MODEL` | `qwen2.5vl:3b` | Image extraction model |
| `REVIEW_THRESHOLD` | `0.8` | Fields below this go to review |
| `MAX_RETRIES` | `2` | Retries after validation failure |
| `MAX_DOC_CHARS` | `12000` | Text sent to the model per document |
| `VERIFY_IMAGES_WITH_OCR` | `true` | Ground vision answers against OCR text |
| `WORKERS` | `2` | Documents processed in parallel |
| `MAX_UPLOAD_MB` | `100` | Upload size limit |

## Layout

```
backend/    FastAPI, SQLAlchemy, Docling (parsing, extraction, pipeline, API)
frontend/   React and Vite, served by nginx
docker-compose.yml   db (Postgres), ollama, backend, frontend
```

## Current limits

- No authentication yet. Run it on a trusted network.
- Tables are created at startup. There are no migrations yet.
- Legacy `.doc`, `.ppt` and `.xls` files are not supported.
- Docling conversions run one at a time. LLM calls run in parallel up to `WORKERS`.
- Small models make mistakes. Use a larger model for harder documents.
