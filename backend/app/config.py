from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STATIC = ROOT / "frontend" / "dist"
MODEL = "en_core_web_sm"
MAX_TEXT = 40_000
MAX_RESTORE_TEXT = 120_000
MAX_ENTITIES = 1_500
MAX_UPLOAD = 5 * 1024 * 1024
MAX_JSON = 8 * 1024 * 1024
MAX_PAGES = 80
SESSION_TTL = 30 * 60
ALLOWED_ORIGINS = (
    "http://127.0.0.1:8765", "http://localhost:8765",
    "http://127.0.0.1:5173", "http://localhost:5173",
)
