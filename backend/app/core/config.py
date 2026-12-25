import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY")
SARVAM_MODEL = os.getenv("SARVAM_MODEL", "sarvam-105b-conversations")
DATABASE_PATH = Path(os.getenv("CARELOOP_DATABASE_PATH", PROJECT_ROOT / "backend" / "careloop.db"))
MAX_VOICE_UPLOAD_BYTES = 10 * 1024 * 1024
MAX_VOICE_DURATION_SECONDS = 30
