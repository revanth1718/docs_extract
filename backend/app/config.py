import os


def env(key, default):
    return os.getenv(key, default)


DATABASE_URL = env("DATABASE_URL", "postgresql+psycopg2://docs:docs@db:5432/docs_extract")
LLM_BASE_URL = env("LLM_BASE_URL", "http://ollama:11434/v1")
LLM_API_KEY = env("LLM_API_KEY", "ollama")
LLM_MODEL = env("LLM_MODEL", "qwen2.5:3b")
VISION_MODEL = env("VISION_MODEL", "qwen2.5vl:3b")
LLM_TIMEOUT = int(env("LLM_TIMEOUT", "300"))
REVIEW_THRESHOLD = float(env("REVIEW_THRESHOLD", "0.8"))
MAX_RETRIES = int(env("MAX_RETRIES", "2"))
MAX_DOC_CHARS = int(env("MAX_DOC_CHARS", "12000"))
VERIFY_IMAGES_WITH_OCR = env("VERIFY_IMAGES_WITH_OCR", "true").lower() == "true"
WORKERS = int(env("WORKERS", "2"))
UPLOAD_DIR = env("UPLOAD_DIR", "/data/uploads")
MAX_UPLOAD_MB = int(env("MAX_UPLOAD_MB", "100"))
